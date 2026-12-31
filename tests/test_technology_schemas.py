# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CIRCUIT-TECHNOLOGY — wire schema validation for the hosted schemas
"""Exercise the schema table, golden cases, exhaustive rule spaces, offline refs and refusals."""

from __future__ import annotations

import hashlib
import io
import itertools
import json
import os
import re
import shutil
import subprocess
import sys
import threading
from functools import partial
from pathlib import Path
from typing import Any, cast

import pytest

from technology_schemas import (
    CORE_DESIGN_VIEW_SCHEMA_ID,
    CORE_ENTITY_REF_SCHEMA_ID,
    CORE_ENVELOPE_SCHEMA_ID,
    CORE_OPERATION_PROFILE_SCHEMA_ID,
    EMT_SCHEMA_ID,
    EXIT_INVALID,
    EXIT_UNAVAILABLE,
    EXIT_USAGE,
    EXIT_VALID,
    HOSTED_SCHEMA_IDS,
    MAX_BYTES,
    MAX_DEPTH,
    ROOT,
    SCHEMA_TABLE,
    URI_PREFIX,
    PinnedSchema,
    SchemaIssue,
    SchemaUnavailableError,
    main,
    pinned_bytes,
    validate,
)

SCHEMA_ID = "circuit_technology.technology_profile.v1"
SCHEMA_RELATIVE = SCHEMA_TABLE[SCHEMA_ID].relative
SCHEMA_PATH = ROOT / SCHEMA_RELATIVE
SCHEMA_SHA256 = SCHEMA_TABLE[SCHEMA_ID].sha256
EMT_SCHEMA_RELATIVE = SCHEMA_TABLE[EMT_SCHEMA_ID].relative
validate_profile = partial(validate, SCHEMA_ID)

GOLDEN = Path(__file__).parent / "fixtures" / f"{SCHEMA_ID}.golden_cases.json"
CASES = json.loads(GOLDEN.read_text(encoding="utf-8"))["cases"]
EXPECTED: dict[str, tuple[SchemaIssue, ...]] = {
    case["case_id"]: tuple(SchemaIssue(**issue) for issue in case["expected_issues"])
    for case in CASES
}


def _case_dict(case_id: str) -> dict[str, Any]:
    """Return an independent JSON copy of one golden case's input document.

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


def _case(case_id: str) -> bytes:
    """Return one golden case's input bytes.

    Parameters
    ----------
    case_id : str
        The case's identifier in the golden cases.

    Returns
    -------
    bytes
        The case input.
    """
    return json.dumps(_case_dict(case_id)).encode()


def test_every_pinned_schema_hashes_to_its_table_entry() -> None:
    """Every hosted and vendor schema file hashes to its table pin and declares its own id."""
    for schema_id, entry in SCHEMA_TABLE.items():
        raw = (ROOT / entry.relative).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == entry.sha256
        parsed = json.loads(raw)
        assert parsed["$id"] == URI_PREFIX + schema_id
    emt = json.loads((ROOT / EMT_SCHEMA_RELATIVE).read_bytes())
    assert "source_ref" in emt["properties"]


def test_every_reference_target_is_a_pinned_dependency_id() -> None:
    """Each external ``$ref`` names a table entry the referring schema may use; no entry is unused."""
    used: set[str] = set()
    for schema_id, entry in SCHEMA_TABLE.items():
        text = (ROOT / entry.relative).read_text(encoding="utf-8")
        assert json.loads(text)["$id"] == URI_PREFIX + schema_id
        targets = {
            ref.split("#", 1)[0].removeprefix(URI_PREFIX)
            for ref in re.findall(r'"\$ref": "([^"]+)"', text)
            if not ref.startswith("#")
        }
        assert targets == set(entry.references)
        used |= targets
    assert used | set(HOSTED_SCHEMA_IDS) == set(SCHEMA_TABLE)


def test_every_hosted_schema_has_its_golden_cases() -> None:
    """Each hosted schema id has a golden file, and the table hosts exactly these schemas."""
    assert HOSTED_SCHEMA_IDS == (
        "circuit_technology.technology_profile.v1",
        "circuit_technology.facility_readiness_record.v1",
        "circuit_technology.leaf_cell_binding_map.v1",
        "circuit_technology.prototyping_board_profile.v1",
    )
    for schema_id in HOSTED_SCHEMA_IDS:
        golden = Path(__file__).parent / "fixtures" / f"{schema_id}.golden_cases.json"
        assert json.loads(golden.read_text(encoding="utf-8"))["schema_id"] == schema_id


def test_the_golden_cases_admit_eight_forms_and_refuse_fifty() -> None:
    """Every refusal case names the rule it exercises, and the case identifiers are unique."""
    outcomes = [case["expected_schema"] for case in CASES]
    assert outcomes.count("accept") == 8
    assert outcomes.count("refuse") == 50
    assert len({case["case_id"] for case in CASES}) == len(CASES)
    assert all(case["rule"] for case in CASES)


@pytest.mark.parametrize("case", CASES, ids=[case["case_id"] for case in CASES])
def test_each_golden_case_yields_exactly_its_expected_issues(case: dict[str, object]) -> None:
    """An ``accept`` case gives no issue, and a ``refuse`` case gives exactly the issues it names.

    Parameters
    ----------
    case : dict[str, object]
        One golden case and its expected schema outcome.
    """
    case_id = str(case["case_id"])
    issues = validate_profile(_case(case_id))
    assert issues == EXPECTED[case_id]
    assert (issues == ()) is (case["expected_schema"] == "accept")


def test_every_refusal_case_states_at_least_one_issue() -> None:
    """A refusal case's expectation is never empty, and an accepted case's always is."""
    for case in CASES:
        assert (EXPECTED[case["case_id"]] == ()) is (case["expected_schema"] == "accept")


def test_schema_issues_carry_no_text_from_the_record() -> None:
    """A refused member's name and value appear in the pointer at most, never in a message."""
    document = _case_dict("accept-open-pdk-g0-original")
    document["zz-profile-member-zz"] = "zz-profile-value-zz"
    document["technology_kind"] = "zz-kind-value-zz"
    issues = validate_profile(json.dumps(document).encode())
    assert {issue.keyword for issue in issues} == {
        "additionalProperties",
        "enum",
        "not",
        "required",
    }
    assert all("zz-" not in issue.message for issue in issues)


def test_a_wrong_source_reference_is_refused_through_the_emt_reference() -> None:
    """A collateral source entry is checked against the pinned EMT source reference offline."""
    document = _case_dict("accept-open-pdk-g0-original")
    document["pdk_collateral"]["layer_map_ref"]["ref"]["digest"] = "not-a-digest"
    issues = validate_profile(json.dumps(document).encode())
    assert any(issue.pointer == "/pdk_collateral/layer_map_ref/ref/digest" for issue in issues)


def test_plasticity_number_format_structure_and_all_144_combinations() -> None:
    """Plasticity widths directly $ref the vendored design view's number format and check all 144 combinations."""
    schema = json.loads(SCHEMA_PATH.read_bytes())
    bounded = schema["properties"]["on_chip_plasticity"]["oneOf"][1]["properties"]
    nf_ref = {
        "$ref": (
            URI_PREFIX
            + CORE_DESIGN_VIEW_SCHEMA_ID
            + "#/properties/co_design_partitions/items/properties/number_format"
        )
    }
    assert bounded["adaptable_weight_bits"] == nf_ref
    assert bounded["adaptable_state_bits"] == nf_ref
    base = _case_dict("accept-commercial-neuromorphic-g1-plasticity-physical-radiation")
    for signedness in ("signed", "unsigned"):
        for bits in range(1, 9):
            for frac in range(0, 9):
                doc = cast(dict[str, Any], json.loads(json.dumps(base)))
                fmt = {
                    "bits": str(bits),
                    "fractional_bits": str(frac),
                    "signedness": signedness,
                }
                doc["on_chip_plasticity"]["adaptable_weight_bits"] = fmt
                doc["on_chip_plasticity"]["adaptable_state_bits"] = fmt
                expected_valid = (signedness == "unsigned" or bits >= 2) and frac <= bits
                issues = validate_profile(json.dumps(doc).encode())
                assert (issues == ()) is expected_valid


