<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
CIRCUIT-TECHNOLOGY — projection onto the target descriptor
-->

# Target-descriptor projection

Instruments and evidence consumers describe the surface a run executes on with the target descriptor
`evidence_manifest_toolkit.target_descriptor.v1`. That schema belongs to EVIDENCE-MANIFEST-TOOLKIT, which hosts its
bytes. CIRCUIT-TECHNOLOGY owns the meaning of the hardware facts a descriptor states about a board. This page is the
normative mapping from a prototyping board profile, and through it its technology profile, onto a version 1 target
descriptor. It covers FPGA prototyping boards only, the targets a board profile describes. A process design kit, a
commercial neuromorphic device or a virtual platform has a technology profile but no board profile; projecting such
a target directly is not defined here and waits for a later version of this page or of the target descriptor.

This repository ships no copy of the target descriptor schema. The facts below were read from the toolkit's shipped
schema at its main `079b476` (`src/evidence_manifest_toolkit/_schemas/target_descriptor.json`, raw SHA-256
`9e763e79a998588210ca6c178277058342187ce750479a79cfb608870232e75b`). A consumer validates a projected descriptor
against the toolkit's own installed schema.

## Field by field

| Target descriptor field | Taken from | Rule |
|---|---|---|
| `schema_id` | — | always `evidence_manifest_toolkit.target_descriptor.v1` |
| `target_id` | the board profile's `board_profile_id` | equal |
| `target_kind` | the board profile's `evidence_class` | mapped as in the next table |
| `hardware_ref` | the board profile record's own bytes | `digest` and `byte_length` of those exact bytes, `media_type: application/json`, `digest_basis: raw_bytes` and `schema_id: circuit_technology.prototyping_board_profile.v1`; always set, so the technology profile is reachable through the board profile's `technology_profile_ref` |
| `toolchain_ref` | the board profile's toolchain flow that produced the run | `digest` and `byte_length` of the exact bytes of the operation profile record that flow's `operation_profile_ref` names, `media_type: application/json`, `digest_basis: raw_bytes` and `schema_id: circuit_core.operation_profile.v1`; the projection refuses a flow that is not admitted, an `operation_profile_ref` without a digest, and resolved bytes whose SHA-256 differs from that digest |
| `environment_ref` | the run | the host image or laboratory environment of the run; a board profile does not state it, and the projection never invents it |
| `capabilities` | — | each of `timebase`, `event_transport`, `power_monitor`, `fault_control`, `run_control` and `boot_reset` is projected as `availability: unknown` with `contract_version: circuit_technology.target_descriptor_projection.v1`, and without `parameters_ref` or `limits_ref`, which the descriptor requires only of an available capability; no hosted board or technology profile states these capabilities, and the projection never writes `available` |

## Evidence class to target kind

| Board profile `evidence_class` | Target descriptor `target_kind` |
|---|---|
| `virtual` | `simulation` |
| `built` | `host` — the synthesised and implemented design before any board, run on the build host; it carries no physical-board qualification |
| `physical` | `board` |
| `cloud_supported` | `remote` |

The mapping is total over the board profile's four evidence classes and stays within the descriptor's four target
kinds.

## What version 1 cannot carry

A version 1 descriptor has no field for the technology profile's `technology_kind`. Projecting it beside `target_kind`
belongs to a planned version 2 of the target descriptor, hosted by the toolkit. Until then, a consumer reads
`technology_kind` from the technology profile that `hardware_ref` leads to. The stochastic-computing target facts of a
technology profile are likewise reached by digest and are not copied into the descriptor.

## The guard

`tests/test_target_descriptor_projection.py` checks the following.

- No schema in this repository names a target descriptor id.
- Every board profile field the tables name exists in the hosted board profile schema.
- The evidence class mapping covers exactly the schema's four classes.
- Its target kinds are within the version 1 enumeration cited above.
- Every capability this page names is projected as `unknown` with the stated contract version.
- The page cites the toolkit schema by its full SHA-256 and covers boards only.
