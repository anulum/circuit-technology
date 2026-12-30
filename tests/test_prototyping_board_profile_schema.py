# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CIRCUIT-TECHNOLOGY — prototyping board profile wire schema validation
"""Exercise the prototyping board profile's golden cases and its exhaustive conditional rules."""

from __future__ import annotations

import itertools
import json
from functools import partial
from pathlib import Path
from typing import Any, cast

import pytest

from technology_schemas import ROOT, SCHEMA_TABLE, URI_PREFIX, SchemaIssue, validate

SCHEMA_ID = "circuit_technology.prototyping_board_profile.v1"
SCHEMA_PATH = ROOT / SCHEMA_TABLE[SCHEMA_ID].relative
validate_board = partial(validate, SCHEMA_ID)
GOLDEN = Path(__file__).parent / "fixtures" / f"{SCHEMA_ID}.golden_cases.json"
CASES = json.loads(GOLDEN.read_text(encoding="utf-8"))["cases"]
EXPECTED: dict[str, tuple[SchemaIssue, ...]] = {
    case["case_id"]: tuple(SchemaIssue(**issue) for issue in case["expected_issues"])
    for case in CASES
}
APPROVAL = {
    "authority_ref": {"entity_id": "owner", "namespace": "anulum"},
    "digest": "sha256:" + "d" * 64,
    "entity_id": "approval-1",
    "kind": "circuit_core.approval_record",
    "namespace": "circuit-core",
    "revision": {"form": "immutable", "value": "1"},
}


def _case(case_id: str) -> dict[str, Any]:
    """Return an independent JSON copy of one golden case's input.

    Parameters
    ----------
    case_id : str
        The case's identifier in the golden cases.

    Returns
    -------
    dict[str, Any]
        A fresh copy of the case input.
    """
    case = next(case for case in CASES if case["case_id"] == case_id)
    return cast(dict[str, Any], json.loads(json.dumps(case["input"])))


def _admitted(doc: dict[str, Any]) -> bool:
    """Return whether the schema admits one document.

    Parameters
    ----------
    doc : dict[str, Any]
        The board profile to validate.

    Returns
    -------
    bool
        True when the validator reports no issue.
    """
    return validate_board(json.dumps(doc).encode()) == ()


def test_the_cases_admit_five_forms_and_refuse_sixty_one() -> None:
    """Every case names its rule, identifiers are unique, and only accepted cases are issue-free."""
    outcomes = [case["expected_schema"] for case in CASES]
    assert (outcomes.count("accept"), outcomes.count("refuse")) == (5, 61)
    assert len({case["case_id"] for case in CASES}) == len(CASES)
    assert all(case["rule"] for case in CASES)
    for case in CASES:
        assert (EXPECTED[case["case_id"]] == ()) is (case["expected_schema"] == "accept")


@pytest.mark.parametrize("case", CASES, ids=[case["case_id"] for case in CASES])
def test_each_case_yields_exactly_its_expected_issues(case: dict[str, object]) -> None:
    """An admitted profile gives no issue; a refused one gives exactly its expected issues.

    Parameters
    ----------
    case : dict[str, object]
        One golden case and its expected schema outcome.
    """
    case_id = str(case["case_id"])
    issues = validate_board(json.dumps(_case(case_id)).encode())
    assert issues == EXPECTED[case_id]
    assert (issues == ()) is (case["expected_schema"] == "accept")


def test_each_refusal_names_exactly_one_issue() -> None:
    """Every refusal case breaks one rule, so the validator reports one issue for it."""
    assert all(
        len(EXPECTED[case["case_id"]]) == 1 for case in CASES if case["expected_schema"] == "refuse"
    )


def test_technology_kind_reuses_the_technology_profile_field_and_is_fpga_board() -> None:
    """The board profile reuses technology_kind by reference and pins it to fpga_board."""
    schema = json.loads(SCHEMA_PATH.read_bytes())
    assert schema["properties"]["technology_kind"] == {
        "allOf": [
            {
                "$ref": URI_PREFIX
                + "circuit_technology.technology_profile.v1#/properties/technology_kind"
            },
            {"const": "fpga_board"},
        ]
    }


def test_the_pynq_z2_profile_carries_the_board_facts() -> None:
    """The PYNQ-Z2 witness states the xc7z020clg400-1 resources, clocks and ten interfaces."""
    doc = _case("accept-pynq-z2-built")
    assert doc["board_module"]["fpga_part"] == "xc7z020clg400-1"
    assert doc["fpga_resources"] == {
        "slice_luts": "53200",
        "lutram_luts": "17400",
        "flip_flops": "106400",
        "slices": "13300",
        "bram36_tiles": "140",
        "bram18_tiles": "280",
        "dsp_slices": "220",
        "user_iobs": "125",
    }
    assert [clock["frequency_hz"] for clock in doc["clocks"]] == ["125000000", "100000000"]
    assert len(doc["load_and_debug_interfaces"]) == 10
    hw_server = next(i for i in doc["load_and_debug_interfaces"] if i["surface"] == "hw_server_tcp")
    assert hw_server["port"] == "3121"


