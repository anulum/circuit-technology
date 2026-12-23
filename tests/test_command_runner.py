# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CIRCUIT-TECHNOLOGY — process launcher behaviour
"""Exercise the one launcher of child processes with real children."""

from __future__ import annotations

import ast
import sys
from pathlib import Path

import pytest

from command_runner import ChildUnavailableError, run_child

ROOT = Path(__file__).resolve().parents[1]
ECHO = "import sys; sys.stdout.buffer.write(sys.stdin.buffer.read()); sys.stderr.write('noise')"


def test_captured_output_and_status_are_returned(tmp_path: Path) -> None:
    """Pass input to the child and return its status and output, without its error stream."""
    echo = [sys.executable, "-c", ECHO]
    assert run_child(echo, cwd=tmp_path, timeout=60, input_bytes=b"a\0b") == (0, b"a\0b")
    leave = [sys.executable, "-c", "raise SystemExit(5)"]
    assert run_child(leave, cwd=tmp_path, timeout=60) == (5, b"")


def test_files_receive_both_streams_and_nothing_is_returned(tmp_path: Path) -> None:
    """Send both streams to the caller's files."""
    with (tmp_path / "out").open("w+b") as out, (tmp_path / "err").open("w+b") as err:
        result = run_child(
            [sys.executable, "-c", ECHO],
            cwd=tmp_path,
            timeout=60,
            input_bytes=b"x",
            stdout=out,
            stderr=err,
        )
    assert result == (0, b"")
    assert (tmp_path / "out").read_bytes() == b"x"
    assert (tmp_path / "err").read_bytes() == b"noise"


def test_a_given_environment_is_complete_and_the_directory_is_used(tmp_path: Path) -> None:
    """Replace the parent's environment and start in the given directory."""
    script = "import os; print(os.environ['ONLY'], os.environ.get('HOME', '-'), os.getcwd())"
    status, output = run_child(
        [sys.executable, "-c", script], cwd=tmp_path, timeout=60, environment={"ONLY": "1"}
    )
    assert (status, output.decode().split()) == (0, ["1", "-", str(tmp_path)])


@pytest.mark.parametrize(
    ("command", "failure"),
    [
        (["/nonexistent/executable"], "FileNotFoundError"),
        ([sys.executable, "-c", "import time; time.sleep(60)"], "TimeoutExpired"),
    ],
)
def test_a_child_that_does_not_start_or_finish_is_unavailable(
    tmp_path: Path, command: list[str], failure: str
) -> None:
    """Raise one exception that names the failure's class and no native text."""
    with pytest.raises(ChildUnavailableError) as raised:
        run_child(command, cwd=tmp_path, timeout=0.5)
    assert str(raised.value) == failure


def test_no_other_tool_imports_the_process_module() -> None:
    """Keep the reviewed scanner exceptions in one place."""
    importers = []
    for path in sorted((ROOT / "tools").glob("*.py")):
        nodes = list(ast.walk(ast.parse(path.read_text(encoding="utf-8"))))
        names = {
            alias.name for node in nodes if isinstance(node, ast.Import) for alias in node.names
        }
        names |= {node.module for node in nodes if isinstance(node, ast.ImportFrom) and node.module}
        if "subprocess" in names:
            importers.append(path.name)
    assert importers == ["command_runner.py"]
