#!/usr/bin/env python3
"""Exact verifier for 5x5 upper-triangular x lower-triangular matrix multiplication (ul).

Verifies a bilinear tensor decomposition over F2 or Z for C = A * B where:
  - A is 5x5 upper-triangular (15 variables: A[i,j] for 0 <= i <= j < 5)
  - B is 5x5 lower-triangular (15 variables: B[i,j] for 0 <= j <= i < 5)
  - C = A * B is a general 5x5 matrix (25 outputs)

Baseline from Khoruzhii, Gelss & Pokutta (arXiv:2511.10786, Table 9): rank 47 over F2 and Z
(naive nonzeros = 55). Target: rank <= 46.

Zero third-party dependencies (Python 3.10+ standard library only).
Never relies on `assert` so rejection controls remain active under `python -O`.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

BASELINE_RANK = 47


def _is_strict_int(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def build_ul_truth(n: int = 5) -> tuple[int, int, int, list[list[list[int]]]]:
    """Build exact 0/1 tensor T[a][b][c] for n x n upper * lower matrix multiplication."""
    u_idx = [[-1] * n for _ in range(n)]
    l_idx = [[-1] * n for _ in range(n)]
    a_dim = 0
    for i in range(n):
        for j in range(i, n):
            u_idx[i][j] = a_dim
            a_dim += 1
    b_dim = 0
    for i in range(n):
        for j in range(i + 1):
            l_idx[i][j] = b_dim
            b_dim += 1
    c_dim = n * n
    truth = [[[0] * c_dim for _ in range(b_dim)] for _ in range(a_dim)]
    for i in range(n):
        for k in range(n):
            a = u_idx[i][k]
            if a < 0:
                continue
            for j in range(n):
                b = l_idx[k][j]
                if b < 0:
                    continue
                truth[a][b][i * n + j] += 1
    return a_dim, b_dim, c_dim, truth


def _decode_vec(raw: Any, dim: int, ring: str) -> list[int] | None:
    if ring == "F2" and _is_strict_int(raw):
        if 0 <= raw < (1 << dim):
            return [(raw >> i) & 1 for i in range(dim)]
        return None
    if isinstance(raw, list) and len(raw) == dim and all(_is_strict_int(x) for x in raw):
        if ring == "F2":
            return [x & 1 for x in raw]
        return list(raw)
    return None


def verify_scheme(doc: Any, expected_n: int = 5) -> tuple[bool, list[str], dict[str, Any]]:
    if not isinstance(doc, dict):
        return False, ["root must be a JSON object"], {}

    errors: list[str] = []
    if doc.get("format") != "ul":
        errors.append(f"format must be 'ul', got {doc.get('format')!r}")
    n = doc.get("n")
    if not _is_strict_int(n) or n != expected_n:
        errors.append(f"n must equal {expected_n}, got {n!r}")
    ring = doc.get("ring")
    if ring not in ("F2", "Z"):
        errors.append(f"ring must be 'F2' or 'Z', got {ring!r}")
    terms = doc.get("terms")
    if not isinstance(terms, list) or not terms:
        return False, errors + ["terms must be a non-empty list"], {}
    if errors:
        return False, errors, {}

    rank = len(terms)
    decl_rank = doc.get("rank")
    if decl_rank is not None and (not _is_strict_int(decl_rank) or decl_rank != rank):
        return False, [f"declared rank {decl_rank!r} != len(terms)={rank}"], {}

    a_dim, b_dim, c_dim, truth = build_ul_truth(expected_n)
    parsed: list[tuple[list[int], list[int], list[int]]] = []
    for idx, t in enumerate(terms):
        if not isinstance(t, dict):
            return False, [f"terms[{idx}] must be an object"], {}
        u = _decode_vec(t.get("u"), a_dim, ring)
        v = _decode_vec(t.get("v"), b_dim, ring)
        w = _decode_vec(t.get("w"), c_dim, ring)
        if u is None or v is None or w is None:
            return False, [f"terms[{idx}] has invalid u/v/w for dims ({a_dim},{b_dim},{c_dim}) in {ring}"], {}
        parsed.append((u, v, w))

    got = [[[0] * c_dim for _ in range(b_dim)] for _ in range(a_dim)]
    for u, v, w in parsed:
        nz_a = [(a, ua) for a, ua in enumerate(u) if ua]
        nz_b = [(b, vb) for b, vb in enumerate(v) if vb]
        nz_c = [(c, wc) for c, wc in enumerate(w) if wc]
        for a, ua in nz_a:
            for b, vb in nz_b:
                uv = ua * vb
                row = got[a][b]
                for c, wc in nz_c:
                    row[c] += uv * wc

    mismatches = 0
    for a in range(a_dim):
        for b in range(b_dim):
            for c in range(c_dim):
                val = (got[a][b][c] & 1) if ring == "F2" else got[a][b][c]
                if val != truth[a][b][c]:
                    mismatches += 1

    if mismatches:
        return False, [f"tensor identity failed on {mismatches} of {a_dim * b_dim * c_dim} entries"], {}

    summary = {
        "format": "ul",
        "n": expected_n,
        "ring": ring,
        "rank": rank,
        "tensor_entries_checked": a_dim * b_dim * c_dim,
        "beats_arxiv_2511_10786": expected_n == 5 and rank < BASELINE_RANK,
    }
    return True, [], summary


def _naive_ul_scheme(n: int = 5, ring: str = "Z") -> dict[str, Any]:
    a_dim, b_dim, c_dim, truth = build_ul_truth(n)
    terms = []
    for a in range(a_dim):
        for b in range(b_dim):
            if any(truth[a][b]):
                u = [1 if i == a else 0 for i in range(a_dim)]
                v = [1 if j == b else 0 for j in range(b_dim)]
                w = list(truth[a][b])
                terms.append({"u": u, "v": v, "w": w})
    return {"format": "ul", "n": n, "ring": ring, "rank": len(terms), "terms": terms}


def self_test() -> int:
    # Positive control: exact naive rank-55 ul scheme over Z and F2
    for ring in ("Z", "F2"):
        naive = _naive_ul_scheme(5, ring)
        ok, errs, info = verify_scheme(naive, expected_n=5)
        if not ok or info["rank"] != 55 or info["beats_arxiv_2511_10786"]:
            print(f"SELF-TEST FAIL: naive {ring} scheme failed: {errs} {info}", file=sys.stderr)
            return 1

    # Negative control A: drop one term
    bad = _naive_ul_scheme(5, "Z")
    bad["terms"] = bad["terms"][:-1]
    bad["rank"] = 54
    if verify_scheme(bad, expected_n=5)[0]:
        print("SELF-TEST FAIL: truncated rank-54 scheme wrongly accepted", file=sys.stderr)
        return 1

    # Negative control B: float entry rejected
    bad_f = _naive_ul_scheme(5, "Z")
    bad_f["terms"][0]["u"][0] = 1.0
    if verify_scheme(bad_f, expected_n=5)[0]:
        print("SELF-TEST FAIL: float entry wrongly accepted", file=sys.stderr)
        return 1

    print("OK: self-test passed (5x5 ul exact tensor verified over Z & F2, 2 rejection controls rejected).")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify a 5x5 upper*lower matrix multiplication scheme.")
    parser.add_argument("scheme_json", nargs="?", type=Path, help="Path to candidate JSON decomposition.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in positive and negative controls.")
    parser.add_argument("--require-improvement", action="store_true", help="Fail unless rank <= 46.")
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

    ok, errs, summary = verify_scheme(doc, expected_n=5)
    if not ok:
        print("VERIFICATION FAILED:", file=sys.stderr)
        for e in errs:
            print(f"  - {e}", file=sys.stderr)
        return 1

    print(json.dumps(summary, indent=2))
    if args.require_improvement and not summary["beats_arxiv_2511_10786"]:
        print(f"NOTE: valid rank {summary['rank']} scheme, does not beat 47.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
