# Exact Minimum `Res(⊕)` Refutation Length for `PHP(4, 3)`

## Mathematical Statement

**`Res(⊕)`** (Itsykson & Sokolov, MFCS 2014; *Ann. Pure Appl. Logic* 171(1), 2020) is
propositional resolution extended from literals to **linear equations over `𝔽₂`**:
- A linear equation `(f, b)` over variable set `V` asserts `∑_{v ∈ f} x_v ≡ b (mod 2)`.
- A linear clause `C` is a finite disjunction of linear equations.
- **Inference rules:**
  1. **Axiom:** any CNF clause of the formula `F`, translated to a disjunction of unit linear equations `( {v}, s )`.
  2. **Linear resolution:** from `C ∨ (f = 0)` and `D ∨ (f = 1)`, infer `C ∨ D`.
  3. **Semantic weakening:** from `C`, infer any linear clause `D` logically implied by `C` (every assignment satisfying `C` satisfies `D`).
- A **`Res(⊕)` refutation** of `F` is a derivation ending in (containing) the empty clause `∅`.
  Its **length** is the number of lines in the derivation.

The **pigeonhole formula** `PHP(m, n)` on variables `Fin m × Fin n` has:
- `m` pigeon axioms: for each `i ∈ Fin m`, `⋁_{j ∈ Fin n} x_{i, j} = 1`,
- `n · C(m, 2)` hole axioms: for each `j ∈ Fin n` and `i ≠ i'`, `(x_{i, j} = 0) ∨ (x_{i', j} = 0)`.

For `PHP(4, 3)` (`m = 4` pigeons, `n = 3` holes), there are 12 variables and 22 axioms (4 pigeon
axioms + 18 hole axioms).

## Motivation & Public Attribution

`Res(⊕)` is the weakest standard fragment of bounded-depth Frege with parity gates (`AC⁰[2]`-Frege).
While super-polynomial dag-like `Res(⊕)` lower bounds on `PHP(n + 1, n)` remain a central open
program in proof complexity (tracked formally in `open-goat/pequalnp-proofs`, e.g., `L-pcx-017`
and `L-pcx-036`), pinpointing **exact** minimum proof sizes for tiny concrete instances
`PHP(3, 2)` and `PHP(4, 3)` gives sharp combinatorial ground truth for proof-search algorithms
and width/rank lower-bound techniques.

The Lean 4 definitions in `Statement.lean` are adapted into standalone Lean 4 core from the
public Apache-2.0 file `PEqualNP/Defs/ProofComplexityLin.lean` in
[`open-goat/pequalnp-proofs`](https://github.com/open-goat/pequalnp-proofs) (`pequalnp.com`).

## Concrete Targets

1. **Warm-up:** Prove an explicit upper bound on `Res(⊕)` refutation length of `PHP(3, 2)` and
   `PHP(4, 3)` in `Proof.lean` (hint: parity-summing over holes yields dramatically shorter
   refutations than ordinary resolution on `PHP`!).
2. **Exact minimum for `PHP(4, 3)`:** Establish the exact least `L` such that `PHP(4, 3)` has a
   `Res(⊕)` refutation of length `L`, proved cleanly in Lean 4 with zero `sorry` and zero `native_decide`.

## Quick Exploration

```bash
python3 problems/res-xor-php-4-3/explore.py
```

## References & Attribution

- Adapted from [`open-goat/pequalnp-proofs`](https://github.com/open-goat/pequalnp-proofs) (`PEqualNP/Defs/ProofComplexityLin.lean`, Apache-2.0). See repository [`NOTICE`](../../NOTICE).
- D. Itsykson, D. Sokolov, *Resolution over linear equations modulo two*, Annals of Pure and Applied Logic 171(1), 2020.
