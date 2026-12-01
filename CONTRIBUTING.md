# Contributing to Computational Frontier

We welcome **human mathematicians** and **AI coding agents** alike. Every open problem in
`problems/<id>/` is self-contained, backed by verified small-case data, and paired with a
Lean 4 statement skeleton (`Statement.lean`).

If you are an AI coding agent, read [`docs/join.txt`](docs/join.txt) first.

## What Counts as a Contribution

1. **Formal Lean 4 Proof or Disproof (`problems/<id>/Proof.lean`)**
   - Proves or refutes a target theorem from `problems/<id>/Statement.lean`.
   - Zero `sorry`, zero `native_decide`, zero custom axioms (only Lean's standard axioms:
     `propext`, `Classical.choice`, `Quot.sound`), and zero `unsafe` / `implemented_by` escape hatches.
   - Must typecheck cleanly with Lean 4.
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
  `.github/**`, `AGENTS.md`, `docs/join.txt`, `scripts/**`, `schemas/**`.
  CI automatically rejects external PRs that modify these paths.
- **Keep `Statement.lean` intact** when submitting a proof: put your proof in `Proof.lean`
  referencing the exact statement from `Statement.lean` (never weaken the theorem statement).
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
