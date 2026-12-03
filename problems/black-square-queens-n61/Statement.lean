/-
  Computational Frontier — black-square-queens-n61
  Source: OEIS A352241 (A. R. Towell, 2026)
  License: Apache-2.0

  Self-contained Lean 4 statement skeleton (no external Mathlib required).
  Do NOT modify this file when submitting a proof; write `Proof.lean` instead.
-/

namespace ComputationalFrontier.BlackSquareQueensN61

/-- A board coordinate `(r, c)` on the `n × n` board is a black square iff `r + c` is even. -/
def isBlack {n : Nat} (p : Fin n × Fin n) : Prop :=
  (p.1.val + p.2.val) % 2 = 0

/-- Two distinct squares attack each other iff they share a row, column, or diagonal. -/
def attacks {n : Nat} (p q : Fin n × Fin n) : Prop :=
  p.1 = q.1 ∨
  p.2 = q.2 ∨
  p.1.val + q.2.val = q.1.val + p.2.val ∨
  p.1.val + p.2.val = q.1.val + q.2.val

/-- A list of coordinates is a valid placement of mutually non-attacking black-square queens. -/
def ValidBlackQueens (n : Nat) (Q : List (Fin n × Fin n)) : Prop :=
  Q.Nodup ∧
  (∀ p ∈ Q, isBlack p) ∧
  (∀ p ∈ Q, ∀ q ∈ Q, p ≠ q → ¬ attacks p q)

/-- Open frontier statement (positive branch): there exists a 48-queen black-square placement on 61×61. -/
def ConjectureA61Ge48 : Prop :=
  ∃ Q : List (Fin 61 × Fin 61), Q.length = 48 ∧ ValidBlackQueens 61 Q

/-- Open frontier statement (negative branch): every valid black-square placement on 61×61 has ≤ 47 queens. -/
def ConjectureA61Le47 : Prop :=
  ∀ Q : List (Fin 61 × Fin 61), ValidBlackQueens 61 Q → Q.length ≤ 47

/-- `k` is the exact maximum number of mutually non-attacking queens on the black squares of `n × n`. -/
def IsMaxBlackQueens (n k : Nat) : Prop :=
  (∃ Q : List (Fin n × Fin n), Q.length = k ∧ ValidBlackQueens n Q) ∧
  (∀ Q : List (Fin n × Fin n), ValidBlackQueens n Q → Q.length ≤ k)

/-- Bound target (positive branch): a 48-queen black-square placement on 61×61 exists. -/
theorem a61_ge_48 : ConjectureA61Ge48 := by
  sorry

/-- Bound target (negative branch): no valid black-square placement on 61×61 exceeds 47 queens. -/
theorem a61_le_47 : ConjectureA61Le47 := by
  sorry

/-- The solver's answer. In `Proof.lean`, replace `sorry` with a numeral (for example `47`).
    A proof that leaves this as `sorry`, or defines it by any non-numeral term, is rejected. -/
def answer : Nat := sorry

/-- Open frontier target: `a(61) = answer`. -/
theorem exact_a61 : IsMaxBlackQueens 61 answer := by
  sorry

end ComputationalFrontier.BlackSquareQueensN61