def test_exhaustive_kind_collateral_deployment_and_errata_presence() -> None:
    """Exhaustively check technology_kind against collateral, deployment facts and errata."""
    pdk_base = _case_dict("accept-open-pdk-g0-original")
    fpga_base = _case_dict("accept-fpga-board-bipolar-and-fixed-point")
    sample_collateral = pdk_base["pdk_collateral"]
    sample_deployment = fpga_base["deployment_target_facts"]
    sample_errata = {"status": "clear"}
    kinds = ("process_pdk", "fpga_board", "commercial_neuromorphic_device", "virtual_platform")
    for kind, has_pdk, has_dep, has_err in itertools.product(
        kinds, (False, True), (False, True), (False, True)
    ):
        doc = cast(dict[str, Any], json.loads(json.dumps(fpga_base)))
        doc["technology_kind"] = kind
        doc.pop("pdk_collateral", None)
        doc.pop("deployment_target_facts", None)
        doc.pop("foundry_errata", None)
        if has_pdk:
            doc["pdk_collateral"] = json.loads(json.dumps(sample_collateral))
        if has_dep:
            doc["deployment_target_facts"] = json.loads(json.dumps(sample_deployment))
        if has_err:
            doc["foundry_errata"] = json.loads(json.dumps(sample_errata))
        expected = (
            (has_pdk and has_err)
            if kind == "process_pdk"
            else (not has_pdk and has_dep and (not has_err if kind == "virtual_platform" else True))
        )
        assert (validate_profile(json.dumps(doc).encode()) == ()) is expected


def test_exhaustive_foundry_errata_status_domains_and_notices() -> None:
    """Exhaustively check every errata status against domains and notice references."""
    base = _case_dict("accept-open-pdk-g0-original")
    notice = _case_dict("accept-analogue-pdk-no-cells-present-lef")["foundry_errata"][
        "errata_notice_refs"
    ]
    statuses = (
        "clear",
        "advisory",
        "scoped_invalidation",
        "critical_revoked",
        "unchecked_at_tapeout",
    )
    for status, has_domains, has_notices in itertools.product(
        statuses, (False, True), (False, True)
    ):
        doc = cast(dict[str, Any], json.loads(json.dumps(base)))
        errata: dict[str, Any] = {"status": status}
        if has_domains:
            errata["scoped_invalidation_domains"] = ["timing_lib", "standard_cell_library"]
        if has_notices:
            errata["errata_notice_refs"] = json.loads(json.dumps(notice))
        doc["foundry_errata"] = errata
        expected_domains = status == "scoped_invalidation"
        expected_notices = status in ("advisory", "scoped_invalidation", "critical_revoked")
        expected = (has_domains is expected_domains) and (has_notices is expected_notices)
        assert (validate_profile(json.dumps(doc).encode()) == ()) is expected


def test_exhaustive_pdk_access_enclave_and_tech_lef_rules() -> None:
    """Exhaustively check PDK access class, compartment D, standard cells and tech_lef_ref."""
    open_base = _case_dict("accept-open-pdk-g0-original")
    nda_base = _case_dict("accept-proprietary-nda-pdk-enclave-scoped-errata-aimc")
    cell_entry = open_base["pdk_collateral"]["standard_cell_library_refs"]
    lef_entry = open_base["pdk_collateral"]["tech_lef_ref"]
    for access, compartment_d, has_cells, lef_state in itertools.product(
        ("open_pdk", "proprietary_nda_pdk"),
        (False, True),
        (False, True),
        ("present", "absent", "omitted"),
    ):
        doc = cast(dict[str, Any], json.loads(json.dumps(nda_base if compartment_d else open_base)))
        doc["pdk_collateral"]["pdk_access_class"] = access
        doc["pdk_collateral"]["standard_cell_library_refs"] = (
            json.loads(json.dumps(cell_entry)) if has_cells else []
        )
        if lef_state == "present":
            doc["pdk_collateral"]["tech_lef_ref"] = json.loads(json.dumps(lef_entry))
        elif lef_state == "absent":
            doc["pdk_collateral"]["tech_lef_ref"] = {
                "reason": "no_standard_cells",
                "state": "absent",
            }
        else:
            del doc["pdk_collateral"]["tech_lef_ref"]
        expected = (
            (access != "proprietary_nda_pdk" or compartment_d)
            and lef_state != "omitted"
            and (not has_cells or lef_state == "present")
        )
        assert (validate_profile(json.dumps(doc).encode()) == ()) is expected


def test_exhaustive_macro_kind_envelope_and_self_test_space() -> None:
    """Exhaustively check all 7 macro kinds against conductance envelope and self-test."""
    open_base = _case_dict("accept-open-pdk-g0-original")
    nda_base = _case_dict("accept-proprietary-nda-pdk-enclave-scoped-errata-aimc")
    sample_env = nda_base["memory_and_nvm_macros"][0]["aimc_conductance_envelope"]
    sample_bist = open_base["memory_and_nvm_macros"][0]["self_test_and_repair"]
    sample_refs = open_base["memory_and_nvm_macros"][0]["collateral_refs"]
    sram_kinds = ("dffram", "openram", "sram22", "vendor_sram")
    nvm_kinds = ("nvm_1t1r_rram", "nvm_1t1r_fefet", "nvm_1t1r_mtj")
    for kind, has_env, has_bist in itertools.product(
        (*sram_kinds, *nvm_kinds), (False, True), (False, True)
    ):
        doc = cast(dict[str, Any], json.loads(json.dumps(open_base)))
        macro: dict[str, Any] = {
            "collateral_refs": json.loads(json.dumps(sample_refs)),
            "macro_id": "macro_probe_0",
            "macro_kind": kind,
        }
        if has_env:
            macro["aimc_conductance_envelope"] = json.loads(json.dumps(sample_env))
        if has_bist:
            macro["self_test_and_repair"] = json.loads(json.dumps(sample_bist))
        doc["memory_and_nvm_macros"] = [macro]
        expected = (has_env and not has_bist) if kind in nvm_kinds else (not has_env)
        assert (validate_profile(json.dumps(doc).encode()) == ()) is expected


def test_exhaustive_randomness_sources_witness_and_generation_space() -> None:
    """Exhaustively check non-empty randomness source subsets against witness and generation."""
    g0_base = _case_dict("accept-fpga-board-bipolar-and-fixed-point")
    g1_base = _case_dict("accept-commercial-neuromorphic-g1-plasticity-physical-radiation")
    witness = g1_base["deployment_target_facts"]["bipolar_encodings"][0]["randomness_witness_ref"]
    sources_all = ("lfsr", "sobol", "physical")
    subsets = [list(combo) for r in range(1, 4) for combo in itertools.combinations(sources_all, r)]
    for sources, has_witness, gen in itertools.product(
        subsets, (False, True), ("g0_predicted", "g1_measured_silicon")
    ):
        doc = cast(
            dict[str, Any],
            json.loads(json.dumps(g1_base if gen == "g1_measured_silicon" else g0_base)),
        )
        entry: dict[str, Any] = {
            "encoding": "stochastic_bipolar",
            "randomness_sources": sources,
            "supported_bitstream_lengths": ["64"],
        }
        if has_witness:
            entry["randomness_witness_ref"] = json.loads(json.dumps(witness))
        doc["deployment_target_facts"]["bipolar_encodings"] = [entry]
        has_physical = "physical" in sources
        expected = (has_witness is has_physical) and (
            not has_physical or gen == "g1_measured_silicon"
        )
        assert (validate_profile(json.dumps(doc).encode()) == ()) is expected


def test_exhaustive_generation_lineage_and_measurement_space() -> None:
    """Exhaustively check capability_generation against lineage and silicon_measurement_refs."""
    g1_base = _case_dict("accept-commercial-neuromorphic-g1-plasticity-physical-radiation")
    pred = g1_base["envelope"]["kind"]["predecessor_ref"]
    meas = g1_base["silicon_measurement_refs"]
    for gen, lineage, has_meas in itertools.product(
        ("g0_predicted", "g1_measured_silicon"),
        ("original", "successor", "migration_successor"),
        (False, True),
    ):
        doc = cast(dict[str, Any], json.loads(json.dumps(g1_base)))
        doc["deployment_target_facts"]["bipolar_encodings"] = []
        doc["capability_generation"] = gen
        kind_obj: dict[str, Any] = {
            "lineage": lineage,
            "record_kind": "circuit_technology.technology_profile",
        }
        if lineage != "original":
            kind_obj["predecessor_ref"] = json.loads(json.dumps(pred))
        doc["envelope"]["kind"] = kind_obj
        if has_meas:
            doc["silicon_measurement_refs"] = json.loads(json.dumps(meas))
        else:
            doc.pop("silicon_measurement_refs", None)
        expected = (
            (lineage == "successor" and has_meas)
            if gen == "g1_measured_silicon"
            else (lineage in ("original", "successor") and not has_meas)
        )
        assert (validate_profile(json.dumps(doc).encode()) == ()) is expected


