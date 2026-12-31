# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CIRCUIT-TECHNOLOGY — settings of a test run
"""Run small test files under the repository's own test settings."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

PLACES = """
import pytest

SEEN = []


@pytest.mark.parametrize("place", range(6))
def test_place(place):
    SEEN.append(place)
    assert SEEN == list(range(place + 1))
"""


def run_tests(root: Path, source: str, *options: str) -> subprocess.CompletedProcess[str]:
    """Run one test file with the settings of the repository.

    Parameters
    ----------
    root : Path
        Fresh directory outside the repository.
    source : str
        Text of the test file.
    *options : str
        Further options of pytest.

    Returns
    -------
    subprocess.CompletedProcess[str]
        Exit status and both texts.
    """
    shutil.copyfile(ROOT / "pyproject.toml", root / "pyproject.toml")
    (root / "tests").mkdir(exist_ok=True)
    (root / "tests/test_planted.py").write_text(source, encoding="utf-8")
    return subprocess.run(
        [sys.executable, "-m", "pytest", *options],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )


def test_tests_that_need_the_order_of_their_file_fail(tmp_path: Path) -> None:
    """Shuffle by default, name the seed, and repeat the order of a seed.

    Parameters
    ----------
    tmp_path : Path
        Fresh directory outside the repository.
    """
    assert run_tests(tmp_path, PLACES, "-p", "no:randomly").returncode == 0
    assert "\nUsing --randomly-seed=" in run_tests(tmp_path, PLACES).stdout
    first, second, other = (
        run_tests(tmp_path, PLACES, "--verbose", "--randomly-seed", seed) for seed in "112"
    )
    assert first.returncode == other.returncode == 1
    orders = [
        [
            line.split()[0]
            for line in run.stdout.splitlines()
            if " PASSED " in line or " FAILED " in line
        ]
        for run in (first, second, other)
    ]
    assert orders[0] == orders[1] != orders[2]


@pytest.mark.parametrize(
    "statement",
    [
        pytest.param("__import__('warnings').warn('old', DeprecationWarning)", id="deprecation"),
        pytest.param("open(__file__)", id="a file that stays open"),
    ],
)
def test_a_warning_fails_the_test_that_causes_it(tmp_path: Path, statement: str) -> None:
    """Fail on a warning that the same run without the setting only reports.

    Parameters
    ----------
    tmp_path : Path
        Fresh directory outside the repository.
    statement : str
        Statement that causes the warning.
    """
    source = f"def test_planted():\n    {statement}\n"
    reported = run_tests(tmp_path, source, "-o", "filterwarnings=default")
    assert reported.returncode == 0, reported.stdout
    assert "1 warning" in reported.stdout
    refused = run_tests(tmp_path, source)
    assert refused.returncode == 1
    assert "1 failed" in refused.stdout


def test_the_complete_run_takes_its_order_from_the_commit(tmp_path: Path) -> None:
    """Give every run of one commit the same order, and any order on request.

    Parameters
    ----------
    tmp_path : Path
        Fresh directory outside the repository.
    """
    shutil.copyfile(ROOT / "Makefile", tmp_path / "Makefile")
    (tmp_path / ".venv").symlink_to(ROOT / ".venv", target_is_directory=True)
    author = ["-c", "user.name=Nobody", "-c", "user.email=nobody@example.invalid"]
    for arguments in (["init", "-q"], [*author, "commit", "-q", "--allow-empty", "-m", "first"]):
        subprocess.run(["git", *arguments], cwd=tmp_path, check=True, timeout=300)
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=tmp_path, check=True, capture_output=True, text=True
    ).stdout
    for argument, seed in (("--silent", int(commit[:8], 16)), ("TEST_SEED=7", 7)):
        shown = subprocess.run(
            ["/usr/bin/make", "--dry-run", argument, "test-ci"],
            cwd=tmp_path,
            check=True,
            capture_output=True,
            text=True,
            timeout=300,
        ).stdout
        assert f" --randomly-seed={seed} " in shown


def test_every_tool_is_named_for_the_type_check_of_the_test_run() -> None:
    """The list in the settings holds each module of tools once, and nothing else."""
    document = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    named = document["tool"]["pytest"]["ini_options"]["typeguard-packages"]
    present = {path.stem for path in (ROOT / "tools").glob("*.py")} - {"__init__"}
    assert named == sorted(present)


def test_a_result_of_another_type_than_the_annotation_fails_its_test(tmp_path: Path) -> None:
    """A tool that returns text where its annotation names a number ends the test run.

    Parameters
    ----------
    tmp_path : Path
        Fresh directory outside the repository.
    """
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools/command_runner.py").write_text(
        "def count(value: object) -> int:\n    return value\n", encoding="utf-8"
    )
    source = "from command_runner import count\n\n\ndef test_count():\n    assert count({})\n"
    assert run_tests(tmp_path, source.format("1")).returncode == 0
    refused = run_tests(tmp_path, source.format("'1'"))
    assert refused.returncode == 1
    assert "TypeCheckError: the return value (str) is not an instance of int" in refused.stdout