def test_exhaustive_evidence_class_and_conditional_member_space() -> None:
    """Check all 64 evidence class x confirmation x use requirement x cloud module combinations."""
    physical = _case("accept-pynq-z2-physical")
    cloud = _case("accept-aws-ec2-f2-1-designed-only")
    for evidence, confirm, requires, module in itertools.product(
        ("virtual", "built", "physical", "cloud_supported"),
        (False, True),
        (False, True),
        (False, True),
    ):
        doc = (
            _case("accept-aws-ec2-f2-1-designed-only")
            if evidence == "cloud_supported"
            else _case("accept-pynq-z2-built")
        )
        doc["evidence_class"] = evidence
        for member, present, value in (
            (
                "physical_board_confirmation_ref",
                confirm,
                physical["physical_board_confirmation_ref"],
            ),
            ("physical_use_requires", requires, physical["physical_use_requires"]),
            ("cloud_module", module, cloud["cloud_module"]),
        ):
            doc.pop(member, None)
            if present:
                doc[member] = value
        expected = (
            (confirm and requires and not module)
            if evidence == "physical"
            else (module and not confirm and not requires)
            if evidence == "cloud_supported"
            else not (confirm or requires or module)
        )
        assert _admitted(doc) is expected, (evidence, confirm, requires, module)


def test_exhaustive_toolchain_class_admission_and_operation_profile_space() -> None:
    """Check all 12 toolchain class x admission x operation profile presence combinations."""
    operation = _case("accept-pynq-z2-physical")["toolchain_flows"][0]["operation_profile_ref"]
    for klass, admission, present in itertools.product(
        ("open", "mixed", "vendor"), ("not_admitted", "admitted"), (False, True)
    ):
        doc = _case("accept-pynq-z2-built")
        flow = doc["toolchain_flows"][0]
        flow["toolchain_class"] = klass
        flow["admission"] = admission
        if present:
            flow["operation_profile_ref"] = operation
        assert _admitted(doc) is (present is (admission == "admitted")), (klass, admission, present)


@pytest.mark.parametrize(
    "surface",
    json.loads(SCHEMA_PATH.read_bytes())["properties"]["load_and_debug_interfaces"]["items"][
        "properties"
    ]["surface"]["enum"],
)
def test_exhaustive_surface_reach_and_port_space(surface: str) -> None:
    """For each surface, a network reach requires a port and a local reach forbids one.

    Parameters
    ----------
    surface : str
        One enumerated load, configuration or debug surface.
    """
    for reach, port in itertools.product(("local", "network"), (False, True)):
        doc = _case("accept-pynq-z2-built")
        interface: dict[str, Any] = {"interface_id": "probe", "surface": surface, "reach": reach}
        if surface == "fpga_manager_sysfs":
            interface["path"] = "/sys/class/fpga_manager/fpga0/firmware"
        if port:
            interface["port"] = "3121"
        doc["load_and_debug_interfaces"] = [interface]
        assert _admitted(doc) is (port is (reach == "network")), (surface, reach, port)


def test_exhaustive_rental_status_and_approval_space() -> None:
    """Check all 4 rental status x rental approval presence combinations."""
    for status, present in itertools.product(
        ("designed_only", "approved_for_rental"), (False, True)
    ):
        doc = _case("accept-aws-ec2-f2-1-designed-only")
        doc["cloud_module"]["rental_status"] = status
        doc["cloud_module"].pop("rental_approval_ref", None)
        if present:
            doc["cloud_module"]["rental_approval_ref"] = APPROVAL
        assert _admitted(doc) is (present is (status == "approved_for_rental")), (status, present)


@pytest.mark.parametrize("count", ["1", "2", "3", "4", "8", "16"])
def test_the_f2_module_class_admits_one_two_or_eight_fpgas(count: str) -> None:
    """The aws_ec2_f2 module class has 1, 2 or 8 FPGAs; another module class is not limited.

    Parameters
    ----------
    count : str
        The FPGA count to declare.
    """
    doc = _case("accept-aws-ec2-f2-1-designed-only")
    doc["board_module"]["fpga_count"] = count
    assert _admitted(doc) is (count in {"1", "2", "8"})
    doc["board_module"]["module_class"] = "another_cloud_module"
    assert _admitted(doc)


@pytest.mark.parametrize("evidence", ["virtual", "built"])
def test_only_a_virtual_board_may_list_no_interface(evidence: str) -> None:
    """An empty interface list is admitted for a virtual board and refused for a built one.

    Parameters
    ----------
    evidence : str
        The evidence class to declare.
    """
    doc = _case("accept-pynq-z2-built")
    doc["evidence_class"] = evidence
    doc["load_and_debug_interfaces"] = []
    assert _admitted(doc) is (evidence == "virtual")