_UNSAFE = "an integer outside the IEEE 754 safe range"


@pytest.mark.parametrize(
    ("data", "keyword", "message"),
    [
        (b"\xff", "json", "the bytes are not UTF-8"),
        (b"\xed\xa0\x80", "json", "the bytes are not UTF-8"),
        (b"{", "json", "the bytes are not exactly one JSON value"),
        (b"\xef\xbb\xbf{}", "json", "the bytes are not exactly one JSON value"),
        (b'{"a": 1, "a": 2}', "json", "an object member name repeats"),
        (b'{"a": NaN}', "json", "NaN and Infinity are not JSON"),
        (b'{"a": -Infinity}', "json", "NaN and Infinity are not JSON"),
        (b'{"a": "\\ud800"}', "json", "a string holds a lone surrogate"),
        (b'{"\\udc00": 1}', "json", "a string holds a lone surrogate"),
        (b'{"a": 9007199254740992}', "limit", _UNSAFE),
        (b'{"a": -9007199254740992}', "limit", _UNSAFE),
        (b"1" + b"0" * 5000, "limit", _UNSAFE),
        (b'{"a": 1e400}', "limit", "a number outside the binary64 range"),
        (b'{"a": -1e400}', "limit", "a number outside the binary64 range"),
        (b"[" * 70 + b"]" * 70, "limit", "nesting deeper than 64"),
        (b"[" * MAX_BYTES, "limit", "nesting too deep to parse"),
    ],
    ids=[
        "not-utf8",
        "encoded-surrogate",
        "truncated",
        "byte-order-mark",
        "repeated-member",
        "nan",
        "negative-infinity",
        "lone-surrogate-value",
        "lone-surrogate-name",
        "above-safe",
        "below-safe",
        "beyond-conversion",
        "overflow",
        "negative-overflow",
        "too-deep",
        "beyond-parser-depth",
    ],
)
def test_input_the_schema_cannot_see_is_one_authored_root_issue(
    data: bytes, keyword: str, message: str
) -> None:
    """Input that is not strict, bounded JSON is one root issue in authored words; nothing raises.

    Parameters
    ----------
    data : bytes
        The refused input.
    keyword : str
        The expected keyword, ``json`` or ``limit``.
    message : str
        The expected authored message.
    """
    assert validate_profile(data) == (SchemaIssue("", keyword, message),)


def test_values_within_the_bounds_reach_schema_validation() -> None:
    """Booleans, null, the safe integer limits and finite numbers raise no json or limit issue."""
    data = b'{"a": true, "b": 9007199254740991, "c": -9007199254740991, "d": 1.5e300, "e": null}'
    issues = validate_profile(data)
    assert issues
    assert all(issue.keyword not in ("json", "limit") for issue in issues)


@pytest.mark.parametrize(
    ("max_bytes", "max_depth"),
    [(0, 1), (MAX_BYTES + 1, 1), (1, 0), (1, MAX_DEPTH + 1)],
    ids=["no-bytes", "more-bytes", "no-depth", "more-depth"],
)
def test_the_bounds_may_only_be_tightened(max_bytes: int, max_depth: int) -> None:
    """A bound that is not positive or that loosens the default is a programming error.

    Parameters
    ----------
    max_bytes : int
        The byte bound passed.
    max_depth : int
        The depth bound passed.
    """
    with pytest.raises(ValueError, match="only be tightened"):
        validate_profile(b"{}", max_bytes=max_bytes, max_depth=max_depth)


@pytest.mark.parametrize(("max_bytes", "max_depth"), [(True, 1), (1, True)], ids=["bytes", "depth"])
def test_a_boolean_bound_is_refused(max_bytes: int, max_depth: int) -> None:
    """A boolean is not a bound, although Python counts it as an integer.

    Parameters
    ----------
    max_bytes : int
        The byte bound under test.
    max_depth : int
        The depth bound under test.
    """
    with pytest.raises(ValueError, match="only be tightened"):
        validate(SCHEMA_ID, b"{}", max_bytes=max_bytes, max_depth=max_depth)


def test_a_tightened_depth_applies() -> None:
    """A caller may lower the depth bound."""
    assert validate_profile(b"[[1]]", max_depth=2) == (
        SchemaIssue("", "limit", "nesting deeper than 2"),
    )


def test_an_oversized_record_is_refused_before_parsing() -> None:
    """A record above the byte bound is refused without being parsed."""
    assert validate_profile(b"{}", max_bytes=1) == (SchemaIssue("", "limit", "more than 1 bytes"),)


def _copied_root(tmp_path: Path) -> Path:
    """Copy every pinned schema file of the table into a private repository root.

    Parameters
    ----------
    tmp_path : Path
        The private directory.

    Returns
    -------
    Path
        The copied root.
    """
    root = tmp_path / "root"
    for entry in SCHEMA_TABLE.values():
        (root / entry.relative).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / entry.relative, root / entry.relative)
    return root


def test_an_exact_copy_of_the_schemas_validates_the_same(tmp_path: Path) -> None:
    """A root holding byte-identical copies admits the same profile.

    Parameters
    ----------
    tmp_path : Path
        Holds the copied root.
    """
    assert validate_profile(_case("accept-open-pdk-g0-original"), root=_copied_root(tmp_path)) == ()


def test_a_changed_pinned_schema_is_unavailable(tmp_path: Path) -> None:
    """A copy of the profile schema with one changed byte is refused before validation.

    Parameters
    ----------
    tmp_path : Path
        Holds the copied root with the changed schema.
    """
    root = _copied_root(tmp_path)
    (root / SCHEMA_RELATIVE).write_bytes(SCHEMA_PATH.read_bytes() + b"\n")
    with pytest.raises(SchemaUnavailableError, match="differs from its pinned digest"):
        validate_profile(_case("accept-open-pdk-g0-original"), root=root)


def test_a_missing_pinned_schema_is_unavailable(tmp_path: Path) -> None:
    """A schema file that cannot be read is unavailable.

    Parameters
    ----------
    tmp_path : Path
        A directory without the file.
    """
    with pytest.raises(SchemaUnavailableError, match="cannot be read"):
        pinned_bytes(tmp_path / "absent.json", SCHEMA_SHA256)


@pytest.mark.parametrize(
    "schema_id",
    [
        CORE_ENVELOPE_SCHEMA_ID,
        CORE_ENTITY_REF_SCHEMA_ID,
        CORE_DESIGN_VIEW_SCHEMA_ID,
        CORE_OPERATION_PROFILE_SCHEMA_ID,
        EMT_SCHEMA_ID,
        "circuit_technology.unknown.v1",
    ],
)
def test_an_unhosted_schema_id_is_a_programming_error(schema_id: str) -> None:
    """Validation refuses an id the repository does not host, every vendor copy included.

    Parameters
    ----------
    schema_id : str
        An id outside ``HOSTED_SCHEMA_IDS``.
    """
    with pytest.raises(ValueError, match="not hosted here"):
        validate(schema_id, b"{}")


@pytest.mark.parametrize(
    "content", [b'{"$id": "urn:gotm:schema:other.v1"}', b"true"], ids=["other-id", "not-object"]
)
def test_a_pinned_schema_that_does_not_name_itself_is_unavailable(
    content: bytes, tmp_path: Path
) -> None:
    """A table entry whose pinned bytes carry another id, or no object, cannot be used.

    Parameters
    ----------
    content : bytes
        The pinned bytes of the stand-in entry.
    tmp_path : Path
        Holds the copied root.
    """
    root = _copied_root(tmp_path)
    stand_in = Path("schemas") / "stand_in.schema.json"
    (root / stand_in).write_bytes(content)
    table = dict(SCHEMA_TABLE)
    table["stand_in.v1"] = PinnedSchema(
        stand_in, hashlib.sha256(content).hexdigest(), (), vendor=True
    )
    with pytest.raises(SchemaUnavailableError, match="does not carry its own schema id"):
        validate(SCHEMA_ID, b"{}", root=root, table=table)


