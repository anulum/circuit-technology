# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CIRCUIT-TECHNOLOGY — downloads that outlast a transient failure

"""Run the download command of the make file against a local server that fails for a while."""

from __future__ import annotations

import re
import shlex
import socket
import subprocess
import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
CONTENT = b"the complete file"
REPEATS = "--retry 4 --retry-connrefused --retry-max-time 120 "


@contextmanager
def server(*statuses: int, port: int = 0) -> Iterator[tuple[str, list[str]]]:
    """Serve these answers in turn, the last one for good, and list the requested paths.

    Parameters
    ----------
    *statuses : int
        Status of each answer; only a 200 carries the content.
    port : int
        Port to listen on; a free one when it is 0.

    Yields
    ------
    tuple[str, list[str]]
        Address of the file and the paths that were requested so far.
    """
    requests: list[str] = []

    class Handler(BaseHTTPRequestHandler):
        """Answer with the next status and send the content only with a 200."""

        def do_GET(self) -> None:
            """Send one answer."""
            status = statuses[min(len(requests), len(statuses) - 1)]
            requests.append(self.path)
            body = CONTENT if status == 200 else b"not the file"
            self.send_response(status)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: object) -> None:
            """Keep the test output free of the server's own lines."""

    local = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    thread = Thread(target=local.serve_forever)
    thread.start()
    try:
        yield f"http://127.0.0.1:{local.server_port}/file", requests
    finally:
        local.shutdown()
        thread.join()
        local.server_close()


def download(address: str, target: Path) -> int:
    """Run the command of the make file; only the protocol differs, for the local server.

    Parameters
    ----------
    address : str
        Address on the local server.
    target : Path
        File to write.

    Returns
    -------
    int
        Exit status of the download.
    """
    show = 'show-download: ; @printf "%s" "$(DOWNLOAD)"'
    shown = subprocess.run(
        ["make", "--no-print-directory", "--eval", show, "show-download"],
        cwd=ROOT,
        capture_output=True,
        check=True,
        text=True,
        timeout=300,
    ).stdout
    return subprocess.run(
        [*shlex.split(shown), "--proto", "=http", "--output", str(target), address],
        capture_output=True,
        timeout=300,
    ).returncode


def test_a_download_outlasts_a_server_that_is_unavailable_twice(tmp_path: Path) -> None:
    """Repeat the request after two answers with 503 and keep the complete file only.

    Parameters
    ----------
    tmp_path : Path
        Fresh directory outside the repository.
    """
    target = tmp_path / "file"
    with server(503, 503, 200) as (address, requests):
        assert download(address, target) == 0
    assert target.read_bytes() == CONTENT
    assert len(requests) == 3


def test_a_download_outlasts_a_refused_connection(tmp_path: Path) -> None:
    """Ask again while nothing listens on the port, and keep the file once the server is there.

    Parameters
    ----------
    tmp_path : Path
        Fresh directory outside the repository.
    """
    target = tmp_path / "file"
    with socket.socket() as held, ThreadPoolExecutor(1) as pool:
        held.bind(("127.0.0.1", 0))
        port = held.getsockname()[1]
        result = pool.submit(download, f"http://127.0.0.1:{port}/file", target)
        time.sleep(0.5)
        held.close()
        with server(200, port=port) as (_, requests):
            assert result.result() == 0
    assert target.read_bytes() == CONTENT
    assert len(requests) == 1


def test_a_download_of_a_missing_file_fails_at_once(tmp_path: Path) -> None:
    """Ask once for a file the server does not have and fail.

    Parameters
    ----------
    tmp_path : Path
        Fresh directory outside the repository.
    """
    with server(404) as (address, requests):
        assert download(address, tmp_path / "file") == 22
    assert len(requests) == 1


def test_every_download_repeats_after_a_transient_failure() -> None:
    """Name the program once in the make file, and repeat in the container and the workflows too."""
    lines = (ROOT / "Makefile").read_text(encoding="utf-8").splitlines()
    calls = [line for line in lines if re.search(r"\bcurl\b", line)]
    assert len(calls) == 1
    assert calls[0].startswith("DOWNLOAD := curl ")
    assert sum(line.startswith("\t$(DOWNLOAD) ") for line in lines) == 6
    others = [ROOT / ".devcontainer/setup.sh", *sorted((ROOT / ".github/workflows").glob("*.yml"))]
    texts = [line for file in others for line in file.read_text(encoding="utf-8").splitlines()]
    calls += [line for line in texts if re.search(r"\bcurl --", line)]
    assert len(calls) == 3
    assert all(REPEATS in f"{line} " for line in calls)
