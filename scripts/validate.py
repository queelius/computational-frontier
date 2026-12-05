#!/usr/bin/env python3
"""Validate all curated problems, Lean 4 proof hygiene, and repository safety rules.

Zero third-party dependencies required (uses Python standard library only).
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import tempfile
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = REPO_ROOT / "schemas" / "problem.schema.json"
PROBLEMS_DIR = REPO_ROOT / "problems"

VALID_DOMAINS = {
    "combinatorial-optimization",
    "additive-combinatorics",
    "extremal-graph-theory",
    "combinatorial-games",
    "algebraic-graph-theory",
    "boolean-complexity",
    "finite-geometry",
    "proof-complexity",
}
VALID_STATUSES = {"open", "partial", "proved", "disproved"}
VALID_DIFFICULTIES = {"warmup", "solid", "hard", "frontier"}
VALID_REF_KINDS = {"oeis", "zenodo", "hog", "github", "paper", "site"}
VALID_RESULT_KINDS = {"lean-proof", "lean-disproof", "exact-term", "lower-bound", "upper-bound"}

ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{2,63}$")
TAG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,31}$")
URL_RE = re.compile(r"^https?://\S+$")
DATE_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
LEAN_PATH_RE = re.compile(r"^[A-Za-z0-9_./-]+\.lean$")
# Fully qualified Lean declaration name; also guarantees safe interpolation into generated checks.
LEAN_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_']*(\.[A-Za-z_][A-Za-z0-9_']*)+$")
VALID_TARGET_ROLES = {"exact", "bound", "warmup"}
# elan accepts toolchains from any GitHub repository; only official Lean releases are allowed.
TOOLCHAIN_PIN_RE = re.compile(r"^leanprover/lean4:v\d+\.\d+\.\d+(-rc\d+)?$")
PY_PATH_RE = re.compile(r"^[A-Za-z0-9_./-]+\.py$")

# Forbidden tokens in contributor Proof.lean (and any non-skeleton Lean file).
FORBIDDEN_PROOF_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("sorry", re.compile(r"\bsorry\b")),
    ("admit", re.compile(r"\badmit\b")),
    ("native_decide", re.compile(r"\bnative_decide\b")),
    ("custom axiom", re.compile(r"^\s*axiom\b", re.MULTILINE)),
    ("unsafe declaration", re.compile(r"\bunsafe\b")),
    ("implemented_by", re.compile(r"\bimplemented_by\b")),
    ("extern attribute", re.compile(r"@\[.*extern.*\]")),
]

# Tokens forbidden even in Statement.lean skeletons.
FORBIDDEN_SKELETON_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("native_decide", re.compile(r"\bnative_decide\b")),
    ("unsafe declaration", re.compile(r"\bunsafe\b")),
    ("implemented_by", re.compile(r"\bimplemented_by\b")),
    ("extern attribute", re.compile(r"@\[.*extern.*\]")),
]

# Privacy / secret leak checks applied across tracked text files.
# Patterns are assembled dynamically so this validator does not self-match.
FORBIDDEN_PRIVACY_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("personal Linux home path", re.compile(r"/" + "home" + r"/[a-z0-9_.-]+", re.IGNORECASE)),
    ("personal macOS home path", re.compile(r"/" + "Users" + r"/[a-z0-9_.-]+")),
    ("HPC scratch path", re.compile(r"/" + "scratch" + r"/[a-z0-9_.-]+", re.IGNORECASE)),
    ("GitHub personal token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9_]{20,}\b")),
    ("OpenAI/Anthropic API key", re.compile(r"\bsk-(?:proj-|ant-)?[A-Za-z0-9_-]{20,}\b")),
    ("private key header", re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----")),
]

TEXT_EXTENSIONS = {
    ".md", ".txt", ".json", ".yaml", ".yml", ".py", ".lean", ".html", ".css", ".js",
    ".cff", ".toml", ".sh", "",
}


def strip_lean_comments(src: str) -> str:
    """Remove Lean 4 line (`--`) and nested block (`/- ... -/`) comments."""
    out: list[str] = []
    i = 0
    n = len(src)
    block_depth = 0
    while i < n:
        if block_depth > 0:
            if src[i : i + 2] == "/-":
                block_depth += 1
                i += 2
            elif src[i : i + 2] == "-/":
                block_depth -= 1
                i += 2
            else:
                if src[i] == "\n":
                    out.append("\n")
                i += 1
        else:
            if src[i : i + 2] == "/-":
                block_depth += 1
                i += 2
            elif src[i : i + 2] == "--":
                while i < n and src[i] != "\n":
                    i += 1
            else:
                out.append(src[i])
                i += 1
    return "".join(out)


def validate_lean_targets(targets: Any) -> list[str]:
    """Check `lean_targets` metadata: names, roles, and answer holes for exact targets."""
    if targets is None:
        return []  # reported as a missing required key
    if not isinstance(targets, list) or not targets:
        return ["lean_targets must be a non-empty list"]
    errors: list[str] = []
    seen: set[str] = set()
    for idx, t in enumerate(targets):
        where = f"lean_targets[{idx}]"
        if not isinstance(t, dict) or set(t.keys()) != {"decl", "role", "holes"}:
            errors.append(f"{where} must be an object with keys decl, role, holes")
            continue
        decl, role, holes = t["decl"], t["role"], t["holes"]
        if not isinstance(decl, str) or not LEAN_NAME_RE.match(decl):
            errors.append(f"{where}.decl must be a fully qualified Lean name, got {decl!r}")
        elif decl in seen:
            errors.append(f"{where}.decl {decl!r} is listed twice")
        else:
            seen.add(decl)
        if role not in VALID_TARGET_ROLES:
            errors.append(f"{where}.role must be one of {sorted(VALID_TARGET_ROLES)}, got {role!r}")
        if not isinstance(holes, list) or any(
            not isinstance(h, str) or not LEAN_NAME_RE.match(h) for h in holes
        ):
            errors.append(f"{where}.holes must be a list of fully qualified Lean names")
            continue
        if role == "exact" and not holes:
            errors.append(
                f"{where}: exact target {decl!r} needs an answer hole "
                "(`def answer : Nat := sorry`); `∃ k, IsExact k` is provable without solving the problem"
            )
        if role != "exact" and holes:
            errors.append(f"{where}: only exact targets take answer holes")
    if all(isinstance(t, dict) and t.get("role") == "warmup" for t in targets):
        errors.append("lean_targets needs at least one exact or bound target, not only warmup lemmas")
    return errors


TARGET_CHECK_SCRIPT = Path(__file__).resolve().parent / "TargetCheck.lean"


def validate_toolchain_pin(text: str) -> list[str]:
    """`lean-toolchain` must name one official Lean release (it decides what elan downloads)."""
    pin = text.strip()
    if "\n" in pin or not TOOLCHAIN_PIN_RE.match(pin):
        return [f"lean-toolchain must be one line of the form leanprover/lean4:vX.Y.Z, got {pin!r}"]
    return []


def find_lean(root: Path) -> str | None:
    """Path of the `lean` binary for the toolchain pinned in `root/lean-toolchain`.

    With elan, `lean` is a proxy that picks a toolchain from the working directory.
    Checks run in temporary directories outside the repository, where the proxy would
    use elan's default toolchain, so ask it for the pinned toolchain's prefix from the
    repository root and use that binary directly. Returns None if Lean is not installed.
    """
    proxy = shutil.which("lean")
    if proxy is None:
        return None
    proc = subprocess.run(
        [proxy, "--print-prefix"], cwd=root, capture_output=True, text=True, check=False
    )
    if proc.returncode != 0:
        return None
    lean = Path(proc.stdout.strip()) / "bin" / "lean"
    return str(lean) if lean.is_file() else None


def check_lean_targets(statement: Path, targets: list[dict[str, Any]], lean_bin: str) -> list[str]:
    """Verify a statement's `lean_targets` with Lean; return errors.

    The statement is compiled to an .olean in one process. A second process
    (scripts/TargetCheck.lean) imports it as data and checks that each target is a
    theorem whose type uses its answer holes, and that each hole is a `Nat`
    definition. Commands in the statement (`#exit`, macros) cannot skip the checks.
    This catches mistakes in statements; it does not judge whether a target is
    mathematically meaningful, which is for review.
    """
    with tempfile.TemporaryDirectory(prefix="cf-targets-") as tmp:
        src, build = Path(tmp) / "src", Path(tmp) / "build"
        src.mkdir()
        build.mkdir()
        shutil.copyfile(statement, src / "Statement.lean")
        olean = build / "Statement.olean"
        comp = subprocess.run(
            [lean_bin, "-o", str(olean), "Statement.lean"],
            cwd=src, capture_output=True, text=True, check=False,
        )
        if comp.returncode != 0 or not olean.is_file():
            return [f"{statement}: does not compile for the lean_targets check:\n{comp.stdout}{comp.stderr}".strip()]
        spec = json.dumps([{"decl": t["decl"], "holes": t["holes"]} for t in targets])
        proc = subprocess.run(
            [lean_bin, "--run", str(TARGET_CHECK_SCRIPT), str(build), "Statement", spec],
            capture_output=True, text=True, check=False,
        )
    try:
        errs = json.loads(proc.stdout.strip().splitlines()[-1]) if proc.stdout.strip() else None
    except json.JSONDecodeError:
        errs = None
    if not isinstance(errs, list) or (proc.returncode == 0) != (errs == []):
        return [f"{statement}: lean_targets check did not run cleanly (exit {proc.returncode}): {proc.stderr.strip()}"]
    return [f"{statement}: lean_targets: {e}" for e in errs]


def validate_problem_data(data: Any, expected_id: str) -> list[str]:
    """Validate one parsed problem.json object against schemas/problem.schema.json rules."""
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["root must be a JSON object"]

    required = {
        "id",
        "title",
        "domain",
        "status",
        "difficulty",
        "summary",
        "known_frontier",
        "lean_statement",
        "lean_targets",
        "tags",
        "references",
        "source_attribution",
        "verified_results",
    }
    allowed = required | {"explore_script"}

    missing = sorted(required - set(data.keys()))
    extra = sorted(set(data.keys()) - allowed)
    if missing:
        errors.append(f"missing required keys: {missing}")
    if extra:
        errors.append(f"unexpected extra keys: {extra}")

    pid = data.get("id")
    if not isinstance(pid, str) or not ID_RE.match(pid):
        errors.append(f"invalid id: {pid!r}")
    elif pid != expected_id:
        errors.append(f"id {pid!r} does not match folder name {expected_id!r}")

    title = data.get("title")
    if not isinstance(title, str) or not (5 <= len(title) <= 140):
        errors.append("title must be a string of length 5..140")

    if data.get("domain") not in VALID_DOMAINS:
        errors.append(f"invalid domain: {data.get('domain')!r}")
    if data.get("status") not in VALID_STATUSES:
        errors.append(f"invalid status: {data.get('status')!r}")
    if data.get("difficulty") not in VALID_DIFFICULTIES:
        errors.append(f"invalid difficulty: {data.get('difficulty')!r}")

    summary = data.get("summary")
    if not isinstance(summary, str) or not (20 <= len(summary) <= 500):
        errors.append("summary must be a string of length 20..500")

    kf = data.get("known_frontier")
    if not isinstance(kf, dict):
        errors.append("known_frontier must be an object")
    else:
        for k, lo, hi in (("label", 3, 160), ("small_terms", 1, 400), ("open_target", 5, 240)):
            val = kf.get(k)
            if not isinstance(val, str) or not (lo <= len(val) <= hi):
                errors.append(f"known_frontier.{k} must be a string of length {lo}..{hi}")
        extra_kf = set(kf.keys()) - {"label", "small_terms", "open_target"}
        if extra_kf:
            errors.append(f"unexpected keys in known_frontier: {sorted(extra_kf)}")

    ls = data.get("lean_statement")
    if not isinstance(ls, str) or not LEAN_PATH_RE.match(ls):
        errors.append(f"invalid lean_statement path: {ls!r}")

    errors.extend(validate_lean_targets(data.get("lean_targets")))

    es = data.get("explore_script")
    if es is not None and (not isinstance(es, str) or not PY_PATH_RE.match(es)):
        errors.append(f"invalid explore_script path: {es!r}")

    tags = data.get("tags")
    if not isinstance(tags, list) or not (1 <= len(tags) <= 10):
        errors.append("tags must be a non-empty list of 1..10 tags")
    else:
        if len(set(tags)) != len(tags):
            errors.append("tags must be unique")
        for t in tags:
            if not isinstance(t, str) or not TAG_RE.match(t):
                errors.append(f"invalid tag: {t!r}")

    refs = data.get("references")
    if not isinstance(refs, list) or len(refs) < 1:
        errors.append("references must be a non-empty list")
    else:
        for idx, ref in enumerate(refs):
            if not isinstance(ref, dict):
                errors.append(f"references[{idx}] must be an object")
                continue
            if set(ref.keys()) != {"label", "url", "kind"}:
                errors.append(f"references[{idx}] keys must be label, url, kind")
            if not isinstance(ref.get("label"), str) or not (2 <= len(ref["label"]) <= 120):
                errors.append(f"references[{idx}].label invalid")
            if not isinstance(ref.get("url"), str) or not URL_RE.match(ref["url"]):
                errors.append(f"references[{idx}].url must be http(s) URL")
            if ref.get("kind") not in VALID_REF_KINDS:
                errors.append(f"references[{idx}].kind invalid: {ref.get('kind')!r}")

    sa = data.get("source_attribution")
    if not isinstance(sa, dict) or set(sa.keys()) != {"origin", "license", "url"}:
        errors.append("source_attribution must have keys origin, license, url")
    else:
        if not isinstance(sa.get("origin"), str) or not (3 <= len(sa["origin"]) <= 160):
            errors.append("source_attribution.origin invalid")
        if not isinstance(sa.get("license"), str) or not (2 <= len(sa["license"]) <= 64):
            errors.append("source_attribution.license invalid")
        if not isinstance(sa.get("url"), str) or not URL_RE.match(sa["url"]):
            errors.append("source_attribution.url must be http(s) URL")

    vr = data.get("verified_results")
    if not isinstance(vr, list):
        errors.append("verified_results must be a list")
    else:
        for idx, res in enumerate(vr):
            if not isinstance(res, dict):
                errors.append(f"verified_results[{idx}] must be an object")
                continue
            req_r = {"contributor", "handle", "kind", "date", "summary"}
            all_r = req_r | {"model", "pr_url"}
            if not req_r.issubset(res.keys()) or not set(res.keys()).issubset(all_r):
                errors.append(f"verified_results[{idx}] has invalid keys")
            if res.get("kind") not in VALID_RESULT_KINDS:
                errors.append(f"verified_results[{idx}].kind invalid")
            if not isinstance(res.get("date"), str) or not DATE_RE.match(res["date"]):
                errors.append(f"verified_results[{idx}].date must be YYYY-MM-DD")
            if res.get("pr_url") is not None and (
                not isinstance(res["pr_url"], str) or not URL_RE.match(res["pr_url"])
            ):
                errors.append(f"verified_results[{idx}].pr_url must be http(s) URL or null")

    return errors


def check_lean_file(path: Path, is_skeleton: bool) -> list[str]:
    """Check Lean 4 source file for forbidden tokens."""
    errors: list[str] = []
    text = path.read_text(encoding="utf-8")
    code = strip_lean_comments(text)
    patterns = FORBIDDEN_SKELETON_PATTERNS if is_skeleton else FORBIDDEN_PROOF_PATTERNS
    for label, pattern in patterns:
        if pattern.search(code):
            errors.append(f"{path}: forbidden token in Lean file ({label})")
    return errors


def check_privacy_and_secrets(root: Path) -> list[str]:
    """Scan repository text files for leaked personal paths or secrets."""
    errors: list[str] = []
    skip_dirs = {".git", ".pytest_cache", "__pycache__", ".lake", ".venv", "venv"}
    for path in sorted(root.rglob("*")):
        if any(part in skip_dirs for part in path.parts):
            continue
        if not path.is_file():
            continue
        if path.suffix.lower() not in TEXT_EXTENSIONS:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        rel = path.relative_to(root)
        for label, pattern in FORBIDDEN_PRIVACY_PATTERNS:
            m = pattern.search(text)
            if m:
                errors.append(f"{rel}: potential {label} leak ({m.group(0)!r})")
    return errors


def validate_repo(root: Path = REPO_ROOT, typecheck_lean: bool = False) -> list[str]:
    """Run all validation checks against `root` and return a list of error strings."""
    errors: list[str] = []

    schema_file = root / "schemas" / "problem.schema.json"
    if not schema_file.is_file():
        errors.append("missing schemas/problem.schema.json")
    else:
        try:
            json.loads(schema_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"schemas/problem.schema.json invalid JSON: {exc}")

    problems_dir = root / "problems"
    if not problems_dir.is_dir():
        return errors + ["missing problems/ directory"]

    problem_dirs = sorted(p for p in problems_dir.iterdir() if p.is_dir())
    if not problem_dirs:
        errors.append("no problem directories found under problems/")

    seen_ids: set[str] = set()
    pin_file = root / "lean-toolchain"
    if pin_file.is_file():
        errors.extend(validate_toolchain_pin(pin_file.read_text(encoding="utf-8")))
    else:
        errors.append("missing lean-toolchain")
    lean_bin = find_lean(root) if typecheck_lean else None
    if typecheck_lean and lean_bin is None:
        errors.append(
            "--lean was requested but no Lean toolchain was found; install elan, which "
            "reads lean-toolchain (https://github.com/leanprover/elan)"
        )

    for pdir in problem_dirs:
        pjson = pdir / "problem.json"
        readme = pdir / "README.md"
        if not pjson.is_file():
            errors.append(f"{pdir.relative_to(root)}: missing problem.json")
            continue
        if not readme.is_file():
            errors.append(f"{pdir.relative_to(root)}: missing README.md")

        try:
            data = json.loads(pjson.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"{pjson.relative_to(root)}: invalid JSON ({exc})")
            continue

        for err in validate_problem_data(data, pdir.name):
            errors.append(f"{pjson.relative_to(root)}: {err}")

        pid = data.get("id")
        if isinstance(pid, str):
            if pid in seen_ids:
                errors.append(f"duplicate problem id: {pid}")
            seen_ids.add(pid)

        ls = data.get("lean_statement")
        if isinstance(ls, str):
            stmt_path = pdir / ls
            if not stmt_path.is_file():
                errors.append(f"{pdir.relative_to(root)}: missing lean_statement {ls}")
        else:
            stmt_path = None

        es = data.get("explore_script")
        if isinstance(es, str) and not (pdir / es).is_file():
            errors.append(f"{pdir.relative_to(root)}: missing explore_script {es}")

        for lean_file in sorted(pdir.rglob("*.lean")):
            is_skeleton = stmt_path is not None and lean_file.resolve() == stmt_path.resolve()
            errors.extend(check_lean_file(lean_file, is_skeleton=is_skeleton))
            if typecheck_lean and lean_bin:
                proc = subprocess.run(
                    [lean_bin, str(lean_file)],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                if proc.returncode != 0:
                    errors.append(
                        f"{lean_file.relative_to(root)}: lean typecheck failed:\n"
                        f"{proc.stdout}{proc.stderr}".strip()
                    )

        targets = data.get("lean_targets")
        if (
            typecheck_lean
            and lean_bin
            and stmt_path is not None
            and stmt_path.is_file()
            and not validate_lean_targets(targets)
        ):
            errors.extend(check_lean_targets(stmt_path, targets, lean_bin))

    errors.extend(check_privacy_and_secrets(root))
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate computational-frontier repository.")
    parser.add_argument(
        "--root",
        type=Path,
        default=REPO_ROOT,
        help="Repository root directory (default: repo containing this script).",
    )
    parser.add_argument(
        "--lean",
        action="store_true",
        help="Also typecheck every .lean file using the local `lean` binary if available.",
    )
    args = parser.parse_args(argv)

    errors = validate_repo(root=args.root, typecheck_lean=args.lean)
    if errors:
        print(f"VALIDATION FAILED ({len(errors)} error(s)):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    count = len([p for p in (args.root / "problems").iterdir() if p.is_dir()])
    print(f"OK: validated {count} problems, Lean proof hygiene, and repository safety rules.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
