import pytest

from markdown_it.common.utils import escapeHtml


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("", ""),
        ("plain text", "plain text"),
        ("a & b", "a &amp; b"),
        ("<p>", "&lt;p&gt;"),
        ('say "hi"', "say &quot;hi&quot;"),
        ("it's", "it's"),  # single quotes are not escaped
        ("&amp;", "&amp;amp;"),
    ],
)
def test_escape_html(raw, expected):
    assert escapeHtml(raw) == expected
