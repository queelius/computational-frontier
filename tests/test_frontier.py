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


@pytest.mark.skipif(shutil.which("lean") is None, reason="lean binary not installed")
@pytest.mark.parametrize(
    "lean_path",
    sorted((REPO_ROOT / "problems").glob("*/Statement.lean")),
    ids=lambda p: p.parent.name,
)
def test_lean_skeletons_typecheck(lean_path: Path) -> None:
    proc = subprocess.run(
        ["lean", str(lean_path)],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert proc.returncode == 0, f"Lean failed on {lean_path}:\n{proc.stdout}\n{proc.stderr}"
