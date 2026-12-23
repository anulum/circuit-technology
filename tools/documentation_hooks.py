# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CIRCUIT-TECHNOLOGY — render original repository policies
"""Include maintained root policies, correct the theme for accessibility and write a plain index of the site."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from mkdocs.config.defaults import MkDocsConfig
from mkdocs.exceptions import PluginError
from mkdocs.structure.files import File, Files

from documentation_policy import RENDERED_ROOT_DOCUMENTS, DocumentationIssue, _read

#: Corrections of the theme for what axe-core finds in it. The notice in the footer takes the theme's readable colour;
#: links in a text are underlined, so that colour is not their only mark; long lines of code wrap, so that no block
#: needs scrolling, which a keyboard cannot do; and the muted colours of the highlighter become #5c6670, whose contrast
#: on the background of the code, #f5f5f5, is 5.37:1 where WCAG AA asks for 4.5:1.
ACCESSIBILITY_STYLE = (
    "<style>"
    ".md-copyright{color:var(--md-footer-fg-color--light)}"
    ".md-typeset a{text-decoration:underline}"
    ".md-typeset pre>code{white-space:pre-wrap;overflow-wrap:anywhere}"
    ":root,[data-md-color-scheme=default]{--md-code-hl-comment-color:#5c6670;"
    "--md-code-hl-generic-color:#5c6670;--md-code-hl-operator-color:#5c6670;"
    "--md-code-hl-punctuation-color:#5c6670;--md-code-hl-variable-color:#5c6670}"
    "</style>"
)


def on_files(files: Files, *, config: MkDocsConfig) -> Files:
    """Render selected policies from their original repository files.

    Parameters
    ----------
    files : mkdocs.structure.files.Files
        Native collection produced from the configured documentation directory.
    config : mkdocs.config.defaults.MkDocsConfig
        Loaded native configuration whose path identifies the repository root.

    Returns
    -------
    mkdocs.structure.files.Files
        The same collection with fixed root policy sources added, without
        copying their content or admitting arbitrary repository files.

    Raises
    ------
    mkdocs.exceptions.PluginError
        A policy is unavailable, linked, oversized or has a colliding route.
    """
    root = Path(config.config_file_path).parent
    for name in sorted(RENDERED_ROOT_DOCUMENTS):
        if files.get_file_from_path(name) is not None:
            raise PluginError(f"Repository policy route already exists: {name}")
        source = _read(root, name)
        if isinstance(source, DocumentationIssue):
            raise PluginError(f"Repository policy unavailable: {name} ({source.code})")
        files.append(File(name, str(root), config.site_dir, config.use_directory_urls))
    return files


def on_post_page(output: str, *, page: object, config: MkDocsConfig) -> str:
    """Add the corrections of the theme to a rendered page.

    Parameters
    ----------
    output : str
        Rendered page.
    page : object
        Page of the native build; unused.
    config : mkdocs.config.defaults.MkDocsConfig
        Loaded native configuration; unused.

    Returns
    -------
    str
        The page with the corrections as the last element of its head.

    Raises
    ------
    mkdocs.exceptions.PluginError
        The page does not have exactly one head.
    """
    if output.count("</head>") != 1:
        raise PluginError("Rendered page without a single head")
    return output.replace("</head>", ACCESSIBILITY_STYLE + "</head>")


def on_post_template(output_content: str, *, template_name: str, config: MkDocsConfig) -> str:
    """Add the same corrections to the not-found page, which the theme renders as a template.

    Parameters
    ----------
    output_content : str
        Rendered template.
    template_name : str
        Name of the template.
    config : mkdocs.config.defaults.MkDocsConfig
        Loaded native configuration.

    Returns
    -------
    str
        The corrected not-found page, or any other template unchanged.
    """
    if template_name != "404.html":
        return output_content
    return on_post_page(output_content, page=None, config=config)


def _index(entries: object, config: MkDocsConfig, indent: str = "") -> Iterator[str]:
    for item in entries if isinstance(entries, list) else []:
        for title, value in item.items():
            if isinstance(value, str):
                page = File(value, config.docs_dir, config.site_dir, config.use_directory_urls)
                yield f"{indent}- [{title}]({config.site_url}{page.url.removeprefix('./')})"
            else:
                yield f"{indent}- {title}"
                yield from _index(value, config, indent + "  ")


def on_post_build(*, config: MkDocsConfig) -> None:
    """Write llms.txt, a plain index of the site for readers that are programs.

    Parameters
    ----------
    config : mkdocs.config.defaults.MkDocsConfig
        Loaded native configuration, whose navigation the index follows.
    """
    lines = [
        f"# {config.site_name}",
        "",
        f"> {config.site_description}",
        "",
        "## Documentation",
        "",
    ]
    lines += _index(config.nav, config)
    Path(config.site_dir, "llms.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
