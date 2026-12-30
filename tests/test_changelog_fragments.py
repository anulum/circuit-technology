# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CIRCUIT-TECHNOLOGY — changelog fragment behaviour
"""Hold the changelog fragments to their names, their header and the release that compiles them."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest

from check_source_provenance import validate_source_provenance
from repository_policy import CHANGELOG_FRAGMENT, changelog_fragments
from repository_tree import inspect_repository_tree

ROOT = Path(__file__).resolve().parents[1]
#: The header a fragment starts with, taken from the page that describes the fragments.
HEADER = (ROOT / "changelog.d/README.md").read_text(encoding="utf-8").partition("# ")[0]


@pytest.fixture
def candidate(tmp_path: Path) -> Path:
    """Supply what a release reads: the settings, the changelog and the directory without fragments."""
    root = tmp_path / "checkout"
    (root / "changelog.d").mkdir(parents=True)
    for name in ("Makefile", "pyproject.toml", "CHANGELOG.md", "changelog.d/README.md"):
        shutil.copyfile(ROOT / name, root / name)
    (root / ".venv").symlink_to(ROOT / ".venv", target_is_directory=True)
    return root


@pytest.mark.parametrize(
    ("name", "admitted"),
    [
        ("changelog.d/semgrep.added.md", True),
        ("changelog.d/test-limits-2.fixed.md", True),
        ("changelog.d/Semgrep.added.md", False),
        ("changelog.d/semgrep.feature.md", False),
        ("changelog.d/semgrep.md", False),
        ("changelog.d/-semgrep.added.md", False),
        ("changelog.d/sub/semgrep.added.md", False),
        ("docs/semgrep.added.md", False),
    ],
)
def test_a_fragment_is_a_lower_case_topic_of_a_known_type(name: str, admitted: bool) -> None:
    """Admit only the form that the release compiles."""
    assert (CHANGELOG_FRAGMENT.fullmatch(name) is not None) is admitted


def test_the_tree_admits_a_fragment_and_refuses_another_file_beside_it(candidate: Path) -> None:
    """List the fragments by name and account for them in the public tree, but for nothing else there."""
    assert changelog_fragments(candidate) == frozenset()
    assert changelog_fragments(candidate / "absent") == frozenset()
    (candidate / "changelog.d/one.added.md").write_text("One.\n", encoding="utf-8")
    (candidate / "changelog.d/two.other.md").write_text("Two.\n", encoding="utf-8")
    assert changelog_fragments(candidate) == {"changelog.d/one.added.md"}
    unaccounted = {
        reason.path
        for reason in inspect_repository_tree(candidate)
        if reason.code == "unaccounted_public_file"
    }
    assert unaccounted == {"changelog.d/two.other.md"}


@pytest.mark.parametrize(
    ("content", "codes"),
    [
        (HEADER + "An entry.\n", set()),
        (HEADER + "  \n", {"changelog_fragment_empty"}),
        (HEADER.replace("ORCID", "Author") + "An entry.\n", {"native_header_invalid"}),
    ],
)
def test_a_fragment_has_a_header_and_a_text(candidate: Path, content: str, codes: set[str]) -> None:
    """Refuse a fragment without a valid header and one with nothing after it."""
    name = "changelog.d/one.added.md"
    (candidate / name).write_text(content, encoding="utf-8")
    reasons = validate_source_provenance(candidate).reasons
    assert {reason.code for reason in reasons if reason.path == name} == codes


def test_a_release_compiles_the_fragments_into_the_changelog(candidate: Path) -> None:
    """Run the make target: the entries stand under the release, the older text stays, the fragments go."""
    entries = {
        "one.added": "The first entry, wrapped by\nits author.",
        "two.fixed": "The second entry.",
        "three.fixed": "The third entry.",
    }
    for name, entry in entries.items():
        (candidate / f"changelog.d/{name}.md").write_text(f"{HEADER}{entry}\n", encoding="utf-8")
    before = (candidate / "CHANGELOG.md").read_text(encoding="utf-8")
    refused = subprocess.run(
        ["make", "changelog"], cwd=candidate, capture_output=True, timeout=60, check=False
    )
    assert refused.returncode != 0
    assert len(changelog_fragments(candidate)) == 3
    result = subprocess.run(
        ["make", "changelog", "VERSION=99.0.0"],
        cwd=candidate,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    after = (candidate / "CHANGELOG.md").read_text(encoding="utf-8")
    added = re.search(r"(?ms)^## \[99\.0\.0\] - (\S+)\n.*", after)
    assert added is not None
    assert added[0] == (
        f"## [99.0.0] - {added[1]}\n\n### Added\n\n- The first entry, wrapped by\n  its author.\n\n"
        "### Fixed\n\n- The third entry.\n- The second entry.\n"
    )
    assert after.replace("\n" + added[0], "") == before
    assert changelog_fragments(candidate) == frozenset()


def test_an_unreleased_entry_that_describes_a_tool_names_no_version() -> None:
    """The receipts hold the versions of the tools; an entry names one only when it reports a move."""
    unreleased = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8").split("\n## [")[1]
    assert unreleased.startswith("Unreleased]")
    tool = re.compile(r"(?:Harden-Runner|Semgrep|lychee|osv-scanner|Vale) [0-9]")
    entries = [line for line in unreleased.splitlines() if " moves " not in line]
    assert [line for line in entries if tool.search(line)] == []
