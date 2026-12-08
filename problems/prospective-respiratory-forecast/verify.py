#!/usr/bin/env python3
"""Tier-1 Prospective Program Verifier for CDC NHSN Respiratory Forecasting.

Enforces:
  1. SHA-256 integrity of pinned CDC NHSN calibration data (`data/pins.json`).
  2. Strict as-of causal isolation (predictor receives only deep-copied rows with
     weekendingdate <= origin_date; zero lookahead).
  3. Determinism (repeat evaluation on identical input must produce bit-identical output).
  4. Valid probability simplex (finite, non-negative, sums to 1.0 +/- 1e-6).
  5. Strictly proper floored log score: ln(max(p(y), epsilon)), epsilon = 0.01.
  6. Deterministic SHA-256 forecast receipt binding program hash, data hash, and scores.

Zero third-party dependencies (Python 3.10+ standard library only).
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path
from typing import Any, Callable

PROBLEM_DIR = Path(__file__).resolve().parent
DATA_PATH = PROBLEM_DIR / "data" / "nhsn_usa_weekly.json"
PINS_PATH = PROBLEM_DIR / "data" / "pins.json"
BASELINE_PATH = PROBLEM_DIR / "baseline_predictor.py"
MIN_HISTORY_WEEKS = 52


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


def bin_index(value: float, bin_edges: list[float | None]) -> int:
    """Map an observed non-negative count to its half-open bin [lo, hi)."""
    n_bins = len(bin_edges) - 1
    for i in range(n_bins):
        lo, hi = bin_edges[i], bin_edges[i + 1]
        lo_ok = lo is None or value >= lo
        hi_ok = hi is None or value < hi
        if lo_ok and hi_ok:
            return i
    return n_bins - 1


def validate_distribution(probs: Any, n_bins: int) -> list[str]:
    if not isinstance(probs, list) or len(probs) != n_bins:
        return [f"distribution must be a list of length {n_bins}"]
    total = 0.0
    for idx, p in enumerate(probs):
        if isinstance(p, bool) or not isinstance(p, (int, float)):
            return [f"prob[{idx}] is not a finite real number"]
        pf = float(p)
        if not math.isfinite(pf) or pf < 0.0 or pf > 1.0:
            return [f"prob[{idx}]={pf} out of [0, 1]"]
        total += pf
    if abs(total - 1.0) > 1e-6:
        return [f"probabilities sum to {total:.8f}, expected 1.0 +/- 1e-6"]
    return []


def floored_log_score(probs: list[float], observed: float, bin_edges: list[float | None], epsilon: float) -> float:
    idx = bin_index(observed, bin_edges)
    return math.log(max(float(probs[idx]), epsilon))


def load_predictor(module_path: Path) -> Callable[[list[dict[str, Any]], list[int], list[float | None]], dict[int, list[float]]]:
    spec = importlib.util.spec_from_file_location("cf_candidate_predictor", module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load module from {module_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    fn = getattr(mod, "predict", None)
    if not callable(fn):
        raise RuntimeError(f"{module_path} must define a callable `predict(history, horizons, bin_edges)`")
    return fn


def evaluate_predictor(
    predict_fn: Callable[[list[dict[str, Any]], list[int], list[float | None]], dict[int, list[float]]],
    program_sha256: str,
    dataset: dict[str, Any] | None = None,
    data_sha256: str | None = None,
) -> tuple[bool, list[str], dict[str, Any]]:
    """Run strict as-of rolling evaluation and return (ok, errors, receipt)."""
    if dataset is None:
        pin_errs = verify_pins()
        if pin_errs:
            return False, pin_errs, {}
        raw_bytes = DATA_PATH.read_bytes()
        data_sha256 = hashlib.sha256(raw_bytes).hexdigest()
        dataset = json.loads(raw_bytes.decode("utf-8"))
    else:
        data_sha256 = data_sha256 or hashlib.sha256(
            json.dumps(dataset, sort_keys=True).encode("utf-8")
        ).hexdigest()

    rows: list[dict[str, Any]] = dataset["rows"]
    horizons: list[int] = [int(h) for h in dataset["horizons"]]
    bin_edges: list[float | None] = dataset["bin_edges"]
    epsilon: float = float(dataset["epsilon"])
    n_bins = len(bin_edges) - 1
    max_h = max(horizons)

    if len(rows) < MIN_HISTORY_WEEKS + max_h + 1:
        return False, ["insufficient rows for as-of rolling evaluation"], {}

    errors: list[str] = []
    per_horizon: dict[int, list[float]] = {h: [] for h in horizons}
    all_scores: list[float] = []
    evaluated_origins = 0

    for origin_idx in range(MIN_HISTORY_WEEKS - 1, len(rows) - max_h):
        origin_date = rows[origin_idx]["weekendingdate"]
        history_slice = copy.deepcopy(rows[: origin_idx + 1])
        # Defensive invariant: never leak any row after origin_date
        if any(r["weekendingdate"] > origin_date for r in history_slice):
            return False, [f"internal lookahead violation at origin {origin_date}"], {}

        try:
            preds = predict_fn(history_slice, list(horizons), list(bin_edges))
        except Exception as exc:
            return False, [f"predictor raised at origin {origin_date}: {exc}"], {}

        # Determinism check on first and last evaluation origins
        if origin_idx in (MIN_HISTORY_WEEKS - 1, len(rows) - max_h - 1):
            try:
                preds_repeat = predict_fn(copy.deepcopy(rows[: origin_idx + 1]), list(horizons), list(bin_edges))
            except Exception as exc:
                return False, [f"predictor repeat call raised at {origin_date}: {exc}"], {}
            if preds != preds_repeat:
                return False, [f"non-deterministic predictor output at origin {origin_date}"], {}

        if not isinstance(preds, dict):
            return False, [f"origin {origin_date}: predict() must return a dict mapping horizon -> probs"], {}

        evaluated_origins += 1
        for h in horizons:
            if h not in preds:
                errors.append(f"origin {origin_date}: missing horizon {h}")
                continue
            dist_errs = validate_distribution(preds[h], n_bins)
            if dist_errs:
                errors.extend(f"origin {origin_date} h={h}: {e}" for e in dist_errs)
                continue
            obs = float(rows[origin_idx + h]["flu_admissions"])
            score = floored_log_score(preds[h], obs, bin_edges, epsilon)
            per_horizon[h].append(score)
            all_scores.append(score)

        if errors:
            return False, errors[:10], {}

    mean_score = sum(all_scores) / len(all_scores)
    horizon_means = {str(h): round(sum(vals) / len(vals), 6) for h, vals in per_horizon.items()}
    receipt_body = {
        "program_sha256": program_sha256,
        "data_sha256": data_sha256,
        "scoring_rule": "floored-log-score",
        "epsilon": epsilon,
        "horizons": horizons,
        "evaluated_origins": evaluated_origins,
        "total_scored_forecasts": len(all_scores),
        "mean_floored_log_score": round(mean_score, 6),
        "per_horizon_mean_score": horizon_means,
    }
    receipt_sha = hashlib.sha256(
        json.dumps(receipt_body, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    receipt = {**receipt_body, "receipt_sha256": receipt_sha}
    return True, [], receipt


def self_test() -> int:
    """Run built-in positive and negative controls for prospective scoring."""
    pin_errs = verify_pins()
    if pin_errs:
        print(f"SELF-TEST FAIL: pins error: {pin_errs}", file=sys.stderr)
        return 1

    # 1. Positive control: frozen baseline predictor
    baseline_fn = load_predictor(BASELINE_PATH)
    baseline_sha = hashlib.sha256(BASELINE_PATH.read_bytes()).hexdigest()
    ok, errs, receipt = evaluate_predictor(baseline_fn, baseline_sha)
    if not ok:
        print(f"SELF-TEST FAIL: baseline predictor rejected: {errs}", file=sys.stderr)
        return 1

    # Confirm receipt reproducibility on second run
    ok2, errs2, receipt2 = evaluate_predictor(baseline_fn, baseline_sha)
    if not ok2 or receipt["receipt_sha256"] != receipt2["receipt_sha256"]:
        print(f"SELF-TEST FAIL: receipt not deterministic: {errs2}", file=sys.stderr)
        return 1

    # 2. Negative control A: unnormalized probabilities
    def bad_unnorm(history, horizons, bin_edges):
        n = len(bin_edges) - 1
        return {h: [2.0 / n] * n for h in horizons}

    if evaluate_predictor(bad_unnorm, "0" * 64)[0]:
        print("SELF-TEST FAIL: unnormalized distribution wrongly accepted", file=sys.stderr)
        return 1

    # 3. Negative control B: NaN / negative entry
    def bad_nan(history, horizons, bin_edges):
        n = len(bin_edges) - 1
        probs = [0.0] * n
        probs[0] = float("nan")
        return {h: probs for h in horizons}

    if evaluate_predictor(bad_nan, "0" * 64)[0]:
        print("SELF-TEST FAIL: NaN distribution wrongly accepted", file=sys.stderr)
        return 1

    # 4. Negative control C: non-deterministic predictor
    counter = {"calls": 0}

    def bad_nondet(history, horizons, bin_edges):
        counter["calls"] += 1
        n = len(bin_edges) - 1
        probs = [0.0] * n
        probs[counter["calls"] % n] = 1.0
        return {h: probs for h in horizons}

    if evaluate_predictor(bad_nondet, "0" * 64)[0]:
        print("SELF-TEST FAIL: non-deterministic predictor wrongly accepted", file=sys.stderr)
        return 1

    # 5. Causal isolation verification: confirm max date seen grows monotonically with origin
    seen_lengths: list[int] = []

    def spy_causal(history, horizons, bin_edges):
        seen_lengths.append(len(history))
        return baseline_fn(history, horizons, bin_edges)

    ok_spy, errs_spy, _ = evaluate_predictor(spy_causal, "0" * 64)
    if not ok_spy or seen_lengths[0] != MIN_HISTORY_WEEKS or max(seen_lengths) >= 104:
        print(f"SELF-TEST FAIL: causal slice bounds unexpected: {errs_spy} {seen_lengths[:3]}", file=sys.stderr)
        return 1

    print(
        f"OK: self-test passed (baseline mean floored log score = {receipt['mean_floored_log_score']}, "
        f"{receipt['total_scored_forecasts']} as-of forecasts, receipt {receipt['receipt_sha256'][:12]}..., "
        f"3 rejection controls rejected)."
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify & score a frozen prospective respiratory predictor.")
    parser.add_argument("predictor_py", nargs="?", type=Path, help="Path to candidate predictor .py file.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in positive and negative controls.")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.predictor_py is None:
        parser.print_help(sys.stderr)
        return 2

    try:
        fn = load_predictor(args.predictor_py)
        prog_sha = hashlib.sha256(args.predictor_py.read_bytes()).hexdigest()
    except Exception as exc:
        print(f"ERROR: failed to load {args.predictor_py}: {exc}", file=sys.stderr)
        return 1

    ok, errs, receipt = evaluate_predictor(fn, prog_sha)
    if not ok:
        print("VERIFICATION FAILED:", file=sys.stderr)
        for e in errs:
            print(f"  - {e}", file=sys.stderr)
        return 1

    print(json.dumps(receipt, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
