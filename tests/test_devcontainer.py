# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CIRCUIT-TECHNOLOGY — development container agreement
"""Keep the development container equal to the environment that the workflows build."""

from __future__ import annotations

import json
import re
from pathlib import Path

import yaml

from workflow_rules import APPROVED_OPERATIONS, BASE_OPERATIONS, UV_CHECKSUM

ROOT = Path(__file__).resolve().parents[1]
CONTAINER = ROOT / ".devcontainer/devcontainer.json"
SETUP = ROOT / ".devcontainer/setup.sh"
IMAGE = re.compile(r"mcr\.microsoft\.com/devcontainers/base:ubuntu-24\.04@sha256:[0-9a-f]{64}")
WORKSPACE = "$" + "{{ github.workspace }}"


def _code() -> str:
    lines = SETUP.read_text(encoding="utf-8").splitlines()
    return "\n".join(line for line in lines if line.strip() and not line.startswith("#")) + "\n"


def test_the_image_is_pinned_and_gets_no_privilege() -> None:
    """Name the runner's system by digest, with no feature, mount, extension or argument beside it."""
    document = json.loads(CONTAINER.read_text(encoding="utf-8"))
    assert set(document) == {"name", "image", "postCreateCommand", "remoteEnv"}
    assert IMAGE.fullmatch(document["image"])
    assert document["postCreateCommand"] == "bash .devcontainer/setup.sh"


def test_the_container_has_the_environment_of_the_workflow() -> None:
    """Give every command the settings of the workflow, and export them while setting up."""
    workflow = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
    settings = {**workflow["env"], **workflow["jobs"]["validation"]["env"]}
    expected = {
        name: str(value).replace(WORKSPACE, "${containerWorkspaceFolder}")
        for name, value in settings.items()
        if not name.startswith("CI_")
    }
    expected["UV_PYTHON_INSTALL_DIR"] = "${containerWorkspaceFolder}/.tool-cache/python"
    expected["CIRCUIT_TECHNOLOGY_REJECTION_PYTHON"] = (
        "${containerWorkspaceFolder}/.tool-cache/python-rejection/bin/python"
    )
    environment = json.loads(CONTAINER.read_text(encoding="utf-8"))["remoteEnv"]
    assert environment == expected
    code = _code()
    for name, value in environment.items():
        if not name.endswith("_REJECTION_PYTHON"):
            local = value.replace("${containerWorkspaceFolder}", "${PWD}")
            assert f'export {name}="{local}"\n' in code


def test_the_setup_checks_the_uv_of_the_workflow_before_it_unpacks_it() -> None:
    """Download one archive, the release that the workflow installs, and compare its digest first."""
    workflow = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
    steps = workflow["jobs"]["validation"]["steps"]
    version = next(x["with"]["version"] for x in steps if "setup-uv@" in x.get("uses", ""))
    code = _code()
    assert f'readonly UV_VERSION="{version}"\n' in code
    assert f'readonly UV_SHA256="{UV_CHECKSUM}"\n' in code
    assert code.count("curl ") == 1
    order = [
        code.index(x) for x in ("curl ", "sha256sum --check --strict", "tar --extract", "\nuv ")
    ]
    assert order == sorted(order)


def test_the_setup_runs_the_commands_of_the_workflow() -> None:
    """Run what the workflow runs before its checks, in the same order, and stop at the first failure."""
    commands = [value for kind, value in BASE_OPERATIONS if kind == "run"]
    commands += [
        value
        for kind, value in APPROVED_OPERATIONS["ci.yml"][len(BASE_OPERATIONS) :]
        if kind == "run" and value not in {"make ci", "make second-types"}
    ]
    code = _code()
    positions = [code.find("\n" + command + "\n") for command in commands]
    assert len(positions) == 4
    assert -1 not in positions
    assert positions == sorted(positions)
    assert "\nset -euo pipefail\n" in "\n" + code
    assert not re.search(r"\|\s*(?:bash|sh)\b|sudo |apt-get|pip install", code)
