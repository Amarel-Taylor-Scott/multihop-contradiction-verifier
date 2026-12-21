# Attribution, Prior Art, and Originality Notice

This repository contains **original, clean-room Python standard library implementations** written for `multihop-contradiction-verifier` under the MIT License ([LICENSE](LICENSE)). No third-party source code is copied or vendored into `src/` or `config/`.

Where verification workflows, epistemic tension modeling, or numerical comparison methods draw on established public scholarship or engineering literature, credit is explicitly attributed below:

| Concept Used in This Project | Foundational Author(s) / Standard | Reference | How Our Implementation Differs |
| :--- | :--- | :--- | :--- |
| Multi-Hop Fact Verification & Claim Grouping | J. Thorne et al. (2018); Y. Jiang et al. (2020) | *FEVER* (NAACL 2018); *HoVer: Many-Hop Fact Extraction And Claim Verification* (EMNLP 2020) | Implemented as a deterministic pure-stdlib `(entity, attribute)` cross-document pairwise auditor without neural model weights. |
| Competing Evidence & Disconfirmation Analysis | R. J. Heuer Jr. | *Psychology of Intelligence Analysis* (1999), Analysis of Competing Hypotheses | Surfaces explicit `affirm` vs `negate` polarity inversions and cross-source discrepancies rather than collapsing evidence into a single winner. |
| Dual-Channel Support, Refutation, and Tension | G. Shafer (1976); A. Josang (2016) | *A Mathematical Theory of Evidence*; *Subjective Logic* | Encodes detected cross-document conflicts on a continuous `0-100` contention severity axis governed by declarative JSON grid parameters. |
| Scale-Safe Relative Numeric Discrepancy | Classical numerical analysis | Normalized relative delta `abs(a - b) / max(abs(a), abs(b), 1.0)` | Prevents zero-division on `0.0` baseline values while keeping tolerance ratios uniform across magnitudes. |
| Declarative Configuration Settings Grids | Teleion Labs open-core engineering pattern | `oss.multihop_contradiction_verifier.grid.v1` (`config/default_verifier_grid.json`) | Externalizes tolerance ratios, rounding precision, and `0-100` severity weights into JSON configuration. |

## Anti-Plagiarism & Clean-Room Policy

1. **Zero copy-paste source reuse:** Every module in `src/` and `tests/` is authored from first principles using only the Python 3.10+ standard library.
2. **Explicit prior-art credit:** Academic benchmarks, intelligence-analysis frameworks, and numerical methods are cited transparently whenever referenced.
3. **No deceptive endorsements:** Citations of academic datasets or publications are strictly scholarly acknowledgments and imply no institutional endorsement.
4. **License preservation:** Downstream redistributions must retain the root `LICENSE` copyright and permission notice.
5. **Synthetic fixture transparency:** Sample claims inside `config/default_verifier_grid.json` are illustrative synthetic test fixtures and never represent real third-party filings.

## Reporting an Attribution Issue

If any file, reference, or concept appears missing an appropriate credit or overlaps an upstream license obligation, please open an issue in the repository tracker with the file path, reference details, and suggested notice text so it can be addressed promptly.
