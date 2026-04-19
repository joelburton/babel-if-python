from __future__ import annotations
import struct

from babel_if.formats.base import FormatHandler
from babel_if.treaty import VALID_STORY_FILE_RV, INVALID_STORY_FILE_RV, INCOMPLETE_REPLY_RV


def _read_alan_int(data: bytes, offset: int) -> int:
    return struct.unpack_from(">I", data, offset)[0]


class AlanHandler(FormatHandler):
    @classmethod
    def get_format_name(cls) -> str:
        return "alan"

    @classmethod
    def get_file_extensions(cls) -> list[str]:
        return [".acd", ".a3c"]

    @classmethod
    def claim(cls, data: bytes) -> int:
        if len(data) < 160:
            return INVALID_STORY_FILE_RV

        size_in_awords = _read_alan_int(data, 4)

        if data[:4] == b"ALAN":
            # Alan 3
            size_in_awords = _read_alan_int(data, 3 * 4)
            calculated_crc = sum(data[50 * 4:size_in_awords * 4]) & 0xFFFFFFFF
            crc_in_file = _read_alan_int(data, 46 * 4)
            if (calculated_crc == crc_in_file or
                    calculated_crc + 284 == crc_in_file):
                return VALID_STORY_FILE_RV
            # Known bad-CRC exceptions
            if crc_in_file in (1427594, 8683866):
                return VALID_STORY_FILE_RV
            return INVALID_STORY_FILE_RV
        else:
            # Alan 2
            if size_in_awords > len(data) // 4:
                return INVALID_STORY_FILE_RV
            for i in range(24, 81, 4):
                if _read_alan_int(data, i) > len(data) // 4:
                    return INVALID_STORY_FILE_RV
            crc = sum(data[160:size_in_awords * 4]) & 0xFFFFFFFF
            if crc != _read_alan_int(data, 152):
                return INVALID_STORY_FILE_RV
            return VALID_STORY_FILE_RV

    @classmethod
    def get_ifid(cls, data: bytes) -> str | None:
        if data[:4] == b"ALAN":
            # Alan 3: scan for "UUID://"
            marker = b"UUID://"
            i = data.find(marker)
            if i != -1:
                j = data.find(b"/", i + 7)
                if j != -1:
                    uuid = data[i + 7:j].decode("ascii", errors="replace").upper()
                    return uuid
        # Fallback: INCOMPLETE (caller appends MD5)
        return "ALAN-"
