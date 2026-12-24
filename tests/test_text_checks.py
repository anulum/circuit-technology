# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CIRCUIT-TECHNOLOGY — text checks of the commit hooks

"""Run each configured text hook on a sound and on a faulty file."""

from __future__ import annotations

import shlex
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]


def command(name: str) -> list[str]:
    """Return the configured command of a hook.

    Parameters
    ----------
    name : str
        Hook identifier in the commit configuration.

    Returns
    -------
    list of str
        Program and arguments, without the files.
    """
    configuration = yaml.safe_load((ROOT / ".pre-commit-config.yaml").read_text(encoding="utf-8"))
    entries = {item["id"]: item["entry"] for item in configuration["repos"][0]["hooks"]}
    return shlex.split(entries[name])


def hook(name: str, path: Path) -> int:
    """Return the exit status of a configured hook for one file.

    Parameters
    ----------
    name : str
        Hook identifier in the commit configuration.
    path : pathlib.Path
        File that the hook receives, as from the hook runner.

    Returns
    -------
    int
        Zero when the hook accepts the file.
    """
    return subprocess.run(
        [*command(name), str(path)], cwd=ROOT, capture_output=True, timeout=60
    ).returncode


@pytest.mark.parametrize(
    ("name", "file", "sound", "faulty"),
    [
        ("typos", "note.md", "The colour of the centre.\n", "The {us} of the centre.\n"),
        ("typos", "note.py", "# Receive the value.\n", "# {typo} the value.\n"),
        ("markdown", "note.md", "# Title\n\n- item\n", "# Title\n- item\n"),
        ("prose", "note.md", "A measured result.\n", "A seamless result.\n"),
        ("yaml", "note.yaml", "key: true\n", "key: yes\n"),
        ("toml", "note.toml", "key = 1\n", "key   =   1\n"),
        ("shell", "note.sh", '#!/bin/sh\nls "$1"\n', "#!/bin/sh\nls $1\n"),
        ("commit-subject", "message", "fix(core): keep the sign\n", "Keep the sign\n"),
        ("commit-subject", "message", "docs: name the unit\n", "fixup! docs: name the unit\n"),
    ],
)
def test_configured_hook_refuses_the_fault_only(
    tmp_path: Path, name: str, file: str, sound: str, faulty: str
) -> None:
    """Accept a sound file and refuse the same file with one fault.

    Parameters
    ----------
    tmp_path : pathlib.Path
        Fresh directory outside the repository.
    name : str
        Hook identifier.
    file : str
        File name, whose suffix selects the rules.
    sound : str
        Content that the hook must accept.
    faulty : str
        Content with one fault; its misspellings are put together here, so that the hook accepts
        this file.
    """
    path = tmp_path / file
    path.write_text(sound, encoding="utf-8")
    assert hook(name, path) == 0
    path.write_text(faulty.format(us="col" + "or", typo="Rec" + "ieve"), encoding="utf-8")
    assert hook(name, path) != 0


def test_prose_hook_refuses_a_rule_that_does_not_exist(tmp_path: Path) -> None:
    """Fail when the settings name a missing rule instead of passing without it.

    Parameters
    ----------
    tmp_path : pathlib.Path
        Fresh directory outside the repository.
    """
    path, settings = tmp_path / "note.md", tmp_path / "settings.ini"
    path.write_text("A measured result.\n", encoding="utf-8")
    text = (ROOT / ".vale.ini").read_text(encoding="utf-8")
    text = text.replace("StylesPath = .vale", f"StylesPath = {ROOT}/.vale")
    entry = [str(settings) if part == ".vale.ini" else part for part in command("prose")]
    for rules, accepted in ((text, True), (f"{text}House.Absent = YES\n", False)):
        settings.write_text(rules, encoding="utf-8")
        run = subprocess.run([*entry, str(path)], cwd=ROOT, capture_output=True, timeout=60)
        assert (run.returncode == 0) is accepted


def test_hook_runner_must_have_the_locked_version() -> None:
    """Refuse a floor of the hook runner that differs from the development lock."""
    configuration = yaml.safe_load((ROOT / ".pre-commit-config.yaml").read_text(encoding="utf-8"))
    lock = (ROOT / "requirements-dev.txt").read_text(encoding="utf-8").splitlines()
    pins = [line.split()[0] for line in lock if line.startswith("pre-commit==")]
    assert pins == [f"pre-commit=={configuration['minimum_pre_commit_version']}"]
