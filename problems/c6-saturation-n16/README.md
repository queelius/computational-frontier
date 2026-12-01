# Exact `C_6`-Saturation Number `sat(16, C_6)`

## Mathematical Statement

A simple graph `G` on `n` vertices is **`C_6`-saturated** if:
1. `G` contains no 6-cycle `C_6` as a subgraph, and
2. For every non-adjacent pair of distinct vertices `{u, v}`, adding the edge `uv` creates a `C_6`.

The **saturation number** `sat(n, C_6)` is the minimum number of edges over all `n`-vertex
`C_6`-saturated simple graphs.

## Known Frontier

```text
n             :  6   7   8   9  10  11  12  13  14  15  16
sat(n, C_6)   :  9  10  11  12  13  14  16  17  19  20   ?
min classes   :  -   -   -   -   -   1  35   4 205  24   ?
```

- Exact values through `n = 15` and complete minimum classifications for `n = 11..15` are
  archived in Alexander R. Towell, *Small-order C6 saturation: exact values, minimum graphs,
  and a correction* (Zenodo v6, [10.5281/zenodo.23527267](https://doi.org/10.5281/zenodo.23527267)),
  with witnesses deposited on House of Graphs (including the correction `sat(11, C_6) = 14`
  as [HoG 58088](https://houseofgraphs.org/graphs/58088) and `sat(15, C_6) = 20` as
  [HoG 58092](https://houseofgraphs.org/graphs/58092)).
- At `n = 15`, exhaustive checking rejected all `784,526,109` graphs through 19 edges and
  classified all **24** minimum classes on 20 edges (12 with leaves and 12 leaf-free).
- Note the `4n / 3` slope emerging for `n ≥ 12`: `16, 17, 19, 20` (`⌊4n/3⌋` gives `16, 17, 18, 20, 21`).
  Zhang, Luo, and Shigeno (2015) proved `sat(n, C_6) ≤ ⌊(4n - 2)/3⌋` (and conjectured `4n/3 + O(1)`).

## Concrete Targets

1. **Exact `sat(16, C_6)`:** Determine the exact value of `sat(16, C_6)` — either exhibit a
   21-edge (or sparser!) `C_6`-saturated 16-vertex graph and prove no sparser one exists, or
   certify the exact threshold via structural kernel reduction / SAT.
2. **Warm-up in Lean 4:** Formalize `sat(6, C_6) = 9` or `sat(7, C_6) = 10` (witness + lower bound).

## Quick Exploration

```bash
python3 problems/c6-saturation-n16/explore.py
```

## References

- A. R. Towell, *Small-order C6 saturation: exact values, minimum graphs, and a correction* (v6), Zenodo [10.5281/zenodo.23527267](https://doi.org/10.5281/zenodo.23527267).
- House of Graphs [58092](https://houseofgraphs.org/graphs/58092) (`sat(15, C_6) = 20`), [58088](https://houseofgraphs.org/graphs/58088) (`sat(11, C_6) = 14`).
- M. Zhang, S. Luo, M. Shigeno, *On the number of edges in a minimum C_6-saturated graph*, Graphs and Combinatorics 31 (2015), 1085–1106.
