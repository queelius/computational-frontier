#!/usr/bin/env python3
"""Exact verifier for noncommutative bilinear matrix multiplication schemes over Z.

Checks that a JSON tensor decomposition {(u_t, v_t, w_t)}_{t=1..r} with integer
entries satisfies the exact bilinear matrix multiplication tensor identity:
    sum_t u_t[i*n + j] * v_t[k*p + l] * w_t[r_i*p + r_j] == [i == r_i and j == k and l == r_j]
for all basis triples of <m, n, p> (default <3, 3, 3>).

Zero third-party dependencies (Python 3.10+ standard library only).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

PROBLEM_DIR = Path(__file__).resolve().parent
BASELINE_PATH = PROBLEM_DIR / "data" / "baseline_rank23.json"
PINS_PATH = PROBLEM_DIR / "data" / "pins.json"
BASELINE_RANK = 23


def _is_strict_int(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def verify_scheme(doc: Any, expected_format: tuple[int, int, int] | None = (3, 3, 3)) -> tuple[bool, list[str], dict[str, Any]]:
    """Verify a bilinear matrix multiplication scheme over Z.

    Returns (ok, errors, summary_dict). Never relies on `assert` so rejection works under `python -O`.
    """
    errors: list[str] = []
    if not isinstance(doc, dict):
        return False, ["root must be a JSON object"], {}

    fmt = doc.get("format")
    if (
        not isinstance(fmt, list)
        or len(fmt) != 3
        or any(not _is_strict_int(d) or d < 1 for d in fmt)
    ):
        return False, [f"format must be [m, n, p] of positive ints, got {fmt!r}"], {}

    m, n, p = fmt
    if expected_format is not None and (m, n, p) != expected_format:
        errors.append(f"format {fmt} does not match expected {list(expected_format)}")

    if doc.get("ring") != "Z":
        errors.append(f"ring must be 'Z' (exact integers), got {doc.get('ring')!r}")

    terms = doc.get("terms")
    if not isinstance(terms, list) or not terms:
        return False, errors + ["terms must be a non-empty list of {u, v, w} objects"], {}

    rank = len(terms)
    declared_rank = doc.get("rank")
    if declared_rank is not None and (not _is_strict_int(declared_rank) or declared_rank != rank):
        errors.append(f"declared rank {declared_rank!r} does not match len(terms)={rank}")

    a_dim, b_dim, c_dim = m * n, n * p, m * p
    parsed: list[tuple[list[int], list[int], list[int]]] = []
    for idx, term in enumerate(terms):
        if not isinstance(term, dict):
            errors.append(f"terms[{idx}] must be an object")
            continue
        u, v, w = term.get("u"), term.get("v"), term.get("w")
        for name, vec, dim in (("u", u, a_dim), ("v", v, b_dim), ("w", w, c_dim)):
            if not isinstance(vec, list) or len(vec) != dim or any(not _is_strict_int(x) for x in vec):
                errors.append(f"terms[{idx}].{name} must be a list of {dim} exact integers")
        if not errors:
            parsed.append((u, v, w))

    if errors:
        return False, errors, {}

    # Exact integer tensor check over all (a_dim * b_dim * c_dim) basis entries.
    mismatches = 0
    first_mismatch: str | None = None
    for i in range(m):
        for j in range(n):
            a = i * n + j
            for k in range(n):
                for l in range(p):
                    b = k * p + l
                    for ri in range(m):
                        for rj in range(p):
                            c = ri * p + rj
                            total = 0
                            for u, v, w in parsed:
                                uv = u[a] * v[b]
                                if uv:
                                    total += uv * w[c]
                            expected = 1 if (i == ri and j == k and l == rj) else 0
                            if total != expected:
                                mismatches += 1
                                if first_mismatch is None:
                                    first_mismatch = (
                                        f"entry (A[{i},{j}], B[{k},{l}], C[{ri},{rj}]): "
                                        f"got {total}, expected {expected}"
                                    )

    if mismatches > 0:
        errors.append(f"tensor identity failed on {mismatches} basis entries; first: {first_mismatch}")
        return False, errors, {"format": fmt, "rank": rank, "mismatches": mismatches}

    max_coeff = max(abs(x) for u, v, w in parsed for vec in (u, v, w) for x in vec)
    nnz = sum(1 for u, v, w in parsed for vec in (u, v, w) for x in vec if x != 0)
    summary = {
        "format": fmt,
        "ring": "Z",
        "rank": rank,
        "tensor_entries_checked": a_dim * b_dim * c_dim,
        "max_abs_coeff": max_coeff,
        "total_nonzeros": nnz,
        "beats_baseline_23": (m, n, p) == (3, 3, 3) and rank < BASELINE_RANK,
    }
    return True, [], summary


def _strassen_2x2() -> dict[str, Any]:
    """Canonical Strassen rank-7 scheme for <2,2,2> over Z."""
    return {
        "format": [2, 2, 2],
        "ring": "Z",
        "rank": 7,
        "terms": [
            {"u": [1, 0, 0, 1], "v": [1, 0, 0, 1], "w": [1, 0, 0, 1]},
            {"u": [0, 0, 1, 1], "v": [1, 0, 0, 0], "w": [0, 0, 1, -1]},
            {"u": [1, 0, 0, 0], "v": [0, 1, 0, -1], "w": [0, 1, 0, 1]},
            {"u": [0, 0, 0, 1], "v": [-1, 0, 1, 0], "w": [1, 0, 1, 0]},
            {"u": [1, 1, 0, 0], "v": [0, 0, 0, 1], "w": [-1, 1, 0, 0]},
            {"u": [-1, 0, 1, 0], "v": [1, 1, 0, 0], "w": [0, 0, 0, 1]},
            {"u": [0, 1, 0, -1], "v": [0, 0, 1, 1], "w": [1, 0, 0, 0]},
        ],
    }


def self_test() -> int:
    """Run built-in positive and negative verification controls."""
    # 1. Verify pinned baseline SHA-256
    pins = json.loads(PINS_PATH.read_text(encoding="utf-8"))
    expected_sha = pins["files"]["data/baseline_rank23.json"]
    actual_sha = hashlib.sha256(BASELINE_PATH.read_bytes()).hexdigest()
    if actual_sha != expected_sha:
        print(f"SELF-TEST FAIL: baseline SHA-256 mismatch ({actual_sha} != {expected_sha})", file=sys.stderr)
        return 1

    # 2. Positive control: Strassen <2,2,2> rank-7
    ok2, errs2, _ = verify_scheme(_strassen_2x2(), expected_format=(2, 2, 2))
    if not ok2:
        print(f"SELF-TEST FAIL: Strassen 2x2 rejected: {errs2}", file=sys.stderr)
        return 1

    # 3. Positive control: pinned <3,3,3> rank-23 baseline
    baseline = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
    ok3, errs3, info3 = verify_scheme(baseline, expected_format=(3, 3, 3))
    if not ok3 or info3.get("rank") != 23 or info3.get("beats_baseline_23"):
        print(f"SELF-TEST FAIL: baseline 3x3 check unexpected: ok={ok3}, errs={errs3}, info={info3}", file=sys.stderr)
        return 1

    # 4. Negative control A: drop 1 term to fake rank 22
    fake_22 = json.loads(json.dumps(baseline))
    fake_22["terms"] = fake_22["terms"][:-1]
    fake_22["rank"] = 22
    ok_bad1, _, _ = verify_scheme(fake_22, expected_format=(3, 3, 3))
    if ok_bad1:
        print("SELF-TEST FAIL: truncated rank-22 scheme was wrongly accepted", file=sys.stderr)
        return 1

    # 5. Negative control B: non-integer float entry
    bad_float = json.loads(json.dumps(baseline))
    bad_float["terms"][0]["u"][0] = 1.0
    ok_bad2, _, _ = verify_scheme(bad_float, expected_format=(3, 3, 3))
    if ok_bad2:
        print("SELF-TEST FAIL: floating-point entry was wrongly accepted", file=sys.stderr)
        return 1

    print(
        f"OK: self-test passed (Strassen <2,2,2> rank 7, pinned <3,3,3> rank 23 over "
        f"{info3['tensor_entries_checked']} basis entries, 2 rejection controls rejected)."
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify an exact integer <3,3,3> matmul tensor scheme.")
    parser.add_argument("scheme_json", nargs="?", type=Path, help="Path to candidate JSON decomposition.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in positive and negative controls.")
    parser.add_argument(
        "--require-improvement",
        action="store_true",
        help="Fail unless the verified scheme has rank <= 22.",
    )
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.scheme_json is None:
        parser.print_help(sys.stderr)
        return 2

    try:
        doc = json.loads(args.scheme_json.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: failed to read {args.scheme_json}: {exc}", file=sys.stderr)
        return 1

    ok, errors, summary = verify_scheme(doc, expected_format=(3, 3, 3))
    if not ok:
        print("VERIFICATION FAILED:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(json.dumps(summary, indent=2))
    if args.require_improvement and not summary["beats_baseline_23"]:
        print(f"NOTE: valid decomposition of rank {summary['rank']}, but does not beat baseline 23.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
