"""Tests for the Bronze.zblorb blorb/zcode test case."""
from pathlib import Path
from babel_if import BabelStory
C_TEST_DIR = __import__("pathlib").Path("/private/tmp/babel-tool/test")

BRONZE = C_TEST_DIR / "bronze" / "Bronze.zblorb"
EXPECTED_IFICTION = C_TEST_DIR / "bronze" / "expected.iFiction"
EXPECTED_COVER = C_TEST_DIR / "bronze" / "expected.jpg"


def test_bronze_format():
    story = BabelStory(BRONZE)
    assert story.format == "blorbed zcode"


def test_bronze_ifid():
    story = BabelStory(BRONZE)
    assert story.ifid == "1810847C-0DC7-44D5-94EF-313A3E7AF257"


def test_bronze_is_blorb():
    story = BabelStory(BRONZE)
    assert story.is_blorb is True


def test_bronze_metadata():
    story = BabelStory(BRONZE)
    meta = story.metadata
    assert meta is not None
    assert "1810847C-0DC7-44D5-94EF-313A3E7AF257" in meta
    assert "Bronze" in meta


def test_bronze_cover():
    story = BabelStory(BRONZE)
    cover = story.cover
    assert cover is not None
    # Compare with expected cover
    expected = EXPECTED_COVER.read_bytes()
    assert cover == expected


def test_bronze_metadata_matches_expected():
    story = BabelStory(BRONZE)
    meta = story.metadata
    expected = EXPECTED_IFICTION.read_text(encoding="utf-8")
    # Normalize whitespace for comparison
    assert meta is not None
    assert meta.strip() == expected.strip()
