# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CIRCUIT-TECHNOLOGY — wire schema validation for the hosted schemas
"""Validate a record's bytes against one of the schemas this repository byte-hosts.

``SCHEMA_TABLE`` is the single source of the pinned schema resources: each hosted CIRCUIT-TECHNOLOGY
schema and each vendor copy it may refer to, with its relative path, its SHA-256 and the ids it may
``$ref``. Every file is checked against its pin before use and must carry ``urn:gotm:schema:<id>``
as its ``$id``. The offline registry holds exactly those resources under their own ``$id``, so every
reference resolves offline and an unknown one is refused, never fetched. The vendor copies of the
CIRCUIT-CORE envelope, entity-reference, design-view and operation-profile schemas are taken from
CIRCUIT-CORE tree ``094982f4499c``, and the vendor copy of the EVIDENCE-MANIFEST-TOOLKIT manifest
schema is taken from the toolkit's main ``079b476``; this repository installs no runtime package.

Every refusal is an authored, stable message located by an RFC 6901 pointer: a parse failure or
a bound overrun is one issue at the root, and a schema failure names its keyword and its keyword
path through the pinned schemas. That path starts at the validated schema's root; where it meets a
reference it continues at the referenced location, with no token for the reference. No interpreter
or library text reaches the caller, and no input makes validation raise.

A valid record is structurally admissible only. Whether its references resolve, its authority holds,
its technology LEF check succeeds first and its domain rules hold needs the owning repository's
domain checks, which this module does not perform.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Final, NoReturn, TextIO, cast

from jsonschema import Draft202012Validator, ValidationError
from referencing import Registry
from referencing.jsonschema import DRAFT202012, Schema

ROOT: Final = Path(__file__).resolve().parents[1]
URI_PREFIX: Final = "urn:gotm:schema:"
CORE_ENVELOPE_SCHEMA_ID: Final = "circuit_core.envelope.v1"
CORE_ENTITY_REF_SCHEMA_ID: Final = "circuit_core.entity_reference.v1"
CORE_DESIGN_VIEW_SCHEMA_ID: Final = "circuit_core.design_view.v1"
CORE_OPERATION_PROFILE_SCHEMA_ID: Final = "circuit_core.operation_profile.v1"
EMT_SCHEMA_ID: Final = "evidence_manifest_toolkit.manifest.v1"
type JsonValue = None | bool | int | float | str | Sequence[JsonValue] | Mapping[str, JsonValue]
"""What the strict reader of JSON returns."""


@dataclass(frozen=True, slots=True)
class PinnedSchema:
    """One pinned schema resource in the table.

    Attributes
    ----------
    relative : Path
        Its path below the repository root.
    sha256 : str
        The lowercase hexadecimal SHA-256 of its bytes.
    references : tuple[str, ...]
        The schema ids its ``$ref`` targets may name.
    vendor : bool
        Whether it is a pinned copy of another repository's schema rather than one hosted here.
    """

    relative: Path
    sha256: str
    references: tuple[str, ...]
    vendor: bool


SCHEMA_TABLE: Final[Mapping[str, PinnedSchema]] = MappingProxyType(
    {
        "circuit_technology.technology_profile.v1": PinnedSchema(
            Path("schemas") / "circuit_technology.technology_profile.v1.schema.json",
            "d5ac1354ae24beda0d18e36e4a8cbacb8ef5f3152628ad1b0297e010e27ed720",
            (CORE_ENVELOPE_SCHEMA_ID, CORE_ENTITY_REF_SCHEMA_ID, CORE_DESIGN_VIEW_SCHEMA_ID),
            vendor=False,
        ),
        "circuit_technology.facility_readiness_record.v1": PinnedSchema(
            Path("schemas") / "circuit_technology.facility_readiness_record.v1.schema.json",
            "cda2ac3eddb85ac3557d0153bc7c0e07ed92c34eaed96b02bf4dcda4ba663ac3",
            (
                CORE_ENVELOPE_SCHEMA_ID,
                CORE_ENTITY_REF_SCHEMA_ID,
                CORE_OPERATION_PROFILE_SCHEMA_ID,
            ),
            vendor=False,
        ),
        "circuit_technology.leaf_cell_binding_map.v1": PinnedSchema(
            Path("schemas") / "circuit_technology.leaf_cell_binding_map.v1.schema.json",
            "dee5711baf7929ef1d53d212748cfd293fc3ba218ea8332755650966218da813",
            (
                CORE_ENVELOPE_SCHEMA_ID,
                CORE_ENTITY_REF_SCHEMA_ID,
                "circuit_technology.technology_profile.v1",
            ),
            vendor=False,
        ),
        "circuit_technology.prototyping_board_profile.v1": PinnedSchema(
            Path("schemas") / "circuit_technology.prototyping_board_profile.v1.schema.json",
            "aafe98ae96a66f09b463da67e20935436974d2899bef50c25c2c2f51cd857ec4",
            (
                CORE_ENVELOPE_SCHEMA_ID,
                CORE_ENTITY_REF_SCHEMA_ID,
                "circuit_technology.technology_profile.v1",
            ),
            vendor=False,
        ),
        CORE_ENVELOPE_SCHEMA_ID: PinnedSchema(
            Path("schemas") / "vendor" / "circuit_core.envelope.v1.schema.json",
            "3efcf0eb63a9e5af7a4ef3d48a74065148b97a7b1be1fb7da66954bf594a1504",
            (EMT_SCHEMA_ID,),
            vendor=True,
        ),
        CORE_ENTITY_REF_SCHEMA_ID: PinnedSchema(
            Path("schemas") / "vendor" / "circuit_core.entity_reference.v1.schema.json",
            "b17567585f5a8630d3c9a6e95f2b1dccde06456a0d42dd0e247d92b8c5e0897a",
            (),
            vendor=True,
        ),
        CORE_DESIGN_VIEW_SCHEMA_ID: PinnedSchema(
            Path("schemas") / "vendor" / "circuit_core.design_view.v1.schema.json",
            "bfabf387a1e3333ef8d2d3d2c01318d94e74336f2bd3c1f6205f580ed56c48e5",
            (CORE_ENVELOPE_SCHEMA_ID, CORE_ENTITY_REF_SCHEMA_ID),
            vendor=True,
        ),
        CORE_OPERATION_PROFILE_SCHEMA_ID: PinnedSchema(
            Path("schemas") / "vendor" / "circuit_core.operation_profile.v1.schema.json",
            "067d00a10fa5033573b51489be0d9d10c09c365fd0da381fa61b7c80c330b78f",
            (CORE_ENVELOPE_SCHEMA_ID, CORE_ENTITY_REF_SCHEMA_ID, EMT_SCHEMA_ID),
            vendor=True,
        ),
        EMT_SCHEMA_ID: PinnedSchema(
            Path("schemas") / "vendor" / "evidence_manifest_toolkit.manifest.v1.schema.json",
            "06028ae6f76b8be9ef313827ed384bb9412e75b04fb33365d572c7e784282f9d",
            (),
            vendor=True,
        ),
    }
)
#: The schema ids this repository hosts and validates records against, in table order.
HOSTED_SCHEMA_IDS: Final = tuple(i for i, entry in SCHEMA_TABLE.items() if not entry.vendor)
MAX_BYTES: Final = 4_194_304
MAX_DEPTH: Final = 64
SAFE_INTEGER: Final = 2**53 - 1
EXIT_VALID: Final = 0
EXIT_INVALID: Final = 1
EXIT_USAGE: Final = 2
EXIT_UNAVAILABLE: Final = 3


@dataclass(frozen=True, slots=True)
class SchemaIssue:
    """One located reason a record is not admissible.

    Attributes
    ----------
    pointer : str
        RFC 6901 pointer into the record; empty for the whole document.
    keyword : str
        The failing JSON Schema keyword, or ``json`` and ``limit`` for refusals before validation.
    message : str
        A short description of the failure.
    """

    pointer: str
    keyword: str
    message: str


class SchemaUnavailableError(Exception):
    """A pinned schema file is missing or its bytes differ from the pinned digest."""


class _RepeatedMemberError(ValueError):
    """An object member name repeats."""


class _ConstantError(ValueError):
    """The input uses NaN or Infinity."""


class _IntegerRangeError(ValueError):
    """An integer lies outside the IEEE 754 safe range."""


class _NumberRangeError(ValueError):
    """A number lies outside the binary64 range."""


class _Parser(argparse.ArgumentParser):
    """An argument parser that reports a usage error instead of exiting."""

    def error(self, message: str) -> NoReturn:
        """Raise the usage error so that the caller chooses the exit status.

        Parameters
        ----------
        message : str
            The parser's description of the error.

        Raises
        ------
        argparse.ArgumentError
            Always.
        """
        raise argparse.ArgumentError(None, message)


def _pointer(tokens: Iterable[str | int]) -> str:
    """Encode a path of keys and indices as an RFC 6901 pointer.

    Parameters
    ----------
    tokens : Iterable[str | int]
        The path from the document root.

    Returns
    -------
    str
        The pointer, empty for the root.
    """
    return "".join("/" + str(token).replace("~", "~0").replace("/", "~1") for token in tokens)


def pinned_bytes(path: Path, digest: str) -> bytes:
    """Read a pinned schema file and check its SHA-256.

    Parameters
    ----------
    path : Path
        The schema file.
    digest : str
        Its pinned lowercase hexadecimal SHA-256.

    Returns
    -------
    bytes
        The file's bytes.

    Raises
    ------
    SchemaUnavailableError
        If the file cannot be read or its digest differs.
    """
    try:
        data = path.read_bytes()
    except OSError as error:
        raise SchemaUnavailableError(f"{path.name} cannot be read") from error
    if hashlib.sha256(data).hexdigest() != digest:
        raise SchemaUnavailableError(f"{path.name} differs from its pinned digest")
    return data


def _refuse_constant(_name: str) -> None:
    """Refuse the non-standard JSON constants NaN and Infinity.

    Parameters
    ----------
    _name : str
        The constant the parser met.

    Raises
    ------
    _ConstantError
        Always.
    """
    raise _ConstantError


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Build an object and refuse a repeated member name.

    Parameters
    ----------
    pairs : list[tuple[str, object]]
        The members in document order.

    Returns
    -------
    dict[str, object]
        The object.

    Raises
    ------
    _RepeatedMemberError
        If a member name repeats.
    """
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise _RepeatedMemberError
        result[key] = value
    return result


