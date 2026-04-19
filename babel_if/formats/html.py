from __future__ import annotations
import re

from babel_if.formats.base import FormatHandler
from babel_if.treaty import VALID_STORY_FILE_RV, INVALID_STORY_FILE_RV
from babel_if.utils import find_uuid_ifid_marker


def _find_ci(data: bytes, needle: bytes) -> int:
    """Case-insensitive search; return offset or -1."""
    lower_data = data.lower()
    lower_needle = needle.lower()
    pos = lower_data.find(lower_needle)
    return pos


def _find_attr(data: bytes, tag_start: int, attr_prefix: bytes) -> str | None:
    """Within the tag starting at tag_start, find attribute value after attr_prefix."""
    end = data.find(b">", tag_start)
    if end == -1:
        return None
    tag_content = data[tag_start:end]
    lower_content = tag_content.lower()
    lower_prefix = attr_prefix.lower()
    pos = lower_content.find(lower_prefix)
    if pos == -1:
        return None
    pos += len(attr_prefix)
    end_quote = tag_content.find(b'"', pos)
    if end_quote == -1:
        return None
    return tag_content[pos:end_quote].decode("utf-8", errors="replace")


class HtmlHandler(FormatHandler):
    @classmethod
    def get_format_name(cls) -> str:
        return "html"

    @classmethod
    def get_file_extensions(cls) -> list[str]:
        return [".html"]

    @classmethod
    def claim(cls, data: bytes) -> int:
        lower = data.lower()
        if b"<tw-storydata" in lower:
            return VALID_STORY_FILE_RV
        if b'modifier="twee"' in lower:
            return VALID_STORY_FILE_RV
        if b"<html" in lower:
            return VALID_STORY_FILE_RV
        if b"<!doctype html" in lower:
            return VALID_STORY_FILE_RV
        # <meta ... property="ifiction:ifid" ...>
        for m in re.finditer(rb'<meta\b', lower):
            end = lower.find(b">", m.start())
            if end != -1:
                chunk = lower[m.start():end]
                if b'property="ifiction:ifid"' in chunk:
                    return VALID_STORY_FILE_RV
        return INVALID_STORY_FILE_RV

    @classmethod
    def get_ifid(cls, data: bytes) -> str | None:
        lower = data.lower()

        # <meta property="ifiction:ifid" content="...">
        for m in re.finditer(rb'<meta\b', lower):
            end = lower.find(b">", m.start())
            if end != -1:
                chunk = lower[m.start():end]
                if b'property="ifiction:ifid"' in chunk:
                    val = _find_attr(data, m.start(), b'content="')
                    if val:
                        return val

        # UUID://...// marker
        uuid = find_uuid_ifid_marker(data)
        if uuid:
            return uuid

        # Twine 2: <tw-storydata ifid="...">
        pos = lower.find(b"<tw-storydata")
        if pos != -1:
            val = _find_attr(data, pos, b'ifid="')
            if val:
                return val

        return "HTML-"  # INCOMPLETE