def _run(arguments: list[str], root: Path | None = None) -> tuple[int, str]:
    """Run the command line and capture its output.

    Parameters
    ----------
    arguments : list[str]
        The command-line arguments.
    root : Path | None
        Another repository root, or None for this repository.

    Returns
    -------
    tuple[int, str]
        The exit status and the printed output.
    """
    out = io.StringIO()
    status = main(arguments, stdout=out) if root is None else main(arguments, stdout=out, root=root)
    printed = out.getvalue()
    assert printed.endswith("\n") and printed.count("\n") == 1
    canonical = json.dumps(json.loads(printed), sort_keys=True, separators=(",", ":"))
    assert printed == canonical + "\n"
    return status, printed


def test_the_command_line_reports_a_valid_record(tmp_path: Path) -> None:
    """A valid record exits 0 with canonical JSON naming no issue.

    Parameters
    ----------
    tmp_path : Path
        Holds the record file.
    """
    record_file = tmp_path / "profile.json"
    record_file.write_bytes(_case("accept-open-pdk-g0-original"))
    status, output = _run([SCHEMA_ID, str(record_file)])
    assert status == EXIT_VALID
    assert json.loads(output) == {"issues": [], "schema_id": SCHEMA_ID, "valid": True}


def test_the_command_line_reports_an_invalid_record(tmp_path: Path) -> None:
    """An invalid record exits 1 and lists its located issues.

    Parameters
    ----------
    tmp_path : Path
        Holds the record file.
    """
    record_file = tmp_path / "profile.json"
    record_file.write_bytes(_case("refuse-pdk-without-collateral"))
    status, output = _run([SCHEMA_ID, str(record_file)])
    assert status == EXIT_INVALID
    outcome = json.loads(output)
    assert outcome["valid"] is False
    assert outcome["issues"] == [
        {"keyword": "required", "message": 'lacks "pdk_collateral"', "pointer": ""}
    ]


def test_the_command_line_refuses_nesting_beyond_the_parser_as_invalid(tmp_path: Path) -> None:
    """Input nested beyond what the parser can follow exits 1 with one limit issue, not a crash.

    Parameters
    ----------
    tmp_path : Path
        Holds the record file.
    """
    record_file = tmp_path / "profile.json"
    record_file.write_bytes(b"[" * MAX_BYTES)
    status, output = _run([SCHEMA_ID, str(record_file)])
    assert status == EXIT_INVALID
    assert json.loads(output)["issues"] == [
        {"keyword": "limit", "message": "nesting too deep to parse", "pointer": ""}
    ]


@pytest.mark.parametrize(
    "arguments",
    [
        [],
        ["-h"],
        [SCHEMA_ID, "profile.json", "extra"],
        ["other.schema.v1", "profile.json"],
        [EMT_SCHEMA_ID, "profile.json"],
        [CORE_ENVELOPE_SCHEMA_ID, "profile.json"],
        [SCHEMA_ID, "absent.json"],
    ],
    ids=[
        "no-arguments",
        "no-help",
        "extra-argument",
        "unknown-schema",
        "vendor-emt-schema",
        "vendor-envelope-schema",
        "unreadable-file",
    ],
)
def test_the_command_line_refuses_a_usage_error(arguments: list[str], tmp_path: Path) -> None:
    """Missing or extra arguments, help, an unhosted schema id or an unreadable file exit 2.

    Parameters
    ----------
    arguments : list[str]
        The arguments, relative to a private directory.
    tmp_path : Path
        The private directory.
    """
    located = [str(tmp_path / a) if a.endswith(".json") else a for a in arguments]
    status, output = _run(located)
    assert status == EXIT_USAGE
    assert json.loads(output)["error"] in {
        "usage: technology_schemas.py SCHEMA_ID FILE",
        "unknown schema id",
        "the record file cannot be read",
    }


def test_the_command_line_reports_an_unavailable_vendor_schema(tmp_path: Path) -> None:
    """A changed vendor EMT manifest copy exits 3.

    Parameters
    ----------
    tmp_path : Path
        Holds the copied root with the changed vendor copy, and the record.
    """
    root = _copied_root(tmp_path)
    emt = root / EMT_SCHEMA_RELATIVE
    emt.write_bytes(emt.read_bytes().replace(b"claims", b"claimz", 1))
    record_file = tmp_path / "profile.json"
    record_file.write_bytes(_case("accept-open-pdk-g0-original"))
    status, output = _run([SCHEMA_ID, str(record_file)], root=root)
    assert status == EXIT_UNAVAILABLE
    assert "pinned digest" in json.loads(output)["error"]


def test_the_tool_runs_as_a_program(tmp_path: Path) -> None:
    """Run as a program, the tool validates a profile file and exits with its status.

    Parameters
    ----------
    tmp_path : Path
        Holds the record file.
    """
    record_file = tmp_path / "profile.json"
    record_file.write_bytes(_case("accept-open-pdk-g0-original"))
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "coverage",
            "run",
            "--branch",
            "--parallel-mode",
            "--source=tools",
            str(Path(__file__).resolve().parents[1] / "tools" / "technology_schemas.py"),
            SCHEMA_ID,
            str(record_file),
        ],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert result.returncode == EXIT_VALID, result.stderr
    assert json.loads(result.stdout)["valid"] is True


def test_the_command_line_stops_reading_one_byte_beyond_the_bound(tmp_path: Path) -> None:
    """The command line reads at most one byte beyond the bound and does not wait for the end.

    A writer sends one byte more than the bound through a named pipe and keeps it open; a reader
    that waited for the end of the stream would block until the writer is released.

    Parameters
    ----------
    tmp_path : Path
        Holds the named pipe.
    """
    pipe = tmp_path / "record.json"
    os.mkfifo(pipe)
    release = threading.Event()
    wrote = threading.Event()

    def write_and_hold() -> None:
        """Write one byte beyond the bound, then hold the pipe open until released."""
        with pipe.open("wb") as stream:
            stream.write(b" " * (MAX_BYTES + 1))
            stream.flush()
            wrote.set()
            release.wait(60)

    writer = threading.Thread(target=write_and_hold)
    writer.start()
    out = io.StringIO()
    statuses: list[int] = []
    reader = threading.Thread(
        target=lambda: statuses.append(main([SCHEMA_ID, str(pipe)], stdout=out))
    )
    reader.start()
    try:
        reader.join(10)
        stopped_reading = not reader.is_alive()
    finally:
        release.set()
        reader.join()
        writer.join()
    assert stopped_reading
    assert wrote.is_set()
    assert statuses == [EXIT_INVALID]
    assert json.loads(out.getvalue())["issues"] == [
        {"keyword": "limit", "message": f"more than {MAX_BYTES} bytes", "pointer": ""}
    ]


FACILITY_SCHEMA_ID = "circuit_technology.facility_readiness_record.v1"
FACILITY_SCHEMA_PATH = ROOT / SCHEMA_TABLE[FACILITY_SCHEMA_ID].relative
validate_facility = partial(validate, FACILITY_SCHEMA_ID)
FACILITY_GOLDEN = Path(__file__).parent / "fixtures" / f"{FACILITY_SCHEMA_ID}.golden_cases.json"
FACILITY_CASES = json.loads(FACILITY_GOLDEN.read_text(encoding="utf-8"))["cases"]
FACILITY_EXPECTED: dict[str, tuple[SchemaIssue, ...]] = {
    case["case_id"]: tuple(SchemaIssue(**issue) for issue in case["expected_issues"])
    for case in FACILITY_CASES
}


def _facility_case_dict(case_id: str) -> dict[str, Any]:
    """Return an independent JSON copy of one facility-readiness golden case.

    Parameters
    ----------
    case_id : str
        The case's identifier in the facility-readiness golden cases.

    Returns
    -------
    dict[str, Any]
        A fresh copy of the case input.
    """
    case = next(case for case in FACILITY_CASES if case["case_id"] == case_id)
    return cast(dict[str, Any], json.loads(json.dumps(case["input"])))


def test_the_facility_readiness_cases_admit_eight_forms_and_refuse_thirty_five() -> None:
    """Every facility-readiness refusal names its rule, and case identifiers are unique."""
    outcomes = [case["expected_schema"] for case in FACILITY_CASES]
    assert (outcomes.count("accept"), outcomes.count("refuse")) == (8, 35)
    assert len({case["case_id"] for case in FACILITY_CASES}) == len(FACILITY_CASES)
    assert all(case["rule"] for case in FACILITY_CASES)
    for case in FACILITY_CASES:
        assert (FACILITY_EXPECTED[case["case_id"]] == ()) is (case["expected_schema"] == "accept")


