#!/usr/bin/env python3
"""Tier-2 Evidence-Agreement Verifier for Oncology Biomarker Mapping.

Enforces:
  1. SHA-256 integrity of pinned ontology slices (MONDO, HGNC, ChEMBL) and passages.
  2. Strict structured answer door (refuses extra free-text fields).
  3. Canonical ontology ID membership in pinned tables.
  4. Exact UTF-8 byte-offset quote slicing against the pinned passage bytes.
  5. Multi-run independent agreement comparison (--compare), requiring distinct models.

Zero third-party dependencies (Python 3.10+ standard library only).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

PROBLEM_DIR = Path(__file__).resolve().parent
DATA_DIR = PROBLEM_DIR / "data"
PINS_PATH = DATA_DIR / "pins.json"
SCHEMA_PATH = PROBLEM_DIR / "schema.answer.json"

DATE_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
SUB_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{2,63}$")


def _load_schema_enums() -> tuple[set[str], set[str], set[str]]:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    cprops = schema["properties"]["claims"]["items"]["properties"]
    return (
        set(cprops["biomarker_variant"]["enum"]),
        set(cprops["relation"]["enum"]),
        set(cprops["approval_caveat"]["enum"]),
    )


def verify_pins() -> list[str]:
    pins = json.loads(PINS_PATH.read_text(encoding="utf-8"))
    errors: list[str] = []
    for rel, expected in pins["files"].items():
        path = PROBLEM_DIR / rel
        if not path.is_file():
            errors.append(f"missing pinned file: {rel}")
            continue
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != expected:
            errors.append(f"SHA-256 mismatch for {rel}: expected {expected[:12]}, got {actual[:12]}")
    return errors


def load_pinned_tables() -> tuple[set[str], set[str], set[str], dict[str, bytes]]:
    def _read_jsonl(name: str) -> list[dict[str, Any]]:
        lines = (DATA_DIR / name).read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines if line.strip()]

    diseases = {row["id"] for row in _read_jsonl("diseases.jsonl")}
    genes = {row["id"] for row in _read_jsonl("genes.jsonl")}
    drugs = {row["id"] for row in _read_jsonl("drugs.jsonl")}
    passages = {
        row["passage_id"]: row["text"].encode("utf-8")
        for row in _read_jsonl("passages.jsonl")
    }
    return diseases, genes, drugs, passages


def verify_submission(doc: Any) -> tuple[bool, list[str]]:
    """Validate one structured submission against pinned ontologies, schema, and UTF-8 byte offsets."""
    pin_errs = verify_pins()
    if pin_errs:
        return False, pin_errs

    if not isinstance(doc, dict):
        return False, ["submission root must be a JSON object"]

    errors: list[str] = []
    req_root = {"submission_id", "run_metadata", "claims"}
    if set(doc.keys()) != req_root:
        extra = sorted(set(doc.keys()) - req_root)
        missing = sorted(req_root - set(doc.keys()))
        if missing:
            errors.append(f"missing top-level keys: {missing}")
        if extra:
            errors.append(f"unexpected top-level keys (free text forbidden): {extra}")

    sid = doc.get("submission_id")
    if not isinstance(sid, str) or not SUB_ID_RE.match(sid):
        errors.append(f"invalid submission_id: {sid!r}")

    meta = doc.get("run_metadata")
    if not isinstance(meta, dict) or set(meta.keys()) != {"contributor", "model", "date"}:
        errors.append("run_metadata must have exact keys contributor, model, date")
    else:
        if not isinstance(meta["contributor"], str) or not (1 <= len(meta["contributor"]) <= 80):
            errors.append("run_metadata.contributor invalid")
        if not isinstance(meta["model"], str) or not (2 <= len(meta["model"]) <= 80):
            errors.append("run_metadata.model invalid")
        if not isinstance(meta["date"], str) or not DATE_RE.match(meta["date"]):
            errors.append("run_metadata.date must be YYYY-MM-DD")

    claims = doc.get("claims")
    if not isinstance(claims, list) or not claims:
        return False, errors + ["claims must be a non-empty list"]

    valid_variants, valid_relations, valid_caveats = _load_schema_enums()
    diseases, genes, drugs, passages = load_pinned_tables()

    req_claim = {
        "passage_id",
        "disease_id",
        "gene_id",
        "biomarker_variant",
        "drug_id",
        "relation",
        "approval_caveat",
        "evidence_quote",
    }

    for idx, claim in enumerate(claims):
        where = f"claims[{idx}]"
        if not isinstance(claim, dict):
            errors.append(f"{where} must be an object")
            continue
        if set(claim.keys()) != req_claim:
            extra = sorted(set(claim.keys()) - req_claim)
            missing = sorted(req_claim - set(claim.keys()))
            if missing:
                errors.append(f"{where} missing keys: {missing}")
            if extra:
                errors.append(f"{where} has forbidden extra keys (answer door refuses free text): {extra}")
            continue

        pid = claim["passage_id"]
        if pid not in passages:
            errors.append(f"{where}.passage_id {pid!r} not in pinned passages.jsonl")
        if claim["disease_id"] not in diseases:
            errors.append(f"{where}.disease_id {claim['disease_id']!r} not in pinned diseases.jsonl")
        if claim["gene_id"] not in genes:
            errors.append(f"{where}.gene_id {claim['gene_id']!r} not in pinned genes.jsonl")
        if claim["drug_id"] not in drugs:
            errors.append(f"{where}.drug_id {claim['drug_id']!r} not in pinned drugs.jsonl")
        if claim["biomarker_variant"] not in valid_variants:
            errors.append(f"{where}.biomarker_variant invalid: {claim['biomarker_variant']!r}")
        if claim["relation"] not in valid_relations:
            errors.append(f"{where}.relation invalid: {claim['relation']!r}")
        if claim["approval_caveat"] not in valid_caveats:
            errors.append(f"{where}.approval_caveat invalid: {claim['approval_caveat']!r}")

        quote = claim["evidence_quote"]
        if not isinstance(quote, dict) or set(quote.keys()) != {"byte_start", "byte_end", "exact_text"}:
            errors.append(f"{where}.evidence_quote must have exact keys byte_start, byte_end, exact_text")
            continue

        bs, be, txt = quote["byte_start"], quote["byte_end"], quote["exact_text"]
        if (
            isinstance(bs, bool)
            or isinstance(be, bool)
            or not isinstance(bs, int)
            or not isinstance(be, int)
            or not isinstance(txt, str)
            or bs < 0
            or be <= bs
            or not (10 <= len(txt) <= 600)
        ):
            errors.append(f"{where}.evidence_quote has invalid byte offsets or text length")
            continue

        if pid in passages:
            raw = passages[pid]
            if be > len(raw):
                errors.append(f"{where}.evidence_quote byte_end={be} exceeds passage byte length {len(raw)}")
            else:
                try:
                    sliced = raw[bs:be].decode("utf-8")
                except UnicodeDecodeError:
                    errors.append(f"{where}.evidence_quote [{bs}:{be}] is not valid UTF-8 boundary")
                else:
                    if sliced != txt:
                        errors.append(
                            f"{where}.evidence_quote mismatch at bytes [{bs}:{be}]: "
                            f"expected {sliced!r}, got {txt!r}"
                        )

    return len(errors) == 0, errors


def _canonical_claim_key(claim: dict[str, Any]) -> tuple[str, ...]:
    return (
        claim["passage_id"],
        claim["disease_id"],
        claim["gene_id"],
        claim["biomarker_variant"],
        claim["drug_id"],
        claim["relation"],
        claim["approval_caveat"],
    )


def compare_submissions(docs: list[dict[str, Any]], require_distinct_models: bool = True) -> tuple[bool, list[str], dict[str, Any]]:
    """Check independent multi-run agreement across 2+ verified submissions."""
    if len(docs) < 2:
        return False, ["agreement check requires at least 2 independent submissions"], {}

    errors: list[str] = []
    models: list[str] = []
    claim_sets: list[set[tuple[str, ...]]] = []
    for idx, doc in enumerate(docs):
        ok, errs = verify_submission(doc)
        if not ok:
            errors.extend(f"submission[{idx}]: {e}" for e in errs)
            continue
        models.append(doc["run_metadata"]["model"])
        claim_sets.append({_canonical_claim_key(c) for c in doc["claims"]})

    if errors:
        return False, errors, {}

    if require_distinct_models and len(set(models)) < 2:
        return False, [f"agreement requires distinct models, got only: {models}"], {}

    agreed = set.intersection(*claim_sets)
    union = set.union(*claim_sets)
    summary = {
        "runs": len(docs),
        "distinct_models": sorted(set(models)),
        "agreed_claim_count": len(agreed),
        "total_unique_claims": len(union),
        "agreement_rate": round(len(agreed) / len(union), 4) if union else 0.0,
    }
    return len(agreed) > 0, ([] if agreed else ["zero claims agreed across runs"]), summary


def _make_sample_submission(sub_id: str, model: str) -> dict[str, Any]:
    _, _, _, passages = load_pinned_tables()
    raw = passages["fda-tagrisso-egfr-1l"]
    needle = "first-line treatment of adult patients with metastatic non-small cell lung cancer (NSCLC) whose tumors have epidermal growth factor receptor (EGFR) exon 19 deletions or exon 21 L858R mutations"
    start = raw.index(needle.encode("utf-8"))
    end = start + len(needle.encode("utf-8"))
    return {
        "submission_id": sub_id,
        "run_metadata": {"contributor": "self-test", "model": model, "date": "2026-12-08"},
        "claims": [
            {
                "passage_id": "fda-tagrisso-egfr-1l",
                "disease_id": "MONDO:0005233",
                "gene_id": "HGNC:3236",
                "biomarker_variant": "EGFR_exon19del_L858R",
                "drug_id": "CHEMBL3691340",
                "relation": "indicated_first_line",
                "approval_caveat": "none",
                "evidence_quote": {
                    "byte_start": start,
                    "byte_end": end,
                    "exact_text": needle,
                },
            }
        ],
    }


def self_test() -> int:
    """Run built-in positive and negative Tier-2 evidence-agreement controls."""
    pin_errs = verify_pins()
    if pin_errs:
        print(f"SELF-TEST FAIL: pins error: {pin_errs}", file=sys.stderr)
        return 1

    # 1. Positive control: valid structured submission
    sub_a = _make_sample_submission("selftest-run-a", "model-alpha-1")
    ok_a, errs_a = verify_submission(sub_a)
    if not ok_a:
        print(f"SELF-TEST FAIL: valid submission rejected: {errs_a}", file=sys.stderr)
        return 1

    # 2. Positive control: independent 2-model agreement
    sub_b = _make_sample_submission("selftest-run-b", "model-beta-2")
    ok_cmp, errs_cmp, info = compare_submissions([sub_a, sub_b], require_distinct_models=True)
    if not ok_cmp or info["agreed_claim_count"] != 1:
        print(f"SELF-TEST FAIL: agreement check failed: {errs_cmp} {info}", file=sys.stderr)
        return 1

    # 3. Negative control A: off-by-one UTF-8 byte offset
    bad_offset = json.loads(json.dumps(sub_a))
    bad_offset["claims"][0]["evidence_quote"]["byte_start"] += 1
    if verify_submission(bad_offset)[0]:
        print("SELF-TEST FAIL: off-by-one byte offset wrongly accepted", file=sys.stderr)
        return 1

    # 4. Negative control B: hallucinated unpinned MONDO ID
    bad_id = json.loads(json.dumps(sub_a))
    bad_id["claims"][0]["disease_id"] = "MONDO:9999999"
    if verify_submission(bad_id)[0]:
        print("SELF-TEST FAIL: unpinned ontology ID wrongly accepted", file=sys.stderr)
        return 1

    # 5. Negative control C: free-text field smuggling
    bad_free = json.loads(json.dumps(sub_a))
    bad_free["claims"][0]["clinical_advice"] = "Take this medication."
    if verify_submission(bad_free)[0]:
        print("SELF-TEST FAIL: free-text field wrongly accepted", file=sys.stderr)
        return 1

    # 6. Negative control D: identical model names rejected by agreement check
    sub_same = _make_sample_submission("selftest-run-same", "model-alpha-1")
    if compare_submissions([sub_a, sub_same], require_distinct_models=True)[0]:
        print("SELF-TEST FAIL: identical model agreement wrongly accepted", file=sys.stderr)
        return 1

    print(
        "OK: self-test passed (pinned ontologies & passages verified, exact UTF-8 byte-offset quote "
        "verified, independent 2-model agreement verified, 4 rejection controls rejected)."
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify Tier-2 oncology biomarker evidence submissions.")
    parser.add_argument("files", nargs="*", type=Path, help="Submission JSON file(s) to verify.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in positive and negative controls.")
    parser.add_argument("--compare", action="store_true", help="Check multi-run independent agreement across 2+ files.")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.files:
        parser.print_help(sys.stderr)
        return 2

    docs: list[dict[str, Any]] = []
    for path in args.files:
        try:
            docs.append(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"ERROR: failed to read {path}: {exc}", file=sys.stderr)
            return 1

    if args.compare:
        ok, errs, summary = compare_submissions(docs, require_distinct_models=True)
        if not ok:
            print("AGREEMENT CHECK FAILED:", file=sys.stderr)
            for e in errs:
                print(f"  - {e}", file=sys.stderr)
            return 1
        print(json.dumps(summary, indent=2))
        return 0

    all_ok = True
    for path, doc in zip(args.files, docs):
        ok, errs = verify_submission(doc)
        if not ok:
            all_ok = False
            print(f"VERIFICATION FAILED ({path}):", file=sys.stderr)
            for e in errs:
                print(f"  - {e}", file=sys.stderr)
        else:
            print(f"OK ({path}): {len(doc['claims'])} structured claim(s) verified.")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
