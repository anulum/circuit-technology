<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
CIRCUIT-TECHNOLOGY — compliance statement
-->
<!-- tier0v2:hand-written pending-regeneration -->

# Compliance statement

**Repository:** Circuit Technology (<https://github.com/anulum/circuit-technology>). **Written:** 2026-12-08, by hand from measured facts, as the rights holder decided on
2026-12-06 (decision record sha256:6c2bcf36491ad424836860706d2c30f301b1649e7bbd8d1c423e87b103527cf0); it will be replaced by a generated statement. **Applies to:** the revision of the repository that contains
this file.

This repository is at the foundation stage: it holds repository validation tooling and documentation, and no product
or service that could be deployed or sold. Each status below is either `implements` (with its evidence) or `planned`.

## Standards

| Standard | Status | Evidence |
|---|---|---|
| REUSE Specification | implements | `reuse lint` in the preflight; [REUSE status](https://api.reuse.software/info/github.com/anulum/circuit-technology) |
| SPDX licence expressions and SPDX 2.1 source document | implements | `REUSE.toml`; `make sbom` writes the SPDX 2.1 source document (`reuse spdx`, check `source-spdx`) |
| CycloneDX 1.6 (software bill of materials of the development toolchain) | implements | the `sbom` target and the SBOM workflow |
| Citation File Format 1.2.0 | implements | [CITATION.cff](CITATION.cff) |
| OpenSSF Best Practices | implements | [project 17592](https://www.bestpractices.dev/projects/17592), passing level |
| OpenSSF Scorecard (published results) | planned | repository-level; introduced in the current practice waves |
| SLSA build provenance | planned | with the first built distribution |
| Semantic Versioning | implements | first release `v0.1.0`, archived under [10.5281/zenodo.24984838](https://doi.org/10.5281/zenodo.24984838) |
| PEP 621 package metadata | planned | with the first package |
| CodeMeta | planned | repository-level; introduced in the current practice waves |

## Licensing

- AGPL-3.0-or-later (baseline), [LICENSE](LICENSE). Hybrid and bespoke licensing reserved by the rights holder;
  commercial licences available ([NOTICE](NOTICE.md)).
- Every file carries its licence and copyright through REUSE.
- Outside contributions are attributed to their authors; a contribution is relicensed only with its author's
  recorded authorisation.

## Security

- Reporting: [SECURITY.md](SECURITY.md); GitHub private vulnerability reporting is enabled.
- Role under the EU Cyber Resilience Act: not yet applicable (software in development). The rights holder assesses
  it when the software becomes deployable and sellable.

## Data and AI

- Personal data: the repository tooling processes none. The planned record formats are assessed for personal data when they are implemented.
- Development: this repository is developed with ANULUM's in-house agentic system,
  AGENTIC-COORDINATION-ASSURANCE-AND-CONTINUITY-SYSTEMS, under the accountability of the rights holder, Miroslav Šotek
  (ANULUM). Controls in place: the author reviews every change against the written rules before it lands, and it passes the
  repository's executable gates listed in [PRACTICES.md](PRACTICES.md); the maintainers keep the review records.
  Planned: signed completion receipts and reproducible releases.

## Export and regulatory

- Product status under the EU Product Liability Directive: not yet applicable (software in development).
- Export classification: not yet applicable (software in development).
- The rights holder determines both when the software becomes deployable and sellable.