@pytest.mark.parametrize("case", FACILITY_CASES, ids=[case["case_id"] for case in FACILITY_CASES])
def test_each_facility_readiness_case_yields_exactly_its_expected_issues(
    case: dict[str, object],
) -> None:
    """An admitted facility readiness record gives no issue; a refused one gives its exact issues.

    Parameters
    ----------
    case : dict[str, object]
        One golden case and its expected schema outcome.
    """
    case_id = str(case["case_id"])
    issues = validate_facility(json.dumps(_facility_case_dict(case_id)).encode())
    assert issues == FACILITY_EXPECTED[case_id]
    assert (issues == ()) is (case["expected_schema"] == "accept")


def test_facility_readiness_reuses_operation_kind_and_utc_by_reference() -> None:
    """Facility readiness directly $refs the vendored operation profile and envelope UTC syntax."""
    schema = json.loads(FACILITY_SCHEMA_PATH.read_bytes())
    utc_ref = {
        "$ref": URI_PREFIX
        + CORE_ENVELOPE_SCHEMA_ID
        + "#/properties/created_at_with_quality/properties/utc"
    }
    op_ref = {
        "$ref": URI_PREFIX
        + CORE_OPERATION_PROFILE_SCHEMA_ID
        + "#/properties/capability/properties/operation_kind"
    }
    assert schema["properties"]["valid_from_utc"] == utc_ref
    assert schema["properties"]["valid_until_utc"] == utc_ref
    cond_props = schema["properties"]["required_conditions"]["items"]["properties"]
    assert cond_props["calibration_valid_until_utc"] == utc_ref
    assert cond_props["scoped_operation_kinds"]["items"] == op_ref


def test_exhaustive_facility_kind_mandatory_domain_and_status_space() -> None:
    """Exhaustively check every single and mixed facility kind against mandatory domains."""
    bases = {
        "cryogenic_bay": (
            _facility_case_dict("accept-cryogenic-bay-ready"),
            ("cryogenic_odh_monitor", "cryogenic_pressure_relief"),
        ),
        "wet_bench": (
            _facility_case_dict("accept-wet-bench-ready"),
            ("wet_bench_scrubber_delta_p", "toxic_gas_monitoring_interlock"),
        ),
        "electronics_bench": (
            _facility_case_dict("accept-electronics-bench-ready-no-contamination"),
            ("esd_continuous_monitor",),
        ),
        "laser_bay": (
            _facility_case_dict("accept-laser-bay-degraded-scoped-block"),
            ("laser_class_3b_4_interlock",),
        ),
        "cleanroom_cell": (
            _facility_case_dict("accept-cleanroom-cell-ready"),
            ("cleanroom_iso_class",),
        ),
    }
    ambient = _facility_case_dict("accept-cleanroom-cell-ready")["required_conditions"][1]
    ambient["condition_id"] = "ambient_probe_extra"
    for kind, (base, domains) in bases.items():
        for target_domain in domains:
            for mode in ("satisfied", "not_applicable", "omitted"):
                doc = cast(dict[str, Any], json.loads(json.dumps(base)))
                doc["readiness_status"] = "ready"
                doc["required_conditions"] = [
                    c for c in doc["required_conditions"] if c["condition_status"] == "satisfied"
                ]
                doc["required_conditions"].append(json.loads(json.dumps(ambient)))
                if mode == "omitted":
                    doc["required_conditions"] = [
                        c
                        for c in doc["required_conditions"]
                        if c["condition_domain"] != target_domain
                    ]
                elif mode == "not_applicable":
                    for cond in doc["required_conditions"]:
                        if cond["condition_domain"] == target_domain:
                            cond["condition_status"] = "not_applicable"
                            cond.pop("calibration_valid_until_utc", None)
                expected = mode == "satisfied"
                assert (validate_facility(json.dumps(doc).encode()) == ()) is expected
                mixed = cast(dict[str, Any], json.loads(json.dumps(doc)))
                mixed["facility_kind"] = "mixed_laboratory"
                mixed["component_kinds"] = [kind]
                assert (validate_facility(json.dumps(mixed).encode()) == ()) is expected


def test_exhaustive_facility_status_calibration_and_observations_space() -> None:
    """Exhaustively check condition_status against calibration deadline and observations_refs."""
    base = _facility_case_dict("accept-electronics-bench-not-ready-unconfirmed")
    obs = _facility_case_dict("accept-electronics-bench-ready-no-contamination")[
        "observations_refs"
    ]
    ambient = _facility_case_dict("accept-cleanroom-cell-ready")["required_conditions"][1]
    ambient["condition_id"] = "ambient_probe_extra"
    statuses = ("satisfied", "missing_or_expired", "interlock_tripped", "not_applicable")
    for status, has_cal, has_obs in itertools.product(statuses, (False, True), (False, True)):
        doc = cast(dict[str, Any], json.loads(json.dumps(base)))
        cond = cast(dict[str, Any], json.loads(json.dumps(ambient)))
        cond["condition_status"] = status
        if has_cal:
            cond["calibration_valid_until_utc"] = "2027-05-01T00:00:00Z"
        else:
            cond.pop("calibration_valid_until_utc", None)
        doc["required_conditions"].append(cond)
        doc["observations_refs"] = json.loads(json.dumps(obs)) if has_obs else []
        expected_cal = (
            has_cal
            if status == "satisfied"
            else (not has_cal if status == "not_applicable" else True)
        )
        expected_obs = has_obs if status == "satisfied" else True
        assert (validate_facility(json.dumps(doc).encode()) == ()) is (
            expected_cal and expected_obs
        )


def test_exhaustive_facility_readiness_confirmation_and_lineage_space() -> None:
    """Exhaustively check readiness_status against conditions, confirmation and lineage."""
    ready_base = _facility_case_dict("accept-electronics-bench-ready-no-contamination")
    pred = _facility_case_dict("accept-cleanroom-cell-revoked-successor")["envelope"]["kind"][
        "predecessor_ref"
    ]
    conf = ready_base["operator_confirmation_ref"]
    readiness_values = ("ready", "degraded_scoped_block", "not_ready", "revoked")
    compositions = ("all_satisfied", "mixed", "all_tripped")
    for readiness, comp, confirmed, lineage in itertools.product(
        readiness_values, compositions, (False, True), ("original", "successor")
    ):
        doc = cast(dict[str, Any], json.loads(json.dumps(ready_base)))
        doc["readiness_status"] = readiness
        if comp == "mixed":
            doc["required_conditions"][1]["condition_status"] = "interlock_tripped"
        elif comp == "all_tripped":
            doc["required_conditions"][0]["condition_status"] = "interlock_tripped"
            doc["required_conditions"][1]["condition_status"] = "interlock_tripped"
        doc["operator_confirmation_ref"] = (
            json.loads(json.dumps(conf))
            if confirmed
            else {"reason": "not_confirmed_not_ready", "state": "absent"}
        )
        kind_obj: dict[str, Any] = {
            "lineage": lineage,
            "record_kind": "circuit_technology.facility_readiness_record",
        }
        if lineage == "successor":
            kind_obj["predecessor_ref"] = json.loads(json.dumps(pred))
        doc["envelope"]["kind"] = kind_obj
        expected_comp = (
            comp == "all_satisfied"
            if readiness == "ready"
            else (comp == "mixed" if readiness == "degraded_scoped_block" else True)
        )
        expected_conf = confirmed if readiness in ("ready", "degraded_scoped_block") else True
        expected_lin = lineage == "successor" if readiness == "revoked" else True
        expected = expected_comp and expected_conf and expected_lin
        assert (validate_facility(json.dumps(doc).encode()) == ()) is expected


