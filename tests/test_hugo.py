"""Tests for Hugo format handler."""
from pathlib import Path
from babel_if import BabelStory
C_TEST_DIR = __import__("pathlib").Path("/private/tmp/babel-tool/test")

MINIMAL_HEX = C_TEST_DIR / "hugo" / "minimal.hex"


def test_hugo_format():
    story = BabelStory(MINIMAL_HEX)
    assert story.format == "hugo"


def test_hugo_ifid():
    story = BabelStory(MINIMAL_HEX)
    assert story.ifid == "39990B7E-B0F2-48FE-818E-C8CA52F2A580"
