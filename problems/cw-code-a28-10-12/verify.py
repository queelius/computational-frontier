#!/usr/bin/env python3
"""Exact verifier for binary constant-weight codes A(n, d, w) (target: A(28, 10, 12)).

Verifies that a candidate JSON file encodes a set of M distinct binary codewords
(each as an integer bitmask in [0, 2^n) or a 0/1 string of length n) such that:
  1. Every codeword has exact Hamming weight w.
  2. Every pair of distinct codewords has exact Hamming distance >= d.

Zero third-party dependencies (Python 3.10+ standard library only).
Never relies on `assert` so rejection controls remain active under `python -O`.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

TARGET_N = 28
TARGET_D = 10
TARGET_W = 12
BASELINE_SIZE = 390


def _is_strict_int(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def _parse_word(item: Any, n: int) -> int | None:
    if _is_strict_int(item):
        if 0 <= item < (1 << n):
            return item
        return None
    if isinstance(item, str) and len(item) == n and set(item) <= {"0", "1"}:
        return int(item, 2)
    return None


def verify_code(
    doc: Any,
    expected_n: int = TARGET_N,
    expected_d: int = TARGET_D,
    expected_w: int = TARGET_W,
) -> tuple[bool, list[str], dict[str, Any]]:
    """Verify a binary constant-weight code exhaustively over all pairs."""
    if not isinstance(doc, dict):
        return False, ["root must be a JSON object"], {}

    errors: list[str] = []
    for k, exp in (("n", expected_n), ("d", expected_d), ("w", expected_w)):
        val = doc.get(k)
        if not _is_strict_int(val) or val != exp:
            errors.append(f"{k} must equal {exp}, got {val!r}")

    raw_words = doc.get("codewords_uint32")
    if raw_words is None:
        raw_words = doc.get("codewords")
    if not isinstance(raw_words, list) or not raw_words:
        return False, errors + ["codewords (or codewords_uint32) must be a non-empty list"], {}

    if errors:
        return False, errors, {}

    words: list[int] = []
    seen: set[int] = set()
    for idx, item in enumerate(raw_words):
        val = _parse_word(item, expected_n)
        if val is None:
            errors.append(f"codeword[{idx}] invalid for n={expected_n}: {item!r}")
            break
        if val.bit_count() != expected_w:
            errors.append(
                f"codeword[{idx}] has weight {val.bit_count()}, expected {expected_w}"
            )
            break
        if val in seen:
            errors.append(f"codeword[{idx}] is a duplicate: {val}")
            break
        seen.add(val)
        words.append(val)

    if errors:
        return False, errors, {}

    declared_size = doc.get("size")
    if declared_size is not None and (not _is_strict_int(declared_size) or declared_size != len(words)):
        return False, [f"declared size {declared_size!r} != actual codeword count {len(words)}"], {}

    min_dist = expected_n + 1
    m = len(words)
    for i in range(m):
        wi = words[i]
        for j in range(i + 1, m):
            dist = (wi ^ words[j]).bit_count()
            if dist < min_dist:
                min_dist = dist
            if dist < expected_d:
                return (
                    False,
                    [f"pair ({i}, {j}) has Hamming distance {dist} < {expected_d}"],
                    {"size": m, "min_distance_found": dist},
                )

    summary = {
        "n": expected_n,
        "d": expected_d,
        "w": expected_w,
        "size": m,
        "min_distance": min_dist if m >= 2 else expected_n,
        "beats_baseline_390": (expected_n, expected_d, expected_w) == (28, 10, 12) and m > BASELINE_SIZE,
    }
    return True, [], summary


def self_test() -> int:
    # Positive control: exact small constant-weight code A(7, 4, 3) = 7 (Fano plane blocks)
    fano = {
        "n": 7,
        "d": 4,
        "w": 3,
        "size": 7,
        "codewords": [
            "1101000",
            "0110100",
            "0011010",
            "0001101",
            "1000110",
            "0100011",
            "1010001",
        ],
    }
    ok, errs, info = verify_code(fano, expected_n=7, expected_d=4, expected_w=3)
    if not ok or info["size"] != 7 or info["min_distance"] != 4:
        print(f"SELF-TEST FAIL: valid Fano A(7,4,3) rejected: {errs} {info}", file=sys.stderr)
        return 1

    # Negative control A: distance violation (two words at distance 2 < 4)
    bad_dist = json.loads(json.dumps(fano))
    bad_dist["codewords"].append("1110000")
    bad_dist["size"] = 8
    if verify_code(bad_dist, expected_n=7, expected_d=4, expected_w=3)[0]:
        print("SELF-TEST FAIL: distance violation wrongly accepted", file=sys.stderr)
        return 1

    # Negative control B: wrong weight
    bad_wt = json.loads(json.dumps(fano))
    bad_wt["codewords"][0] = "1111000"
    if verify_code(bad_wt, expected_n=7, expected_d=4, expected_w=3)[0]:
        print("SELF-TEST FAIL: wrong Hamming weight wrongly accepted", file=sys.stderr)
        return 1

    # Negative control C: duplicate codeword
    bad_dup = json.loads(json.dumps(fano))
    bad_dup["codewords"][1] = bad_dup["codewords"][0]
    if verify_code(bad_dup, expected_n=7, expected_d=4, expected_w=3)[0]:
        print("SELF-TEST FAIL: duplicate codeword wrongly accepted", file=sys.stderr)
        return 1

    print("OK: self-test passed (Fano A(7,4,3)=7 verified, 3 rejection controls rejected).")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify a binary constant-weight code A(28, 10, 12).")
    parser.add_argument("code_json", nargs="?", type=Path, help="Path to candidate JSON code file.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in positive and negative controls.")
    parser.add_argument("--require-improvement", action="store_true", help="Fail unless size >= 391.")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.code_json is None:
        parser.print_help(sys.stderr)
        return 2

    try:
        doc = json.loads(args.code_json.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: failed to read {args.code_json}: {exc}", file=sys.stderr)
        return 1

    ok, errs, summary = verify_code(doc)
    if not ok:
        print("VERIFICATION FAILED:", file=sys.stderr)
        for e in errs:
            print(f"  - {e}", file=sys.stderr)
        return 1

    print(json.dumps(summary, indent=2))
    if args.require_improvement and not summary["beats_baseline_390"]:
        print(f"NOTE: valid A(28,10,12) code of size {summary['size']}, does not beat 390.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