def test_exhaustive_facility_contamination_by_kind_and_mixed_components() -> None:
    """Exhaustively check contamination_compatibility_ref presence across all facility kinds."""
    samples = [
        ("cleanroom_cell", _facility_case_dict("accept-cleanroom-cell-ready"), True),
        ("wet_bench", _facility_case_dict("accept-wet-bench-ready"), True),
        (
            "electronics_bench",
            _facility_case_dict("accept-electronics-bench-ready-no-contamination"),
            False,
        ),
        ("cryogenic_bay", _facility_case_dict("accept-cryogenic-bay-ready"), False),
        ("laser_bay", _facility_case_dict("accept-laser-bay-degraded-scoped-block"), False),
        (
            "mixed_with_wet_bench",
            _facility_case_dict("accept-mixed-laboratory-ready-multi-component"),
            True,
        ),
    ]
    mixed_no_contam = _facility_case_dict("accept-cryogenic-bay-ready")
    mixed_no_contam["facility_kind"] = "mixed_laboratory"
    mixed_no_contam["component_kinds"] = ["cryogenic_bay"]
    samples.append(("mixed_cryo_only", mixed_no_contam, False))
    present_ref = _facility_case_dict("accept-cleanroom-cell-ready")[
        "contamination_compatibility_ref"
    ]
    for _label, base, required_present in samples:
        for is_present in (False, True):
            doc = cast(dict[str, Any], json.loads(json.dumps(base)))
            doc["contamination_compatibility_ref"] = (
                json.loads(json.dumps(present_ref))
                if is_present
                else {"reason": "no_contamination_sensitive_process", "state": "absent"}
            )
            expected = is_present if required_present else True
            assert (validate_facility(json.dumps(doc).encode()) == ()) is expected


BINDING_SCHEMA_ID = "circuit_technology.leaf_cell_binding_map.v1"
BINDING_SCHEMA_PATH = ROOT / SCHEMA_TABLE[BINDING_SCHEMA_ID].relative
validate_binding = partial(validate, BINDING_SCHEMA_ID)
BINDING_GOLDEN = Path(__file__).parent / "fixtures" / f"{BINDING_SCHEMA_ID}.golden_cases.json"
BINDING_CASES = json.loads(BINDING_GOLDEN.read_text(encoding="utf-8"))["cases"]
BINDING_EXPECTED: dict[str, tuple[SchemaIssue, ...]] = {
    case["case_id"]: tuple(SchemaIssue(**issue) for issue in case["expected_issues"])
    for case in BINDING_CASES
}


def _binding_case_dict(case_id: str) -> dict[str, Any]:
    """Return an independent JSON copy of one leaf-cell-binding-map golden case.

    Parameters
    ----------
    case_id : str
        The case's identifier in the leaf-cell-binding-map golden cases.

    Returns
    -------
    dict[str, Any]
        A fresh copy of the case input.
    """
    case = next(case for case in BINDING_CASES if case["case_id"] == case_id)
    return cast(dict[str, Any], json.loads(json.dumps(case["input"])))


def test_the_binding_map_cases_admit_four_forms_and_refuse_forty_two() -> None:
    """Every binding-map refusal names its rule, and case identifiers are unique."""
    outcomes = [case["expected_schema"] for case in BINDING_CASES]
    assert (outcomes.count("accept"), outcomes.count("refuse")) == (4, 42)
    assert len({case["case_id"] for case in BINDING_CASES}) == len(BINDING_CASES)
    assert all(case["rule"] for case in BINDING_CASES)
    for case in BINDING_CASES:
        assert (BINDING_EXPECTED[case["case_id"]] == ()) is (case["expected_schema"] == "accept")


@pytest.mark.parametrize("case", BINDING_CASES, ids=[case["case_id"] for case in BINDING_CASES])
def test_each_binding_map_case_yields_exactly_its_expected_issues(
    case: dict[str, object],
) -> None:
    """An admitted binding map gives no issue; a refused one gives its exact issues.

    Parameters
    ----------
    case : dict[str, object]
        One golden case and its expected schema outcome.
    """
    case_id = str(case["case_id"])
    issues = validate_binding(json.dumps(_binding_case_dict(case_id)).encode())
    assert issues == BINDING_EXPECTED[case_id]
    assert (issues == ()) is (case["expected_schema"] == "accept")


def test_binding_map_reuses_technology_kind_by_reference() -> None:
    """The binding map reuses the hosted technology profile's technology_kind directly by $ref."""
    schema = json.loads(BINDING_SCHEMA_PATH.read_bytes())
    assert schema["properties"]["technology_kind"] == {
        "$ref": URI_PREFIX + SCHEMA_ID + "#/properties/technology_kind"
    }


def test_exhaustive_binding_family_class_obligation_and_mode_space() -> None:
    """Exhaustively check all 672 family x class x obligation x mode combinations."""
    base = _binding_case_dict("accept-fpga-board-with-physical-stand-ins")
    sample_native = base["bindings"][0]["implementation"]
    sample_standin = base["bindings"][6]["implementation"]
    sample_meta = base["bindings"][4]["metastability_params"]
    class_families = {
        "l_digital": (
            "sram_1rw_masked",
            "regfile_2r1w",
            "trace_sink",
            "mask_boot_rom",
            "tmr_voter_or_register",
        ),
        "l_clocking": ("clk_gate", "glitch_free_clk_mux", "dynamic_clk_divider"),
        "l_cdc": ("cdc_synchroniser", "reset_sync"),
        "l_physical": (
            "io_pad_and_pll",
            "physical_entropy_source",
            "nvm_1t1r_macro",
            "memory_phy",
        ),
    }
    family_to_class = {fam: cls for cls, fams in class_families.items() for fam in fams}
    obligations = (
        "formal_eqy",
        "vendor_flow_only",
        "structural_clock_check",
        "structural_and_formal_cdc_check",
        "physical_native_characterisation",
        "non_equivalent_stand_in_substitution",
    )
    for fam, cls, ob, mode in itertools.product(
        family_to_class, class_families, obligations, ("native_cell", "non_equivalent_stand_in")
    ):
        doc = cast(dict[str, Any], json.loads(json.dumps(base)))
        entry: dict[str, Any] = {
            "abstract_primitive_name": "prim_probe_cell",
            "binding_id": "bind_probe_cell",
            "implementation": json.loads(
                json.dumps(sample_native if mode == "native_cell" else sample_standin)
            ),
            "leaf_family": fam,
            "leaf_proof_class": cls,
            "proof_obligation": ob,
        }
        if fam == "io_pad_and_pll":
            entry["io_role"] = "pad"
        if fam == "tmr_voter_or_register":
            entry["synthesis_preserve_dont_touch"] = True
        if fam in class_families["l_cdc"]:
            entry["metastability_params"] = json.loads(json.dumps(sample_meta))
        doc["bindings"].append(entry)
        expected_class = cls == family_to_class[fam]
        expected_ob = (
            ob in ("formal_eqy", "vendor_flow_only")
            if cls == "l_digital"
            else (
                ob == "structural_clock_check"
                if cls == "l_clocking"
                else (
                    ob == "structural_and_formal_cdc_check"
                    if cls == "l_cdc"
                    else (
                        ob == "non_equivalent_stand_in_substitution"
                        if mode == "non_equivalent_stand_in"
                        else ob == "physical_native_characterisation"
                    )
                )
            )
        )
        expected_mode = True if cls == "l_physical" else (mode == "native_cell")
        expected = expected_class and expected_ob and expected_mode
        assert (validate_binding(json.dumps(doc).encode()) == ()) is expected


def test_exhaustive_binding_target_kind_board_ref_and_stand_in_space() -> None:
    """Exhaustively check technology_kind against board_profile_ref and stand-in presence."""
    base = _binding_case_dict("accept-commercial-neuromorphic-successor")
    board_ref = _binding_case_dict("accept-fpga-board-with-physical-stand-ins")["board_profile_ref"]
    stand_in_entry = _binding_case_dict("accept-fpga-board-with-physical-stand-ins")["bindings"][6]
    kinds = ("process_pdk", "fpga_board", "commercial_neuromorphic_device", "virtual_platform")
    for kind, has_board, has_standin in itertools.product(kinds, (False, True), (False, True)):
        doc = cast(dict[str, Any], json.loads(json.dumps(base)))
        doc["technology_kind"] = kind
        if has_board:
            doc["board_profile_ref"] = json.loads(json.dumps(board_ref))
        if has_standin:
            doc["bindings"].append(json.loads(json.dumps(stand_in_entry)))
        expected = (has_board is (kind == "fpga_board")) and (
            not has_standin or kind != "process_pdk"
        )
        assert (validate_binding(json.dumps(doc).encode()) == ()) is expected


