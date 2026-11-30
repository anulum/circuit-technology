# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CIRCUIT-TECHNOLOGY — guard of the projection onto the target descriptor
"""Guard the documented projection of a board profile onto the toolkit's target descriptor."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from technology_schemas import ROOT, SCHEMA_TABLE

BOARD_SCHEMA_ID = "circuit_technology.prototyping_board_profile.v1"
BOARD_SCHEMA = json.loads((ROOT / SCHEMA_TABLE[BOARD_SCHEMA_ID].relative).read_bytes())
PROJECTION = ROOT / "docs" / "target-descriptor-projection.md"
#: The SHA-256 of EVIDENCE-MANIFEST-TOOLKIT's shipped target descriptor schema at main ``079b476``.
DESCRIPTOR_SHA256 = "9e763e79a998588210ca6c178277058342187ce750479a79cfb608870232e75b"
#: The target descriptor's target kinds, read from that schema.
TARGET_KINDS = frozenset({"simulation", "board", "host", "remote"})
#: The target descriptor's required capability names at the same commit.
CAPABILITIES = (
    "timebase",
    "event_transport",
    "power_monitor",
    "fault_control",
    "run_control",
    "boot_reset",
)
_DESCRIPTOR_ID = re.compile(r"evidence_manifest_toolkit\.target_descriptor\.v[0-9]+")


def _rows(heading: str) -> list[list[str]]:
    """Return the body rows of the first table after one heading of the projection page.

    Parameters
    ----------
    heading : str
        The heading text, without its leading hashes.

    Returns
    -------
    list[list[str]]
        Each row's cells, stripped of surrounding spaces.
    """
    lines = PROJECTION.read_text(encoding="utf-8").splitlines()
    start = lines.index(f"## {heading}") + 1
    later = [index for index in range(start, len(lines)) if lines[index].startswith("## ")]
    end = later[0] if later else len(lines)
    table = [
        [cell.strip() for cell in line.strip("|").split("|")]
        for line in lines[start:end]
        if line.startswith("|")
    ]
    return table[2:]


def _schema_id_values(value: Any) -> list[str]:
    """Return every ``$id`` value inside a parsed schema.

    Parameters
    ----------
    value : Any
        A parsed JSON value.

    Returns
    -------
    list[str]
        The ``$id`` strings, in document order.
    """
    if isinstance(value, dict):
        own = [value["$id"]] if isinstance(value.get("$id"), str) else []
        return own + [s for item in value.values() for s in _schema_id_values(item)]
    if isinstance(value, list):
        return [s for item in value for s in _schema_id_values(item)]
    return []


def test_no_schema_here_is_a_target_descriptor() -> None:
    """The repository ships no copy of any target descriptor schema."""
    for path in sorted((ROOT / "schemas").rglob("*.json")):
        ids = _schema_id_values(json.loads(path.read_bytes()))
        assert not any(_DESCRIPTOR_ID.search(schema_id) for schema_id in ids), path


def test_the_evidence_class_mapping_is_total_and_within_the_target_kinds() -> None:
    """Every board evidence class maps to exactly one target kind of the version 1 descriptor."""
    rows = _rows("Evidence class to target kind")
    mapping = {row[0].strip("`"): row[1].split(" ")[0].strip("`") for row in rows}
    assert len(rows) == len(mapping)
    assert set(mapping) == set(BOARD_SCHEMA["properties"]["evidence_class"]["enum"])
    assert set(mapping.values()) <= TARGET_KINDS
    assert mapping == {
        "virtual": "simulation",
        "built": "host",
        "physical": "board",
        "cloud_supported": "remote",
    }


def test_every_named_board_field_exists_in_the_board_schema() -> None:
    """Each board profile field the projection takes from is a property of the hosted schema."""
    properties = BOARD_SCHEMA["properties"]
    flow = properties["toolchain_flows"]["items"]["properties"]
    for name in ("board_profile_id", "evidence_class", "technology_profile_ref", "toolchain_flows"):
        assert name in properties, name
    assert "operation_profile_ref" in flow
    sources = " ".join(row[1] for row in _rows("Field by field"))
    for name in ("board_profile_id", "evidence_class"):
        assert name in sources, name


def test_every_capability_is_projected_as_unknown() -> None:
    """The page names each required capability and projects it as unknown, never as available."""
    capability_row = next(row for row in _rows("Field by field") if row[0] == "`capabilities`")
    rule = capability_row[2]
    for name in CAPABILITIES:
        assert f"`{name}`" in rule, name
    assert "availability: unknown" in rule
    assert "contract_version: circuit_technology.target_descriptor_projection.v1" in rule
    assert "without `parameters_ref` or `limits_ref`" in rule
    assert "never writes `available`" in rule


def test_the_page_names_the_descriptor_and_the_board_schema_by_full_id() -> None:
    """The projection page cites the descriptor and the board profile only by their full ids."""
    text = PROJECTION.read_text(encoding="utf-8")
    assert "evidence_manifest_toolkit.target_descriptor.v1" in text
    assert BOARD_SCHEMA_ID in text
    assert Path(PROJECTION).name in {p.name for p in (ROOT / "docs").iterdir()}


def test_the_page_pins_the_descriptor_digest_and_covers_boards_only() -> None:
    """The page cites the toolkit schema by its full SHA-256 and limits itself to board targets."""
    text = PROJECTION.read_text(encoding="utf-8")
    assert DESCRIPTOR_SHA256 in text
    assert "It covers FPGA prototyping boards only" in text


def test_both_references_are_complete_raw_byte_references() -> None:
    """The hardware and toolchain references state every field the descriptor's closed reference requires."""
    rules = {row[0].strip("`"): row[2] for row in _rows("Field by field")}
    for name, schema_id in (
        ("hardware_ref", BOARD_SCHEMA_ID),
        ("toolchain_ref", "circuit_core.operation_profile.v1"),
    ):
        for part in (
            "`digest`",
            "`byte_length`",
            "`media_type: application/json`",
            "`digest_basis: raw_bytes`",
        ):
            assert part in rules[name], (name, part)
        assert f"`schema_id: {schema_id}`" in rules[name]
    assert "differs from that digest" in rules["toolchain_ref"]
