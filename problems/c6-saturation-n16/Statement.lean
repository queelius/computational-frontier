/-
  Computational Frontier — c6-saturation-n16
  Source: Zenodo 10.5281/zenodo.23527267 & House of Graphs 58092 (A. R. Towell, 2026)
  License: Apache-2.0

  Self-contained Lean 4 statement skeleton (no external Mathlib required).
  Do NOT modify this file when submitting a proof; write `Proof.lean` instead.
-/

namespace ComputationalFrontier.C6SaturationN16

/-- A finite simple undirected graph on `Fin n` given by a decidable symmetric irreflexive adjacency. -/
structure FinGraph (n : Nat) where
  adj : Fin n → Fin n → Bool
  loopless : ∀ v, adj v v = false
  symm : ∀ u v, adj u v = adj v u

/-- Graph obtained by adding the undirected edge `{u, v}` (`u ≠ v`) to `G`. -/
def addEdge {n : Nat} (G : FinGraph n) (u v : Fin n) (huv : u ≠ v) : FinGraph n where
  adj x y := G.adj x y || (x == u && y == v) || (x == v && y == u)
  loopless x := by
    simp only [Bool.or_eq_false_iff, Bool.and_eq_false_iff, beq_eq_false_iff_ne]
    refine ⟨⟨G.loopless x, ?_⟩, ?_⟩
    · by_cases h : x = u
      · right; intro hxv; exact huv (h.symm.trans hxv)
      · left; exact h
    · by_cases h : x = v
      · right; intro hxu; exact huv (hxu.symm.trans h)
      · left; exact h
  symm x y := by
    dsimp only
    rw [G.symm x y]
    cases G.adj y x <;> cases (x == u) <;> cases (y == v) <;> cases (x == v) <;> cases (y == u) <;>
      rfl

/-- `G` contains a 6-cycle `C_6`. -/
def HasC6 {n : Nat} (G : FinGraph n) : Prop :=
  ∃ v0 v1 v2 v3 v4 v5 : Fin n,
    [v0, v1, v2, v3, v4, v5].Nodup ∧
    G.adj v0 v1 = true ∧ G.adj v1 v2 = true ∧ G.adj v2 v3 = true ∧
    G.adj v3 v4 = true ∧ G.adj v4 v5 = true ∧ G.adj v5 v0 = true

/-- `G` is `C_6`-saturated: `C_6`-free, and adding any missing edge creates a `C_6`. -/
def IsC6Saturated {n : Nat} (G : FinGraph n) : Prop :=
  ¬ HasC6 G ∧
  ∀ u v : Fin n, (huv : u ≠ v) → G.adj u v = false → HasC6 (addEdge G u v huv)

/-- Number of undirected edges of `G`. -/
def edgeCount {n : Nat} (G : FinGraph n) : Nat :=
  ((List.finRange n).foldl
    (fun acc u => acc + (List.finRange n).countP (fun v => u.val < v.val && G.adj u v))
    0)

/-- `k` is the exact saturation number `sat(n, C_6)`. -/
def IsSatC6 (n k : Nat) : Prop :=
  (∃ G : FinGraph n, IsC6Saturated G ∧ edgeCount G = k) ∧
  (∀ G : FinGraph n, IsC6Saturated G → k ≤ edgeCount G)

/-- The solver's answer. In `Proof.lean`, replace `sorry` with a numeral (for example `47`).
    A proof that leaves this as `sorry`, or defines it by any non-numeral term, is rejected. -/
def answer : Nat := sorry

/-- Open frontier target: `sat(16, C_6) = answer`. -/
theorem exact_sat_16_C6 : IsSatC6 16 answer := by
  sorry

end ComputationalFrontier.C6SaturationN16
