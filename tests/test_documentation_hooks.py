# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CIRCUIT-TECHNOLOGY — original-policy renderer integration tests
"""Exercise native file routing and the actual registered MkDocs callback."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from mkdocs.config import load_config
from mkdocs.exceptions import PluginError
from mkdocs.structure.files import get_files

from documentation_hooks import (
    ACCESSIBILITY_STYLE,
    on_files,
    on_post_build,
    on_post_page,
    on_post_template,
)
from documentation_html import inspect_html
from documentation_policy import RENDERED_ROOT_DOCUMENTS, SITE_PATH
from repository_policy import PUBLIC_PATHS

SOURCE = Path(__file__).resolve().parents[1]


@pytest.fixture
def policy_checkout(tmp_path: Path) -> Path:
    """Supply actual public build inputs, without any generated policy copies."""
    root = tmp_path / "checkout"
    root.mkdir()
    for name in sorted(PUBLIC_PATHS):
        source = SOURCE / name
        if source.is_file() and (name.startswith(("docs/", "tools/")) or name == "mkdocs.yml"):
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
    for source in SOURCE.glob("*.md"):
        shutil.copyfile(source, root / source.name)
    return root


def test_native_file_collection_reads_original_policy_sources(policy_checkout: Path) -> None:
    """Bind each rendered route to its original file and retain normal docs."""
    config = load_config(config_file=str(policy_checkout / "mkdocs.yml"))
    files = on_files(get_files(config), config=config)
    assert files.get_file_from_path("index.md") is not None
    for name in RENDERED_ROOT_DOCUMENTS:
        page = files.get_file_from_path(name)
        assert page is not None
        assert page.abs_src_path is not None
        assert Path(page.abs_src_path) == policy_checkout / name
        assert not (policy_checkout / "docs" / name).exists()


@pytest.mark.parametrize("problem", ["missing", "linked", "collision"])
def test_real_policy_source_and_route_failures_stop_the_builder(
    policy_checkout: Path, problem: str
) -> None:
    """Reject missing/linked original policies and duplicate native routes."""
    source = policy_checkout / "GOVERNANCE.md"
    if problem == "collision":
        shutil.copyfile(source, policy_checkout / "docs/GOVERNANCE.md")
    else:
        source.unlink()
        if problem == "linked":
            source.symlink_to(SOURCE / "GOVERNANCE.md")
    config = load_config(config_file=str(policy_checkout / "mkdocs.yml"))
    expected = "route already exists" if problem == "collision" else "policy unavailable"
    with pytest.raises(PluginError, match=expected):
        on_files(get_files(config), config=config)
    actual = subprocess.run(
        [
            sys.executable,
            "-m",
            "mkdocs",
            "build",
            "--strict",
            "-f",
            str(policy_checkout / "mkdocs.yml"),
        ],
        cwd=policy_checkout,
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    assert actual.returncode != 0
    assert expected in actual.stdout + actual.stderr


def test_real_registered_hook_builds_all_policy_routes(policy_checkout: Path) -> None:
    """Exercise native event registration, policy rendering and local cross-links."""
    actual = subprocess.run(
        [
            sys.executable,
            "-m",
            "mkdocs",
            "build",
            "--strict",
            "-f",
            str(policy_checkout / "mkdocs.yml"),
        ],
        cwd=policy_checkout,
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    assert actual.returncode == 0, actual.stdout + actual.stderr
    for name in RENDERED_ROOT_DOCUMENTS:
        rendered = policy_checkout / ".tool-cache/site" / Path(name).stem / "index.html"
        assert rendered.is_file()
        assert ("SPDX" + "-License-Identifier:") not in inspect_html(
            rendered.read_text()
        ).visible_text


def test_every_built_page_carries_the_accessibility_corrections_once(policy_checkout: Path) -> None:
    """Add the style to each page and to the not-found page, and refuse a page without one head."""
    config = load_config(str(policy_checkout / "mkdocs.yml"))
    page = "<html><head><title>t</title></head><body></body></html>"
    styled = page.replace("</head>", ACCESSIBILITY_STYLE + "</head>")
    assert on_post_page(page, page=None, config=config) == styled
    assert on_post_template(page, template_name="404.html", config=config) == styled
    assert on_post_template(page, template_name="sitemap.xml", config=config) == page
    with pytest.raises(PluginError, match="single head"):
        on_post_page(page + page, page=None, config=config)
    for built in (SOURCE / ".tool-cache/site").rglob("*.html"):
        assert built.read_text(encoding="utf-8").count(ACCESSIBILITY_STYLE) == 1


def test_the_built_not_found_page_names_its_files_below_the_published_path() -> None:
    """Keep the page usable at any address: its style and its links start at the site, not the host."""
    text = (SOURCE / ".tool-cache/site/404.html").read_text(encoding="utf-8")
    links = [value for value in inspect_html(text).links if value.startswith("/")]
    assert links
    assert all(value.startswith(SITE_PATH) for value in links)


def test_the_plain_index_lists_every_page_of_the_navigation(policy_checkout: Path) -> None:
    """Name the site, its description and each page with its published address, in the order of the site."""
    config = load_config(str(policy_checkout / "mkdocs.yml"))
    Path(config.site_dir).mkdir(parents=True)
    on_post_build(config=config)
    lines = (Path(config.site_dir) / "llms.txt").read_text(encoding="utf-8").splitlines()
    assert lines[:5] == [
        f"# {config.site_name}",
        "",
        f"> {config.site_description}",
        "",
        "## Documentation",
    ]
    assert f"- [Overview]({config.site_url})" in lines
    assert f"- [Validation tooling]({config.site_url}validation-tooling/)" in lines
    group = lines.index("- Contribution and support")
    assert lines[group + 1] == f"  - [Contributing]({config.site_url}CONTRIBUTING/)"
    files = on_files(get_files(config), config=config)
    assert len([line for line in lines if "](" in line]) == len(files.documentation_pages())
