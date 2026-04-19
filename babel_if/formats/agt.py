from __future__ import annotations
import struct

from babel_if.formats.base import FormatHandler
from babel_if.treaty import VALID_STORY_FILE_RV, INVALID_STORY_FILE_RV

_AGX_MAGIC = bytes([0x58, 0xC7, 0xC1, 0x51])


def _read_le_short(data: bytes, offset: int) -> int:
    return struct.unpack_from("<H", data, offset)[0]


def _read_le_int(data: bytes, offset: int) -> int:
    return struct.unpack_from("<I", data, offset)[0]


class AgtHandler(FormatHandler):
    @classmethod
    def get_format_name(cls) -> str:
        return "agt"

    @classmethod
    def get_file_extensions(cls) -> list[str]:
        return [".agx"]

    @classmethod
    def claim(cls, data: bytes) -> int:
        if len(data) < 36 or data[:4] != _AGX_MAGIC:
            return INVALID_STORY_FILE_RV
        return VALID_STORY_FILE_RV

    @classmethod
    def get_ifid(cls, data: bytes) -> str | None:
        l = _read_le_int(data, 32)
        if len(data) < l + 6:
            return None
        game_version = _read_le_short(data, l)
        game_sig = _read_le_int(data, l + 2)
        return f"AGT-{game_version:05d}-{game_sig:08X}"
