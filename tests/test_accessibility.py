# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CIRCUIT-TECHNOLOGY — accessibility check behaviour
"""Check built pages with the real browser: what passes, what is refused and what is unavailable."""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from check_accessibility import (
    AXE,
    SITE,
    AccessibilityReport,
    check_accessibility,
    main,
    short_directory,
)
from documentation_policy import SITE_PATH

SOURCE = Path(__file__).resolve().parents[1]
HTML = (
    '<!doctype html><html lang="en"><head><title>Page</title>{head}</head>'
    "<body><main><h1>Page</h1><p>Plain text.</p>{body}</main></body></html>"
)
STYLED = '<link rel="stylesheet" href="{}theme.css">'
UNNAMED_IMAGE = '<img src="picture.svg">'
#: What a page would have to contain to pass itself off as checked, were the marker known in advance.
FORGED = '<!--AXE-RESULT {"remote": [], "unloaded": [], "violations": []}-->'
SOUND = {
    "index.html": HTML.format(head=STYLED.format(""), body=""),
    "404.html": HTML.format(head=STYLED.format(SITE_PATH), body=""),
}
UNSOUND = {
    "image.html": HTML.format(head="", body=UNNAMED_IMAGE),
    "forged.html": HTML.format(head="", body=FORGED + UNNAMED_IMAGE),
    "remote.html": HTML.format(
        head="", body='<img alt="Far" src="https://remote.invalid/picture.png">'
    ),
    "unstyled.html": HTML.format(head='<link rel="stylesheet" href="absent.css">', body=""),
    "silent.html": HTML.format(
        head='<meta http-equiv="Content-Security-Policy" content="script-src \'none\'">', body=""
    ),
    "guide/unfinished.html": "<html><head><title>Page</title></head></html>",
    "guide/large.html": HTML.format(head="", body="x" * 8_388_608),
}