def test_exhaustive_binding_io_role_and_pll_interface_space() -> None:
    """Exhaustively check io_role and pll_interface on io_pad_and_pll and non-IO leaves."""
    base = _binding_case_dict("accept-asic-pdk-full-native")
    sample_pll = base["bindings"][5]["pll_interface"]
    for is_io, role, has_pll in itertools.product(
        (False, True), (None, "pad", "pll"), (False, True)
    ):
        doc = cast(dict[str, Any], json.loads(json.dumps(base)))
        entry = doc["bindings"][6 if is_io else 0]
        entry.pop("io_role", None)
        entry.pop("pll_interface", None)
        if role is not None:
            entry["io_role"] = role
        if has_pll:
            entry["pll_interface"] = json.loads(json.dumps(sample_pll))
        expected = (
            ((role == "pll" and has_pll) or (role == "pad" and not has_pll))
            if is_io
            else (role is None and not has_pll)
        )
        assert (validate_binding(json.dumps(doc).encode()) == ()) is expected


def test_exhaustive_binding_family_dont_touch_and_metastability_space() -> None:
    """Exhaustively check all 14 families against synthesis_preserve_dont_touch and metastability."""
    base = _binding_case_dict("accept-asic-pdk-full-native")
    sample_meta = base["bindings"][11]["metastability_params"]
    cdc_fams = {"cdc_synchroniser", "reset_sync"}
    dont_touch_allowed = {
        "tmr_voter_or_register",
        "clk_gate",
        "glitch_free_clk_mux",
        "dynamic_clk_divider",
        "cdc_synchroniser",
        "reset_sync",
    }
    by_family: dict[str, dict[str, Any]] = {}
    for item in base["bindings"]:
        by_family.setdefault(item["leaf_family"], item)
    for fam, has_dt, has_meta in itertools.product(by_family, (False, True), (False, True)):
        doc = cast(dict[str, Any], json.loads(json.dumps(base)))
        probe = cast(dict[str, Any], json.loads(json.dumps(by_family[fam])))
        probe["binding_id"] = "bind_attr_probe"
        probe["abstract_primitive_name"] = "prim_attr_probe"
        probe.pop("synthesis_preserve_dont_touch", None)
        probe.pop("metastability_params", None)
        if has_dt:
            probe["synthesis_preserve_dont_touch"] = True
        if has_meta:
            probe["metastability_params"] = json.loads(json.dumps(sample_meta))
        doc["bindings"].append(probe)
        expected_dt = (
            has_dt
            if fam == "tmr_voter_or_register"
            else (True if fam in dont_touch_allowed else not has_dt)
        )
        expected_meta = has_meta is (fam in cdc_fams)
        assert (validate_binding(json.dumps(doc).encode()) == ()) is (expected_dt and expected_meta)


def _mutate_binding_field(doc: dict[str, Any], field: str, value: str) -> None:
    """Apply one single-field string mutation to a binding-map document in place.

    Parameters
    ----------
    doc : dict[str, Any]
        A fresh copy of an admitted binding-map document.
    field : str
        Symbolic target field covering each string-pattern family in the schema.
    value : str
        Replacement string value to assign.
    """
    if field == "binding_map_id":
        doc["binding_map_id"] = value
    elif field == "abstract_primitive_name":
        doc["bindings"][0]["abstract_primitive_name"] = value
    elif field == "target_cell_name":
        doc["bindings"][0]["implementation"]["target_cell_name"] = value
    elif field == "metastability_stages":
        doc["bindings"][11]["metastability_params"]["stages"] = value
    else:
        assert field == "metastability_tau_0_ps"
        doc["bindings"][11]["metastability_params"]["tau_0_ps"] = value


