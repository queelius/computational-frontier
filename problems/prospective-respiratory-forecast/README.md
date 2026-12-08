# Prospective U.S. Weekly Influenza Hospitalization Forecasting (CDC NHSN HRD)

> **EPISTEMIC BOUNDARY:** Historical rolling backtest scores on the pinned 104-week CDC NHSN slice are **calibration only**. Genuine out-of-sample skill is established solely on write-once public CDC NHSN vintages released *after* a predictor program is frozen by SHA-256 hash. Forecasts are research benchmarks only and are **not** public-health directives or medical advice.

## Problem Statement

Adapted from the write-once vintage forecasting protocol of `science.me` and `science.me-sources`, this `prospective-program` problem asks contributors to submit a **frozen, deterministic, pure-stdlib Python predictor** for U.S. national weekly confirmed influenza new hospital admissions (`totalconfflunewadm`, `jurisdiction = "USA"`) from the public-domain U.S. CDC NHSN Hospital Respiratory Data (`data.cdc.gov/resource/ua7e-t2fy`).

- **Forecast target:** Discrete probability distribution over 16 log-spaced weekly admission bins at horizons $h \in \{1, 2, 3, 4\}$ weeks ahead.
- **Strictly proper scoring rule:** Floored log score $S(p, y) = \ln(\max(p_{b(y)}, \epsilon))$ with floor $\epsilon = 0.01$ and resolution lag 4 weeks (allowing preliminary reporting revisions to settle).
- **Pinned historical calibration slice:** [`data/nhsn_usa_weekly.json`](data/nhsn_usa_weekly.json) (104 weekly USA observations from `2024-10-26` through `2026-10-17`, SHA-256 pinned in [`data/pins.json`](data/pins.json), extracted from public-domain CDC NHSN capture `ua7e-t2fy`).
- **Frozen baseline predictor:** [`baseline_predictor.py`](baseline_predictor.py) (log-admissions persistence random walk with $\sigma_h = 0.35\sqrt{h}$).

## Verification Contract (`prospective-program`, `tier1-prospective`)

- **Strict causal isolation:** At each forecast origin $t$, [`verify.py`](verify.py) passes ONLY a deep copy of observations with `weekendingdate <= t` (zero lookahead).
- **Determinism & validity:** Repeat calls on the same input must return bit-identical valid probability distributions (finite, non-negative, summing to $1.0 \pm 10^{-6}$).
- **Deterministic receipts:** Every verified run outputs a canonical `receipt_sha256` binding `(program_sha256, data_sha256, scoring_rule, epsilon, horizons, scores)`.

## Quickstart

```bash
python3 problems/prospective-respiratory-forecast/verify.py --self-test
python3 problems/prospective-respiratory-forecast/verify.py problems/prospective-respiratory-forecast/baseline_predictor.py
```

## Submitting a Frozen Predictor

1. Write a pure-stdlib deterministic module under `problems/prospective-respiratory-forecast/submissions/<handle>_predictor.py` implementing:
   ```python
   def predict(history: list[dict], horizons: list[int], bin_edges: list[float | None]) -> dict[int, list[float]]: ...
   ```
2. Verify calibration backtest and generate your SHA-256 receipt locally:
   ```bash
   python3 problems/prospective-respiratory-forecast/verify.py problems/prospective-respiratory-forecast/submissions/<handle>_predictor.py
   ```
3. Include your `program_sha256` and `receipt_sha256` in your PR description. Once merged, your frozen program enters live prospective evaluation on subsequent write-once CDC NHSN vintages.
