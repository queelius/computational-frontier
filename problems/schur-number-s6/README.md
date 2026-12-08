# Sixth Schur Number Lower Bound ($S(6) \ge 537$)

## Problem Statement

A set $C \subseteq \{1, \dots, n\}$ is **sum-free** if there are no $x, y \in C$ (not necessarily distinct) such that $x + y \in C$. The **Schur number** $S(k)$ is the largest $n$ for which $\{1, \dots, n\}$ can be partitioned into $k$ sum-free sets.

- Known exact values: $S(1) = 1$, $S(2) = 4$, $S(3) = 13$, $S(4) = 44$, $S(5) = 160$ (Heule, 2018).
- For $k = 6$, Fredricksen & Sweet (2000) established $S(6) \ge 536$, which stood for 26 years until **Chen, Zhu & Long (`arXiv:2610.31362`, 22 October 2026)** exhibited an explicit 6-color sum-free partition of $\{1, \dots, 537\}$ (along with 131 pairwise inequivalent 537-partitions).
- **Open target:** Exhibit an explicit partition of $\{1, \dots, n\}$ with $n \ge 538$ into 6 sum-free sets passing `verify.py --require-improvement`.

## Verification Contract (`executable-verifier`, `tier1-machine`)

- **Pinned baseline:** [`data/chen_2026_s6_537.json`](data/chen_2026_s6_537.json) (exact 537-partition from `arXiv:2610.31362`, CC-BY-4.0, SHA-256 pinned in [`data/pins.json`](data/pins.json)).
- **Verifier:** [`verify.py`](verify.py) checks disjointness, full coverage of $\{1, \dots, n\}$, and absence of any monochromatic $x + y = z$ (including $x = y$).
- **Metric:** `max_n_sumfree_6_coloring`, direction `maximize`, baseline `537`, target `538`.

## Quickstart

```bash
python3 problems/schur-number-s6/verify.py --self-test
python3 problems/schur-number-s6/verify.py problems/schur-number-s6/data/chen_2026_s6_537.json
```

## References

- Z. Chen, L. Zhu, and F. Long (2026), *A new lower bound for the sixth Schur number: $S(6) \ge 537$*, [`arXiv:2610.31362`](https://arxiv.org/abs/2610.31362) (CC-BY-4.0).
- H. Fredricksen and M. M. Sweet (2000), *Symmetric sum-free partitions and lower bounds for Schur numbers*, Electron. J. Combin. 7:R32.
- M. J. H. Heule (2018), *Schur Number Five*, AAAI 2018.
