# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2027 Miroslav Šotek. All rights reserved.
# © Code 2020–2027 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CIRCUIT-TECHNOLOGY — real inventory behaviour
"""Run actual maintained checks and ordinary missing-environment refusals."""

from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
from importlib.metadata import distributions
from pathlib import Path

from packaging.utils import canonicalize_name

from preflight import main as run_all
from preflight_checks import main, run_check
from repository_policy import DIRECTORIES, PUBLIC_PATHS, changelog_fragments

ROOT = Path(__file__).resolve().parents[1]


def test_actual_native_and_json_checks_report_their_real_exit() -> None:
    """Execute actual metadata and native Ruff with no fabricated child result."""
    for name in ("repository-metadata", "ruff"):
        result = run_check(ROOT, name)
        assert result.exit_code == 0, result
        assert result.status == "pass"
        assert result.code == "check_passed"
        assert len(str(result.stdout_sha256)) == 64


def test_real_guard_refusal_is_retained(tmp_path: Path) -> None:
    """Run the actual guard with real missing source inputs."""
    (tmp_path / ".venv/bin").mkdir(parents=True)
    (tmp_path / ".venv/bin/python").symlink_to(ROOT / ".venv/bin/python")
    (tmp_path / "tools").mkdir()
    shutil.copyfile(
        ROOT / "tools/check_repository_metadata.py", tmp_path / "tools/check_repository_metadata.py"
    )
    result = run_check(tmp_path, "repository-metadata")
    assert result.status == "unavailable"
    assert result.exit_code == 3
    assert result.code == "check_failed"


def test_native_bootstrap_missing_input_preserves_unavailability(tmp_path: Path) -> None:
    """Propagate the real bootstrap report and exit through the named-check boundary."""
    (tmp_path / ".venv/bin").mkdir(parents=True)
    (tmp_path / ".venv/bin/python").symlink_to(ROOT / ".venv/bin/python")
    (tmp_path / "tools").mkdir()
    shutil.copyfile(
        ROOT / "tools/bootstrap_native_tools.py", tmp_path / "tools/bootstrap_native_tools.py"
    )
    result = run_check(tmp_path, "native-tools")
    assert result.exit_code == 3
    assert result.status == "unavailable"
    assert result.code == "check_failed"


def _checkout_for_tests(root: Path, tests: str) -> None:
    """Write a small checkout whose tests run through the repository's own target.

    Parameters
    ----------
    root : Path
        Empty folder that receives the checkout.
    tests : str
        Content of its only test file.
    """
    for name in ("Makefile", "pyproject.toml"):
        shutil.copyfile(ROOT / name, root / name)
    (root / ".venv").symlink_to(ROOT / ".venv", target_is_directory=True)
    (root / "tools").mkdir()
    (root / "tools/sign.py").write_text(
        "def sign(x: int) -> int:\n    if x < 0:\n        return -1\n    return 1\n"
    )
    (root / "tests").mkdir()
    (root / "tests/test_sign.py").write_text(tests)
    subprocess.run(["git", "init", "-q", "--initial-branch=main"], cwd=root, check=True, timeout=60)
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=test",
            "-c",
            "user.email=test@example.org",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "-q",
            "--allow-empty",
            "--message=test",
        ],
        cwd=root,
        check=True,
        timeout=60,
    )


def test_a_red_test_run_names_its_failed_and_broken_tests(tmp_path: Path) -> None:
    """Name the tests that failed or broke, and nothing of what they said."""
    _checkout_for_tests(
        tmp_path,
        """import pytest
from sign import sign


@pytest.fixture
def broken() -> int:
    raise OSError("PRIVATE_WORDS_OF_A_FIXTURE")


def test_passes() -> None:
    assert sign(-1) == -1


@pytest.mark.parametrize("value", [1, 2])
def test_fails(value: int) -> None:
    print("FAILED tests/test_other.py::test_printed - by a test")
    assert sign(value) == value, "PRIVATE_WORDS_OF_A_TEST"


@pytest.mark.parametrize("value", ["two words"])
def test_fails_with_words(value: str) -> None:
    assert not value


def test_breaks(broken: int) -> None:
    assert sign(broken) == 1
""",
    )
    result = run_check(tmp_path, "tests")
    assert (result.code, result.exit_code) == ("check_failed", 2)
    assert result.failures == (
        "tests/test_sign.py::test_breaks",
        "tests/test_sign.py::test_fails[2]",
        "tests/test_sign.py::test_fails_with_words",
    )
    assert result.as_dict()["failures"] == list(result.failures)
    assert "PRIVATE" not in json.dumps(result.as_dict())
    text = io.StringIO()
    assert run_all(["--root", str(tmp_path), "--only", "tests"], output=text) == 2
    assert "tests: refused (check_failed)\n  tests/test_sign.py::test_breaks\n" in text.getvalue()


