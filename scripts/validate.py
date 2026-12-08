#!/usr/bin/env python3
"""Validate all curated problems, verification contracts, Lean 4 hygiene, and repository safety rules.

Supports four first-class verification kinds:
  - lean4-proof          (tier1-machine): pinned Lean 4 kernel + Statement.lean + lean_targets
  - executable-verifier  (tier1-machine): maintainer verify.py + metric + optional SHA-256 pins
  - evidence-agreement   (tier2-agreement): pinned ontologies/corpus + answer_schema + verify.py + non_claims
  - prospective-program  (tier1-prospective): frozen predictor + proper scoring rule + pinned vintages

Zero third-party dependencies required (uses Python standard library only).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = REPO_ROOT / "schemas" / "problem.schema.json"
PROBLEMS_DIR = REPO_ROOT / "problems"


def _load_schema_enums(schema_path: Path = SCHEMA_PATH) -> dict[str, set[str]]:
    """Derive closed enum sets from schemas/problem.schema.json (single source of truth)."""
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    props = schema["properties"]
    verif_kinds: set[str] = set()
    verif_tiers: set[str] = set()
    for branch in props["verification"]["oneOf"]:
        verif_kinds.add(branch["properties"]["kind"]["const"])
        verif_tiers.add(branch["properties"]["tier"]["const"])
    return {
        "tracks": set(props["track"]["enum"]),
        "statuses": set(props["status"]["enum"]),
        "difficulties": set(props["difficulty"]["enum"]),
        "ref_kinds": set(props["references"]["items"]["properties"]["kind"]["enum"]),
        "result_kinds": set(props["verified_results"]["items"]["properties"]["kind"]["enum"]),
        "target_roles": set(props["lean_targets"]["items"]["properties"]["role"]["enum"]),
        "verif_kinds": verif_kinds,
        "verif_tiers": verif_tiers,
    }


_ENUMS = _load_schema_enums()
VALID_TRACKS = _ENUMS["tracks"]
VALID_STATUSES = _ENUMS["statuses"]
VALID_DIFFICULTIES = _ENUMS["difficulties"]
VALID_REF_KINDS = _ENUMS["ref_kinds"]
VALID_RESULT_KINDS = _ENUMS["result_kinds"]
VALID_TARGET_ROLES = _ENUMS["target_roles"]
VALID_VERIFICATION_KINDS = _ENUMS["verif_kinds"]
VALID_VERIFICATION_TIERS = _ENUMS["verif_tiers"]
VALID_METRIC_DIRECTIONS = {"minimize", "maximize", "exact"}

ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{2,63}$")
DOMAIN_RE = re.compile(r"^[a-z0-9][a-z0-9-]{2,47}$")
TAG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,31}$")
URL_RE = re.compile(r"^https?://\S+$")
DATE_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
LEAN_PATH_RE = re.compile(r"^[A-Za-z0-9_./-]+\.lean$")
PY_PATH_RE = re.compile(r"^[A-Za-z0-9_./-]+\.py$")
JSON_PATH_RE = re.compile(r"^[A-Za-z0-9_./-]+\.json$")
# Fully qualified Lean declaration name; also guarantees safe interpolation into generated checks.
LEAN_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_']*(\.[A-Za-z_][A-Za-z0-9_']*)+$")
# elan accepts toolchains from any GitHub repository; only official Lean releases are allowed.
TOOLCHAIN_PIN_RE = re.compile(r"^leanprover/lean4:v\d+\.\d+\.\d+(-rc\d+)?$")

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
    ".md", ".txt", ".json", ".jsonl", ".csv", ".tsv", ".yaml", ".yml",
    ".py", ".lean", ".html", ".css", ".js", ".cff", ".toml", ".sh", "",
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


def _is_safe_relpath(rel: str, pdir: Path) -> Path | None:
    """Resolve `rel` inside `pdir` and reject absolute paths or traversal outside `pdir`."""
    p = Path(rel)
    if p.is_absolute() or ".." in p.parts:
        return None
    resolved = (pdir / p).resolve()
    try:
        resolved.relative_to(pdir.resolve())
    except ValueError:
        return None
    return resolved


def validate_lean_targets(targets: Any) -> list[str]:
    """Check `lean_targets` metadata: names, roles, and answer holes for exact targets."""
    if targets is None:
        return []  # reported by caller when required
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


def validate_verification_block(verif: Any) -> list[str]:
    """Validate the discriminated `verification` contract."""
    if not isinstance(verif, dict):
        return ["verification must be an object"]

    kind = verif.get("kind")
    tier = verif.get("tier")
    if kind not in VALID_VERIFICATION_KINDS:
        return [f"verification.kind invalid: {kind!r}"]

    errors: list[str] = []
    if kind == "lean4-proof":
        if tier != "tier1-machine":
            errors.append("verification.tier must be 'tier1-machine' for lean4-proof")
        extra = set(verif.keys()) - {"kind", "tier"}
        if extra:
            errors.append(f"unexpected keys in lean4-proof verification: {sorted(extra)}")
        return errors

    if kind == "executable-verifier":
        if tier != "tier1-machine":
            errors.append("verification.tier must be 'tier1-machine' for executable-verifier")
        req = {"kind", "tier", "verifier", "metric"}
        allowed = req | {"pins"}
        missing = sorted(req - set(verif.keys()))
        extra = sorted(set(verif.keys()) - allowed)
        if missing:
            errors.append(f"verification missing required keys: {missing}")
        if extra:
            errors.append(f"unexpected keys in executable-verifier verification: {extra}")
        vpath = verif.get("verifier")
        if not isinstance(vpath, str) or not PY_PATH_RE.match(vpath):
            errors.append(f"verification.verifier must be a relative .py path, got {vpath!r}")
        pins = verif.get("pins")
        if pins is not None and (not isinstance(pins, str) or not JSON_PATH_RE.match(pins)):
            errors.append(f"verification.pins must be a relative .json path, got {pins!r}")
        metric = verif.get("metric")
        if not isinstance(metric, dict) or set(metric.keys()) != {"name", "direction", "baseline", "target"}:
            errors.append("verification.metric must have keys name, direction, baseline, target")
        else:
            if not isinstance(metric["name"], str) or not (2 <= len(metric["name"]) <= 80):
                errors.append("verification.metric.name invalid")
            if metric["direction"] not in VALID_METRIC_DIRECTIONS:
                errors.append(f"verification.metric.direction invalid: {metric['direction']!r}")
            for num_k in ("baseline", "target"):
                val = metric[num_k]
                if isinstance(val, bool) or not isinstance(val, (int, float)):
                    errors.append(f"verification.metric.{num_k} must be a number")
        return errors

    if kind == "evidence-agreement":
        if tier != "tier2-agreement":
            errors.append("verification.tier must be 'tier2-agreement' for evidence-agreement")
        req = {"kind", "tier", "verifier", "answer_schema", "pins", "agreement_rule"}
        missing = sorted(req - set(verif.keys()))
        extra = sorted(set(verif.keys()) - req)
        if missing:
            errors.append(f"verification missing required keys: {missing}")
        if extra:
            errors.append(f"unexpected keys in evidence-agreement verification: {extra}")
        vpath = verif.get("verifier")
        if not isinstance(vpath, str) or not PY_PATH_RE.match(vpath):
            errors.append(f"verification.verifier must be a relative .py path, got {vpath!r}")
        for jk in ("answer_schema", "pins"):
            val = verif.get(jk)
            if not isinstance(val, str) or not JSON_PATH_RE.match(val):
                errors.append(f"verification.{jk} must be a relative .json path, got {val!r}")
        rule = verif.get("agreement_rule")
        if not isinstance(rule, dict) or set(rule.keys()) != {
            "min_independent_runs",
            "require_distinct_models",
        }:
            errors.append(
                "verification.agreement_rule must have keys min_independent_runs, require_distinct_models"
            )
        else:
            runs = rule["min_independent_runs"]
            if isinstance(runs, bool) or not isinstance(runs, int) or runs < 2:
                errors.append("verification.agreement_rule.min_independent_runs must be an integer >= 2")
            if not isinstance(rule["require_distinct_models"], bool):
                errors.append("verification.agreement_rule.require_distinct_models must be a boolean")
        return errors

    if kind == "prospective-program":
        if tier != "tier1-prospective":
            errors.append("verification.tier must be 'tier1-prospective' for prospective-program")
        req = {"kind", "tier", "verifier", "scoring_rule", "horizons", "resolution_lag", "pins"}
        allowed = req | {"baseline_program"}
        missing = sorted(req - set(verif.keys()))
        extra = sorted(set(verif.keys()) - allowed)
        if missing:
            errors.append(f"verification missing required keys: {missing}")
        if extra:
            errors.append(f"unexpected keys in prospective-program verification: {extra}")
        vpath = verif.get("verifier")
        if not isinstance(vpath, str) or not PY_PATH_RE.match(vpath):
            errors.append(f"verification.verifier must be a relative .py path, got {vpath!r}")
        bp = verif.get("baseline_program")
        if bp is not None and (not isinstance(bp, str) or not PY_PATH_RE.match(bp)):
            errors.append(f"verification.baseline_program must be a relative .py path, got {bp!r}")
        sr = verif.get("scoring_rule")
        if not isinstance(sr, str) or not (3 <= len(sr) <= 64):
            errors.append("verification.scoring_rule must be a string of length 3..64")
        horizons = verif.get("horizons")
        if (
            not isinstance(horizons, list)
            or not horizons
            or any(isinstance(h, bool) or not isinstance(h, int) or h < 1 for h in horizons)
        ):
            errors.append("verification.horizons must be a non-empty list of positive integers")
        lag = verif.get("resolution_lag")
        if isinstance(lag, bool) or not isinstance(lag, int) or lag < 0:
            errors.append("verification.resolution_lag must be a non-negative integer")
        pins = verif.get("pins")
        if not isinstance(pins, str) or not JSON_PATH_RE.match(pins):
            errors.append(f"verification.pins must be a relative .json path, got {pins!r}")
        return errors

    return errors


def check_pins_file(pdir: Path, pins_rel: str) -> list[str]:
    """Verify SHA-256 digests listed in `pins_rel` against actual files inside `pdir`."""
    pins_path = _is_safe_relpath(pins_rel, pdir)
    if pins_path is None or not pins_path.is_file():
        return [f"{pdir.name}: missing or unsafe pins file {pins_rel!r}"]
    try:
        payload = json.loads(pins_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"{pdir.name}/{pins_rel}: invalid JSON ({exc})"]
    if not isinstance(payload, dict) or not isinstance(payload.get("files"), dict) or not payload["files"]:
        return [f"{pdir.name}/{pins_rel}: must contain a non-empty 'files' mapping"]

    errors: list[str] = []
    for rel_file, expected_sha in payload["files"].items():
        if not isinstance(rel_file, str) or not isinstance(expected_sha, str) or not SHA256_RE.match(expected_sha):
            errors.append(f"{pdir.name}/{pins_rel}: invalid entry {rel_file!r} -> {expected_sha!r}")
            continue
        target = _is_safe_relpath(rel_file, pdir)
        if target is None or not target.is_file():
            errors.append(f"{pdir.name}/{pins_rel}: pinned file missing or unsafe: {rel_file!r}")
            continue
        actual_sha = hashlib.sha256(target.read_bytes()).hexdigest()
        if actual_sha != expected_sha:
            errors.append(
                f"{pdir.name}/{pins_rel}: SHA-256 mismatch for {rel_file} "
                f"(expected {expected_sha[:12]}..., got {actual_sha[:12]}...)"
            )
    return errors


TARGET_CHECK_SCRIPT = Path(__file__).resolve().parent / "TargetCheck.lean"


def validate_toolchain_pin(text: str) -> list[str]:
    """`lean-toolchain` must name one official Lean release (it decides what elan downloads)."""
    pin = text.strip()
    if "\n" in pin or not TOOLCHAIN_PIN_RE.match(pin):
        return [f"lean-toolchain must be one line of the form leanprover/lean4:vX.Y.Z, got {pin!r}"]
    return []


def find_lean(root: Path) -> str | None:
    """Path of the `lean` binary for the toolchain pinned in `root/lean-toolchain`."""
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
    """Verify a statement's `lean_targets` with Lean; return errors."""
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
        "track",
        "domain",
        "status",
        "difficulty",
        "summary",
        "known_frontier",
        "verification",
        "tags",
        "references",
        "source_attribution",
        "verified_results",
    }
    allowed = required | {
        "domain_label",
        "non_claims",
        "lean_statement",
        "lean_targets",
        "explore_script",
    }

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

    track = data.get("track")
    if track not in VALID_TRACKS:
        errors.append(f"invalid track: {track!r}")

    domain = data.get("domain")
    if not isinstance(domain, str) or not DOMAIN_RE.match(domain):
        errors.append(f"invalid domain slug: {domain!r}")

    dl = data.get("domain_label")
    if dl is not None and (not isinstance(dl, str) or not (3 <= len(dl) <= 64)):
        errors.append("domain_label must be a string of length 3..64")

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

    verif = data.get("verification")
    errors.extend(validate_verification_block(verif))
    vkind = verif.get("kind") if isinstance(verif, dict) else None

    # Track/kind conditional requirements
    if vkind == "lean4-proof":
        ls = data.get("lean_statement")
        if not isinstance(ls, str) or not LEAN_PATH_RE.match(ls):
            errors.append(f"lean4-proof requires valid lean_statement path, got {ls!r}")
        if "lean_targets" not in data:
            errors.append("lean4-proof requires lean_targets")
        else:
            errors.extend(validate_lean_targets(data.get("lean_targets")))
    else:
        if "lean_statement" in data and data["lean_statement"] is not None:
            if not isinstance(data["lean_statement"], str) or not LEAN_PATH_RE.match(data["lean_statement"]):
                errors.append(f"invalid lean_statement path: {data['lean_statement']!r}")
        if "lean_targets" in data and data["lean_targets"] is not None:
            errors.extend(validate_lean_targets(data["lean_targets"]))

    needs_non_claims = track == "biomedicine-oncology" or vkind == "evidence-agreement"
    non_claims = data.get("non_claims")
    if needs_non_claims and non_claims is None:
        errors.append("non_claims is required for biomedicine-oncology and evidence-agreement problems")
    if non_claims is not None:
        if (
            not isinstance(non_claims, list)
            or not non_claims
            or any(not isinstance(nc, str) or not (10 <= len(nc) <= 240) for nc in non_claims)
        ):
            errors.append("non_claims must be a non-empty list of strings (10..240 chars)")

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


