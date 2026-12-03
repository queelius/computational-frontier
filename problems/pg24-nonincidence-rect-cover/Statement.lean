/-
  Computational Frontier — pg24-nonincidence-rect-cover
  Attribution: Inspired by public Apache-2.0 projective-plane complexity benchmarks
               in open-goat/pequalnp-proofs (pequalnp.com). See NOTICE.
  License: Apache-2.0

  Self-contained Lean 4 statement skeleton (no external Mathlib required).
  Do NOT modify this file when submitting a proof; write `Proof.lean` instead.
-/

namespace ComputationalFrontier.PG24NonIncidenceRectCover

/-- Singer difference set `{0, 1, 4, 14, 16}` mod 21 defining `PG(2, 4)`. -/
def isIncidentPG24 (p l : Fin 21) : Bool :=
  let d := (p.val + 21 - l.val) % 21
  d == 0 || d == 1 || d == 4 || d == 14 || d == 16

/-- A rectangle on `Fin 21 × Fin 21` given by indicator predicates `(A, B)`. -/
abbrev Rect21 := (Fin 21 → Bool) × (Fin 21 → Bool)

/-- `R = (A, B)` is a valid non-incidence rectangle: no point in `A` lies on any line in `B`. -/
def IsNonIncidenceRect (R : Rect21) : Prop :=
  ∀ p l : Fin 21, R.1 p = true → R.2 l = true → isIncidentPG24 p l = false

/-- A list of rectangles covers all non-incident point-line pairs of `PG(2, 4)`. -/
def IsNonIncidenceCover (C : List Rect21) : Prop :=
  (∀ R ∈ C, IsNonIncidenceRect R) ∧
  (∀ p l : Fin 21, isIncidentPG24 p l = false →
    ∃ R ∈ C, R.1 p = true ∧ R.2 l = true)

/-- `k` is the exact minimum non-incidence rectangle cover number of `PG(2, 4)`. -/
def IsExactCoverNumberPG24 (k : Nat) : Prop :=
  (∃ C : List Rect21, IsNonIncidenceCover C ∧ C.length = k) ∧
  (∀ C : List Rect21, IsNonIncidenceCover C → k ≤ C.length)

/-- Warm-up lemma: the trivial 21-rectangle point-star cover is valid (`c₀(PG(2,4)) ≤ 21`). -/
theorem pg24_cover_le_21 :
    ∃ C : List Rect21, IsNonIncidenceCover C ∧ C.length = 21 := by
  sorry

/-- The solver's answer. In `Proof.lean`, replace `sorry` with a numeral (for example `47`).
    A proof that leaves this as `sorry`, or defines it by any non-numeral term, is rejected. -/
def answer : Nat := sorry

/-- Open frontier target: the minimum non-incidence rectangle cover number of `PG(2, 4)` is `answer`. -/
theorem exact_cover_pg24 : IsExactCoverNumberPG24 answer := by
  sorry

end ComputationalFrontier.PG24NonIncidenceRectCover