def _safe_integer(text: str) -> int:
    """Convert an integer literal that lies within the IEEE 754 safe range.

    Parameters
    ----------
    text : str
        The literal as written, at most one sign and decimal digits.

    Returns
    -------
    int
        Its value.

    Raises
    ------
    _IntegerRangeError
        If the value lies outside the safe range; a literal too long to be safe is never converted.
    """
    if len(text.removeprefix("-")) > len(str(SAFE_INTEGER)) or abs(int(text)) > SAFE_INTEGER:
        raise _IntegerRangeError
    return int(text)


def _finite_number(text: str) -> float:
    """Convert a number literal with a fraction or exponent that is finite in binary64.

    Parameters
    ----------
    text : str
        The literal as written.

    Returns
    -------
    float
        Its nearest binary64 value.

    Raises
    ------
    _NumberRangeError
        If the value overflows binary64.
    """
    value = float(text)
    if not math.isfinite(value):
        raise _NumberRangeError
    return value


def _structure_issue(document: object, max_depth: int) -> SchemaIssue | None:
    """Find nesting deeper than the bound or a string holding a lone surrogate.

    The walk keeps its own stack, so it needs no interpreter recursion.

    Parameters
    ----------
    document : object
        The parsed JSON value.
    max_depth : int
        The deepest nesting admitted, 1 for a scalar document.

    Returns
    -------
    SchemaIssue | None
        The root issue, or None.
    """
    stack: list[tuple[object, int]] = [(document, 1)]
    while stack:
        value, depth = stack.pop()
        if depth > max_depth:
            return SchemaIssue("", "limit", f"nesting deeper than {max_depth}")
        strings: list[str] = []
        if isinstance(value, dict):
            strings = list(value)
            stack.extend((child, depth + 1) for child in value.values())
        elif isinstance(value, list):
            stack.extend((child, depth + 1) for child in value)
        elif isinstance(value, str):
            strings = [value]
        for text in strings:
            try:
                text.encode("utf-8")
            except UnicodeEncodeError:
                return SchemaIssue("", "json", "a string holds a lone surrogate")
    return None