def run_verifier_self_test(verifier_path: Path, root: Path) -> list[str]:
    """Execute a problem's maintainer verifier with `--self-test`."""
    proc = subprocess.run(
        [sys.executable, str(verifier_path), "--self-test"],
        cwd=verifier_path.parent,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if proc.returncode != 0:
        detail = (proc.stdout + "\n" + proc.stderr).strip()
        return [f"{verifier_path.relative_to(root)}: --self-test failed (exit {proc.returncode}): {detail}"]
    return []


def validate_repo(
    root: Path = REPO_ROOT,
    typecheck_lean: bool = False,
    run_verifiers: bool = False,
) -> list[str]:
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

        verif = data.get("verification") if isinstance(data.get("verification"), dict) else {}

        # Check declared files for non-Lean verification contracts
        verifier_rel = verif.get("verifier")
        if isinstance(verifier_rel, str):
            vpath = _is_safe_relpath(verifier_rel, pdir)
            if vpath is None or not vpath.is_file():
                errors.append(f"{pdir.relative_to(root)}: missing verification.verifier {verifier_rel}")
            elif run_verifiers:
                errors.extend(run_verifier_self_test(vpath, root))

        answer_schema_rel = verif.get("answer_schema")
        if isinstance(answer_schema_rel, str):
            spath = _is_safe_relpath(answer_schema_rel, pdir)
            if spath is None or not spath.is_file():
                errors.append(f"{pdir.relative_to(root)}: missing verification.answer_schema {answer_schema_rel}")
            else:
                try:
                    json.loads(spath.read_text(encoding="utf-8"))
                except json.JSONDecodeError as exc:
                    errors.append(f"{pdir.relative_to(root)}/{answer_schema_rel}: invalid JSON ({exc})")

        baseline_rel = verif.get("baseline_program")
        if isinstance(baseline_rel, str):
            bpath = _is_safe_relpath(baseline_rel, pdir)
            if bpath is None or not bpath.is_file():
                errors.append(f"{pdir.relative_to(root)}: missing verification.baseline_program {baseline_rel}")

        pins_rel = verif.get("pins")
        if isinstance(pins_rel, str):
            errors.extend(check_pins_file(pdir, pins_rel))

        ls = data.get("lean_statement")
        if isinstance(ls, str):
            stmt_path = _is_safe_relpath(ls, pdir)
            if stmt_path is None or not stmt_path.is_file():
                errors.append(f"{pdir.relative_to(root)}: missing lean_statement {ls}")
                stmt_path = None
        else:
            stmt_path = None

        es = data.get("explore_script")
        if isinstance(es, str):
            epath = _is_safe_relpath(es, pdir)
            if epath is None or not epath.is_file():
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
            and targets is not None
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
        help="Also typecheck every .lean file and lean_targets using the pinned Lean toolchain.",
    )
    parser.add_argument(
        "--verifiers",
        action="store_true",
        help="Also run `--self-test` on every problem with a Python verification.verifier.",
    )
    args = parser.parse_args(argv)

    errors = validate_repo(
        root=args.root,
        typecheck_lean=args.lean,
        run_verifiers=args.verifiers,
    )
    if errors:
        print(f"VALIDATION FAILED ({len(errors)} error(s)):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    count = len([p for p in (args.root / "problems").iterdir() if p.is_dir()])
    print(f"OK: validated {count} problems, verification contracts, Lean hygiene, and safety rules.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
