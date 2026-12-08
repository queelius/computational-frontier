#!/usr/bin/env python3
"""Exact verifier for k-color sum-free partitions of {1, ..., n} (Schur number S(6)).

Zero third-party dependencies (Python 3.10+ standard library only).
Never relies on `assert` so rejection controls remain active under `python -O`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

PROBLEM_DIR = Path(__file__).resolve().parent
BASELINE_PATH = PROBLEM_DIR / "data" / "chen_2026_s6_537.json"
PINS_PATH = PROBLEM_DIR / "data" / "pins.json"
BASELINE_N = 537


def _is_strict_int(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def verify_partition(doc: Any, expected_k: int = 6) -> tuple[bool, list[str], dict[str, Any]]:
    """Check that `colors` is a disjoint k-partition of {1..n} with every color sum-free."""
    if not isinstance(doc, dict):
        return False, ["root must be a JSON object"], {}

    k = doc.get("k")
    n = doc.get("n")
    colors = doc.get("colors")
    errors: list[str] = []

    if not _is_strict_int(k) or k != expected_k:
        errors.append(f"k must be {expected_k}, got {k!r}")
    if not _is_strict_int(n) or n < 1:
        errors.append(f"n must be a positive integer, got {n!r}")
    if not isinstance(colors, list) or len(colors) != expected_k:
        return False, errors + [f"colors must be a list of {expected_k} lists"], {}
    if errors:
        return False, errors, {}

    seen: set[int] = set()
    sizes: list[int] = []
    for ci, bucket in enumerate(colors, start=1):
        if not isinstance(bucket, list) or any(not _is_strict_int(x) for x in bucket):
            errors.append(f"colors[{ci - 1}] must be a list of exact integers")
            continue
        bset: set[int] = set()
        for x in bucket:
            if x < 1 or x > n:
                errors.append(f"color {ci}: element {x} out of range 1..{n}")
            if x in bset:
                errors.append(f"color {ci}: duplicate element {x}")
            if x in seen:
                errors.append(f"element {x} appears in more than one color")
            bset.add(x)
            seen.add(x)
        # Sum-free check including x == y
        for x in bset:
            for y in bset:
                if x + y in bset:
                    errors.append(f"color {ci} violates sum-free property: {x} + {y} = {x + y}")
                    break
            if errors:
                break
        sizes.append(len(bset))

    if len(seen) != n:
        missing = sorted(set(range(1, n + 1)) - seen)
        errors.append(f"partition covers {len(seen)}/{n} integers (first missing: {missing[:5]})")

    if errors:
        return False, errors[:10], {"k": k, "n": n}

    summary = {
        "k": k,
        "n": n,
        "color_sizes": sizes,
        "beats_baseline_537": n > BASELINE_N,
    }
    return True, [], summary


def self_test() -> int:
    pins = json.loads(PINS_PATH.read_text(encoding="utf-8"))
    expected_sha = pins["files"]["data/chen_2026_s6_537.json"]
    actual_sha = hashlib.sha256(BASELINE_PATH.read_bytes()).hexdigest()
    if actual_sha != expected_sha:
        print("SELF-TEST FAIL: baseline SHA-256 mismatch", file=sys.stderr)
        return 1

    baseline = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
    ok, errs, info = verify_partition(baseline, expected_k=6)
    if not ok or info["n"] != 537 or info["beats_baseline_537"]:
        print(f"SELF-TEST FAIL: baseline 537 check failed: {errs} {info}", file=sys.stderr)
        return 1

    # Negative control A: x + y = z violation (add 538 to color 1 where 1 + 537 = 538)
    bad_sum = json.loads(json.dumps(baseline))
    bad_sum["n"] = 538
    bad_sum["colors"][0].append(538)
    if verify_partition(bad_sum, expected_k=6)[0]:
        print("SELF-TEST FAIL: monochromatic x+y=z wrongly accepted", file=sys.stderr)
        return 1

    # Negative control B: doubling violation 2x = z (put 1 and 2 together in small test)
    bad_dbl = {"k": 6, "n": 2, "colors": [[1, 2], [], [], [], [], []]}
    if verify_partition(bad_dbl, expected_k=6)[0]:
        print("SELF-TEST FAIL: monochromatic x+x=2x wrongly accepted", file=sys.stderr)
        return 1

    # Negative control C: missing integer
    bad_miss = json.loads(json.dumps(baseline))
    bad_miss["colors"][0].remove(1)
    if verify_partition(bad_miss, expected_k=6)[0]:
        print("SELF-TEST FAIL: incomplete partition wrongly accepted", file=sys.stderr)
        return 1

    print("OK: self-test passed (pinned arXiv:2610.31362 S(6)>=537 verified, 3 rejection controls rejected).")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify a 6-color sum-free Schur partition of {1..n}.")
    parser.add_argument("partition_json", nargs="?", type=Path, help="Path to candidate JSON partition.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in positive and negative controls.")
    parser.add_argument("--require-improvement", action="store_true", help="Fail unless n >= 538.")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.partition_json is None:
        parser.print_help(sys.stderr)
        return 2

    try:
        doc = json.loads(args.partition_json.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: failed to read {args.partition_json}: {exc}", file=sys.stderr)
        return 1

    ok, errs, summary = verify_partition(doc, expected_k=6)
    if not ok:
        print("VERIFICATION FAILED:", file=sys.stderr)
        for e in errs:
            print(f"  - {e}", file=sys.stderr)
        return 1

    print(json.dumps(summary, indent=2))
    if args.require_improvement and not summary["beats_baseline_537"]:
        print(f"NOTE: valid S(6) >= {summary['n']}, does not beat 537.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
