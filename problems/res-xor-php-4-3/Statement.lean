/-
  Computational Frontier — res-xor-php-4-3
  Attribution: Definitions adapted into standalone Lean 4 core from
               PEqualNP/Defs/ProofComplexity.lean and PEqualNP/Defs/ProofComplexityLin.lean
               in open-goat/pequalnp-proofs (pequalnp.com, Apache-2.0). See NOTICE.
  License: Apache-2.0

  Self-contained Lean 4 statement skeleton (no external Mathlib required).
  Do NOT modify this file when submitting a proof; write `Proof.lean` instead.
-/

namespace ComputationalFrontier.ResXorPHP43

/-- A literal `(v, s)` asserts `x_v = s`. -/
abbrev Literal (V : Type) := V × Bool

/-- A CNF clause represented as a list of literals (disjunction). -/
abbrev Clause (V : Type) := List (Literal V)

/-- A linear equation `(f, b)` over `𝔽₂`: parity of `{v ∈ f | a v = true}` equals `b`. -/
abbrev LinEq (V : Type) := List V × Bool

/-- A linear clause: disjunction of `𝔽₂`-linear equations. -/
abbrev LinClause (V : Type) := List (LinEq V)

/-- Whether assignment `a` satisfies the `𝔽₂`-linear equation `(f, b)`. -/
def LinEqSat {V : Type} (a : V → Bool) (q : LinEq V) : Prop :=
  ((q.1.countP (fun v => a v)) % 2 == 1) = q.2

/-- Whether assignment `a` satisfies the linear clause `C`. -/
def LinClauseSat {V : Type} (a : V → Bool) (C : LinClause V) : Prop :=
  ∃ q ∈ C, LinEqSat a q

/-- Embed a standard CNF clause as a linear clause of singleton equations. -/
def linOfClause {V : Type} (C : Clause V) : LinClause V :=
  C.map (fun l => ([l.1], l.2))

/-- Res(⊕) resolution step on linear form `f`: resolve `(f, false) ∈ C` with `(f, true) ∈ D`. -/
def IsLinResolvent {V : Type} [BEq V] (C D R : LinClause V) : Prop :=
  ∃ f : List V,
    (f, false) ∈ C ∧
    (f, true) ∈ D ∧
    R = (C.filter (fun q => q != (f, false))) ++ (D.filter (fun q => q != (f, true)))

/-- Dag-like Res(⊕) derivation (newest clause first) from linear clause set `F`. -/
inductive IsLinDerivation {V : Type} [BEq V] (F : LinClause V → Prop) :
    List (LinClause V) → Prop where
  | nil : IsLinDerivation F []
  | ax {π : List (LinClause V)} {C : LinClause V} :
      IsLinDerivation F π → F C → IsLinDerivation F (C :: π)
  | res {π : List (LinClause V)} {C D R : LinClause V} :
      IsLinDerivation F π → C ∈ π → D ∈ π → IsLinResolvent C D R →
      IsLinDerivation F (R :: π)
  | weak {π : List (LinClause V)} {C D : LinClause V} :
      IsLinDerivation F π → C ∈ π →
      (∀ a : V → Bool, LinClauseSat a C → LinClauseSat a D) →
      IsLinDerivation F (D :: π)

/-- Pigeonhole CNF formula `PHP(m, n)` on variables `Fin m × Fin n`. -/
def PHP (m n : Nat) (C : Clause (Fin m × Fin n)) : Prop :=
  (∃ i : Fin m, C = (List.finRange n).map (fun j => ((i, j), true))) ∨
  (∃ (i i' : Fin m) (j : Fin n), i ≠ i' ∧ C = [((i, j), false), ((i', j), false)])

/-- A Res(⊕) refutation of `PHP(m, n)`: derives the empty linear clause `[]`. -/
def IsLinRefutationPHP (m n : Nat) (π : List (LinClause (Fin m × Fin n))) : Prop :=
  IsLinDerivation (fun L => ∃ C, PHP m n C ∧ L = linOfClause C) π ∧ [] ∈ π

/-- `k` is the exact minimum Res(⊕) refutation length of `PHP(m, n)`. -/
def IsMinResXorLength (m n k : Nat) : Prop :=
  (∃ π, IsLinRefutationPHP m n π ∧ π.length = k) ∧
  (∀ π, IsLinRefutationPHP m n π → k ≤ π.length)

/-- Warm-up target: construct an explicit Res(⊕) refutation of `PHP(3, 2)`. -/
theorem php_3_2_refutable : ∃ π, IsLinRefutationPHP 3 2 π := by
  sorry

/-- The solver's answer. In `Proof.lean`, replace `sorry` with a numeral (for example `47`).
    A proof that leaves this as `sorry`, or defines it by any non-numeral term, is rejected. -/
def answer : Nat := sorry

/-- Open frontier target: the minimum Res(⊕) refutation length of `PHP(4, 3)` is `answer`. -/
theorem exact_min_res_xor_php_4_3 : IsMinResXorLength 4 3 answer := by
  sorry

end ComputationalFrontier.ResXorPHP43
