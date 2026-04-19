from __future__ import annotations

from babel_if.formats.base import FormatHandler
from babel_if.treaty import VALID_STORY_FILE_RV, INVALID_STORY_FILE_RV
from babel_if.formats.tads_common import (
    T2_SIGNATURE, tads_match_sig,
    get_tads_ifid, get_tads_metadata, find_cover,
)


class Tads2Handler(FormatHandler):
    @classmethod
    def get_format_name(cls) -> str:
        return "tads2"

    @classmethod
    def get_file_extensions(cls) -> list[str]:
        return [".gam"]

    @classmethod
    def claim(cls, data: bytes) -> int:
        if tads_match_sig(data, T2_SIGNATURE):
            return VALID_STORY_FILE_RV
        return INVALID_STORY_FILE_RV

    @classmethod
    def get_ifid(cls, data: bytes) -> str | None:
        return get_tads_ifid(data)

    @classmethod
    def get_metadata(cls, data: bytes) -> str | None:
        return get_tads_metadata(data)

    @classmethod
    def get_cover(cls, data: bytes) -> bytes | None:
        cover, _ = find_cover(data)
        return cover