@pytest.mark.parametrize(
    ("field", "valid_max", "bad_short_lf", "bad_max_lf", "bad_cr"),
    [
        ("binding_map_id", "a" * 64, "sky130_map_v1\n", "a" * 64 + "\n", "sky130_map_v1\r"),
        (
            "abstract_primitive_name",
            "A" * 128,
            "sc_and2_gate\n",
            "A" * 128 + "\n",
            "sc_and2_gate\r",
        ),
        (
            "target_cell_name",
            "C" * 128,
            "openram_1rw_256x32\n",
            "C" * 128 + "\n",
            "openram_1rw_256x32\r",
        ),
        ("metastability_stages", "99", "2\n", "99\n", "2\r"),
        (
            "metastability_tau_0_ps",
            "999999999999.999999999",
            "12.5\n",
            "999999999999.999999999\n",
            "12.5\r",
        ),
    ],
    ids=["token", "abstract_primitive_name", "cell_name", "stages", "positive_decimal"],
)
def test_binding_map_patterns_refuse_trailing_newlines_and_preserve_max_lengths(
    field: str,
    valid_max: str,
    bad_short_lf: str,
    bad_max_lf: str,
    bad_cr: str,
    tmp_path: Path,
) -> None:
    """Every binding-map string pattern admits exact max length and refuses LF/CR via API and CLI.

    Parameters
    ----------
    field : str
        Symbolic target field covering one string-pattern family.
    valid_max : str
        Maximum-length valid string without any line terminator.
    bad_short_lf : str
        Otherwise-valid short string followed by a trailing LF.
    bad_max_lf : str
        Maximum-length valid string followed by a trailing LF.
    bad_cr : str
        Otherwise-valid short string followed by a trailing CR.
    tmp_path : Path
        Temporary directory for real CLI file probes.
    """
    good_doc = _binding_case_dict("accept-asic-pdk-full-native")
    _mutate_binding_field(good_doc, field, valid_max)
    assert validate_binding(json.dumps(good_doc).encode()) == ()

    for suffix, bad_value in (("short_lf", bad_short_lf), ("max_lf", bad_max_lf), ("cr", bad_cr)):
        bad_doc = _binding_case_dict("accept-asic-pdk-full-native")
        _mutate_binding_field(bad_doc, field, bad_value)
        payload = json.dumps(bad_doc).encode()
        issues = validate_binding(payload)
        assert issues != (), f"API admitted {field}={bad_value!r}"
        record_file = tmp_path / f"{field}_{suffix}.json"
        record_file.write_bytes(payload)
        cli = subprocess.run(
            [
                sys.executable,
                str(Path(__file__).resolve().parents[1] / "tools" / "technology_schemas.py"),
                BINDING_SCHEMA_ID,
                str(record_file),
            ],
            cwd=Path(__file__).resolve().parents[1],
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        assert cli.returncode == EXIT_INVALID, f"CLI admitted {field}={bad_value!r}: {cli.stdout}"
        assert cli.stderr == ""
        report = json.loads(cli.stdout)
        assert report["valid"] is False
        assert report["issues"]


def _bare_dollar_positions(pattern: str) -> tuple[int, ...]:
    """Return indices of unescaped ``$`` anchors outside ``[...]`` character classes.

    Parameters
    ----------
    pattern : str
        A regular expression string from a JSON Schema ``pattern`` or ``patternProperties`` key.

    Returns
    -------
    tuple[int, ...]
        Zero-based character offsets of every bare ``$`` anchor.
    """
    positions: list[int] = []
    in_class = False
    class_start = -1
    index = 0
    length = len(pattern)
    while index < length:
        character = pattern[index]
        if character == "\\" and index + 1 < length:
            index += 2
            continue
        if in_class:
            if character == "]" and not (
                index == class_start + 1
                or (index == class_start + 2 and pattern[class_start + 1] == "^")
            ):
                in_class = False
            index += 1
            continue
        if character == "[":
            in_class = True
            class_start = index
            index += 1
            continue
        if character == "$":
            positions.append(index)
        index += 1
    return tuple(positions)


def _schema_patterns(node: object, pointer: str = "") -> list[tuple[str, str]]:
    """Collect every ``pattern`` value and ``patternProperties`` key from a parsed schema AST.

    Parameters
    ----------
    node : object
        The current JSON value in the schema tree.
    pointer : str
        The RFC 6901 pointer leading to ``node``.

    Returns
    -------
    list[tuple[str, str]]
        Pairs of ``(schema_pointer, regex_pattern)`` in traversal order.
    """
    found: list[tuple[str, str]] = []
    if isinstance(node, dict):
        for key, value in node.items():
            escaped = key.replace("~", "~0").replace("/", "~1")
            child_pointer = f"{pointer}/{escaped}"
            if key == "pattern" and isinstance(value, str):
                found.append((child_pointer, value))
            elif key == "patternProperties" and isinstance(value, dict):
                for prop_pattern, prop_schema in value.items():
                    prop_escaped = prop_pattern.replace("~", "~0").replace("/", "~1")
                    prop_pointer = f"{child_pointer}/{prop_escaped}"
                    found.append((prop_pointer, prop_pattern))
                    found.extend(_schema_patterns(prop_schema, prop_pointer))
            else:
                found.extend(_schema_patterns(value, child_pointer))
    elif isinstance(node, list):
        for idx, item in enumerate(node):
            found.extend(_schema_patterns(item, f"{pointer}/{idx}"))
    return found


def _bare_dollar_offenders(schema_id: str, schema: object) -> list[tuple[str, str, str]]:
    """Return every pattern in ``schema`` that carries a bare ``$`` anchor.

    Parameters
    ----------
    schema_id : str
        Identifier of the schema under inspection.
    schema : object
        Parsed JSON schema AST.

    Returns
    -------
    list[tuple[str, str, str]]
        Triples ``(schema_id, schema_pointer, pattern)`` for every offending pattern.
    """
    return [
        (schema_id, schema_pointer, pattern)
        for schema_pointer, pattern in _schema_patterns(schema)
        if _bare_dollar_positions(pattern)
    ]


def test_bare_dollar_scanner_distinguishes_anchors_from_literals() -> None:
    """The schema pattern lint catches bare ``$`` anchors while allowing literals and lookaheads."""
    assert _bare_dollar_positions(r"^[a-z]+$") == (7,)
    assert _bare_dollar_positions(r"(a|$)") == (3,)
    assert _bare_dollar_positions(r"^[a-z]+(?![\s\S])") == ()
    assert _bare_dollar_positions(r"^[A-Za-z_][A-Za-z0-9_$.-]{0,127}(?![\s\S])") == ()
    assert _bare_dollar_positions(r"^[]$]+(?![\s\S])") == ()
    assert _bare_dollar_positions(r"^[^]$]+(?![\s\S])") == ()
    assert _bare_dollar_positions(r"^price\$[0-9]+(?![\s\S])") == ()
    synthetic = {
        "patternProperties": {
            r"^bad$": {"pattern": r"^ok(?![\s\S])"},
        },
        "properties": {"name": {"pattern": r"^also_bad$"}},
    }
    assert _bare_dollar_offenders("synthetic.v1", synthetic) == [
        ("synthetic.v1", "/patternProperties/^bad$", r"^bad$"),
        ("synthetic.v1", "/properties/name/pattern", r"^also_bad$"),
    ]


def test_hosted_and_vendored_circuit_schemas_contain_no_bare_dollar_anchors() -> None:
    """Hosted CIRCUIT-TECHNOLOGY schemas and vendored CIRCUIT-CORE copies have zero bare ``$`` anchors."""
    offenders: list[tuple[str, str, str]] = []
    checked = 0
    for schema_id, entry in SCHEMA_TABLE.items():
        if schema_id == EMT_SCHEMA_ID:
            continue
        schema = json.loads((ROOT / entry.relative).read_bytes())
        patterns = _schema_patterns(schema)
        checked += len(patterns)
        offenders.extend(_bare_dollar_offenders(schema_id, schema))
    assert checked > 0
    assert offenders == []


def test_cell_name_preserves_literal_dollar_and_refuses_line_endings() -> None:
    """Literal ``$`` characters remain admitted inside cell names while trailing or embedded newlines fail."""
    admitted = _binding_case_dict("accept-asic-pdk-full-native")
    _mutate_binding_field(admitted, "target_cell_name", "BUF$1")
    assert validate_binding(json.dumps(admitted).encode()) == ()

    for bad_cell in ("BUF$1\n", "BUF$1\r", "BUF$1\r\n", "BUF\n$1"):
        rejected = _binding_case_dict("accept-asic-pdk-full-native")
        _mutate_binding_field(rejected, "target_cell_name", bad_cell)
        assert validate_binding(json.dumps(rejected).encode()) != ()


@pytest.mark.parametrize("ending", ["\n", "\r", "\r\n"], ids=["lf", "cr", "crlf"])
def test_technology_and_facility_patterns_refuse_trailing_line_endings(ending: str) -> None:
    """Trailing LF, CR and CRLF are refused on technology_profile, facility_readiness and vendored fields.

    Parameters
    ----------
    ending : str
        The trailing line terminator appended to a valid field value.
    """
    tech_doc = _case_dict("accept-open-pdk-g0-original")
    tech_doc["technology_id"] = str(tech_doc["technology_id"]) + ending
    tech_issues = validate(
        "circuit_technology.technology_profile.v1", json.dumps(tech_doc).encode()
    )
    assert any(i.pointer == "/technology_id" and i.keyword == "pattern" for i in tech_issues)

    env_doc = _case_dict("accept-open-pdk-g0-original")
    env = cast(dict[str, object], env_doc["envelope"])
    created = cast(dict[str, object], env["created_at_with_quality"])
    created["utc"] = str(created["utc"]) + ending
    env_issues = validate("circuit_technology.technology_profile.v1", json.dumps(env_doc).encode())
    assert any(
        i.pointer == "/envelope/created_at_with_quality/utc" and i.keyword == "pattern"
        for i in env_issues
    )

    fac_doc = _facility_case_dict("accept-cleanroom-cell-ready")
    fac_doc["facility_id"] = str(fac_doc["facility_id"]) + ending
    fac_issues = validate(
        "circuit_technology.facility_readiness_record.v1", json.dumps(fac_doc).encode()
    )
    assert any(i.pointer == "/facility_id" and i.keyword == "pattern" for i in fac_issues)

    ref_doc = _facility_case_dict("accept-cleanroom-cell-ready")
    ref = cast(dict[str, object], ref_doc["contamination_compatibility_ref"])
    ref["entity_id"] = str(ref["entity_id"]) + ending
    ref_issues = validate(
        "circuit_technology.facility_readiness_record.v1", json.dumps(ref_doc).encode()
    )
    assert any(
        i.pointer == "/contamination_compatibility_ref/entity_id" and i.keyword == "pattern"
        for i in ref_issues
    )


def test_a_bare_dollar_only_ends_a_pattern_of_the_copied_manifest_schema() -> None:
    """The validator reads a last ``$`` as the end of the text; no pinned pattern has one elsewhere."""
    found = [
        offender
        for schema_id, entry in SCHEMA_TABLE.items()
        for offender in _bare_dollar_offenders(
            schema_id, json.loads((ROOT / entry.relative).read_bytes())
        )
    ]
    assert {schema_id for schema_id, _, _ in found} == {EMT_SCHEMA_ID}
    for _, schema_pointer, pattern in found:
        assert schema_pointer.endswith("/pattern")
        assert _bare_dollar_positions(pattern) == (len(pattern) - 1,)


@pytest.mark.parametrize(
    ("schema_id", "case_id", "pointer"),
    [
        (
            "circuit_technology.technology_profile.v1",
            "accept-open-pdk-g0-original",
            "/envelope/source_refs/0/ref/digest",
        ),
        (
            "circuit_technology.technology_profile.v1",
            "accept-open-pdk-g0-original",
            "/envelope/source_refs/0/ref/byte_length",
        ),
        (
            "circuit_technology.leaf_cell_binding_map.v1",
            "accept-asic-pdk-full-native",
            "/binding_filelist_ref/ref/digest",
        ),
    ],
)
def test_the_command_line_refuses_a_line_feed_behind_a_copied_pattern(
    schema_id: str, case_id: str, pointer: str, tmp_path: Path
) -> None:
    """A digest or a length with a line feed behind it exits 1, although the copied schema says ``$``.

    Parameters
    ----------
    schema_id : str
        The hosted schema that refers to the copied manifest schema.
    case_id : str
        An accepted golden case of that schema.
    pointer : str
        The text that gets the line feed.
    tmp_path : Path
        Holds the record file.
    """
    golden = Path(__file__).parent / "fixtures" / f"{schema_id}.golden_cases.json"
    cases = json.loads(golden.read_text(encoding="utf-8"))["cases"]
    record = next(case["input"] for case in cases if case["case_id"] == case_id)
    record_file = tmp_path / "record.json"
    record_file.write_text(json.dumps(record), encoding="utf-8")
    assert _run([schema_id, str(record_file)])[0] == EXIT_VALID

    *path, last = pointer[1:].split("/")
    node = record
    for token in path:
        node = node[int(token) if isinstance(node, list) else token]
    node[last] += "\n"
    record_file.write_text(json.dumps(record), encoding="utf-8")
    status, output = _run([schema_id, str(record_file)])
    assert status == EXIT_INVALID
    issues = json.loads(output)["issues"]
    assert {(issue["pointer"], issue["keyword"]) for issue in issues} == {(pointer, "pattern")}
