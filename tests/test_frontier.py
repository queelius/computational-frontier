"""Test suite for queelius/computational-frontier."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import build_site  # noqa: E402
import validate  # noqa: E402


def test_validate_repo_passes() -> None:
    errors = validate.validate_repo(REPO_ROOT, typecheck_lean=False)
    assert errors == [], f"Validation failed: {errors}"


def test_problem_count_and_unique_ids() -> None:
    problems = build_site.load_problems(REPO_ROOT)
    assert len(problems) >= 6
    ids = [p["id"] for p in problems]
    assert len(ids) == len(set(ids))
    for p in problems:
        pdir = REPO_ROOT / "problems" / p["id"]
        assert (pdir / "README.md").is_file()
        assert (pdir / p["lean_statement"]).is_file()


def test_site_and_readme_are_in_sync() -> None:
    assert build_site.build(REPO_ROOT, check=True) == 0
    assert (REPO_ROOT / "site" / "join.txt").read_text(encoding="utf-8") == (
        REPO_ROOT / "docs" / "join.txt"
    ).read_text(encoding="utf-8")
    payload = json.loads((REPO_ROOT / "site" / "problems.json").read_text(encoding="utf-8"))
    assert payload["count"] == len(payload["problems"]) >= 6


def test_forbidden_tokens_rejected_in_proof_lean(tmp_path: Path) -> None:
    for bad_token in ("sorry", "admit", "native_decide", "axiom fake : False", "unsafe def f := 1"):
        p = tmp_path / "Proof.lean"
        p.write_text(f"theorem t : True := by\n  {bad_token}\n", encoding="utf-8")
        errs = validate.check_lean_file(p, is_skeleton=False)
        assert errs, f"Expected Proof.lean containing {bad_token!r} to be rejected"


def test_sorry_allowed_only_in_skeleton_not_proof(tmp_path: Path) -> None:
    p = tmp_path / "Statement.lean"
    p.write_text("theorem t : True := by\n  sorry\n", encoding="utf-8")
    assert validate.check_lean_file(p, is_skeleton=True) == []
    assert len(validate.check_lean_file(p, is_skeleton=False)) == 1


def test_comments_do_not_trigger_false_positives_in_proof(tmp_path: Path) -> None:
    p = tmp_path / "Proof.lean"
    p.write_text(
        "/- Never use sorry or native_decide here! -/\n"
        "-- No sorry in comments\n"
        "theorem t : True := trivial\n",
        encoding="utf-8",
    )
    assert validate.check_lean_file(p, is_skeleton=False) == []


def test_privacy_scanner_catches_personal_paths_and_tokens(tmp_path: Path) -> None:
    bad_file = tmp_path / "leak.txt"
    bad_file.write_text("path=/" + "home" + "/alice/secret\n", encoding="utf-8")
    errs = validate.check_privacy_and_secrets(tmp_path)
    assert any("personal Linux home path" in e for e in errs)

    bad_tok = tmp_path / "tok.txt"
    bad_tok.write_text("token=" + "ghp_" + "A" * 30 + "\n", encoding="utf-8")
    errs2 = validate.check_privacy_and_secrets(tmp_path)
    assert any("GitHub personal token" in e for e in errs2)


def test_workflows_obey_security_rules() -> None:
    wf_dir = REPO_ROOT / ".github" / "workflows"
    ci_text = (wf_dir / "ci.yml").read_text(encoding="utf-8")
    for wf in wf_dir.glob("*.yml"):
        text = wf.read_text(encoding="utf-8")
        assert "pull_request_target" not in text, f"{wf.name} must never use pull_request_target"
    assert "contents: read" in ci_text
    assert "docs/join" in ci_text
    assert "AGENTS" in ci_text
    assert (REPO_ROOT / ".github" / "CODEOWNERS").is_file()


@pytest.mark.parametrize(
    "script_path",
    sorted((REPO_ROOT / "problems").glob("*/explore.py")),
    ids=lambda p: p.parent.name,
)
def test_explore_scripts_run_cleanly(script_path: Path) -> None:
    proc = subprocess.run(
        [sys.executable, str(script_path)],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert proc.returncode == 0, f"{script_path} failed:\n{proc.stdout}\n{proc.stderr}"


@pytest.mark.skipif(validate.find_lean(REPO_ROOT) is None, reason="pinned Lean toolchain not installed")
@pytest.mark.parametrize(
    "lean_path",
    sorted((REPO_ROOT / "problems").glob("*/Statement.lean")),
    ids=lambda p: p.parent.name,
)
def test_lean_skeletons_typecheck(lean_path: Path) -> None:
    proc = subprocess.run(
        [validate.find_lean(REPO_ROOT), str(lean_path)],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert proc.returncode == 0, f"Lean failed on {lean_path}:\n{proc.stdout}\n{proc.stderr}"


# ---------------------------------------------------------------------------
# Formal targets must not be provable without solving the problem.
# A target like `∃ k, IsExact n k` is provable classically for any n, so every
# "determine the value" target must be stated against a numeral answer hole.
# ---------------------------------------------------------------------------

LEAN = validate.find_lean(REPO_ROOT)
needs_lean = pytest.mark.skipif(LEAN is None, reason="pinned Lean toolchain not installed")


def _problem(pid: str) -> dict:
    return json.loads((REPO_ROOT / "problems" / pid / "problem.json").read_text(encoding="utf-8"))


def test_lean_targets_are_required() -> None:
    data = _problem("sumfree-partition-zmod-3")
    del data["lean_targets"]
    errs = validate.validate_problem_data(data, "sumfree-partition-zmod-3")
    assert any("lean_targets" in e for e in errs), errs


def test_exact_target_without_answer_hole_is_rejected() -> None:
    data = _problem("sumfree-partition-zmod-3")
    exact = next(t for t in data["lean_targets"] if t["role"] == "exact")
    exact["holes"] = []
    errs = validate.validate_problem_data(data, "sumfree-partition-zmod-3")
    assert any("hole" in e for e in errs), errs


def test_problem_needs_a_target_beyond_warmups() -> None:
    data = _problem("sumfree-partition-zmod-3")
    data["lean_targets"] = [t for t in data["lean_targets"] if t["role"] == "warmup"]
    errs = validate.validate_problem_data(data, "sumfree-partition-zmod-3")
    assert any("warmup" in e for e in errs), errs


def test_every_problem_has_an_exact_target_with_a_hole() -> None:
    for p in build_site.load_problems(REPO_ROOT):
        exact = [t for t in p["lean_targets"] if t["role"] == "exact"]
        assert exact, f"{p['id']} has no exact target"
        assert all(t["holes"] for t in exact), p["id"]


@needs_lean
def test_lean_targets_resolve_in_every_statement() -> None:
    for p in build_site.load_problems(REPO_ROOT):
        stmt = REPO_ROOT / "problems" / p["id"] / p["lean_statement"]
        errs = validate.check_lean_targets(stmt, p["lean_targets"], LEAN)
        assert errs == [], (p["id"], errs)


@needs_lean
def test_lean_target_check_flags_exact_target_that_ignores_its_hole(tmp_path: Path) -> None:
    stmt = tmp_path / "Statement.lean"
    stmt.write_text(
        "namespace T\n"
        "def answer : Nat := sorry\n"
        "def IsMax (k : Nat) : Prop := k < 5 ∧ ∀ n, n < 5 → n ≤ k\n"
        "theorem exact_v : ∃ k : Nat, IsMax k := by sorry\n"
        "end T\n",
        encoding="utf-8",
    )
    targets = [{"decl": "T.exact_v", "role": "exact", "holes": ["T.answer"]}]
    errs = validate.check_lean_targets(stmt, targets, LEAN)
    assert any("does not mention" in e for e in errs), errs


@needs_lean
def test_lean_target_check_flags_missing_target_and_non_nat_hole(tmp_path: Path) -> None:
    stmt = tmp_path / "Statement.lean"
    stmt.write_text("namespace T\ndef answer : Bool := sorry\nend T\n", encoding="utf-8")
    targets = [{"decl": "T.nope", "role": "exact", "holes": ["T.answer"]}]
    errs = validate.check_lean_targets(stmt, targets, LEAN)
    joined = "\n".join(errs)
    assert "T.nope" in joined and "T.answer" in joined, errs


@needs_lean
def test_lean_target_check_cannot_be_silenced_by_the_statement(tmp_path: Path) -> None:
    # Commands in the statement (here `#exit`) must not be able to skip the target checks.
    stmt = tmp_path / "Statement.lean"
    stmt.write_text("namespace T\ndef answer : Nat := sorry\nend T\n#exit\n", encoding="utf-8")
    targets = [{"decl": "T.exact_v", "role": "exact", "holes": ["T.answer"]}]
    errs = validate.check_lean_targets(stmt, targets, LEAN)
    assert any("T.exact_v" in e for e in errs), errs

    stmt.write_text(
        'namespace T\ndef answer : Nat := sorry\nend T\nmacro "#eval" "show" t:term "from" e:term : command => `(#check 0)\n',
        encoding="utf-8",
    )
    errs = validate.check_lean_targets(stmt, targets, LEAN)
    assert any("T.exact_v" in e for e in errs), errs


def test_lean_mode_fails_closed_without_lean(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(validate, "find_lean", lambda root: None)
    errs = validate.validate_repo(REPO_ROOT, typecheck_lean=True)
    assert any("Lean" in e and "lean-toolchain" in e for e in errs), errs


@needs_lean
def test_find_lean_uses_the_pinned_toolchain() -> None:
    pinned = (REPO_ROOT / "lean-toolchain").read_text(encoding="utf-8").strip()
    version = pinned.rsplit(":", 1)[-1].lstrip("v")
    out = subprocess.run([LEAN, "--version"], capture_output=True, text=True, check=True).stdout
    assert f"version {version}" in out, (pinned, out)


def test_toolchain_pin_must_be_an_official_lean_release() -> None:
    assert validate.validate_toolchain_pin("leanprover/lean4:v4.16.0\n") == []
    assert validate.validate_toolchain_pin("leanprover/lean4:v4.29.0-rc8\n") == []
    for bad in ("someone/lean4:v4.16.0", "leanprover/lean4:nightly", "leanprover/lean4:v4.16.0\nextra", ""):
        assert validate.validate_toolchain_pin(bad), bad
