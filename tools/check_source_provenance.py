# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CIRCUIT-TECHNOLOGY — source and JSON attribution
"""Check native source attribution and selected original bytes without domain claims."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import stat
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, DecimalException
from pathlib import Path
from typing import NoReturn, TextIO

from repository_policy import CHANGELOG_FRAGMENT

LICENCE_TAG = "SPDX" + "-License-Identifier"
COPYRIGHT_TAG = "SPDX" + "-FileCopyrightText"
PROJECT_PREFIX = "CIRCUIT-TECHNOLOGY — "
FIRST_END_YEAR = 2026
MAX_SOURCE_BYTES = 4_194_304
MAX_TREE_ENTRIES = 512
EXCLUDED = frozenset(
    {
        ".git",
        ".venv",
        ".tool-cache",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        "docs/internal",
        "site",
        "dist",
        "build",
        "node_modules",
        "target",
    }
)
SELECTED_ORIGINALS = {
    "LICENSE": "d8a6cc31abc16b6748c7a21f21611f5a1ec33f67d22ca23d7da1c19b95496bee",
    "LICENSES/AGPL-3.0-or-later.txt": "d8a6cc31abc16b6748c7a21f21611f5a1ec33f67d22ca23d7da1c19b95496bee",
    "vendor/axe-core-4.14.1/axe.min.js": "29348999450cdf2849a8e70b7912fc2da85a849da39c0d0d5394f51d4a9ed95c",
    "vendor/axe-core-4.14.1/LICENSE": "af175b9d96ee93c21a036152e1b905b0b95304d4ae8c2c921c7609100ba8df7e",
    "LICENSES/MPL-2.0.txt": "af175b9d96ee93c21a036152e1b905b0b95304d4ae8c2c921c7609100ba8df7e",
    "REUSE.toml": "6926de10d42dc769fbd6e7d827b1642771f0ee71727e1856b8a25fb089cbd01c",
    "docs/assets/anulum_logo.png": "fe4b3b24226e87045d4aac09284f30ee8a83bd95f9af0509272a063e284067d3",
    "docs/assets/anulum_logo_company.jpg": "9da6307f95e6873a8cfd832711198585f3c941643ba34e294ecdee75c969ac98",
    "docs/assets/fortis_studio_logo.jpg": "2ca030309b1c4a8dafcf0cf9de57d2b44fa6ff7725aa915ddb1bdd4718dc9b06",
    "LICENSES/LicenseRef-Owner-Supplied-Emblem.txt": "6b99b38d3f74463f9c4cfb0dc3a8c4e46c80ea2827be14712a50dffc67cc8bff",
    "docs/assets/brand/PROTOSCIENCE.svg": "4e9ce3e8daad06abfd40adaacf6cc1eb0fb9d5de54ce870f6811716f6cba4763",
    "docs/assets/brand/PROTOSCIENCE_transparent.png": "fecb8c1947c3a766bd444aea120eef3fd86e28d9244943f843d935b727df1e79",
    "docs/assets/brand/SC-NCS_emblem_black.svg": "c48710c41eb3fd6fb08349c24a24676edd172063aab7076d8f10c8bbd054c2cc",
    "docs/assets/brand/SC-NCS_emblem_black_2048.png": "3e9978684ebab1cd80a0b28b5d4eb9d13bbd3a4f8998de94b56ef843fbf6109c",
    "docs/assets/brand/SC-NCS_emblem_white.svg": "2d27586071c1d5047c043f19a30382fbb321f02fd139633dd148e6ae88ea6c5b",
    "docs/assets/brand/SC-NCS_emblem_white_2048.png": "4ec44bd133ef2e04ab6e4e86e0bc60e04336b95233d551c9380fbc322f856cb1",
    "docs/assets/brand/SC-NCS_logo_with_title_black.svg": "d09b6ddb592d9462c6fdaf67635b913169d75c8fe6c29fd930ea481bf1414649",
    "docs/assets/brand/SC-NCS_logo_with_title_black_2048.png": "5191d3383e90a7407dbb60377ab1676306787f286edfdb6496aee2f277ab465f",
    "docs/assets/brand/SC-NCS_logo_with_title_white.svg": "2a99fdebd4631f83e995414e29feddf5e5c16321fd69ae68af7b365c74ad7754",
    "docs/assets/brand/SC-NCS_logo_with_title_white_2048.png": "fc7625cbe562c78eb172cc018389ff0775ae0bbc5b150c2354b6a990b929526e",
    "docs/assets/brand/anulum_aaa.svg": "350b0de8ade43bc49fcc36a3970f9fc6bbcc0e4f263f379d660f88e31cb30115",
    "docs/assets/brand/anulum_aaa_transparent.png": "2efb1126ed18f5999da8efc4863fd1acc56fe5cdebf809d398887066e7ad39fd",
    "docs/assets/circuit-technology_header.png": "2a84f415892c46d2c46f3c524b65c2799b7b4160823303a20f0a3d7a1fb2ef37",
    "docs/assets/protoscience_logo.png": "3b7df0f1098a265acbcdefdd584e35695beb074f8efd752129982892299493e5",
    "docs/assets/sc_neurocore_board_protection_records.svg": "1f59bf092dc2ab0da6728d06599f5328e91f63425c3935ff62ce13deba946c54",
    "docs/assets/sc_neurocore_capability_proof_matrix.svg": "cca61c36600f7325ae9cd5231a93c662616b96b29fadb1765c502b3463625ca3",
    "docs/assets/sc_neurocore_circuit_platform_map.svg": "883b5295131b8a12c2645bf8daf01eabc67956e8d5e59842860a4aab3b4cbe77",
    "docs/assets/sc_neurocore_delivery_status_2026.svg": "e91a63fdd1feb2aa2043dfec5207749dd90f53415d71b6a1ae58fd4b58394ea5",
    "docs/assets/sc_neurocore_design_lifecycle.svg": "2d381466d3e98014ee9496fdfd5157b0396d8a14f594af74ecc9d97d783f1790",
    "docs/assets/sc_neurocore_group_map.svg": "d6e969f3ee7900e9590afaa1bec76f2900d57fe4d8acd105111a1e6993c9e108",
    "docs/assets/sc_neurocore_moats_pipeline.svg": "09b562c4f20712f2d31fd35f89760fccfa53560e7d998fa8acfe4256abd4a7c1",
    "docs/assets/sc_neurocore_partner_entry_map.svg": "43eb9593a813d227df508b64c76a299d00f630f80590bfdcc9deea4e91b8e809",
    "docs/assets/sc_neurocore_process_map.svg": "f37378eb71267b0b0b138cc0ac4b78cfc8d1b099f0e03f4a09173f31c1bb983b",
    "docs/assets/sc_neurocore_programme_trajectory.svg": "481f95f4ea67e6976dafbc90a4f08f6417e3335371c566f96fb3dccf6f719074",
    "docs/assets/sc_neurocore_repository_standard.svg": "0c84e50d7bd0fbd7270e1263a6b7a27f7eed698aa29e3f66040011ff2c4c8964",
    "docs/assets/sc_neurocore_roadmap_layers_gates.svg": "557cafec3c7ce0726538b567eaac97e309958725bd6ddbcff2d6f08e76a98cc2",
    "docs/assets/sc_neurocore_studio_evidence.svg": "911bcebe2078f1499f52681f3f1a1cbe1dbb3053c13783a2f9a07fe2edaa727b",
    "docs/assets/sc_neurocore_studio_first_experiment.svg": "f88d96c0cf1138b0e93f2cf12c5b66526f6b29cedda1d51bf01ee36d71d0200d",
    "docs/assets/sc_neurocore_studio_workflow.svg": "2d42c0b3415d6a14fe004f64b07b16df9b0897010b8bd36c3e5202ff89e73b56",
    "docs/assets/sc_neurocore_target_state.svg": "2d1891201c8864152e42e9723120c6e709e588d9ef4f47d2e8d92cbd9774b2d0",
}
COMMENT_SUFFIXES = frozenset(
    {".py", ".md", ".yml", ".yaml", ".toml", ".cff", ".in", ".ini", ".sh", ".txt"}
)
COMMENT_NAMES = frozenset(
    {".editorconfig", ".gitattributes", ".gitignore", "Makefile", "CODEOWNERS"}
)


@dataclass(frozen=True)
class SourceIssue:
    """Locate a fixed source-provenance diagnostic.

    Parameters
    ----------
    path : str
        Repository-relative source name, or the fixed scope name.
    code : str
        Authored diagnostic identifier.
    exit_code : int
        Refusal (2), unavailable input (3), or invalid invocation (4).
    """

    path: str
    code: str
    exit_code: int = 2


@dataclass(frozen=True)
class SourceReport:
    """Retain the complete deterministic source-attribution outcome.

    Parameters
    ----------
    reasons : tuple of SourceIssue
        All diagnoses, without supplied file contents or absolute paths.
    """

    reasons: tuple[SourceIssue, ...]

    @property
    def exit_code(self) -> int:
        """Return configuration, availability, refusal, then success precedence."""
        return max((x.exit_code for x in self.reasons), default=0)

    def as_dict(self) -> dict[str, object]:
        """Return only the named local source-provenance gate and located reasons."""
        return {
            "gate": "source_provenance",
            "scope": "local_scaffold",
            "status": {0: "pass", 2: "refused", 3: "unavailable", 4: "invalid"}[self.exit_code],
            "reasons": [{"path": x.path, "code": x.code} for x in self.reasons],
        }


def _source_paths(root: Path) -> tuple[set[str], list[SourceIssue]]:
    names: set[str] = set()
    reasons: list[SourceIssue] = []
    directories = [root]
    seen = 0
    while directories:
        directory = directories.pop()
        try:
            entries: list[Path] = []
            for path in directory.iterdir():
                relative = path.relative_to(root).as_posix()
                if relative in EXCLUDED or path.name == "__pycache__":
                    continue
                seen += 1
                if seen > MAX_TREE_ENTRIES:
                    return names, [*reasons, SourceIssue("source_tree", "tree_limit_exceeded")]
                entries.append(path)
            for path in sorted(entries):
                relative = path.relative_to(root).as_posix()
                try:
                    relative.encode("utf-8")
                except UnicodeError:
                    reasons.append(SourceIssue("source_tree", "invalid_source_name"))
                    continue
                if path.is_symlink():
                    reasons.append(SourceIssue(relative, "source_link_refused"))
                elif path.is_dir():
                    directories.append(path)
                else:
                    names.add(relative)
        except OSError:
            relative = directory.relative_to(root).as_posix()
            reasons.append(SourceIssue(relative, "source_directory_unavailable", 3))
    return names, reasons


def _read(root: Path, name: str) -> bytes | SourceIssue:
    path = root / name
    try:
        mode = path.stat(follow_symlinks=False).st_mode
        if not stat.S_ISREG(mode):
            return SourceIssue(name, "source_not_regular")
        with path.open("rb") as stream:
            data = stream.read(MAX_SOURCE_BYTES + 1)
    except OSError:
        return SourceIssue(name, "source_unavailable", 3)
    if len(data) > MAX_SOURCE_BYTES:
        return SourceIssue(name, "source_limit_exceeded")
    return data


def _notice(year: int) -> tuple[str, ...]:
    return (
        f"{LICENCE_TAG}: AGPL-3.0-or-later",
        "Commercial license available",
        f"© Concepts 1996–{year} Miroslav Šotek. All rights reserved.",
        f"© Code 2020–{year} Miroslav Šotek. All rights reserved.",
        "ORCID: 0009-0009-3560-0851",
        "Contact: www.anulum.li | protoscience@anulum.li",
    )


def _copyrights(year: int) -> tuple[str, ...]:
    return (
        f"1996-{year} Miroslav Šotek <protoscience@anulum.li> (concepts)",
        f"2020-{year} Miroslav Šotek <protoscience@anulum.li> (code)",
    )


def _notice_year(text: str, markdown: bool, sidecar: bool, years: range) -> int | None:
    lines = text.splitlines()
    if markdown:
        if not lines or lines[0] != "<!--" or len(lines) < 9 or lines[8] != "-->":
            return None
        fields = lines[1:8]
    elif sidecar:
        fields = lines[:7]
    else:
        if lines and lines[0].startswith("#!"):
            lines = lines[1:]
        if any(not line.startswith("# ") for line in lines[:7]):
            return None
        fields = [line.removeprefix("# ") for line in lines[:7]]
    if (
        len(fields) != 7
        or not fields[6].startswith(PROJECT_PREFIX)
        or len(fields[6]) == len(PROJECT_PREFIX)
    ):
        return None
    return next((year for year in years if tuple(fields[:6]) == _notice(year)), None)


def _pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON member")
        result[key] = value
    return result


def _nonfinite(_value: str) -> NoReturn:
    raise ValueError("nonfinite JSON constant")


def _json_document(data: bytes) -> object:
    value: object = json.loads(
        data.decode("utf-8"),
        object_pairs_hook=_pairs,
        parse_constant=_nonfinite,
        parse_int=Decimal,
        parse_float=Decimal,
    )
    pending: list[object] = [value]
    while pending:
        item = pending.pop()
        if isinstance(item, str):
            item.encode("utf-8")
        elif isinstance(item, dict):
            pending.extend(item.keys())
            pending.extend(item.values())
        elif isinstance(item, list):
            pending.extend(item)
    return value


def _text_issues(name: str, text: str, *, sidecar: bool, years: range) -> list[SourceIssue]:
    reasons: list[SourceIssue] = []
    year = _notice_year(text, name.lower().endswith(".md"), sidecar, years)
    if year is None:
        reasons.append(SourceIssue(name, "native_header_invalid"))
    declarations = re.findall(
        r"(?m)^\s*(?:#\s*)?" + re.escape(LICENCE_TAG) + r":\s*(.+?)\s*$", text
    )
    if declarations != ["AGPL-3.0-or-later"]:
        reasons.append(SourceIssue(name, "licence_declaration_conflict"))
    if sidecar:
        records = re.findall(r"(?m)^" + re.escape(COPYRIGHT_TAG) + r":(.*)$", text)
        records = [record.strip() for record in records]
        if (
            not any(
                all(records.count(expected) == 1 for expected in _copyrights(candidate))
                for candidate in (years if year is None else (year,))
            )
            or len(records) != len(set(records))
            or any(not record or COPYRIGHT_TAG in record for record in records)
        ):
            reasons.append(SourceIssue(name, "copyright_records_invalid"))
    return reasons


def validate_source_provenance(root: Path, *, now: datetime | None = None) -> SourceReport:
    """Inspect actual public source headers, JSON sidecars and selected originals.

    Parameters
    ----------
    root : pathlib.Path
        Caller-selected source tree, never changed by this check.
    now : datetime.datetime or None, optional
        Aware instant whose UTC year is the last accepted end year of a
        notice, or None for the current time.

    Returns
    -------
    SourceReport
        All source-attribution diagnoses in deterministic relative-path order.

    Notes
    -----
    Fixed cache/build/private locations are outside this source cohort. This is
    not a Git-index, complete-tree, dependency, native REUSE or domain check.
    Every other entry is inspected; unknown formats and links refuse. There is
    a 512-entry tree limit and a four-MiB limit per regular source. Original
    licence, branding and attribution-recipe bytes are selected by source.
    Invalid UTF-8 or NUL-containing root names return an invocation diagnosis.
    """
    try:
        str(root).encode("utf-8")
        if "\0" in str(root):
            raise ValueError("invalid root")
    except ValueError:
        return SourceReport((SourceIssue("invocation", "invalid_root", 4),))
    if root.is_symlink():
        return SourceReport((SourceIssue("source_tree", "source_link_refused"),))
    last = (datetime.now(UTC) if now is None else now.astimezone(UTC)).year
    years = range(FIRST_END_YEAR, last + 1)
    names, reasons = _source_paths(root)
    for name in sorted(names | SELECTED_ORIGINALS.keys()):
        data = _read(root, name)
        if isinstance(data, SourceIssue):
            reasons.append(data)
            continue
        if name in SELECTED_ORIGINALS:
            if hashlib.sha256(data).hexdigest() != SELECTED_ORIGINALS[name]:
                reasons.append(SourceIssue(name, "selected_original_changed"))
            continue
        if name.startswith("LICENSES/"):
            reasons.append(SourceIssue(name, "original_source_not_selected"))
            continue
        path = Path(name)
        sidecar = name.lower().endswith(".json.license")
        if path.suffix.lower() == ".json":
            sibling = name + ".license"
            if sibling not in names:
                reasons.append(SourceIssue(name, "exact_sidecar_not_enrolled"))
            try:
                document = _json_document(data)
            except (UnicodeError, ValueError, RecursionError, DecimalException):
                reasons.append(SourceIssue(name, "invalid_source_json"))
            else:
                if isinstance(document, dict):
                    for key in (LICENCE_TAG, "spdx_license_identifier"):
                        if key in document and document[key] != "AGPL-3.0-or-later":
                            reasons.append(SourceIssue(name, "json_licence_conflict"))
            continue
        if sidecar and name[:-8] not in names:
            reasons.append(SourceIssue(name, "orphan_json_sidecar"))
        if not (sidecar or path.suffix.lower() in COMMENT_SUFFIXES or path.name in COMMENT_NAMES):
            reasons.append(SourceIssue(name, "source_format_not_selected"))
            continue
        try:
            text = data.decode("utf-8")
        except UnicodeError:
            reasons.append(SourceIssue(name, "invalid_source_utf8"))
        else:
            reasons.extend(_text_issues(name, text, sidecar=sidecar, years=years))
            if CHANGELOG_FRAGMENT.fullmatch(name) and not text.partition("-->")[2].strip():
                reasons.append(SourceIssue(name, "changelog_fragment_empty"))
    ordered = tuple(sorted(reasons, key=lambda x: (x.path, x.code, x.exit_code)))
    return SourceReport(ordered)


class _Arguments(argparse.Namespace):
    root: str
    json: bool


def main(argv: list[str] | None = None, *, output: TextIO | None = None) -> int:
    """Run the read-only source-provenance CLI with controlled diagnostics.

    Parameters
    ----------
    argv : list of str or None, optional
        Command arguments, or the current process arguments.
    output : text stream or None, optional
        Report destination, defaulting to standard output.

    Returns
    -------
    int
        Zero for this complete named source check, 2 for refusal, 3 for
        unavailable input/output, and 4 for invalid invocation. Help is an
        informational operation and does not validate sources.
    """
    parser = argparse.ArgumentParser(description=__doc__, exit_on_error=False)
    parser.add_argument(
        "--root", default=".", help="Source root; source files are never rewritten."
    )
    parser.add_argument("--json", action="store_true", help="Emit the scoped JSON report.")
    try:
        args, unknown = parser.parse_known_args(argv, namespace=_Arguments())
    except argparse.ArgumentError:
        report = SourceReport((SourceIssue("invocation", "invalid_arguments", 4),))
        json_output = True
    else:
        json_output = args.json
        report = (
            SourceReport((SourceIssue("invocation", "unknown_arguments", 4),))
            if unknown
            else validate_source_provenance(Path(args.root))
        )
    document = report.as_dict()
    text = (
        json.dumps(document, ensure_ascii=True, sort_keys=True, indent=2) + "\n"
        if json_output
        else "source_provenance: "
        + str(document["status"])
        + "\n"
        + "".join(f"{x.path}: {x.code}\n" for x in report.reasons)
    )
    destination = sys.stdout if output is None else output
    try:
        destination.write(text)
        destination.flush()
    except (OSError, ValueError):
        return max(3, report.exit_code)
    return report.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