def test_a_test_file_that_cannot_be_imported_is_named(tmp_path: Path) -> None:
    """Name the file when pytest finds no test in it."""
    _checkout_for_tests(tmp_path, "import module_that_nobody_has\n")
    assert run_check(tmp_path, "tests").failures == ("tests/test_sign.py",)


def test_a_file_without_complete_coverage_is_named(tmp_path: Path) -> None:
    """Name the file that the tests do not cover when every test passes."""
    _checkout_for_tests(
        tmp_path,
        "from sign import sign\n\n\ndef test_passes() -> None:\n    assert sign(1) == 1\n",
    )
    result = run_check(tmp_path, "tests")
    assert (result.code, result.failures) == ("check_failed", ("tools/sign.py",))


def test_a_long_list_of_failures_says_how_many_it_leaves_out(tmp_path: Path) -> None:
    """Bound the report when a whole suite is red."""
    _checkout_for_tests(
        tmp_path,
        "import pytest\n\n\n@pytest.mark.parametrize('x', range(45))\n"
        "def test_fails(x: int) -> None:\n    assert x < 0\n",
    )
    failures = run_check(tmp_path, "tests").failures
    assert len(failures) == 41
    assert failures[0] == "tests/test_sign.py::test_fails[0]"
    assert failures[-1] == "5 more"


def test_invalid_missing_and_linked_cache_are_distinct(tmp_path: Path) -> None:
    """Refuse unsupported selectors, invalid roots and real unavailable executables."""
    assert run_check(ROOT, "not-a-command").exit_code == 4
    assert run_check(Path("bad\0root"), "ruff").exit_code == 4
    assert run_check(tmp_path, "ruff").code == "required_check_unavailable"
    (tmp_path / "cache").mkdir()
    (tmp_path / ".tool-cache/preflight").rmdir()
    (tmp_path / ".tool-cache").rmdir()
    (tmp_path / ".tool-cache").symlink_to(tmp_path / "cache", target_is_directory=True)
    assert run_check(tmp_path, "ruff").code == "cache_link_refused"


def test_real_broken_source_cannot_forge_a_successful_child_report(tmp_path: Path) -> None:
    """Reject a genuine copied guard after an adverse syntax mutation."""
    (tmp_path / ".venv/bin").mkdir(parents=True)
    (tmp_path / ".venv/bin/python").symlink_to(ROOT / ".venv/bin/python")
    (tmp_path / "tools").mkdir()
    source = (ROOT / "tools/check_repository_metadata.py").read_text()
    (tmp_path / "tools/check_repository_metadata.py").write_text(source + "\ninvalid syntax here\n")
    assert run_check(tmp_path, "repository-metadata").code == "invalid_child_report"


def test_real_wrong_gate_report_is_refused(tmp_path: Path) -> None:
    """Detect an actual copied guard after a source-level report-identity mutation."""
    (tmp_path / ".venv/bin").mkdir(parents=True)
    (tmp_path / ".venv/bin/python").symlink_to(ROOT / ".venv/bin/python")
    (tmp_path / "tools").mkdir()
    source = (ROOT / "tools/check_repository_metadata.py").read_text()
    source = source.replace('"gate": "repository_metadata"', '"gate": "wrong_gate"')
    (tmp_path / "tools/check_repository_metadata.py").write_text(source)
    assert run_check(tmp_path, "repository-metadata").code == "invalid_child_report"


def test_real_native_output_limit_and_nonzero_status(tmp_path: Path) -> None:
    """Bound actual Ruff output and retain native failures without rewriting source."""
    (tmp_path / ".venv/bin").mkdir(parents=True)
    (tmp_path / ".venv/bin/ruff").symlink_to(ROOT / ".venv/bin/ruff")
    (tmp_path / "tools").mkdir()
    (tmp_path / "tests").mkdir()
    source = tmp_path / "tools/invalid.py"
    source.write_text("invalid syntax here\n")
    assert run_check(tmp_path, "ruff").code == "check_failed"
    source.write_text("".join(f"import unused_module_{number}\n" for number in range(15000)))
    result = run_check(tmp_path, "ruff")
    assert result.code == "child_output_limit", result
    assert "unused_module" not in str(result.as_dict())


