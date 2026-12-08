# Bilinear Rank of 5×5 Upper-Triangular × Lower-Triangular Matrix Multiplication (`ul`)

## Problem Statement

Let $A \in R^{5 \times 5}$ be upper-triangular ($A_{ij} = 0$ for $i > j$, 15 free entries) and $B \in R^{5 \times 5}$ be lower-triangular ($B_{ij} = 0$ for $i < j$, 15 free entries). Their noncommutative product $C = AB \in R^{5 \times 5}$ has 25 general entries and 55 naive scalar multiplications.

In November 2025, Khoruzhii, Gelß & Pokutta ([`arXiv:2511.10786`](https://arxiv.org/abs/2511.10786), Table 9) applied flip-graph search to structured matrix multiplication and achieved:
- **Rank 47** over $\mathbb{F}_2$ and $\mathbb{Z}$ (and rank 50 over $\mathbb{F}_3$), down from 55 naive multiplications.
- **Open target:** Exhibit an exact bilinear decomposition of the $5 \times 5$ `ul` tensor over $\mathbb{F}_2$ or $\mathbb{Z}$ with rank $r \le 46$ passing `verify.py --require-improvement`.

## Verification Contract (`executable-verifier`, `tier1-machine`)

- **Verifier:** [`verify.py`](verify.py) checks exact tensor equality over all $15 \times 15 \times 25 = 5{,}625$ basis entries in $\mathbb{F}_2$ or $\mathbb{Z}$.
- **Metric:** `bilinear_rank_ul_5x5`, direction `minimize`, baseline `47`, target `46`.

## Quickstart

```bash
python3 problems/mm-structured-ul-5x5/verify.py --self-test
```

## References

- K. Khoruzhii, P. Gelß, and S. Pokutta (2025), *Faster Algorithms for Structured Matrix Multiplication via Flip Graph Search*, [`arXiv:2511.10786`](https://arxiv.org/abs/2511.10786).
