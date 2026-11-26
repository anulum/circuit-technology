<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
CIRCUIT-TECHNOLOGY — repository foundation
-->

# Changelog

## [Unreleased]

Repository foundation and validation tooling are being prepared. There is no released package, technology-profile package, leaf-cell binder, board-profile loader, registered record format, qualified facility record or hosted service.

### Added

- The facility readiness record wire schema `circuit_technology.facility_readiness_record.v1`: the declarative readiness record for physical laboratory, bench or cleanroom premises. It embeds the common envelope with discriminator pinned to `physical` and states the facility identity and kind, component kinds for mixed laboratories, readiness status (`ready`, `degraded_scoped_block`, `not_ready` or `revoked`, where `revoked` requires successor lineage), validity window, typed environmental and safety conditions with per-condition operation scopes referencing the vendored operation profile's `operation_kind`, calibration deadlines and signed-decimal SI threshold bounds (enforcing active safety conditions per facility kind and per mixed-laboratory component: oxygen-deficiency monitoring and pressure relief for cryogenic bays, scrubber differential pressure and toxic-gas monitoring interlocks for wet benches, continuous electrostatic-discharge monitoring for electronics benches, Class 3B/4 laser interlocks for laser bays and ISO class for cleanroom cells), observation references from qualified local providers (required whenever any condition is satisfied), maintenance and consumables references, contamination compatibility reference (required on cleanroom cells, wet benches and mixed laboratories containing either), operator confirmation approval reference (required on `ready` and `degraded_scoped_block`, confirming the canonical JSON bytes of the record with `operator_confirmation_ref` removed) and validity and emergency-response policy reference. Forty-three golden cases witness it (eight admitted forms and thirty-five refusals), and it moves from the planned to the qualified owned schemas while evidence maturity, capabilities and claims remain unchanged.

- The technology profile wire schema `circuit_technology.technology_profile.v1`: the declarative profile of a process design kit, FPGA board, commercial neuromorphic device or virtual platform. It embeds the common envelope and states the technology identity and kind, capability generation (predicted or measured silicon, where measured silicon requires successor lineage and measured-silicon references), transfer policy reference, explicit allowlist of supported operation kinds, process-design-kit collateral (required for process design kits and forbidden otherwise, with proprietary non-disclosure process design kits requiring compartment D and standard-cell libraries requiring a present technology LEF while cell-free photonic or analogue process design kits may record an explicit absence; whenever present, the technology LEF is pin-checked before any other collateral), memory and non-volatile macros (with analogue conductance envelopes required for 1T1R non-volatile macros and forbidden for SRAM macros, and autoMBIST self-test and repair admitted only on SRAM macros), deployment target facts (byte and count limits bounded below 2^63, strictly positive timing limits, fixed-point widths, separate binary and stochastic bipolar encodings where physical randomness requires both a witness reference and measured-silicon generation, and at least one numeric format declared), on-chip plasticity capabilities reusing the design view's fixed-point number format, foundry errata status with scoped invalidation domains (including standard cell libraries, while technology LEF errata are critically revoked) and an optional radiation environment profile. `tools/technology_schemas.py` validates a record's exact bytes offline against the pinned schema and byte-identical vendor copies of the CIRCUIT-CORE envelope, entity-reference and design-view schemas and the EVIDENCE-MANIFEST-TOOLKIT manifest schema. Fifty-eight golden cases witness it (eight admitted forms and fifty refusals), and it moves from the planned to the qualified owned schemas while evidence maturity, capabilities and claims remain unchanged. `referencing` becomes a direct development dependency.

### Security

- The development lock moves virtualenv to 21.14.13, which fixes PYSEC-2026-4402 (GHSA-cx6f-vjhg-g3cc, CVE-2026-115586): its bash activation script could copy an unescaped `--prompt` value into PS1. virtualenv is a transitive development tool only. The dependency receipt records the new wheel, its metadata and the dependency edge that selects it, and every pinned digest follows the changed files. No other package moves.
