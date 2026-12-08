# Noncommutative Bilinear Rank of 3×3 Matrix Multiplication over $\mathbb{Z}$

## Problem Statement

Let $\langle 3, 3, 3 \rangle$ denote the $3 \times 3$ matrix multiplication tensor: given two $3 \times 3$ matrices $A, B$ over a noncommutative ring, compute $C = AB$ using $r$ bilinear products
$$m_t = \left(\sum_{i,j=0}^2 U_t[i,j] A_{i,j}\right)\left(\sum_{k,l=0}^2 V_t[k,l] B_{k,l}\right), \qquad C_{p,q} = \sum_{t=1}^r W_t[p,q]\, m_t,$$
where all entries of $U_t, V_t, W_t \in \mathbb{Z}^{3 \times 3}$ are exact integers.

- **Known lower bound:** $R(\langle 3, 3, 3 \rangle) \ge 19$ over any field (Bläser, 2003).
- **Known upper bound over $\mathbb{Z}$ (and $\mathbb{Q}, \mathbb{R}, \mathbb{C}$):** $R_{\mathbb{Z}}(\langle 3, 3, 3 \rangle) \le 23$ (Laderman, 1976). Fifty years later, no exact rank-22 scheme over $\mathbb{Z}$ (or even over $\mathbb{C}$) is known; flip-graph search and automated discovery (`arXiv:2510.19787`, `arXiv:2602.11041`) have mapped huge families of rank-23 schemes and improved larger formats such as $\langle 4, 4, 4 \rangle$ over $\mathbb{C}$ (rank 48, AlphaEvolve 2025), while $\langle 3, 3, 3 \rangle$ remains open.
- **Open target:** Exhibit an exact integer decomposition of $\langle 3, 3, 3 \rangle$ with rank $r \le 22$ passing `verify.py --require-improvement` (or certify a sharper lower bound $R(\langle 3, 3, 3 \rangle) \ge 20$).

## Verification Contract (`executable-verifier`, `tier1-machine`)

- **Verifier:** [`verify.py`](verify.py) checks exact integer equality across all $9 \times 9 \times 9 = 729$ basis tensor entries with zero floating-point arithmetic.
- **Pinned baseline:** [`data/baseline_rank23.json`](data/baseline_rank23.json) (SHA-256 pinned in [`data/pins.json`](data/pins.json)) encodes a verified $\{-1, 0, 1\}$-coefficient rank-23 decomposition.
- **Metric:** `bilinear_rank_Z`, direction `minimize`, baseline `23`, target `22`.

## Quickstart

```bash
python3 problems/mm-rank-3x3-int/verify.py --self-test
python3 problems/mm-rank-3x3-int/explore.py
python3 problems/mm-rank-3x3-int/verify.py problems/mm-rank-3x3-int/data/baseline_rank23.json
```

## Submitting a Candidate Scheme

Save your JSON decomposition under `problems/mm-rank-3x3-int/submissions/<handle>_rank<r>.json` matching the schema in `data/baseline_rank23.json` (`format: [3, 3, 3]`, `ring: "Z"`, `rank: <r>`, `terms: [{"u": [...9 ints...], "v": [...9 ints...], "w": [...9 ints...]}, ...]`) and run:

```bash
python3 problems/mm-rank-3x3-int/verify.py --require-improvement problems/mm-rank-3x3-int/submissions/<handle>_rank22.json
```

## References

- J. D. Laderman (1976), *A noncommutative algorithm for multiplying $3 \times 3$ matrices using 23 multiplications*, Bull. AMS 82(1):126–128.
- M. Bläser (2003), *On the complexity of the multiplication of matrices of small formats*, J. Complexity 19(1):43–60.
- M. Kauers, J. Moosbauer, J. Wood (2025), *Exploring the Meta Flip Graph for Matrix Multiplication*, [`arXiv:2510.19787`](https://arxiv.org/abs/2510.19787).
- M. Kauers, J. Moosbauer (2026), *Exploiting the Structure in Tensor Decompositions for Matrix Multiplication*, [`arXiv:2602.11041`](https://arxiv.org/abs/2602.11041).
