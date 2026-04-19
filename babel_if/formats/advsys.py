from __future__ import annotations

from babel_if.formats.base import FormatHandler
from babel_if.treaty import VALID_STORY_FILE_RV, INVALID_STORY_FILE_RV


class AdvsysHandler(FormatHandler):
    @classmethod
    def get_format_name(cls) -> str:
        return "advsys"

    @classmethod
    def get_file_extensions(cls) -> list[str]:
        return [".dat"]

    @classmethod
    def claim(cls, data: bytes) -> int:
        if len(data) < 8:
            return INVALID_STORY_FILE_RV
        # Bytes 2-7 encode "ADVSYS": each byte has 30 added, then bits reversed (~(b+30))
        decoded = bytes(~(data[i + 2] + 30) & 0xFF for i in range(6))
        if decoded == b"ADVSYS":
            return VALID_STORY_FILE_RV
        return INVALID_STORY_FILE_RV

    @classmethod
    def get_ifid(cls, data: bytes) -> str | None:
        # INCOMPLETE — caller appends MD5
        return "ADVSYS-"
