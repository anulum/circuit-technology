# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# CIRCUIT-TECHNOLOGY — HTML documentation inspection tests
"""Exercise the real structural parser and genuine native output."""

from html import escape
from pathlib import Path

from hypothesis import given
from hypothesis import strategies as st

from documentation_html import inspect_html


def test_links_anchors_headings_entities_comments_and_preformatted_text() -> None:
    """Retain structural facts while excluding comments and unevaluated script/style bodies."""
    document = inspect_html(
        '<!-- hidden note --><h1 id="heading">Hello &amp; world</h1>'
        '<a name="legacy" href="#heading">jump</a><img src="image.png" disabled>'
        '<span id="plain">ordinary</span><a href>empty</a>'
        "<pre>first<pre>nested</pre>last</pre></pre>"
        '<script src="bundle.js">ignored script</script><style>ignored style</style>'
        "<p>ending</p><br/>"
    )
    assert document.links == ("#heading", "image.png", "bundle.js")
    assert document.anchors == frozenset({"heading", "legacy", "plain"})
    assert document.headings == frozenset({"heading"})
    text = document.visible_text
    assert text == "Hello & world jump ordinary empty first nested last ending"
    assert document.visible_text is text
    assert [text for text, pre in document.text if pre] == ["first", "nested", "last"]


def test_actual_native_page_exposes_real_api_anchors_and_no_source_header() -> None:
    """Inspect the genuine current MkDocs page instead of a fabricated successful renderer."""
    source = Path(__file__).resolve().parents[1]
    text = (source / ".tool-cache/site/validation-tooling/index.html").read_text()
    actual = inspect_html(text)
    assert "check_documentation" in actual.anchors
    assert "documentation_policy.validate_documentation_configuration" in actual.anchors
    assert "builder_execution_attested" in actual.visible_text
    assert "SPDX" + "-License-Identifier:" not in actual.visible_text


def test_empty_and_whitespace_documents_have_no_invented_content() -> None:
    """Keep an empty artefact distinguishable from a populated native page."""
    empty = inspect_html(" \n\t<!-- only a comment -->")
    assert empty.links == ()
    assert empty.anchors == empty.headings == frozenset()
    assert empty.text == () and empty.visible_text == ""


#: A parser of HTML replaces NUL and turns a carriage return into a line feed; surrogates are no text.
TEXT = st.text(st.characters(exclude_categories=["Cs"], exclude_characters="\0\r"))


@given(st.lists(TEXT, max_size=5))
def test_escaped_text_and_addresses_come_back_as_they_were(values: list[str]) -> None:
    """Every escaped link and paragraph returns decoded and in the order of the page."""
    page = "".join(f'<p><a href="{escape(value)}">{escape(value)}</a></p>' for value in values)
    document = inspect_html(page)
    assert document.links == tuple(value for value in values if value)
    assert [text for text, _ in document.text] == [value for value in values if value.strip()]
    assert document.visible_text == " ".join(" ".join(values).split())


@given(st.text(alphabet="<>/!-&;=\"' abpre", max_size=80))
def test_a_broken_page_is_inspected_without_an_exception(page: str) -> None:
    """Unclosed tags, quotes and comments give a result whose headings are anchors too."""
    document = inspect_html(page)
    assert document.headings <= document.anchors
