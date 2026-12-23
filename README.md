<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
CIRCUIT-TECHNOLOGY — repository foundation
-->

<p align="center">
  <img src="docs/assets/circuit-technology_header.png" width="1280" alt="Circuit Technology: Identified PDK, device, library, verification-deck and assembly profiles with tool compatibility and applicability">
</p>

# Circuit Technology

[![Repository correctness](https://github.com/anulum/circuit-technology/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/anulum/circuit-technology/actions/workflows/ci.yml)
[![Sponsor](https://img.shields.io/badge/Sponsor-GitHub%20Sponsors-ea4aaa?logo=githubsponsors&logoColor=white)](https://github.com/sponsors/anulum)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-anulum-ffdd00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/anulum)
[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](https://www.gnu.org/licenses/agpl-3.0)
[![REUSE status](https://api.reuse.software/badge/github.com/anulum/circuit-technology)](https://api.reuse.software/info/github.com/anulum/circuit-technology)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/17592/badge)](https://www.bestpractices.dev/projects/17592)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24984838.svg)](https://doi.org/10.5281/zenodo.24984838)

Circuit Technology is being built as the single repository that holds semiconductor process technology profiles, four-class leaf-cell bindings, prototyping board profiles, target descriptor semantics and laboratory or cleanroom facility readiness records. No physical prototyping board is present yet. This checkout contains repository validation tooling and documentation only. Full foundation qualification is in progress. There is no installed technology-profile package, leaf-cell binder, board-profile loader or qualified facility record.

Circuit Technology is part of the **SC Neuromorphic Computing Systems** group (SC-NEUROMORPHIC-COMPUTING-SYSTEMS). The [group and project map](docs/ecosystem.md), shared by every repository of the group, shows the whole programme and where this repository sits in it.

<p align="center">
  <a href="docs/ecosystem.md"><img src="docs/assets/sc_neurocore_group_map.svg" width="960" alt="Group map of the SC Neuromorphic Computing Systems programme: every repository and where it sits"></a>
</p>

**What does not exist yet:**

- a technology-profile, leaf-binding, board-profile or facility-readiness package;
- a registered runtime record schema;
- a connected prototyping board, foundry shuttle slot or qualified process design kit mount.

## Boundary

**What this project owns:**

| Record | Scope |
|---|---|
| Facility readiness record | Cleanroom class, electrostatic-discharge controls, Class 3B/4 laser interlocks, toxic-gas monitoring and cryogenic oxygen-deficiency readiness for a laboratory or cell |
| Technology profile | Process node, supply corners, metal stack, SRAM/BIST compilers (`OpenRAM`, `sram22`, `autoMBIST`), edge-target limits, bit widths, bipolar encoding rules, on-chip plasticity capabilities, synchroniser metastability parameters, radiation latch-up/upset bounds, wafer-acceptance-test corners and digest-pinned process-design-kit and post-silicon errata |
| Prototyping board profile | Board identity (such as `PYNQ-Z2` `xc7z020clg400-1`), utilisation ceiling (`70 %` max), positive timing-slack requirement, admitted toolchain profile and complete inventory of local and network configuration/debug surfaces |
| Leaf-cell binding map | Mapping of abstract platform primitives across four leaf classes (standard logic, clock/reset/synchroniser cells, compiled memories and analogue/physical macros) to target cells |
| Target descriptor semantics | Semantic definition of `technology_kind` paired alongside Evidence Manifest Toolkit's `target_kind` |

**Static imports:** only Circuit Core. Fourteen circuit repositories import Circuit Technology, and SC-NC Hardware registers against it.

**Records read without importing domain code:**

| Source | Records consumed |
|---|---|
| Circuit Core | entity references, data-handling profiles, operation profiles and person approvals |
| Circuit Automation | equipment profiles and state observations |
| Circuit Devices | approved compact-model candidates |
| Circuit Lab | measurement associations |
| Circuit Manufacturing | change proposals, wafer-sort scribe-line distributions and corrective-action errata |

**Capability registration and handoffs:** Registers its technology, leaf-cell and board-profile manifest with Circuit Core, owns the semantic definition of the target descriptor view hosted in Evidence Manifest Toolkit, and receives generic leaf and board profiles split from SC-NeuroCore.

**Explicit non-claims and operating boundaries:**

- Adding a technology or board profile never implies cloud FPGA rental, foundry shuttle access, cleanroom readiness or silicon availability.
- It runs no synthesis, place-and-route, circuit simulation or board programming itself.
- Proprietary vendor toolchains stay refused until their licence terms are read and admitted; open FPGA flows stay refused for a silicon part until exact part support is verified.
- Material carrying a contractual obligation to destroy on expiry is refused at intake under current owner policy.

## Current tooling

Repository controls inspect:

- metadata and source attribution;
- workflows and dependency alignment;
- native documentation and repository inventory;
- preflight orchestration.

Metadata declares architecture-only maturity with empty implemented domain capability and claim inventories.

- Use the exact environment in [Contributing](CONTRIBUTING.md).
- Full CI and preflight belong in CI or in an explicitly admitted pre-push environment.
- See [Validation](VALIDATION.md) for the maintained validation scope.

## Intended evidence

Every future domain artefact will carry the platform's common provenance envelope, its source and environment digests, its confidentiality compartment and its explicit verification boundary. None of the planned record schemas is registered or qualified by this foundation.

## Documentation and support

Read [Architecture](ARCHITECTURE.md), [support](SUPPORT.md), [security reporting](SECURITY.md) and [citation metadata](CITATION.cff).

**Not claimed:**

- a hosted service or released package;
- a performed simulation, hardware measurement or sign-off verdict.

## Licence

Source is licensed under [AGPL-3.0-or-later](LICENSE). A commercial licence is available through the contact in [NOTICE](NOTICE.md).

<!-- standards:start -->
<!-- tier0v2:hand-written pending-regeneration -->
## Standards

**Implements:** REUSE · SPDX 2.1 · CycloneDX 1.6 · CFF 1.2.0 · OpenSSF Best Practices (passing)

**Practices:** typed (mypy strict) · tested with 100 % statement and branch coverage · CodeQL · Bandit · Gitleaks · dependency-audited · hash-locked dependencies · independently reviewed. Details in [PRACTICES.md](PRACTICES.md); full statement with evidence in [COMPLIANCE.md](COMPLIANCE.md).
<!-- standards:end -->

<p align="center">
  <a href="https://www.anulum.li">
    <img src="docs/assets/protoscience_logo.png" height="44" alt="PROTOSCIENCE">
  </a>
  <br><br>
  <a href="https://www.anulum.li">
    <img src="docs/assets/brand/anulum_aaa_transparent.png" height="70" alt="ANULUM">
  </a>
  &nbsp;&nbsp;&nbsp;&nbsp;
  <a href="https://www.anulum.li">
    <img src="docs/assets/fortis_studio_logo.jpg" height="70" alt="Fortis Studio">
  </a>
  <br>
  <em>Developed by <a href="https://www.anulum.li">ANULUM</a> / Fortis Studio under PROTOSCIENCE</em>
</p>

## Text and data mining reservation

The rightsholder, Miroslav Šotek (ANULUM), expressly reserves the use of the
works in this repository for text and data mining, including the collection of
this content for, and its use in, training, fine-tuning or evaluating machine
learning and artificial intelligence models, in accordance with Article 4(3) of
Directive (EU) 2019/790 and the national provisions transposing it.

No permission for such use has been granted beyond what the licence in
`LICENSE` grants. This reservation does not change that licence: uses the
licence permits remain permitted on its terms, including its attribution and
share-alike conditions.

Reservation made on 2026-11-22. Requests for permission: contact the
rightsholder through the contact listed in this repository.