def _parse(data: bytes, max_depth: int) -> JsonValue | SchemaIssue:
    """Parse strict JSON and check its structural bounds.

    Parameters
    ----------
    data : bytes
        The input.
    max_depth : int
        The deepest nesting admitted.

    Returns
    -------
    JsonValue | SchemaIssue
        The parsed document, or the single root issue that refuses it.
    """
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return SchemaIssue("", "json", "the bytes are not UTF-8")
    try:
        document = cast(
            JsonValue,
            json.loads(
                text,
                object_pairs_hook=_unique_object,
                parse_constant=_refuse_constant,
                parse_int=_safe_integer,
                parse_float=_finite_number,
            ),
        )
    except _RepeatedMemberError:
        return SchemaIssue("", "json", "an object member name repeats")
    except _ConstantError:
        return SchemaIssue("", "json", "NaN and Infinity are not JSON")
    except _IntegerRangeError:
        return SchemaIssue("", "limit", "an integer outside the IEEE 754 safe range")
    except _NumberRangeError:
        return SchemaIssue("", "limit", "a number outside the binary64 range")
    except ValueError:
        return SchemaIssue("", "json", "the bytes are not exactly one JSON value")
    except RecursionError:
        return SchemaIssue("", "limit", "nesting too deep to parse")
    issue = _structure_issue(document, max_depth)
    return document if issue is None else issue


