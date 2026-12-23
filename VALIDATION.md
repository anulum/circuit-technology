<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
CIRCUIT-TECHNOLOGY — repository foundation
-->

# Validation

This checkout's repository foundation is under qualification. Another repository's tests or coverage do not qualify it.

**Qualified here:** the technology profile schema `circuit_technology.technology_profile.v1`, the facility readiness record schema `circuit_technology.facility_readiness_record.v1`, the leaf-cell binding map schema `circuit_technology.leaf_cell_binding_map.v1` and the prototyping board profile schema `circuit_technology.prototyping_board_profile.v1`. A qualified owned schema means its wire bytes are hosted, digest-pinned and pass their golden witnesses; that is structural qualification, not runtime evidence.

**Not qualified here:**

- any connected prototyping board, its interface guards or refusal probes;
- any foundry process design kit or SRAM macro;
- any physical board or laboratory interlock;
- target-descriptor conformance.

The projection of a board profile onto the toolkit's target descriptor is documentation and a guard on its mapping; no target descriptor is hosted or qualified here.

## Maintained scope

The Python repository controls and their dedicated tests are enrolled in:

- Ruff linting and formatting;
- strict mypy;
- native NumPy-style documentation;
- statement and branch coverage.

**Coverage target:** full meaningful coverage of every maintained source file.

**Test surface:** each repository control exposes a public entry point tested on both success and refusal paths.

## Local and CI entry points

- **Environment:** the selected interpreter and hash-locked dependencies in [Contributing](CONTRIBUTING.md).
- **Named make targets:** inspect their declared local scopes only.
- **Full runs:** full `make ci` and `make preflight` belong in CI or in an admitted pre-push environment.
- **Partial preflight:** records omitted checks as not run and never clears whole-repository acceptance.
- **Public CI:** runs on public material only.

## Evidence limits

- **Profiles.** A profile describes constraints and capabilities; it is not a synthesis, timing or silicon measurement.
- **Built-stage targets.** Fitting a board profile in tools does not prove physical board behaviour.
- **Workflows.** A static workflow policy check is not hosted execution.

**The maintained repository controls do not establish:**

- domain correctness or physical sign-off;
- a release or DOI;
- hosted acceptance.