def test_actual_secret_scanner_uses_only_public_projection(tmp_path: Path) -> None:
    """Run the real scanner on actual selected source and refuse a missing input."""
    assert run_check(ROOT, "gitleaks").exit_code == 0
    assert run_check(ROOT, "source-spdx").exit_code == 0
    result = run_check(tmp_path, "gitleaks")
    assert result.code == "source_projection_refused"
    assert result.exit_code == 3


def test_single_named_check_cli_and_destination_failures(tmp_path: Path) -> None:
    """Exercise actual scoped child CLI and fixed invocation/output diagnostics."""
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "coverage",
            "run",
            "--branch",
            "--parallel-mode",
            "--source=tools",
            str(ROOT / "tools/preflight_checks.py"),
            "--root",
            str(ROOT),
            "--check",
            "repository-metadata",
            "--json",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    assert result.returncode == 0
    assert json.loads(result.stdout)["scope"] == "single_named_infrastructure_check"
    for arguments in (["--check"], ["--unknown"], []):
        stream = io.StringIO()
        assert main(arguments, output=stream) == 4
        assert json.loads(stream.getvalue())["status"] == "invalid"
    closed = io.StringIO()
    closed.close()
    assert main(["--root", str(tmp_path), "--check", "ruff"], output=closed) == 3
    assert main(["--unknown"], output=closed) == 4


def test_real_software_inventories_match_source_bytes_and_installed_versions(
    tmp_path: Path,
) -> None:
    """Exercise actual Make/native SBOM producers and compare independent source facts."""
    fragments = changelog_fragments(ROOT)
    for name in (PUBLIC_PATHS - DIRECTORIES) | fragments:
        destination = tmp_path / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, destination)
    for name in (
        ".tool-cache/native/bin/actionlint",
        ".tool-cache/native/bin/gitleaks",
        ".tool-cache/native/licences/actionlint/LICENSE.txt",
        ".tool-cache/native/licences/gitleaks/LICENSE",
        ".tool-cache/native/bin/osv-scanner",
        ".tool-cache/native/bin/vale",
        ".tool-cache/native/licences/osv-scanner/LICENSE",
        ".tool-cache/native/licences/vale/LICENSE",
    ):
        destination = tmp_path / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        os.link(ROOT / name, destination)
    (tmp_path / ".venv").symlink_to(ROOT / ".venv", target_is_directory=True)
    subprocess.run(
        ["git", "init", "-q", "--initial-branch=main"], cwd=tmp_path, check=True, timeout=15
    )
    private = tmp_path / "docs/internal/nonsecret-inventory-fixture.md"
    private.parent.mkdir(parents=True)
    private.write_text("PRIVATE_BITSTREAM_SBOM_FIXTURE_20261022")
    result = run_check(tmp_path, "sbom")
    assert result.exit_code == 0, result
    text = (tmp_path / ".tool-cache/reports/source.spdx").read_text()
    records: dict[str, str] = {}
    for block in text.split("FileName: ./")[1:]:
        lines = block.splitlines()
        records[lines[0]] = next(
            x.removeprefix("FileChecksum: SHA1: ")
            for x in lines
            if x.startswith("FileChecksum: SHA1: ")
        )
    ancillary = {
        name for name in PUBLIC_PATHS if name.endswith(".license") or name.startswith("LICENSES/")
    } | {"LICENSE", "REUSE.toml", "vendor/axe-core-4.14.1/LICENSE"}
    assert set(records) == (PUBLIC_PATHS - DIRECTORIES - ancillary) | fragments
    assert all(
        records[name] == hashlib.sha1((ROOT / name).read_bytes(), usedforsecurity=False).hexdigest()
        for name in records
    )
    assert not any(name.startswith("docs/internal/") for name in records)
    assert "PRIVATE_BITSTREAM_SBOM_FIXTURE_20261022" not in text
    bom = json.loads((tmp_path / ".tool-cache/reports/tooling.cdx.json").read_bytes())
    actual = {canonicalize_name(x["name"]): x["version"] for x in bom["components"]}
    expected = {canonicalize_name(x.metadata["Name"]): x.version for x in distributions()}
    assert actual == expected
    assert len(actual) == 118
    assert bom["bomFormat"] == "CycloneDX"

    target = tmp_path / ".tool-cache/reports/source.spdx"
    original = private.read_bytes()
    target.unlink()
    target.symlink_to(private)
    assert run_check(tmp_path, "source-spdx").code == "source_output_link_refused"
    assert private.read_bytes() == original
    target.unlink()
    target.mkdir()
    assert run_check(tmp_path, "source-spdx").code == "required_check_unavailable"
