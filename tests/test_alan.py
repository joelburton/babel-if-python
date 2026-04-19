"""Tests for Alan format handler."""
from pathlib import Path
from babel_if import BabelStory
C_TEST_DIR = __import__("pathlib").Path("/private/tmp/babel-tool/test")

ALAN_DIR = C_TEST_DIR / "alan"


def test_alan_valid_ifid():
    story = BabelStory(ALAN_DIR / "valid.a3c")
    assert story.format == "alan"
    assert story.ifid == "C065A752-A476-A252-731F-E9FE96FCDC6D"


def test_alan_without_uuid_format():
    # File without embedded UUID — C reference tool identifies as executable
    story = BabelStory(ALAN_DIR / "withoutUUID.a3c")
    assert story.format == "executable"
