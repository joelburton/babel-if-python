"""Tests for glulx blorb (sensory.blb)."""
from pathlib import Path
from babel_if import BabelStory
C_TEST_DIR = __import__("pathlib").Path("/private/tmp/babel-tool/test")

SENSORY_DIR = C_TEST_DIR / "sensory"


def test_sensory_blorb_format():
    story = BabelStory(SENSORY_DIR / "sensory.blb")
    assert story.format == "blorbed glulx"


def test_sensory_blorb_ifid():
    story = BabelStory(SENSORY_DIR / "sensory.blb")
    assert story.ifid == "GLULX-4-000329-5C2240F3"


def test_sensory_bare_ulx_format():
    story = BabelStory(SENSORY_DIR / "sensory.ulx")
    assert story.format == "glulx"


def test_sensory_bare_ulx_ifid():
    story = BabelStory(SENSORY_DIR / "sensory.ulx")
    assert story.ifid == "GLULX-4-000329-5C2240F3"
