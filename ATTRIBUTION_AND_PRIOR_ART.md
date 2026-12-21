# Attribution, Prior Art, and Originality Notice

This repository contains **original, clean-room Python standard library implementations** written for `multihop-contradiction-verifier` under the MIT License ([LICENSE](LICENSE)). No third-party source code is copied or vendored into `src/` or `config/`.

Where verification workflows, correlated-evidence discounting, epistemic tension propagation, or canonical receipt serialization draw on established public standards or scholarly literature, credit is explicitly attributed below:

| Concept Used in This Project | Foundational Author(s) / Standard | Reference | How Our Implementation Differs |
| :--- | :--- | :--- | :--- |
| Multi-Hop Fact Verification & Claim Grouping | J. Thorne et al. (2018); Y. Jiang et al. (2020) | *FEVER* (NAACL 2018); *HoVer: Many-Hop Fact Extraction And Claim Verification* (EMNLP 2020) | Implemented as a deterministic pure-stdlib `(entity, attribute)` cross-silo pairwise and directed-graph auditor without neural model weights. |
| Syndicated Quote-Lineage Collapse (`n_eff`) | R. L. Winkler & R. T. Clemen (1985); H. Jeffreys (1939) | Correlated expert/information-source redundancy discounting and effective sample size | Collapses documents sharing `lineage_id`, `quote_origin_id`, or normalized `verbatim_quote` digests so syndicated reposts do not falsely cross the `70.0` confidence floor. |
| Competing Evidence & Disconfirmation Analysis | R. J. Heuer Jr. (1999) | *Psychology of Intelligence Analysis*, Analysis of Competing Hypotheses | Surfaces explicit `affirm` vs `negate` polarity inversions and specification, lead-time, or capex discrepancies rather than collapsing evidence into a single binary verdict. |
| Dual-Channel Support, Contention & Graph Propagation | G. Shafer (1976); A. Josang (2016) | *A Mathematical Theory of Evidence*; *Subjective Logic* | Propagates continuous `0-100` upstream contention across directed multi-hop dependency edges with declarative hop attenuation. |
| JSON Canonicalization Scheme (JCS) | A. Rundgren, B. Jordan, S. Erdtman (2020) | IETF RFC 8785: *JSON Canonicalization Scheme (JCS)* | Implemented from scratch in `src/multihop_verifier/jcs.py` with UTF-16 code unit key ordering, `-0.0` normalization, and SHA-256 sealing. |

## Anti-Plagiarism & Clean-Room Policy

1. **Zero copy-paste source reuse:** Every module in `src/` and `tests/` is authored from first principles using only the Python 3.10+ standard library.
2. **Explicit prior-art credit:** Academic benchmarks, correlated-evidence theory, and IETF RFC standards are cited transparently whenever referenced.
3. **No deceptive endorsements:** Citations of academic datasets, standards, or publications are strictly scholarly acknowledgments and imply no institutional endorsement.
4. **License preservation:** Downstream redistributions must retain the root `LICENSE` copyright and permission notice.
5. **Synthetic fixture transparency:** Sample claims and multi-hop graphs inside `config/default_verifier_grid.json` are illustrative synthetic test fixtures and never represent real third-party filings or sealed benchmark items.

## Reporting an Attribution Issue

If any file, reference, or concept appears missing an appropriate credit or overlaps an upstream license obligation, please open an issue in the repository tracker with the file path, reference details, and suggested notice text so it can be addressed promptly.
