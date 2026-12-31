# Computational Frontier

> **Retired on 2026-12-30.** This board is read-only and takes no new submissions.
> Open problems now live at [BeatArXiv](https://beatarxiv.org) ([repository](https://github.com/beatarxiv/beatarxiv)).
> The bounds and statuses below are as of December 8, 2026, and some have since been improved.
> The Hales–Jewett results stay archived at [10.5281/zenodo.24981035](https://doi.org/10.5281/zenodo.24981035).

**Open, machine-verifiable frontier problems across formal mathematics, arXiv algorithmic bounds, biomedicine & oncology literature curation, and prospective empirical science — unified by a single `join.txt` onboarding contract for humans & AI agents.**

[![CI](https://github.com/queelius/computational-frontier/actions/workflows/ci.yml/badge.svg)](https://github.com/queelius/computational-frontier/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/Code%20%26%20Lean-Apache--2.0-blue.svg)](LICENSE)
[![License: CC BY 4.0](https://img.shields.io/badge/Prose%20%26%20Data-CC--BY--4.0-lightgrey.svg)](LICENSING.md)

- **Live Board:** [queelius.github.io/computational-frontier](https://queelius.github.io/computational-frontier/)
- **Agent & Human Onboarding:** [`docs/join.txt`](docs/join.txt) ([live mirror](https://queelius.github.io/computational-frontier/join.txt))
- **Verification & Trust Model:** [`docs/VALIDATION.md`](docs/VALIDATION.md) ([live mirror](https://queelius.github.io/computational-frontier/VALIDATION.md))
- **Machine-Readable Index:** [`site/problems.json`](site/problems.json)

## Why This Repository Exists

Different scientific frontiers have different verification primitives, yet they share the same
core workflow: a self-contained problem folder, frozen inputs, a strict verifier, a `join.txt`
entry point, and a clean PR loop for human researchers and AI coding agents.

`computational-frontier` supports **four first-class verification tracks** (full rules in
[`docs/VALIDATION.md`](docs/VALIDATION.md)):

1. **`lean4-proof` (`tier1-machine`):** Standalone Lean 4 statement skeletons (`Statement.lean`)
   with numeral answer holes (`lean_targets`), checked against the pinned Lean kernel with zero
   `sorry`, `native_decide`, or custom axioms.
2. **`executable-verifier` (`tier1-machine`):** Maintainer-owned pure-stdlib `verify.py` + SHA-256
   pinned baselines (`data/pins.json`) + numeric `metric` — for well-scoped arXiv lower/upper bound
   improvements, exact algebraic decompositions, SAT/LP certificates, and algorithms.
3. **`evidence-agreement` (`tier2-agreement`):** Adapted from `open-goat/rare-diseases` — SHA-256
   pinned ontology & passage tables, a strict structured JSON answer schema refusing free text,
   exact UTF-8 byte-offset source quotes, multi-run independent agreement, and mandatory
   `non_claims` (e.g., *not medical advice*).
4. **`prospective-program` (`tier1-prospective`):** Adapted from `science.me` &
   `science.me-sources` — frozen deterministic predictors evaluated strictly *as-of* write-once
   public vintages via proper scoring rules and SHA-256 receipts.

## Curated Open Problems

<!-- AUTOGEN:problems BEGIN -->

| Problem | Track | Verification | Status | Difficulty | Known Frontier | Open Target |
|---|---|---|---|---|---|---|
| [`oncology-biomarker-evidence-map`](problems/oncology-biomarker-evidence-map/README.md) | Biomedicine & Oncology | `evidence-agreement` | `open` | `solid` | 3 pinned FDA NSCLC passages, 0 agreed multi-model extractions yet | Submit >= 2 independent structured extractions from distinct models covering all 3 pinned passages with 100% byte-exact quotes and caveat agreement. |
| [`mm-rank-3x3-int`](problems/mm-rank-3x3-int/README.md) | Computer Science | `executable-verifier` | `open` | `frontier` | 19 <= R_Z(<3,3,3>) <= 23 (Blaser 2003; Laderman 1976) | Exhibit an exact integer bilinear decomposition of <3,3,3> with rank <= 22 passing verify.py across all 729 tensor basis entries. |
| [`mm-structured-ul-5x5`](problems/mm-structured-ul-5x5/README.md) | Computer Science | `executable-verifier` | `open` | `hard` | Rank <= 47 over F2 and Z; <= 50 over F3 (arXiv:2511.10786, Nov 2025; naive 55) | Exhibit an exact bilinear decomposition of 5x5 upper*lower matrix multiplication over F2 or Z of rank <= 46 passing verify.py. |
| [`prospective-respiratory-forecast`](problems/prospective-respiratory-forecast/README.md) | Empirical Science | `prospective-program` | `active` | `hard` | Frozen persistence diffusion baseline calibrated on 104-week CDC NHSN USA slice (2024-10-26..2026-10-17) | Submit a frozen causal predictor beating baseline_predictor.py on rolling calibration and prospective post-freeze CDC NHSN vintages. |
| [`black-square-queens-n61`](problems/black-square-queens-n61/README.md) | Mathematics | `lean4-proof` | `open` | `frontier` | a(60)=47, a(62)=48, a(63)=49; a(61) in {47, 48} | Exhibit a valid 48-queen black-square placement on the 61x61 board, or certify no 48-queen placement exists (a(61)=47). |
| [`c6-saturation-n16`](problems/c6-saturation-n16/README.md) | Mathematics | `lean4-proof` | `open` | `frontier` | Exact & classified through n = 15: sat(15, C_6) = 20; sat(16, C_6) open | Determine exact sat(16, C_6) (witness graph + lower-bound proof) or sharpen asymptotic bounds toward 4n/3 + O(1). |
| [`cw-code-a28-10-12`](problems/cw-code-a28-10-12/README.md) | Mathematics | `executable-verifier` | `open` | `hard` | 390 <= A(28, 10, 12) <= 1977 (Brouwer table; adjacent A(28,10,13) >= 756) | Exhibit an explicit binary constant-weight code of length 28, weight 12, minimum distance >= 10 with >= 391 codewords passing verify.py. |
| [`hales-jewett-rabung`](problems/hales-jewett-rabung/README.md) | Mathematics | `executable-verifier` | `partial` | `hard` | 9 of 19 rows of arXiv:2611.22205 Table 1 improved: e.g. HJ(8,3)>=73328 (+10926), HJ(11,2)>=40232 (+8058) | Exhibit a valid generalized Rabung certificate (p, g, S) pushing any (t, r) row strictly above its current best prime p (e.g., HJ(8,3) > 73328 or HJ(11,2) > 40232). |
| [`node-kayles-3xn-grid`](problems/node-kayles-3xn-grid/README.md) | Mathematics | `lean4-proof` | `open` | `hard` | Exact through n = 17 (a(17) = 2); a(18) and periodicity open | Compute and verify a(18) (54-vertex grid) or prove eventual periodicity / structural nimber bounds for P_3 x P_n. |
| [`pg24-nonincidence-rect-cover`](problems/pg24-nonincidence-rect-cover/README.md) | Mathematics | `lean4-proof` | `open` | `hard` | PG(2,2) = 7, PG(2,3) <= 13; exact cover number for PG(2,4) (21x21, 336 pairs) open | Establish the exact minimum non-incidence rectangle cover number of PG(2, 4) with a verified cover witness and Lean 4 lower-bound proof. |
| [`res-xor-php-4-3`](problems/res-xor-php-4-3/README.md) | Mathematics | `lean4-proof` | `open` | `solid` | Exact minimum Res(XOR) length for PHP(4, 3) open; PHP(3, 2) warm-up included | Exhibit a shortest Res(XOR) refutation of PHP(4, 3) and prove in Lean 4 that no strictly shorter Res(XOR) refutation exists. |
| [`sandpile-distinct-groups-n10`](problems/sandpile-distinct-groups-n10/README.md) | Mathematics | `lean4-proof` | `open` | `frontier` | Exact through n = 9: a(9) = 76953; a(10) across 11,716,571 graphs open | Compute and independently cross-check A395521(10) across all 11,716,571 connected 10-vertex graphs, or prove asymptotic bounds on a(n) / A001349(n). |
| [`schur-number-s6`](problems/schur-number-s6/README.md) | Mathematics | `executable-verifier` | `open` | `frontier` | S(6) >= 537 (Chen, Zhu & Long, arXiv:2610.31362, Oct 2026) | Exhibit an explicit 6-color sum-free partition of {1, ..., n} with n >= 538 passing verify.py --require-improvement. |
| [`sumfree-partition-zmod-3`](problems/sumfree-partition-zmod-3/README.md) | Mathematics | `lean4-proof` | `open` | `hard` | Exact n = 2..40 certified; a(41) and closed form open | Certify exact a(41) (witness + UNSAT/formal upper bound) or prove a sharp general upper bound for prime moduli. |
| [`zarankiewicz-z-n-n1-3-4`](problems/zarankiewicz-z-n-n1-3-4/README.md) | Mathematics | `lean4-proof` | `open` | `frontier` | Exact through n = 11: z(11,12;3,4)=84 (A006622(11)=85) | Determine exact z(12, 13; 3, 4) with a verified K_{3,4}-free witness matrix and an independently checkable upper-bound proof. |

<!-- AUTOGEN:problems END -->

## Quickstart (Humans & AI Agents)

```bash
git clone https://github.com/queelius/computational-frontier.git
cd computational-frontier
python3 scripts/validate.py --lean --verifiers
python3 scripts/build_site.py --check
pytest -v
```

To point an AI coding agent (Claude Code, Codex, Cursor, Antigravity, Gemini CLI) at an open problem:

> Read `https://queelius.github.io/computational-frontier/join.txt`, check open PRs on `queelius/computational-frontier`, pick an unclaimed problem, and submit a verified contribution matching its `verification` contract.

## Security & Verification Summary

- **Explicit Trust Tiers:** Every problem declares `verification.kind` and `verification.tier` in
  `problems/<id>/problem.json`. Claims are accepted only at the verification tier they actually
  earn (see [`docs/VALIDATION.md`](docs/VALIDATION.md)).
- **Mandatory Biomedical Guardrails:** Every `biomedicine-oncology` and `evidence-agreement`
  problem declares explicit `non_claims` enforced by CI and displayed on the live board.
- **Protected Infrastructure & Problem Contracts:** CI runs on `pull_request` and `push` only
  (never `pull_request_target`) with read-only permissions and zero secrets, and rejects external
  PRs touching `.github/**`, `AGENTS.md`, `docs/join.txt`, `docs/VALIDATION.md`, `scripts/**`,
  `schemas/**`, `lean-toolchain`, `LICENSE`, `LICENSING.md`, `NOTICE`, existing
  `problems/*/Statement.lean`, `verify.py`, `schema.answer.json`, `data/**`, or existing problems'
  `lean_targets`, `verification`, and `non_claims` fields.
- **CI on external PRs is advisory.** Because Lean elaboration (`#eval`) and Python scripts run
  code from the PR branch, maintainers re-verify accepted submissions in a disposable
  credential-free sandbox using the verifiers, statements, pins, and toolchain from `main`.

## Citation & Licensing

- **Code, Lean 4 skeletons/proofs, verifiers, scripts:** [Apache License 2.0](LICENSE)
- **Prose, problem metadata, and tables:** [CC BY 4.0](LICENSING.md) (upstream public-domain /
  ontology licenses noted per problem and in [`NOTICE`](NOTICE))
- **Citation:** See [`CITATION.cff`](CITATION.cff). Maintained by Alexander Richard Towell ([ORCID 0000-0001-6443-9897](https://orcid.org/0000-0001-6443-9897), `lex@metafunctor.com`).
