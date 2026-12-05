/-
  Computational Frontier — node-kayles-3xn-grid
  Source: OEIS A316632 (A. R. Towell, 2026)
  License: Apache-2.0

  Self-contained Lean 4 statement skeleton (no external Mathlib required).
  Do NOT modify this file when submitting a proof; write `Proof.lean` instead.
-/

namespace ComputationalFrontier.NodeKayles3xN

/-- Grid adjacency on the `3 × n` grid graph `P_3 □ P_n` (row `r ∈ Fin 3`, col `c ∈ Fin n`). -/
def gridAdj {n : Nat} (u v : Fin 3 × Fin n) : Bool :=
  (u.1 == v.1 && (u.2.val + 1 == v.2.val || v.2.val + 1 == u.2.val)) ||
  (u.2 == v.2 && (u.1.val + 1 == v.1.val || v.1.val + 1 == u.1.val))

/-- Closed neighborhood membership in `P_3 □ P_n`. -/
def inClosedNbhd {n : Nat} (v u : Fin 3 × Fin n) : Bool :=
  (u == v) || gridAdj v u

/-- A Node-Kayles position on `P_3 □ P_n` represented as a duplicate-free list of remaining vertices. -/
abbrev Position (n : Nat) := List (Fin 3 × Fin n)

/-- Initial full `3 × n` grid position. -/
def fullGrid (n : Nat) : Position n :=
  (List.finRange 3).flatMap (fun r => (List.finRange n).map (fun c => (r, c)))

/-- Result of playing at vertex `v`: remove `v` and all its neighbors. -/
def move {n : Nat} (pos : Position n) (v : Fin 3 × Fin n) : Position n :=
  pos.filter (fun u => !inClosedNbhd v u)

/-- Minimum excluded natural number (`mex`) of a finite list of naturals. -/
def mexAux (vals : List Nat) : Nat → Nat → Nat
  | 0, c => c
  | fuel + 1, c => if vals.contains c then mexAux vals fuel (c + 1) else c

def mex (vals : List Nat) : Nat :=
  mexAux vals (vals.length + 1) 0

/-- Exact Sprague–Grundy value computed by structural recursion on play depth `fuel`.
    Because every valid move deletes at least `v ∈ pos`, `fuel = pos.length` is exact. -/
def grundyFuel {n : Nat} : Nat → Position n → Nat
  | 0, _ => 0
  | fuel + 1, pos =>
    if pos.isEmpty then 0
    else mex (pos.map (fun v => grundyFuel fuel (move pos v)))

/-- Exact Sprague–Grundy value `g(pos)` of a Node-Kayles position on `P_3 □ P_n`. -/
def grundy {n : Nat} (pos : Position n) : Nat :=
  grundyFuel pos.length pos

/-- Warm-up target: the 3×4 grid is a P-position (`a(4) = 0`). -/
theorem grid_3x4_grundy_zero : grundy (fullGrid 4) = 0 := by
  sorry

/-- The solver's answer. In `Proof.lean`, replace `sorry` with a numeral (for example `47`).
    A proof that leaves this as `sorry`, or defines it by any non-numeral term, is rejected. -/
def answer : Nat := sorry

/-- Open frontier target: `a(18) = g(P_3 □ P_18) = answer`. (`native_decide` is not allowed;
    evaluating `grundy` directly is exponential, so a proof needs a verified faster method.) -/
theorem exact_grid_3x18 : grundy (fullGrid 18) = answer := by
  sorry

end ComputationalFrontier.NodeKayles3xN
