"""Tests for HTML (Twine) format handler."""
from pathlib import Path
from babel_if import BabelStory
C_TEST_DIR = __import__("pathlib").Path("/private/tmp/babel-tool/test")

HTML_DIR = C_TEST_DIR / "html"
TWINE_DIR = C_TEST_DIR / "twine"


def test_html_meta_ifid():
    story = BabelStory(HTML_DIR / "Test-Game-Meta.html")
    assert story.format == "html"
    assert story.ifid == "448E73DF-2D2F-47E7-A494-A46B40D4CFB4"


def test_html_uuid_ifid():
    story = BabelStory(HTML_DIR / "Test-Game-UUID.html")
    assert story.format == "html"
    assert story.ifid == "448E73DF-2D2F-47E7-A494-A46B40D4CFB5"


def test_html_legacy_md5_ifid():
    story = BabelStory(HTML_DIR / "Test-Game-Legacy.html")
    assert story.format == "html"
    assert story.ifid == "HTML-EF90C68CBD0776A66D5D3BC824DDD7B9"


def test_twine_ifid():
    story = BabelStory(TWINE_DIR / "Test-Game.html")
    assert story.format == "html"
    assert story.ifid == "8665FC08-15CD-4BEC-B15A-7F72E34F4F51"
