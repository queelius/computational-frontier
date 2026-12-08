# Licensing Policy

This repository uses a clean **dual-license** structure so that formal proofs, verification
scripts, and scientific exposition can all be reused freely with proper credit:

| Scope | Files | License |
|---|---|---|
| **Code, Verifiers & Formal Proofs** | `problems/*/Statement.lean`, `problems/*/Proof.lean`, `problems/*/*.py`, `scripts/**`, `schemas/**`, `tests/**`, `.github/**` | [Apache License 2.0](LICENSE) |
| **Prose, Metadata & Curated Tables** | `README.md`, `docs/**`, `problems/*/README.md`, `problems/*/problem.json`, `problems/*/schema.answer.json`, `problems/*/data/**`, `site/**`, `CONTRIBUTORS.md` | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (unless an upstream public-domain or open ontology license applies; see `NOTICE`) |

## Attribution & Third-Party Notices

See [`NOTICE`](NOTICE) for full source attributions, including:
- Published integer sequences and finite proofs on the [OEIS](https://oeis.org)
- Extremal graph witnesses deposited on [House of Graphs](https://houseofgraphs.org) and archived on Zenodo
- Proof complexity and finite-geometry problem formulations adapted from [`open-goat/pequalnp-proofs`](https://github.com/open-goat/pequalnp-proofs) (`pequalnp.com`, Apache-2.0)
- Matrix multiplication tensor rank literature (Laderman 1976; Bläser 2003; Kauers, Moosbauer & Wood `arXiv:2510.19787`, `arXiv:2602.11041`)
- Tier-2 evidence-agreement validation discipline adapted from `open-goat/rare-diseases`, pinned public ontology slices (MONDO CC-BY-4.0, HGNC Public Domain/CC0, ChEMBL CC-BY-SA-3.0), and U.S. FDA public-domain drug labeling text
- Prospective vintage forecasting discipline adapted from `science.me` / `science.me-sources` and public-domain U.S. Government CDC NHSN Hospital Respiratory Data (`data.cdc.gov/resource/ua7e-t2fy`)

## Contributor Licensing

By submitting a pull request to `queelius/computational-frontier`, you agree that:
- Code, Lean 4 proofs, verifiers, and scripts in your contribution are licensed under **Apache-2.0**.
- Explanatory text, metadata, and structured evidence tables in your contribution are licensed under **CC-BY-4.0**.
- You retain copyright over your original work and receive credit in `CONTRIBUTORS.md`, git history, and archived Zenodo releases.