@pytest.mark.parametrize(
    ("port", "admitted"),
    [
        ("1", True),
        ("3121", True),
        ("65535", True),
        ("0", False),
        ("65536", False),
        ("099", False),
        ("99999", False),
    ],
)
def test_ports_are_one_to_65535_without_leading_zeros(port: str, admitted: bool) -> None:
    """A port is a decimal string from 1 to 65535 with no leading zero.

    Parameters
    ----------
    port : str
        The port to declare on the hw_server interface.
    admitted : bool
        Whether the schema admits it.
    """
    doc = _case("accept-pynq-z2-built")
    hw_server = next(i for i in doc["load_and_debug_interfaces"] if i["surface"] == "hw_server_tcp")
    hw_server["port"] = port
    assert _admitted(doc) is admitted


@pytest.mark.parametrize(
    "surface",
    json.loads(SCHEMA_PATH.read_bytes())["properties"]["load_and_debug_interfaces"]["items"][
        "properties"
    ]["surface"]["enum"],
)
def test_only_a_sysfs_fpga_manager_interface_names_a_path(surface: str) -> None:
    """A sysfs FPGA manager interface requires a path, and every other surface forbids one.

    Parameters
    ----------
    surface : str
        One enumerated load, configuration or debug surface.
    """
    for path in (False, True):
        doc = _case("accept-pynq-z2-built")
        interface: dict[str, Any] = {"interface_id": "probe", "surface": surface, "reach": "local"}
        if path:
            interface["path"] = "/sys/class/fpga_manager/fpga0/firmware"
        doc["load_and_debug_interfaces"] = [interface]
        assert _admitted(doc) is (path is (surface == "fpga_manager_sysfs")), (surface, path)


@pytest.mark.parametrize("primitive", ["mmcm", "pll", "ccc"])
def test_every_clock_conditioning_primitive_is_admitted(primitive: str) -> None:
    """Xilinx MMCM and PLL and Microchip CCC primitives each drive nested output clocks.

    Parameters
    ----------
    primitive : str
        The clock conditioning primitive to declare.
    """
    doc = _case("accept-aws-ec2-f2-1-designed-only")
    doc["clocks"][0]["plls"][0]["primitive"] = primitive
    assert _admitted(doc)


@pytest.mark.parametrize("evidence", ["virtual", "built", "physical", "cloud_supported"])
def test_the_f2_module_class_is_only_cloud_supported(evidence: str) -> None:
    """The aws_ec2_f2 module class is admitted only at the cloud_supported evidence class.

    Parameters
    ----------
    evidence : str
        The evidence class to declare, with the members that class requires.
    """
    doc = _case("accept-aws-ec2-f2-1-designed-only")
    doc["evidence_class"] = evidence
    if evidence != "cloud_supported":
        doc.pop("cloud_module")
    if evidence == "physical":
        physical = _case("accept-pynq-z2-physical")
        doc["physical_board_confirmation_ref"] = physical["physical_board_confirmation_ref"]
        doc["physical_use_requires"] = physical["physical_use_requires"]
    assert _admitted(doc) is (evidence == "cloud_supported")


#: Every pattern-constrained string, as (path into the PYNQ-Z2 witness, a valid value).
_PATTERN_FIELDS = [
    (("board_profile_id",), "pynq-z2"),
    (("board_module", "fpga_part"), "xc7z020clg400-1"),
    (("board_module", "fpga_count"), "1"),
    (("fpga_resources", "slice_luts"), "53200"),
    (("clocks", 0, "frequency_hz"), "125000000"),
    (("pin_map", "default_io_standard"), "LVCMOS33"),
    (("toolchain_flows", 0, "synthesis_tool", "version"), "2025.2"),
    (("load_and_debug_interfaces", 1, "path"), "/sys/class/fpga_manager/fpga0/firmware"),
    (("load_and_debug_interfaces", 6, "port"), "3121"),
]


def _set(doc: dict[str, Any], path: tuple[str | int, ...], value: str) -> None:
    """Set one nested member of a document.

    Parameters
    ----------
    doc : dict[str, Any]
        The document to change.
    path : tuple[str | int, ...]
        The keys and indices leading to the member.
    value : str
        The new value.
    """
    node: Any = doc
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value


@pytest.mark.parametrize(
    ("path", "valid"), _PATTERN_FIELDS, ids=["/".join(map(str, p)) for p, _ in _PATTERN_FIELDS]
)
@pytest.mark.parametrize("ending", ["\n", "\r", "\r\n"], ids=["lf", "cr", "crlf"])
def test_every_pattern_holds_to_the_true_end_of_input(
    path: tuple[str | int, ...], valid: str, ending: str
) -> None:
    """A valid value is admitted, and the same value followed by a line ending is refused.

    Parameters
    ----------
    path : tuple[str | int, ...]
        The member to set in the PYNQ-Z2 witness.
    valid : str
        A value the pattern admits.
    ending : str
        A line ending appended to it.
    """
    doc = _case("accept-pynq-z2-built")
    _set(doc, path, valid)
    assert _admitted(doc)
    _set(doc, path, valid + ending)
    assert not _admitted(doc)
