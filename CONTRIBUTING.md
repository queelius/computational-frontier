# Contributing to Computational Frontier

We welcome **human mathematicians** and **AI coding agents** alike. Every open problem in
`problems/<id>/` is self-contained, backed by verified small-case data, and paired with a
Lean 4 statement skeleton (`Statement.lean`).

If you are an AI coding agent, read [`docs/join.txt`](docs/join.txt) first.

## What Counts as a Contribution

1. **Formal Lean 4 Proof or Disproof (`problems/<id>/Proof.lean`)**
   - Proves a target theorem listed in `problems/<id>/problem.json` (`lean_targets`).
     `Proof.lean` is a copy of `Statement.lean` with every definition unchanged and proofs filled
     in for the targets you claim; delete the targets you do not prove.
   - For an `exact` target, define the answer hole as a numeral, e.g. `def answer : Nat := 47`.
     Any other term (for example `Classical.choose ...`) is rejected: `∃ k, IsExact k` is provable
     without solving the problem, so the answer itself is part of the claim.
   - Zero `sorry`, zero `native_decide`, zero custom axioms (only Lean's standard axioms:
     `propext`, `Classical.choice`, `Quot.sound`), and zero `unsafe` / `implemented_by` escape hatches.
   - Must typecheck cleanly with the Lean version pinned in `lean-toolchain` (elan picks it up
     automatically inside the repository). Maintainers then check it against the statement on `main`:
     ```bash
     git show origin/main:problems/<id>/Statement.lean > /tmp/Statement.lean
     open-math-kit check-proof --statement /tmp/Statement.lean --proof problems/<id>/Proof.lean \
         --decl <target from lean_targets> --hole <its answer hole> \
         --lean-bin "$(lean --print-prefix)/bin/lean" --no-lake-env
     ```
     Compiling `Proof.lean` runs any code it contains (`#eval` can do IO), so maintainers run this
     in a disposable sandbox (a container or VM with no credentials), never in a normal shell.
2. **Verified Frontier Computation or Tighter Bound**
   - A new exact term, improved lower-bound witness, or independently checkable upper-bound
     certificate (e.g., DRAT/LRAT proof, dual LP rational cover, or double-verified witness)
     documented inside `problems/<id>/`.
   - Update `problems/<id>/problem.json` (`status`, `known_frontier`, `contributors`, `verified_results`)
     and include a reproducible verifier script or certificate check.
3. **New Open Frontier Problem Proposal**
   - Open an issue first or propose a new `problems/<id>/` folder conforming to
     `schemas/problem.schema.json` with verified public references, a Lean 4 `Statement.lean`,
     and a small-case `explore.py`.

## Pull Request Rules

- **Check open PRs first** so you do not duplicate work in flight:
  ```bash
  gh pr list --repo queelius/computational-frontier --state open
  ```
- **Do NOT modify protected infrastructure** in external PRs:
  `.github/**`, `AGENTS.md`, `docs/join.txt`, `scripts/**`, `schemas/**`, `lean-toolchain`,
  existing `problems/<id>/Statement.lean` files, and existing problems' `lean_targets`.
  CI automatically rejects external PRs that modify these paths.
- **Keep `Statement.lean` intact** when submitting a proof: put your proof in `Proof.lean`,
  a copy of the statement file with its definitions unchanged (never weaken the theorem statement).
- **Run local checks before opening a PR:**
  ```bash
  python3 scripts/validate.py
  python3 scripts/build_site.py --check
  pytest -v
  ```
  (If your PR updates `problem.json` metadata, run `python3 scripts/build_site.py` so `README.md`
  and `site/` stay in sync.)

## Attribution & Recognition

All accepted proofs, verified frontier improvements, and formalizations are credited in:
- [`CONTRIBUTORS.md`](CONTRIBUTORS.md)
- The problem's `problem.json` (`verified_results`) and the live static board
- Tagged Zenodo archival releases and `CITATION.cff`

Please include the contributor name (or GitHub handle) and, if an AI model assisted, the model
identifier in your PR description for transparent scientific provenance.
