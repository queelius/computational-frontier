#!/usr/bin/env python3
"""Exact verifier for Generalized Rabung Hales-Jewett certificates (t, r, p, g, S).

Implements Theorem 2 and Proposition 3 of Younes Mouhib (arXiv:2611.22205v1, 17 Nov 2026):
  Let p be prime, r | (p - 1), g a primitive root modulo p, chi(x) = ind_g(x) mod r for x in F_p*.
  If S subset F_p of size t >= 3 has both even and odd integer representatives and satisfies (R):
      for every y in F_p, {chi(y + s) : s in S, y + s != 0} has size >= 2,
  then HJ(t, r) >= p + 1 and kappa_ow(t, r) >= p - 1.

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
BASELINE_PATH = PROBLEM_DIR / "data" / "mouhib_2026_table1.json"
PINS_PATH = PROBLEM_DIR / "data" / "pins.json"
SUBMISSION_PATH = PROBLEM_DIR / "submissions" / "queelius_2026_rabung_improvements.json"


def _is_strict_int(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def is_prime(n: int) -> bool:
    if n < 2:
        return False
    if n % 2 == 0:
        return n == 2
    d = 3
    while d * d <= n:
        if n % d == 0:
            return False
        d += 2
    return True


def is_primitive_root(g: int, p: int) -> bool:
    if not (1 < g < p):
        return False
    phi = p - 1
    factors: set[int] = set()
    x = phi
    d = 2
    while d * d <= x:
        while x % d == 0:
            factors.add(d)
            x //= d
        d += 1
    if x > 1:
        factors.add(x)
    return all(pow(g, phi // q, p) != 1 for q in factors)


def verify_certificate(cert: Any) -> tuple[bool, list[str], dict[str, Any]]:
    """Exhaustively check one Generalized Rabung certificate (t, r, p, g, S)."""
    if not isinstance(cert, dict):
        return False, ["certificate must be a JSON object"], {}

    errors: list[str] = []
    for k in ("t", "r", "p", "g"):
        if not _is_strict_int(cert.get(k)):
            errors.append(f"{k} must be an integer")
    S = cert.get("S")
    if not isinstance(S, list) or any(not _is_strict_int(x) for x in S):
        errors.append("S must be a list of exact integers")
    if errors:
        return False, errors, {}

    t, r, p, g = cert["t"], cert["r"], cert["p"], cert["g"]
    if t < 3:
        errors.append(f"t must be >= 3, got {t}")
    if r < 2:
        errors.append(f"r must be >= 2, got {r}")
    if not is_prime(p):
        errors.append(f"p={p} is not prime")
    elif (p - 1) % r != 0:
        errors.append(f"r={r} does not divide p-1={p - 1}")
    elif not is_primitive_root(g, p):
        errors.append(f"g={g} is not a primitive root modulo p={p}")

    if len(S) != t:
        errors.append(f"len(S)={len(S)} does not match t={t}")
    elif len({x % p for x in S}) != t:
        errors.append("S does not consist of t distinct residues modulo p")

    if not (any(x % 2 == 0 for x in S) and any(x % 2 == 1 for x in S)):
        errors.append("S must contain both even and odd integer weights for Proposition 3 (HJ >= p + 1)")

    if errors:
        return False, errors, {}

    # Build character table chi(x) = ind_g(x) mod r
    chi = [-1] * p
    cur = 1
    for k in range(p - 1):
        chi[cur] = k % r
        cur = (cur * g) % p

    S_mod = [x % p for x in S]
    for y in range(p):
        first_c = -1
        ok_y = False
        for s in S_mod:
            z = y + s
            if z >= p:
                z -= p
            if z == 0:
                continue
            c = chi[z]
            if first_c == -1:
                first_c = c
            elif c != first_c:
                ok_y = True
                break
        if not ok_y:
            return (
                False,
                [f"Condition (R) failed for (t={t}, r={r}, p={p}) at translate y={y}"],
                {"t": t, "r": r, "p": p},
            )

    summary = {
        "t": t,
        "r": r,
        "p": p,
        "g": g,
        "hj_lower_bound": p + 1,
        "kappa_ow_lower_bound": p - 1,
        "translates_checked": p,
    }
    return True, [], summary


def verify_bundle(doc: Any) -> tuple[bool, list[str], list[dict[str, Any]]]:
    """Verify either a single certificate object or a bundle with a `certificates` list."""
    if isinstance(doc, dict) and "certificates" in doc:
        certs = doc["certificates"]
        if not isinstance(certs, list) or not certs:
            return False, ["certificates must be a non-empty list"], []
    else:
        certs = [doc]

    summaries: list[dict[str, Any]] = []
    for idx, cert in enumerate(certs):
        ok, errs, info = verify_certificate(cert)
        if not ok:
            return False, [f"certificates[{idx}]: {e}" for e in errs], summaries
        summaries.append(info)
    return True, [], summaries


def self_test() -> int:
    # 1. Verify pinned baseline SHA-256
    pins = json.loads(PINS_PATH.read_text(encoding="utf-8"))
    expected_sha = pins["files"]["data/mouhib_2026_table1.json"]
    actual_sha = hashlib.sha256(BASELINE_PATH.read_bytes()).hexdigest()
    if actual_sha != expected_sha:
        print("SELF-TEST FAIL: baseline SHA-256 mismatch", file=sys.stderr)
        return 1

    # 2. Verify all 19 pinned Mouhib (arXiv:2611.22205) baseline certificates
    base_doc = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
    ok_b, errs_b, sum_b = verify_bundle(base_doc)
    if not ok_b or len(sum_b) != 19:
        print(f"SELF-TEST FAIL: pinned baseline failed: {errs_b}", file=sys.stderr)
        return 1

    # 3. Verify all 9 improved certificates in submissions/queelius_2026_rabung_improvements.json
    sub_doc = json.loads(SUBMISSION_PATH.read_text(encoding="utf-8"))
    ok_s, errs_s, sum_s = verify_bundle(sub_doc)
    if not ok_s or len(sum_s) != 9:
        print(f"SELF-TEST FAIL: improved submission failed: {errs_s}", file=sys.stderr)
        return 1
    base_map = {(c["t"], c["r"]): c["p"] for c in base_doc["certificates"]}
    for s in sum_s:
        if s["p"] <= base_map[(s["t"], s["r"])]:
            print(f"SELF-TEST FAIL: submission ({s['t']},{s['r']}) p={s['p']} did not beat baseline", file=sys.stderr)
            return 1

    # 4. Negative control A: composite modulus p=15
    if verify_certificate({"t": 4, "r": 2, "p": 15, "g": 2, "S": [0, 1, 3, 11]})[0]:
        print("SELF-TEST FAIL: composite p wrongly accepted", file=sys.stderr)
        return 1

    # 5. Negative control B: non-primitive root g=3 mod 13 (ord(3)=3)
    if verify_certificate({"t": 4, "r": 2, "p": 13, "g": 3, "S": [0, 1, 3, 11]})[0]:
        print("SELF-TEST FAIL: non-primitive root wrongly accepted", file=sys.stderr)
        return 1

    # 6. Negative control C: all-even weights S (breaks Proposition 3 diagonal parity)
    if verify_certificate({"t": 4, "r": 2, "p": 13, "g": 2, "S": [0, 2, 6, 8]})[0]:
        print("SELF-TEST FAIL: same-parity S wrongly accepted", file=sys.stderr)
        return 1

    # 7. Negative control D: invalid S failing Condition (R)
    if verify_certificate({"t": 4, "r": 2, "p": 13, "g": 2, "S": [0, 1, 2, 3]})[0]:
        print("SELF-TEST FAIL: invalid S={0,1,2,3} mod 13 wrongly accepted", file=sys.stderr)
        return 1

    tot_trans = sum(x["translates_checked"] for x in sum_b) + sum(x["translates_checked"] for x in sum_s)
    print(
        f"OK: self-test passed (19 baseline + 9 improved certificates verified across "
        f"{tot_trans:,} translates, 4 rejection controls rejected)."
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify Generalized Rabung Hales-Jewett certificates.")
    parser.add_argument("cert_json", nargs="?", type=Path, help="Path to certificate or bundle JSON.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in positive and negative controls.")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.cert_json is None:
        parser.print_help(sys.stderr)
        return 2

    try:
        doc = json.loads(args.cert_json.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: failed to read {args.cert_json}: {exc}", file=sys.stderr)
        return 1

    ok, errs, summaries = verify_bundle(doc)
    if not ok:
        print("VERIFICATION FAILED:", file=sys.stderr)
        for e in errs:
            print(f"  - {e}", file=sys.stderr)
        return 1

    print(json.dumps({"verified_count": len(summaries), "results": summaries}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
