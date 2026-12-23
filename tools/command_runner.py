# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CIRCUIT-TECHNOLOGY — process launcher
"""Start one direct child process without a shell, and report every failure to run it in one way.

This module is the only one that starts processes. The tools pass it argument vectors that the repository's
source selects, never received input, so its two reviewed scanner exceptions are stated here and nowhere else.
"""

from __future__ import annotations

import subprocess  # nosec B404  # Required bounded native tool execution.
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import BinaryIO


class ChildUnavailableError(Exception):
    """The child could not be started, or it did not finish in time."""


def run_child(
    command: Sequence[str],
    *,
    cwd: Path,
    timeout: float,
    environment: Mapping[str, str] | None = None,
    input_bytes: bytes | None = None,
    stdout: BinaryIO | None = None,
    stderr: BinaryIO | None = None,
) -> tuple[int, bytes]:
    """Run a command once and wait for it.

    Parameters
    ----------
    command : collections.abc.Sequence of str
        Source-selected argument vector, the executable first.
    cwd : pathlib.Path
        Working directory of the child.
    timeout : float
        Seconds after which the child is stopped.
    environment : collections.abc.Mapping of str to str or None
        The child's complete environment; None passes the parent's.
    input_bytes : bytes or None
        Standard input of the child.
    stdout : typing.BinaryIO or None
        File for the standard output; None captures and returns it.
    stderr : typing.BinaryIO or None
        File for the standard error; None captures and discards it.

    Returns
    -------
    tuple of int and bytes
        Exit status and captured standard output, empty when a file received it.

    Raises
    ------
    ChildUnavailableError
        The child did not start or finish. The message names only the kind of failure.

    Notes
    -----
    The call waits for its direct child, also after a timeout. A started tool stays responsible for its own
    descendants; neither their end nor a limit on system resources is attested.
    """
    try:
        result = subprocess.run(  # nosec B603  # Only source-selected argument vectors; no shell.
            list(command),
            cwd=cwd,
            env=environment,
            input=input_bytes,
            stdout=subprocess.PIPE if stdout is None else stdout,
            stderr=subprocess.PIPE if stderr is None else stderr,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as error:
        raise ChildUnavailableError(type(error).__name__) from error
    return result.returncode, result.stdout or b""