def _checkout(root: Path, pages: dict[str, str]) -> Path:
    for name, text in pages.items():
        page = root / SITE / name
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text(text, encoding="utf-8")
    (root / SITE / "theme.css").write_text("main { color: #000; background: #fff }\n")
    (root / SITE / "picture.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg"/>\n')
    (root / AXE).parent.mkdir(parents=True)
    shutil.copyfile(SOURCE / AXE, root / AXE)
    return root


@pytest.fixture
def sound(tmp_path: Path) -> Path:
    """Supply a checkout whose two built pages have no fault."""
    return _checkout(tmp_path / "checkout", SOUND)


@pytest.fixture(scope="module")
def unsound(tmp_path_factory: pytest.TempPathFactory) -> AccessibilityReport:
    """Supply the report on a site whose pages have one planted fault each, beside a sound page."""
    root = _checkout(
        tmp_path_factory.mktemp("unsound") / "checkout",
        {"index.html": SOUND["index.html"], **UNSOUND},
    )
    (root / SITE / "linked.html").symlink_to(root / SITE / "index.html")
    return check_accessibility(root)


def _codes(report: AccessibilityReport) -> tuple[int, set[tuple[str, str]]]:
    return report.exit_code, {(reason.path, reason.code) for reason in report.reasons}


def test_a_site_without_fault_passes_and_stays_as_it_was_built(sound: Path) -> None:
    """Pass both pages, the not-found page with its own address of the theme, and change neither."""
    assert check_accessibility(sound).as_dict() == {
        "gate": "accessibility",
        "scope": "built_documentation_site",
        "status": "pass",
        "pages": 2,
        "findings": [],
        "reasons": [],
    }
    assert {name: (sound / SITE / name).read_text() for name in SOUND} == SOUND


def test_each_planted_fault_is_reported_at_its_page(unsound: AccessibilityReport) -> None:
    """Refuse every faulty page for its own fault, and check the others all the same."""
    assert unsound.pages == 9
    assert _codes(unsound) == (
        3,
        {
            (SITE, "accessibility_violation"),
            ("remote.html", "remote_request"),
            ("unstyled.html", "file_not_loaded"),
            ("silent.html", "axe_without_result"),
            ("guide/unfinished.html", "page_form_not_supported"),
            ("guide/large.html", "page_too_large"),
            ("linked.html", "page_link_refused"),
        },
    )
    assert unsound.as_dict()["status"] == "unavailable"


def test_a_violation_names_its_rule_and_its_element(unsound: AccessibilityReport) -> None:
    """Report the image without a name, also on the page that carries a forged clean result."""
    assert unsound.as_dict()["findings"] == [
        {"page": page, "rule": "image-alt", "impact": "critical", "targets": ["img"]}
        for page in ("forged.html", "image.html")
    ]


@pytest.mark.parametrize(
    ("change", "code", "exit_code"),
    [
        ("missing", "input_unavailable", 3),
        ("linked", "input_link_refused", 2),
        ("changed", "axe_not_selected", 2),
    ],
)
def test_only_the_selected_axe_core_is_used(
    sound: Path, change: str, code: str, exit_code: int
) -> None:
    """Refuse a missing, linked or changed copy of the checking library before any page is opened."""
    axe = sound / AXE
    data = axe.read_bytes()
    axe.unlink()
    if change == "linked":
        axe.symlink_to(SOURCE / AXE)
    elif change == "changed":
        axe.write_bytes(data + b"\n")
    assert _codes(check_accessibility(sound)) == (exit_code, {(AXE, code)})


@pytest.mark.parametrize(
    ("change", "code", "exit_code"),
    [
        ("missing", "site_unavailable", 3),
        ("linked", "site_unavailable", 3),
        ("empty", "site_without_pages", 2),
        ("crowded", "site_too_large", 2),
    ],
)
def test_an_unusable_site_never_passes(sound: Path, change: str, code: str, exit_code: int) -> None:
    """Report a site that is missing, reached through a link, without pages or with too many."""
    site = sound / SITE
    if change == "crowded":
        for number in range(500):
            (site / f"{number}.html").write_text(SOUND["index.html"])
    else:
        shutil.move(site, sound / "elsewhere")
    if change == "linked":
        site.symlink_to(sound / "elsewhere", target_is_directory=True)
    elif change == "empty":
        site.mkdir()
    assert _codes(check_accessibility(sound)) == (exit_code, {(SITE, code)})


def test_a_browser_that_cannot_answer_is_unavailable(
    sound: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Report a missing browser and a program that is none, with that program's status and message."""
    missing = check_accessibility(sound, browser=str(sound / "no-browser"))
    assert _codes(missing) == (3, {(page, "browser_unavailable") for page in SOUND})
    assert capsys.readouterr().err == ""
    other = check_accessibility(sound, browser=sys.executable)
    assert _codes(other) == (3, {(page, "browser_failed") for page in SOUND})
    message = capsys.readouterr().err
    assert message.count("the browser exited with status 2") == 2
    assert "unknown option --headless=new" in message.lower()


def test_the_first_short_writable_directory_is_taken(tmp_path: Path) -> None:
    """Skip a directory whose path is too long for the browser's socket, a missing and a closed one."""
    limit = len(str(tmp_path).encode()) + 8
    deep = tmp_path / ("d" * 20)
    short, closed = tmp_path / "s", tmp_path / "c"
    for directory in (deep, short, closed):
        directory.mkdir()
    closed.chmod(0o500)
    candidates = [deep, tmp_path / "m", closed, short]
    assert short_directory(candidates, limit) == short
    assert short_directory(candidates[:3], limit) is None


def _script(root: Path, environment: dict[str, str]) -> subprocess.CompletedProcess[str]:
    command = ["-m", "coverage", "run", "--branch", "--parallel-mode", "--source=tools"]
    return subprocess.run(
        [
            sys.executable,
            *command,
            str(SOURCE / "tools/check_accessibility.py"),
            "--root",
            str(root),
            "--json",
        ],
        cwd=SOURCE,
        env=environment,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )


def test_the_command_reports_a_host_without_a_short_directory(sound: Path) -> None:
    """Run the command as make does, where every temporary directory is too deep for the socket."""
    deep = sound / ("d" * 60) / ("e" * 60)
    deep.mkdir(parents=True)
    names = {"XDG_RUNTIME_DIR", "RUNNER_TEMP"}
    kept = {name: value for name, value in os.environ.items() if name not in names}
    result = _script(sound, {**kept, "TMPDIR": str(deep)})
    assert result.returncode == 3, result.stderr
    assert json.loads(result.stdout)["reasons"] == [
        {"path": "browser_profile", "code": "profile_path_too_long"}
    ]


def test_reports_and_invalid_invocations(tmp_path: Path) -> None:
    """Write both report forms, refuse unknown arguments and roots, and notice a closed stream."""
    text, document = io.StringIO(), io.StringIO()
    assert main(["--root", str(tmp_path)], stdout=text) == 3
    assert text.getvalue() == f"accessibility: unavailable\n{AXE}: input_unavailable\n"
    assert main(["--root", str(tmp_path), "--json"], stdout=document) == 3
    assert json.loads(document.getvalue())["reasons"] == [
        {"path": AXE, "code": "input_unavailable"}
    ]
    for arguments, code in (
        (["--unknown"], "unknown_arguments"),
        (["--root"], "invalid_arguments"),
        (["--root", "bad\0root", "--json"], "invalid_root"),
    ):
        stream = io.StringIO()
        assert main(arguments, stdout=stream) == 4
        assert code in stream.getvalue()
    closed = io.StringIO()
    closed.close()
    assert main(["--unknown"], stdout=closed) == 4
    assert main(["--root", str(tmp_path)], stdout=closed) == 3
