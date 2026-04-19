"""Tests for Adrift format handler."""
from pathlib import Path
from babel_if import BabelStory
C_TEST_DIR = __import__("pathlib").Path("/private/tmp/babel-tool/test")

ADRIFT_DIR = C_TEST_DIR / "adrift"


def test_adrift5_format():
    story = BabelStory(ADRIFT_DIR / "test5.taf")
    assert story.format == "adrift"


def test_adrift5_ifid():
    story = BabelStory(ADRIFT_DIR / "test5.taf")
    assert story.ifid == "ADRIFT-500-8FAD-A170-4086-B29E-C46FEED294AA"


def test_adrift4_ifid():
    story = BabelStory(ADRIFT_DIR / "test4.taf")
    # MD5-based IFID with ADRIFT-400- prefix
    assert story.ifid == "ADRIFT-400-EBD1AD75C67D3BA024D60B45776040D3"
