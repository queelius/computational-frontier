"""Test suite for queelius/computational-frontier across all four verification tracks."""

from __future__ import annotations

import copy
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
    errors = validate.validate_repo(REPO_ROOT, typecheck_lean=False, run_verifiers=True)
    assert errors == [], f"Validation failed: {errors}"


def test_problem_count_unique_ids_and_all_tracks_represented() -> None:
    problems = build_site.load_problems(REPO_ROOT)
    assert len(problems) >= 11
    ids = [p["id"] for p in problems]
    assert len(ids) == len(set(ids))

    tracks = {p["track"] for p in problems}
    vkinds = {p["verification"]["kind"] for p in problems}
    assert tracks == {"mathematics", "computer-science", "biomedicine-oncology", "empirical-science"}
    assert vkinds == {"lean4-proof", "executable-verifier", "evidence-agreement", "prospective-program"}

    for p in problems:
        pdir = REPO_ROOT / "problems" / p["id"]
        assert (pdir / "README.md").is_file()
        verif = p["verification"]
        if verif["kind"] == "lean4-proof":
            assert (pdir / p["lean_statement"]).is_file()
        else:
            assert (pdir / verif["verifier"]).is_file()
        if "pins" in verif:
            assert (pdir / verif["pins"]).is_file()
        if "answer_schema" in verif:
            assert (pdir / verif["answer_schema"]).is_file()


def test_site_and_readme_are_in_sync() -> None:
    assert build_site.build(REPO_ROOT, check=True) == 0
    assert (REPO_ROOT / "site" / "join.txt").read_text(encoding="utf-8") == (
        REPO_ROOT / "docs" / "join.txt"
    ).read_text(encoding="utf-8")
    assert (REPO_ROOT / "site" / "VALIDATION.md").read_text(encoding="utf-8") == (
        REPO_ROOT / "docs" / "VALIDATION.md"
    ).read_text(encoding="utf-8")
    payload = json.loads((REPO_ROOT / "site" / "problems.json").read_text(encoding="utf-8"))
    assert payload["schema_version"] == 2
    assert payload["count"] == len(payload["problems"]) >= 11
    assert set(payload["verification_kinds"]) == {
        "lean4-proof",
        "executable-verifier",
        "evidence-agreement",
        "prospective-program",
    }
    html_text = (REPO_ROOT / "site" / "index.html").read_text(encoding="utf-8")
    assert "Non-claims:" in html_text
    assert "VALIDATION.md" in html_text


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

    bad_jsonl = tmp_path / "data.jsonl"
    bad_jsonl.write_text('{"p": "/' + 'Users' + '/alice/file"}\n', encoding="utf-8")
    errs_jsonl = validate.check_privacy_and_secrets(tmp_path)
    assert any("personal macOS home path" in e for e in errs_jsonl)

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
    assert "docs/VALIDATION" in ci_text
    assert "AGENTS" in ci_text
    assert "problems/*/verify.py" in ci_text
    assert "problems/*/schema.answer.json" in ci_text
    assert "problems/*/data/**" in ci_text
    assert '"verification"' in ci_text
    assert '"non_claims"' in ci_text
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