def _schema_issue(error: ValidationError) -> SchemaIssue:
    """Describe one schema failure in authored words.

    Parameters
    ----------
    error : ValidationError
        The failure.

    Returns
    -------
    SchemaIssue
        Located in the record, naming the keyword and its location in the pinned schema;
        a missing required member is named from the schema, never from the record.
    """
    keyword = str(error.validator)
    pointer = _pointer(error.absolute_path)
    if keyword == "required":
        present = cast(dict[str, object], error.instance)
        names = [n for n in cast(list[str], error.validator_value) if n not in present]
        return SchemaIssue(
            pointer, keyword, "lacks " + ", ".join(json.dumps(n, allow_nan=False) for n in names)
        )
    location = _pointer(error.absolute_schema_path)
    return SchemaIssue(pointer, keyword, f"does not meet {keyword} at schema {location or '/'}")


def _exact_pattern(node: dict[str, object]) -> dict[str, object]:
    r"""Let the pattern of one schema object end where the text ends.

    The copied manifest schema ends its patterns with ``$``, the end of the text in JSON Schema. Python
    also matches it before a final line feed, but not ``(?![\s\S])``, the end the other schemas state.

    Parameters
    ----------
    node : dict[str, object]
        One decoded object of a pinned schema.

    Returns
    -------
    dict[str, object]
        The same object.
    """
    pattern = node.get("pattern")
    if isinstance(pattern, str) and pattern.endswith("$"):
        node["pattern"] = pattern[:-1] + r"(?![\s\S])"
    return node


def _registry(root: Path, table: Mapping[str, PinnedSchema]) -> dict[str, Schema]:
    """Load every pinned schema in the table and check that each names itself.

    Parameters
    ----------
    root : Path
        The repository root holding ``schemas/``.
    table : Mapping[str, PinnedSchema]
        The pinned schema resources.

    Returns
    -------
    dict[str, Schema]
        Each schema id's parsed schema.

    Raises
    ------
    SchemaUnavailableError
        If a pinned file is missing, altered, or carries another ``$id``.
    """
    schemas: dict[str, Schema] = {}
    for schema_id, entry in table.items():
        schema: object = json.loads(
            pinned_bytes(root / entry.relative, entry.sha256), object_hook=_exact_pattern
        )
        if not isinstance(schema, dict) or schema.get("$id") != URI_PREFIX + schema_id:
            raise SchemaUnavailableError(f"{entry.relative.name} does not carry its own schema id")
        schemas[schema_id] = cast(Schema, schema)
    return schemas


def _validator(
    schema_id: str, root: Path, table: Mapping[str, PinnedSchema]
) -> Draft202012Validator:
    """Build the offline validator for one hosted schema over every pinned resource.

    Parameters
    ----------
    schema_id : str
        A hosted schema id.
    root : Path
        The repository root holding ``schemas/``.
    table : Mapping[str, PinnedSchema]
        The pinned schema resources.

    Returns
    -------
    Draft202012Validator
        A validator whose registry holds exactly the table's resources, each under its own ``$id``.
    """
    schemas = _registry(root, table)
    registry: Registry[Schema] = Registry().with_resources(
        (URI_PREFIX + i, DRAFT202012.create_resource(schema)) for i, schema in schemas.items()
    )
    return Draft202012Validator(schemas[schema_id], registry=registry)


