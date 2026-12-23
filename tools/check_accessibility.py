# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CIRCUIT-TECHNOLOGY — accessibility of the built documentation
"""Check every page of the built documentation against WCAG 2.0, 2.1 and 2.2, levels A and AA, with axe-core.

Google Chrome opens each page of a temporary copy of the site, with every host name unresolvable, and axe-core judges
the rendered page. Every violation is refused, whatever its impact. So is a page that asks for a remote resource, or
with a file that does not load: without its stylesheet, axe-core would judge the browser's defaults. A browser that is
missing or gives no answer is unavailable, never a pass. Automatic rules find only part of the possible barriers.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import secrets
import shutil
import sys
import tempfile
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO, TextIO, TypedDict

from command_runner import ChildUnavailableError, run_child
from documentation_policy import SITE_PATH
from repository_policy import InventoryIssue, admit_root, read_inventory_input

SITE = ".tool-cache/site"
#: package/axe.min.js of the npm package axe-core 4.14.1, unchanged; its licence, MPL-2.0, lies beside it.
AXE = "vendor/axe-core-4.14.1/axe.min.js"
AXE_SHA256 = "29348999450cdf2849a8e70b7912fc2da85a849da39c0d0d5394f51d4a9ed95c"
BROWSER = "google-chrome"
RULES = ("wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa")
MAX_PAGES = 500
MAX_PAGE_BYTES = 8_388_608
ATTEMPTS = 3
WORKERS = 4
TIMEOUT_SECONDS = 120.0
DIAGNOSTIC_BYTES = 4096
#: Chrome puts a socket below its temporary directory. The path of a Unix socket holds at most 107 bytes, so that
#: directory needs a short path of its own.
SOCKET_LIMIT = 107
SOCKET_SUFFIX = "/axe-12345678/499/.org.chromium.Chromium.123456/SingletonSocket"
#: Runs before anything else in the page and records every file of the site that an element fails to load.
RECORDER = """
var unloaded = [];
window.addEventListener('error', function (event) {
  var address = event.target.href || event.target.src || '';
  if (address.indexOf('file:') === 0) { unloaded.push(address); }
}, true);
"""
#: Runs in the page one second after its load event, when the theme's own scripts have finished. The result is left as
#: a comment; its hyphens are written as escapes, so that no text of the page can end the comment.
RUNNER = """
window.addEventListener('load', function () { setTimeout(function () {
  axe.run(document, {runOnly: {type: 'tag', values: %(rules)s}}).then(function (result) {
    var answer = {
      remote: performance.getEntriesByType('resource').map(function (entry) { return entry.name; })
        .filter(function (name) { return name.indexOf('file:') !== 0; }),
      unloaded: unloaded,
      violations: result.violations.map(function (violation) {
        return {rule: violation.id, impact: violation.impact, targets: violation.nodes.map(function (node) {
          return node.target.join(' '); })}; })
    };
    var text = JSON.stringify(answer).replace(/-/g, '\\\\u002d');
    document.documentElement.appendChild(document.createComment('%(marker)s ' + text));
  });
}, 1000); });
"""


class _Violation(TypedDict):
    rule: str
    impact: str | None
    targets: list[str]


class _Answer(TypedDict):
    remote: list[str]
    unloaded: list[str]
    violations: list[_Violation]


@dataclass(frozen=True)
class AccessibilityFinding:
    """Name one rule that a page breaks.

    Parameters
    ----------
    page : str
        Page, relative to the site.
    rule : str
        Identifier of the axe-core rule.
    impact : str
        Impact that axe-core states.
    targets : tuple of str
        Selectors of the failing elements.
    """

    page: str
    rule: str
    impact: str
    targets: tuple[str, ...]


@dataclass(frozen=True)
class AccessibilityReport:
    """Describe the check of the whole built site.

    Parameters
    ----------
    reasons : tuple of InventoryIssue
        Every failure, by page or input.
    pages : int
        Number of pages of the site.
    findings : tuple of AccessibilityFinding
        Every violation.
    """

    reasons: tuple[InventoryIssue, ...]
    pages: int = 0
    findings: tuple[AccessibilityFinding, ...] = ()

    @property
    def exit_code(self) -> int:
        """Return invocation, availability, refusal, then success precedence."""
        return max((reason.exit_code for reason in self.reasons), default=0)

    def as_dict(self) -> dict[str, object]:
        """Return the pages, the violations with at most five elements each, and the failures."""
        return {
            "gate": "accessibility",
            "scope": "built_documentation_site",
            "status": {0: "pass", 2: "refused", 3: "unavailable", 4: "invalid"}[self.exit_code],
            "pages": self.pages,
            "findings": [
                {"page": x.page, "rule": x.rule, "impact": x.impact, "targets": list(x.targets[:5])}
                for x in self.findings
            ],
            "reasons": [{"path": x.path, "code": x.code} for x in self.reasons],
        }


def short_directory(
    candidates: Iterable[Path], limit: int = SOCKET_LIMIT - len(SOCKET_SUFFIX)
) -> Path | None:
    """Return the first writable directory whose path leaves room for the browser's socket.

    Parameters
    ----------
    candidates : collections.abc.Iterable of pathlib.Path
        Directories in the order of preference.
    limit : int
        Longest admitted path in bytes.

    Returns
    -------
    pathlib.Path or None
        The directory, or None when no candidate fits.
    """
    for path in candidates:
        if len(os.fsencode(path)) <= limit and path.is_dir() and os.access(path, os.W_OK | os.X_OK):
            return path
    return None


def _pages(site: Path) -> list[str] | InventoryIssue:
    if site.is_symlink() or not site.is_dir():
        return InventoryIssue(SITE, "site_unavailable", 3)
    pages = sorted(path.relative_to(site).as_posix() for path in site.rglob("*.html"))
    if not pages:
        return InventoryIssue(SITE, "site_without_pages")
    if len(pages) > MAX_PAGES:
        return InventoryIssue(SITE, "site_too_large")
    return pages


def _instrument(site: Path, page: str, scripts: str) -> InventoryIssue | None:
    path = site / page
    if path.is_symlink():
        return InventoryIssue(page, "page_link_refused")
    data = path.read_bytes()
    if len(data) > MAX_PAGE_BYTES:
        return InventoryIssue(page, "page_too_large")
    text = data.decode("utf-8", "replace")
    if text.count("<head>") != 1 or text.count("</body>") != 1:
        return InventoryIssue(page, "page_form_not_supported")
    if page == "404.html":
        # The server returns this page at any address, so it names its files from the root of the host.
        text = text.replace(f'="{SITE_PATH}', '="./')
    text = text.replace("<head>", f"<head><script>{RECORDER}</script>")
    path.write_text(text.replace("</body>", scripts + "</body>"), encoding="utf-8")
    return None


def _report_failure(page: str, status: int, stream: BinaryIO) -> None:
    stream.seek(max(0, stream.seek(0, os.SEEK_END) - DIAGNOSTIC_BYTES))
    tail = stream.read().decode("utf-8", "replace")
    sys.stderr.write(
        f"{page}: the browser exited with status {status}; its last messages:\n{tail}\n"
    )


def _render(browser: str, page: Path, name: str, folder: Path) -> str | InventoryIssue:
    folder.mkdir(exist_ok=True)
    command = [
        browser,
        "--headless=new",
        "--disable-gpu",
        "--no-first-run",
        f"--user-data-dir={folder / 'profile'}",
        "--host-resolver-rules=MAP * ~NOTFOUND",
        "--virtual-time-budget=60000",
        "--dump-dom",
        page.as_uri(),
    ]
    with tempfile.TemporaryFile() as messages:
        try:
            status, output = run_child(
                command,
                cwd=page.parent,
                timeout=TIMEOUT_SECONDS,
                environment={**os.environ, "TMPDIR": str(folder)},
                stderr=messages,
            )
        except ChildUnavailableError:
            return InventoryIssue(name, "browser_unavailable", 3)
        if status != 0:
            _report_failure(name, status, messages)
            return InventoryIssue(name, "browser_failed", 3)
    return output.decode("utf-8", "replace")


def _check_page(
    browser: str, page: Path, name: str, folder: Path, marker: str
) -> tuple[list[InventoryIssue], list[AccessibilityFinding]]:
    for _ in range(ATTEMPTS):
        text = _render(browser, page, name, folder)
        if isinstance(text, InventoryIssue):
            return [text], []
        match = re.search(f"<!--{marker} (.*?)-->", text, re.S)
        if match is not None:
            answer: _Answer = json.loads(match[1])
            issues = [InventoryIssue(name, "remote_request")] if answer["remote"] else []
            if answer["unloaded"]:
                issues.append(InventoryIssue(name, "file_not_loaded"))
            return issues, [
                AccessibilityFinding(name, x["rule"], str(x["impact"]), tuple(x["targets"]))
                for x in answer["violations"]
            ]
    return [InventoryIssue(name, "axe_without_result", 3)], []


def check_accessibility(root: Path, *, browser: str = BROWSER) -> AccessibilityReport:
    """Check every page of the built documentation of a checkout.

    Parameters
    ----------
    root : pathlib.Path
        Repository with the built site and the selected axe-core.
    browser : str
        Google Chrome or Chromium, by name or path.

    Returns
    -------
    AccessibilityReport
        Every violation and every failure; the built site itself is not changed.
    """
    admitted = admit_root(root)
    if isinstance(admitted, InventoryIssue):
        return AccessibilityReport((admitted,))
    axe = read_inventory_input(admitted, AXE)
    if isinstance(axe, InventoryIssue):
        return AccessibilityReport((axe,))
    if hashlib.sha256(axe).hexdigest() != AXE_SHA256:
        return AccessibilityReport((InventoryIssue(AXE, "axe_not_selected"),))
    pages = _pages(admitted / SITE)
    if isinstance(pages, InventoryIssue):
        return AccessibilityReport((pages,))
    named = (os.environ.get(name) for name in ("XDG_RUNTIME_DIR", "RUNNER_TEMP"))
    base = short_directory([Path(tempfile.gettempdir()), *(Path(x) for x in named if x)])
    if base is None:
        return AccessibilityReport((InventoryIssue("browser_profile", "profile_path_too_long", 3),))
    # No page can know this marker, so none can leave a result of its own.
    marker = "AXE-RESULT " + secrets.token_hex(16)
    with (
        tempfile.TemporaryDirectory(prefix="accessibility-") as work,
        tempfile.TemporaryDirectory(
            prefix="axe-", dir=base, ignore_cleanup_errors=True
        ) as profiles,
        ThreadPoolExecutor(WORKERS) as pool,
    ):
        site, library = Path(work) / "site", Path(work) / "axe.min.js"
        shutil.copytree(admitted / SITE, site, symlinks=True)
        library.write_bytes(axe)
        runner = RUNNER % {"rules": json.dumps(RULES), "marker": marker}
        scripts = f'<script src="{library.as_uri()}"></script><script>{runner}</script>'
        refused = {page: _instrument(site, page, scripts) for page in pages}
        ready = [page for page in pages if refused[page] is None]
        results = list(
            pool.map(
                lambda item: _check_page(
                    browser, site / item[1], item[1], Path(profiles) / str(item[0]), marker
                ),
                enumerate(ready),
            )
        )
    reasons = [issue for issue in refused.values() if issue is not None]
    reasons += [issue for issues, _ in results for issue in issues]
    findings = tuple(finding for _, found in results for finding in found)
    if findings:
        reasons.append(InventoryIssue(SITE, "accessibility_violation"))
    return AccessibilityReport(tuple(reasons), len(pages), findings)


class _Arguments(argparse.Namespace):
    root: str
    browser: str
    json: bool


def main(argv: list[str] | None = None, *, stdout: TextIO | None = None) -> int:
    """Check the built documentation and write one report.

    Parameters
    ----------
    argv : list of str or None
        Explicit arguments, or process arguments when None.
    stdout : text stream or None
        Report destination, defaulting to standard output.

    Returns
    -------
    int
        Zero when every page passed, 2 for a refusal, 3 for an unavailable input, browser or output, and 4 for an
        invalid invocation.
    """
    parser = argparse.ArgumentParser(description=__doc__, exit_on_error=False)
    parser.add_argument("--root", default=".", help="Repository with the built documentation.")
    parser.add_argument("--browser", default=BROWSER, help="Google Chrome or Chromium.")
    parser.add_argument("--json", action="store_true", help="Emit a JSON report.")
    json_output = True
    try:
        args, unknown = parser.parse_known_args(argv, namespace=_Arguments())
    except argparse.ArgumentError:
        report = AccessibilityReport((InventoryIssue("invocation", "invalid_arguments", 4),))
    else:
        json_output = args.json
        report = (
            AccessibilityReport((InventoryIssue("invocation", "unknown_arguments", 4),))
            if unknown
            else check_accessibility(Path(args.root), browser=args.browser)
        )
    document = report.as_dict()
    text = (
        json.dumps(document, indent=2) + "\n"
        if json_output
        else f"accessibility: {document['status']}\n"
        + "".join(f"{x.page}: {x.rule}: {', '.join(x.targets[:5])}\n" for x in report.findings)
        + "".join(f"{x.path}: {x.code}\n" for x in report.reasons)
    )
    destination = sys.stdout if stdout is None else stdout
    try:
        destination.write(text)
        destination.flush()
    except (OSError, ValueError):
        return max(3, report.exit_code)
    return report.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
