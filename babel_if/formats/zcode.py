from __future__ import annotations
import struct

from babel_if.formats.base import FormatHandler
from babel_if.treaty import VALID_STORY_FILE_RV, INVALID_STORY_FILE_RV
from babel_if.utils import find_uuid_ifid_marker


class ZcodeHandler(FormatHandler):
    @classmethod
    def get_format_name(cls) -> str:
        return "zcode"

    @classmethod
    def get_file_extensions(cls) -> list[str]:
        return [".z3", ".z4", ".z5", ".z6", ".z7", ".z8"]

    @classmethod
    def claim(cls, data: bytes) -> int:
        if len(data) < 0x3C:
            return INVALID_STORY_FILE_RV
        version = data[0]
        if version < 1 or version > 8:
            return INVALID_STORY_FILE_RV
        for offset in range(4, 15, 2):
            val = struct.unpack_from(">H", data, offset)[0]
            if val > len(data) or val < 0x40:
                return INVALID_STORY_FILE_RV
        return VALID_STORY_FILE_RV

    @classmethod
    def get_ifid(cls, data: bytes) -> str | None:
        if len(data) < 0x1E:
            return None

        serial = data[0x12:0x18].decode("ascii", errors="replace")

        # Modern files: try embedded UUID first
        first = serial[0] if serial else ""
        is_vintage = (first == "8" or first == "9" or
                      (first == "0" and len(serial) > 1 and "0" <= serial[1] <= "5"))
        if not is_vintage:
            uuid = find_uuid_ifid_marker(data)
            if uuid:
                return uuid

        release = struct.unpack_from(">H", data, 0x02)[0]
        checksum = struct.unpack_from(">H", data, 0x1C)[0]
        serial_clean = "".join(c if c.isalnum() else "-" for c in serial)

        if serial_clean != "000000" and serial[0].isdigit() and serial[0] != "8":
            return f"ZCODE-{release}-{serial_clean}-{checksum:04X}"
        else:
            return f"ZCODE-{release}-{serial_clean}"

    @classmethod
    def get_extension(cls, data: bytes) -> str | None:
        if not data:
            return None
        return f".z{data[0]}"
