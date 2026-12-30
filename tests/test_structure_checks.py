# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CIRCUIT-TECHNOLOGY — structure checks of the tools
"""Run each structure check on a sound copy of the tools and on the copy with one fault."""

from __future__ import annotations

import re
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest

from preflight_checks import CHECKS, run_check

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def copied_tools(tmp_path: Path) -> Path:
    """Copy the maintained Python files with the settings that the checks read.

    Parameters
    ----------
    tmp_path : Path
        Fresh directory outside the repository.

    Returns
    -------
    Path
        Root of the copy, with the environment of the repository.
    """
    for name in ("tools", "tests"):
        (tmp_path / name).mkdir()
        for source in (ROOT / name).glob("*.py"):
            shutil.copyfile(source, tmp_path / name / source.name)
    for name in ("Makefile", "pyproject.toml", "requirements-dev.in"):
        shutil.copyfile(ROOT / name, tmp_path / name)
    (tmp_path / ".venv").symlink_to(ROOT / ".venv", target_is_directory=True)
    return tmp_path


def report(root: Path, name: str) -> subprocess.CompletedProcess[str]:
    """Run the command of one preflight check, whose texts the preflight does not show.

    Parameters
    ----------
    root : Path
        Copy that the check reads.
    name : str
        Name of the check.

    Returns
    -------
    subprocess.CompletedProcess[str]
        Exit status and both texts.
    """
    return subprocess.run(
        next(check.command for check in CHECKS if check.name == name),
        cwd=root,
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )


@pytest.mark.parametrize(
    ("name", "file", "old", "new", "fault"),
    [
        pytest.param(
            "import-layers",
            "tools/workflow_rules.py",
            "\nfrom dataclasses import dataclass\n",
            "\nfrom dataclasses import dataclass\n\nfrom workflow_yaml import load_workflow_yaml\n",
            "tools.workflow_rules is not allowed to import workflow_yaml",
            id="a low module imports a high one",
        ),
        pytest.param(
            "import-layers",
            "tools/documentation_html.py",
            "",
            "\n\ndef late() -> None:\n    import command_runner\n",
            "tools.documentation_html is not allowed to import command_runner",
            id="a late import of a module above",
        ),
        pytest.param(
            "import-layers",
            "tools/new_module.py",
            "",
            '"""A module that the order does not name."""\n',
            "< new_module",
            id="a module without a place in the order",
        ),
        pytest.param(
            "declared-dependencies",
            "tools/documentation_html.py",
            "",
            "\nimport numpy\n",
            "'numpy' imported but missing from the dependency definitions",
            id="an import that nothing provides",
        ),
        pytest.param(
            "declared-dependencies",
            "tests/test_command_runner.py",
            "",
            "\nimport click\n",
            "'click' imported but it is a transitive dependency",
            id="an import that the development inputs do not declare",
        ),
        pytest.param(
            "declared-dependencies",
            "requirements-dev.in",
            "",
            "click==8.5.1\n",
            "'click' defined as a dependency but not used in the codebase",
            id="a declared dependency that nothing uses",
        ),
        pytest.param(
            "documented-signatures",
            "tools/workflow_yaml.py",
            "    data : bytes\n",
            "    raw : bytes\n",
            "Arguments in the function signature but not in the docstring: [data: bytes]",
            id="an argument that the docstring misnames",
        ),
        pytest.param(
            "documented-signatures",
            "tools/workflow_yaml.py",
            "    data : bytes\n",
            "    data : str\n",
            "type hints in these args do not match: data",
            id="a documented type that is not the annotation",
        ),
        pytest.param(
            "dead-code",
            "tools/documentation_html.py",
            "",
            "\n\ndef first(value: int, spare: int) -> int:\n    return value\n",
            "unused variable 'spare' (100% confidence)",
            id="an argument that its function ignores",
        ),
        pytest.param(
            "dead-code",
            "tests/test_command_runner.py",
            "",
            "\n\ndef stop() -> int:\n    return 1\n    print()\n",
            "unreachable code after 'return' (100% confidence)",
            id="a statement that nothing reaches",
        ),
        pytest.param(
            "ruff",
            "tools/documentation_html.py",
            "",
            '\n\ndef branches(value: int) -> None:\n    """Branch too often."""\n'
            + "    if value:\n        value += 1\n" * 36,
            "`branches` is too complex (37 > 36)",
            id="a function above the ceiling of complexity",
        ),
    ],
)
def test_structure_check_refuses_the_fault_only(
    copied_tools: Path, name: str, file: str, old: str, new: str, fault: str
) -> None:
    """Pass the tools as they stand, then refuse the one fault that is planted and name it.

    Parameters
    ----------
    copied_tools : Path
        Copy that the check reads.
    name : str
        Name of the check in the preflight.
    file : str
        Changed file of the copy.
    old : str
        Text that occurs once in it; empty for an addition at the end.
    new : str
        Text in its place.
    fault : str
        Words of the report that name the fault.
    """
    assert run_check(copied_tools, name).code == "check_passed"
    path = copied_tools / file
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    if old:
        assert text.count(old) == 1
        path.write_text(text.replace(old, new), encoding="utf-8")
    else:
        path.write_text(text + new, encoding="utf-8")
    faulty = report(copied_tools, name)
    assert faulty.returncode != 0
    assert fault in " ".join((faulty.stdout + faulty.stderr).split())


def test_an_unused_name_is_listed_for_review(copied_tools: Path) -> None:
    """List a function that no tool uses, without a refusal, but refuse a missing folder.

    Parameters
    ----------
    copied_tools : Path
        Copy that the report reads.
    """
    with (copied_tools / "tools/command_runner.py").open("a", encoding="utf-8") as source:
        source.write("\n\ndef nobody_calls_this() -> None:\n    pass\n")
    listed = report(copied_tools, "dead-code")
    assert listed.returncode == 0, (listed.stdout, listed.stderr)
    assert "unused function 'nobody_calls_this' (60% confidence)" in listed.stdout
    shutil.rmtree(copied_tools / "tools")
    assert report(copied_tools, "dead-code").returncode != 0


def test_the_ceiling_of_complexity_is_a_value_that_the_source_reaches() -> None:
    """Refuse a ceiling above the highest value, so that it falls with the source."""
    settings = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    ceiling = settings["tool"]["ruff"]["lint"]["mccabe"]["max-complexity"]
    below = f"lint.mccabe.max-complexity = {ceiling - 1}"
    result = subprocess.run(
        [".venv/bin/ruff", "check", "--no-cache", "--select", "C901", "--config", below]
        + ["--output-format", "concise", "tools", "tests"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    assert result.returncode == 1, result.stderr
    assert set(re.findall(r"\((\d+) > \d+\)", result.stdout)) == {str(ceiling)}