def validate(
    schema_id: str,
    data: bytes,
    *,
    root: Path = ROOT,
    table: Mapping[str, PinnedSchema] = SCHEMA_TABLE,
    max_bytes: int = MAX_BYTES,
    max_depth: int = MAX_DEPTH,
) -> tuple[SchemaIssue, ...]:
    """Validate a record's exact bytes against one pinned hosted schema.

    Parameters
    ----------
    schema_id : str
        A schema id the table hosts, by default one of ``HOSTED_SCHEMA_IDS``.
    data : bytes
        The record as UTF-8 JSON.
    root : Path
        The repository root holding the pinned ``schemas/``.
    table : Mapping[str, PinnedSchema]
        The pinned schema resources, by default ``SCHEMA_TABLE``.
    max_bytes : int
        The largest record admitted, at most ``MAX_BYTES``.
    max_depth : int
        The deepest nesting admitted, at most ``MAX_DEPTH``.

    Returns
    -------
    tuple[SchemaIssue, ...]
        The issues sorted by pointer, keyword and message; empty when the record is admissible.

    Raises
    ------
    ValueError
        If the schema id is not hosted here, or a bound is a boolean, not positive or loosens the
        default; no input raises.
    SchemaUnavailableError
        If a pinned schema is missing, altered or misnamed.
    """
    entry = table.get(schema_id)
    if entry is None or entry.vendor:
        raise ValueError("the schema id is not hosted here")
    if (
        isinstance(max_bytes, bool)
        or isinstance(max_depth, bool)
        or not 0 < max_bytes <= MAX_BYTES
        or not 0 < max_depth <= MAX_DEPTH
    ):
        raise ValueError("the bounds may only be tightened")
    validator = _validator(schema_id, root, table)
    if len(data) > max_bytes:
        return (SchemaIssue("", "limit", f"more than {max_bytes} bytes"),)
    document = _parse(data, max_depth)
    if isinstance(document, SchemaIssue):
        return (document,)
    issues = {_schema_issue(error) for error in validator.iter_errors(document)}
    return tuple(sorted(issues, key=lambda issue: (issue.pointer, issue.keyword, issue.message)))


def _emit(out: TextIO, outcome: dict[str, object]) -> None:
    """Print one outcome as canonical JSON: sorted members, no insignificant space, ASCII.

    Parameters
    ----------
    out : TextIO
        The stream.
    outcome : dict[str, object]
        The outcome.
    """
    print(json.dumps(outcome, sort_keys=True, separators=(",", ":"), allow_nan=False), file=out)


def main(argv: Sequence[str] | None = None, stdout: TextIO | None = None, root: Path = ROOT) -> int:
    """Validate one record file against one hosted schema and print the outcome as canonical JSON.

    Every outcome, an error included, is one canonical JSON object in authored words. There is no
    help option, so nothing else is ever printed. At most one byte more than ``MAX_BYTES`` is read,
    so a larger file is refused without being read whole.

    Parameters
    ----------
    argv : Sequence[str] | None
        The arguments: a hosted schema id and the record file.
    stdout : TextIO | None
        Where the outcome goes; standard output by default.
    root : Path
        The repository root holding the pinned ``schemas/``.

    Returns
    -------
    int
        0 valid, 1 invalid, 2 usage error, 3 a pinned schema unavailable.
    """
    out = stdout if stdout is not None else sys.stdout
    parser = _Parser(add_help=False)
    parser.add_argument("schema_id")
    parser.add_argument("file", type=Path)
    try:
        arguments = parser.parse_args(argv)
    except argparse.ArgumentError:
        _emit(out, {"error": "usage: technology_schemas.py SCHEMA_ID FILE"})
        return EXIT_USAGE
    schema_id = cast(str, arguments.schema_id)
    if schema_id not in HOSTED_SCHEMA_IDS:
        _emit(out, {"error": "unknown schema id"})
        return EXIT_USAGE
    try:
        with cast(Path, arguments.file).open("rb") as handle:
            data = handle.read(MAX_BYTES + 1)
    except OSError:
        _emit(out, {"error": "the record file cannot be read"})
        return EXIT_USAGE
    try:
        issues = validate(schema_id, data, root=root)
    except SchemaUnavailableError as error:
        _emit(out, {"error": str(error)})
        return EXIT_UNAVAILABLE
    _emit(
        out,
        {
            "issues": [
                {"keyword": i.keyword, "message": i.message, "pointer": i.pointer} for i in issues
            ],
            "schema_id": schema_id,
            "valid": not issues,
        },
    )
    return EXIT_VALID if not issues else EXIT_INVALID


if __name__ == "__main__":
    raise SystemExit(main())