@pytest.mark.parametrize(
    "verifier_path",
    sorted((REPO_ROOT / "problems").glob("*/verify.py")),
    ids=lambda p: p.parent.name,
)
def test_verifier_self_tests_pass_even_under_python_O(verifier_path: Path) -> None:
    """Every verifier's --self-test (including rejection controls) must pass under python -O."""
    proc = subprocess.run(
        [sys.executable, "-O", str(verifier_path), "--self-test"],
        cwd=verifier_path.parent,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert proc.returncode == 0, f"{verifier_path} --self-test failed under -O:\n{proc.stdout}\n{proc.stderr}"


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
# Verification contract & negative/rejection controls across all 4 tracks
# ---------------------------------------------------------------------------

LEAN = validate.find_lean(REPO_ROOT)
needs_lean = pytest.mark.skipif(LEAN is None, reason="pinned Lean toolchain not installed")


def _problem(pid: str) -> dict:
    return json.loads((REPO_ROOT / "problems" / pid / "problem.json").read_text(encoding="utf-8"))


def test_lean_targets_are_required_for_lean4_proof() -> None:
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


def test_every_lean_problem_has_an_exact_target_with_a_hole() -> None:
    lean_problems = [
        p for p in build_site.load_problems(REPO_ROOT) if p["verification"]["kind"] == "lean4-proof"
    ]
    assert len(lean_problems) >= 8
    for p in lean_problems:
        exact = [t for t in p["lean_targets"] if t["role"] == "exact"]
        assert exact, f"{p['id']} has no exact target"
        assert all(t["holes"] for t in exact), p["id"]


def test_biomedicine_and_evidence_agreement_require_non_claims() -> None:
    data = _problem("oncology-biomarker-evidence-map")
    del data["non_claims"]
    errs = validate.validate_problem_data(data, "oncology-biomarker-evidence-map")
    assert any("non_claims" in e for e in errs), errs

    data2 = _problem("oncology-biomarker-evidence-map")
    data2["non_claims"] = []
    errs2 = validate.validate_problem_data(data2, "oncology-biomarker-evidence-map")
    assert any("non_claims" in e for e in errs2), errs2


def test_evidence_agreement_requires_at_least_two_runs() -> None:
    data = _problem("oncology-biomarker-evidence-map")
    data["verification"]["agreement_rule"]["min_independent_runs"] = 1
    errs = validate.validate_problem_data(data, "oncology-biomarker-evidence-map")
    assert any("min_independent_runs" in e for e in errs), errs


def test_verification_tier_mismatch_is_rejected() -> None:
    data = _problem("mm-rank-3x3-int")
    data["verification"]["tier"] = "tier2-agreement"
    errs = validate.validate_problem_data(data, "mm-rank-3x3-int")
    assert any("tier1-machine" in e for e in errs), errs

    data2 = _problem("prospective-respiratory-forecast")
    data2["verification"]["tier"] = "tier1-machine"
    errs2 = validate.validate_problem_data(data2, "prospective-respiratory-forecast")
    assert any("tier1-prospective" in e for e in errs2), errs2


def test_pins_tampering_and_path_traversal_rejected(tmp_path: Path) -> None:
    pdir = tmp_path / "demo-prob"
    shutil.copytree(REPO_ROOT / "problems" / "mm-rank-3x3-int", pdir)
    assert validate.check_pins_file(pdir, "data/pins.json") == []

    # Tamper with pinned baseline file
    baseline = pdir / "data" / "baseline_rank23.json"
    baseline.write_text(baseline.read_text(encoding="utf-8") + " ", encoding="utf-8")
    errs = validate.check_pins_file(pdir, "data/pins.json")
    assert any("SHA-256 mismatch" in e for e in errs), errs

    # Reject path traversal in pins.json
    pins = json.loads((pdir / "data" / "pins.json").read_text(encoding="utf-8"))
    pins["files"] = {"../escape.txt": "0" * 64}
    (pdir / "data" / "pins.json").write_text(json.dumps(pins), encoding="utf-8")
    errs2 = validate.check_pins_file(pdir, "data/pins.json")
    assert any("missing or unsafe" in e for e in errs2), errs2


def test_domain_label_derived_structurally_without_hardcoded_table() -> None:
    assert build_site.get_domain_label({"domain": "tensor-complexity"}) == "Tensor Complexity"
    assert build_site.get_domain_label({"domain": "precision-oncology"}) == "Precision Oncology"
    assert (
        build_site.get_domain_label({"domain": "finite-geometry", "domain_label": "Finite Geometry & Complexity"})
        == "Finite Geometry & Complexity"
    )


@needs_lean
def test_lean_targets_resolve_in_every_lean_statement() -> None:
    for p in build_site.load_problems(REPO_ROOT):
        if p["verification"]["kind"] != "lean4-proof":
            continue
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
