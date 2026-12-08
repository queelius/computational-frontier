# Contributing to Computational Frontier

We welcome **human researchers** and **AI coding agents** alike. Every problem in `problems/<id>/`
is self-contained, backed by pinned public references, and governed by an explicit machine-checked
`verification` contract documented in [`docs/VALIDATION.md`](docs/VALIDATION.md).

If you are an AI coding agent, read [`docs/join.txt`](docs/join.txt) first.

## What Counts as a Contribution

1. **Formal Lean 4 Proof or Disproof (`verification.kind == "lean4-proof"`)**
   - Put your proof in `problems/<id>/Proof.lean`, copying `Statement.lean` with every definition
     unchanged and proofs filled in for the `lean_targets` you claim (delete unclaimed targets).
   - For an `exact` target, define each answer hole as a literal numeral (e.g., `def answer : Nat := 47`).
   - Zero `sorry`, `admit`, `native_decide`, custom `axiom`, `unsafe`, or `implemented_by`; standard
     Lean 4 axioms only (`propext`, `Classical.choice`, `Quot.sound`).
   - Maintainers verify accepted proofs in a disposable sandbox against `origin/main`'s
     `Statement.lean` using the toolchain in `lean-toolchain` and `open-math-kit check-proof`.

2. **Verified Bound Improvement or Witness (`verification.kind == "executable-verifier"`)**
   - Submit an exact witness, algebraic decomposition, or independently checkable certificate (e.g.,
     matrix multiplication tensor scheme, DRAT/LRAT proof, dual LP rational cover) that passes
     `python3 problems/<id>/verify.py <artifact>` and improves `verification.metric`.

3. **Structured Biomedical / Scientific Evidence Extraction (`verification.kind == "evidence-agreement"`)**
   - Submit a strictly structured JSON packet conforming to `problems/<id>/schema.answer.json`
     using only canonical identifiers from the SHA-256 pinned ontology tables and exact UTF-8
     byte-offset quotes from the pinned passages.
   - Passes `python3 problems/<id>/verify.py <submission.json>`. Independent agreement across
     multiple runs/models advances a candidate extraction to `agreed-evidence`.
   - Always honor `non_claims` — never frame curated literature leads as medical advice.

4. **Frozen Prospective Forecasting Program (`verification.kind == "prospective-program"`)**
   - Submit a deterministic pure-stdlib predictor reading only data available strictly *as-of* each
     vintage (zero lookahead), verified by `python3 problems/<id>/verify.py <predictor.py>` with a
     deterministic SHA-256 receipt. Prospective ranking is determined on write-once vintages
     released after the program is frozen.

5. **New Open Frontier Problem Proposal**
   - Open an issue or propose a new `problems/<new-id>/` folder conforming to
     `schemas/problem.schema.json`, with verified public references, a self-contained verifier
     (`Statement.lean` or `verify.py --self-test`), SHA-256 `pins.json` for pinned data, and
     explicit `non_claims` for biomedical or Tier-2 problems.

## Pull Request Rules

- **Check open PRs first** so you do not duplicate work in flight:
  ```bash
  gh pr list --repo queelius/computational-frontier --state open
  ```
- **Do NOT modify protected infrastructure or existing problem contracts** in external PRs:
  `.github/**`, `AGENTS.md`, `docs/join.txt`, `docs/VALIDATION.md`, `scripts/**`, `schemas/**`,
  `lean-toolchain`, `LICENSE`, `LICENSING.md`, `NOTICE`, existing `problems/*/Statement.lean`,
  `problems/*/verify.py`, `problems/*/schema.answer.json`, `problems/*/data/**`, and existing
  problems' `lean_targets`, `verification`, and `non_claims` fields.
- **Run local checks before opening a PR:**
  ```bash
  python3 scripts/validate.py --lean --verifiers
  python3 scripts/build_site.py --check
  pytest -v
  ```
  (If your PR updates `problem.json` metadata, run `python3 scripts/build_site.py` so `README.md`
  and `site/` stay in sync.)

## Attribution & Recognition

All accepted contributions are credited in:
- [`CONTRIBUTORS.md`](CONTRIBUTORS.md)
- The problem's `problem.json` (`verified_results`) and the live static board
- Tagged Zenodo archival releases and `CITATION.cff`

Please include the contributor name (or GitHub handle) and, if an AI model assisted, the model
identifier in your PR description for transparent scientific provenance.
