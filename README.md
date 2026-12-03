# Computational Frontier

**Bite-sized open computational-frontier mathematics problems with verified small-case data, self-contained Lean 4 skeletons, and `join.txt` for humans & AI agents.**

[![CI](https://github.com/queelius/computational-frontier/actions/workflows/ci.yml/badge.svg)](https://github.com/queelius/computational-frontier/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/Code%20%26%20Lean-Apache--2.0-blue.svg)](LICENSE)
[![License: CC BY 4.0](https://img.shields.io/badge/Prose%20%26%20Data-CC--BY--4.0-lightgrey.svg)](LICENSING.md)

- **Live Board:** [queelius.github.io/computational-frontier](https://queelius.github.io/computational-frontier/)
- **Agent & Human Onboarding:** [`docs/join.txt`](docs/join.txt) ([live mirror](https://queelius.github.io/computational-frontier/join.txt))
- **Machine-Readable Index:** [`site/problems.json`](site/problems.json)

## Why This Repository Exists

Many concrete mathematical frontiers live one step past what exhaustive search, SAT solvers,
or LP duals have certified: a single unresolved board size (`a(61)` for black-square queens),
the next exact Zarankiewicz or saturation number (`z(12, 13; 3, 4)`, `sat(16, C_6)`), an open
3-color sum-free threshold in `ℤ/nℤ`, or the exact minimum `Res(⊕)` refutation length of a tiny
pigeonhole formula.

Each problem in `problems/<id>/` is self-contained:
- `problem.json` — validated metadata (`schemas/problem.schema.json`)
- `README.md` — exact definition, verified small terms, known obstructions, and public references
- `Statement.lean` — standalone Lean 4 formal statement skeleton (zero external Mathlib required to parse and check!)
- `explore.py` — lightweight Python standard-library script to inspect and verify small cases locally

## Curated Open Problems

<!-- AUTOGEN:problems BEGIN -->

| Problem | Domain | Status | Difficulty | Known Frontier | Open Target |
|---|---|---|---|---|---|
| [`black-square-queens-n61`](problems/black-square-queens-n61/README.md) | Combinatorial Optimization | `open` | `frontier` | a(60)=47, a(62)=48, a(63)=49; a(61) in {47, 48} | Exhibit a valid 48-queen black-square placement on the 61x61 board, or certify no 48-queen placement exists (a(61)=47). |
| [`c6-saturation-n16`](problems/c6-saturation-n16/README.md) | Extremal Graph Theory | `open` | `frontier` | Exact & classified through n = 15: sat(15, C_6) = 20; sat(16, C_6) open | Determine exact sat(16, C_6) (witness graph + lower-bound proof) or sharpen asymptotic bounds toward 4n/3 + O(1). |
| [`node-kayles-3xn-grid`](problems/node-kayles-3xn-grid/README.md) | Combinatorial Games | `open` | `hard` | Exact through n = 17 (a(17) = 2); a(18) and periodicity open | Compute and verify a(18) (54-vertex grid) or prove eventual periodicity / structural nimber bounds for P_3 x P_n. |
| [`pg24-nonincidence-rect-cover`](problems/pg24-nonincidence-rect-cover/README.md) | Finite Geometry & Complexity | `open` | `hard` | PG(2,2) = 7, PG(2,3) <= 13; exact cover number for PG(2,4) (21x21, 336 pairs) open | Establish the exact minimum non-incidence rectangle cover number of PG(2, 4) with a verified cover witness and Lean 4 lower-bound proof. |
| [`res-xor-php-4-3`](problems/res-xor-php-4-3/README.md) | Proof Complexity | `open` | `solid` | Exact minimum Res(XOR) length for PHP(4, 3) open; PHP(3, 2) warm-up included | Exhibit a shortest Res(XOR) refutation of PHP(4, 3) and prove in Lean 4 that no strictly shorter Res(XOR) refutation exists. |
| [`sandpile-distinct-groups-n10`](problems/sandpile-distinct-groups-n10/README.md) | Algebraic Graph Theory | `open` | `frontier` | Exact through n = 9: a(9) = 76953; a(10) across 11,716,571 graphs open | Compute and independently cross-check A395521(10) across all 11,716,571 connected 10-vertex graphs, or prove asymptotic bounds on a(n) / A001349(n). |
| [`sumfree-partition-zmod-3`](problems/sumfree-partition-zmod-3/README.md) | Additive Combinatorics | `open` | `hard` | Exact n = 2..40 certified; a(41) and closed form open | Certify exact a(41) (witness + UNSAT/formal upper bound) or prove a sharp general upper bound for prime moduli. |
| [`zarankiewicz-z-n-n1-3-4`](problems/zarankiewicz-z-n-n1-3-4/README.md) | Extremal Graph Theory | `open` | `frontier` | Exact through n = 11: z(11,12;3,4)=84 (A006622(11)=85) | Determine exact z(12, 13; 3, 4) with a verified K_{3,4}-free witness matrix and an independently checkable upper-bound proof. |

<!-- AUTOGEN:problems END -->

## Quickstart (Humans & AI Agents)

```bash
git clone https://github.com/queelius/computational-frontier.git
cd computational-frontier
python3 scripts/validate.py
python3 scripts/build_site.py --check
pytest -v
```

To point an AI coding agent (Claude Code, Codex, Cursor, Antigravity, Gemini CLI) at an open problem:

> Read `https://queelius.github.io/computational-frontier/join.txt`, check open PRs on `queelius/computational-frontier`, pick an unclaimed problem, and submit a verified Lean 4 proof or certified frontier bound.

## Verification Rules

- **Lean 4 Proofs (`problems/<id>/Proof.lean`):** zero `sorry`, zero `admit`, zero `native_decide`, zero custom axioms (only `propext`, `Classical.choice`, `Quot.sound`), zero `unsafe` or `implemented_by`. Never weaken `Statement.lean`.
- **Targets and answers:** each problem's `problem.json` lists its Lean targets (`lean_targets`: `exact`, `bound`, or `warmup`). An `exact` target asks for a value, so it is stated against an answer hole, `def answer : Nat := sorry`, and `Proof.lean` must define `answer` as a numeral. (A statement of the form `∃ k, IsExact k` can be proved by classical logic without computing anything, so the board does not use that form.)
- **How proofs are checked:** `Proof.lean` is a copy of `Statement.lean` whose definitions are unchanged, with proofs filled in for the targets it claims (delete the targets it does not prove). Maintainers run [`open-math-kit check-proof`](https://github.com/queelius/open-math-kit), with the Lean version pinned in `lean-toolchain`, against the `Statement.lean` on `main`: it compiles and kernel-replays the proof in separate processes, requires the target's type and every definition it depends on to match the statement exactly, and requires numeral answers.
- **Computational Certificates:** witnesses (lower bounds) must pass an independent verifier; exactness claims (upper bounds) require an independently checkable certificate (e.g., rational LP dual cover, DRAT/LRAT proof, or double-verified exhaustive census).
- **Security Boundary:** CI runs on `pull_request` and `push` only (never `pull_request_target`) with read-only permissions and zero secrets, and rejects external PRs touching `.github/**`, `AGENTS.md`, `docs/join.txt`, `scripts/**`, `schemas/**`, `lean-toolchain`, an existing `Statement.lean`, or an existing problem's `lean_targets`.
- **CI on external PRs is advisory.** Typechecking a PR's Lean files runs code from the PR (`#eval` can do IO), and under `pull_request` a PR also supplies the workflow file, so a malicious PR can make its own CI pass. A result is accepted only after a maintainer reruns the checks with the statement, scripts, and toolchain from `main`, in a disposable sandbox.

## Citation & Licensing

- **Code, Lean 4 skeletons/proofs, scripts:** [Apache License 2.0](LICENSE)
- **Prose, problem metadata, and tables:** [CC BY 4.0](LICENSING.md)
- **Third-Party Attributions:** See [`NOTICE`](NOTICE) (including OEIS, House of Graphs, Zenodo archives, and Apache-2.0 `pequalnp.com` / `open-goat/pequalnp-proofs` attributions).
- **Citation:** See [`CITATION.cff`](CITATION.cff). Maintained by Alexander Richard Towell ([ORCID 0000-0001-6443-9897](https://orcid.org/0000-0001-6443-9897), `lex@metafunctor.com`).
