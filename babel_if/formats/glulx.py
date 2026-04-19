from __future__ import annotations
import struct

from babel_if.formats.base import FormatHandler
from babel_if.treaty import VALID_STORY_FILE_RV, INVALID_STORY_FILE_RV
from babel_if.utils import find_uuid_ifid_marker


class GlulxHandler(FormatHandler):
    @classmethod
    def get_format_name(cls) -> str:
        return "glulx"

    @classmethod
    def get_file_extensions(cls) -> list[str]:
        return [".ulx"]

    @classmethod
    def claim(cls, data: bytes) -> int:
        if len(data) < 256 or data[:4] != b"Glul":
            return INVALID_STORY_FILE_RV
        return VALID_STORY_FILE_RV

    @classmethod
    def get_ifid(cls, data: bytes) -> str | None:
        if len(data) < 256:
            return None

        uuid = find_uuid_ifid_marker(data)
        if uuid:
            return uuid

        j = struct.unpack_from(">I", data, 32)[0]   # checksum
        k = struct.unpack_from(">I", data, 12)[0]   # version

        if data[36:40] == b"Info":
            # Inform-generated
            bb = data[52:60]
            k = struct.unpack_from(">H", bb, 0)[0]
            serial = bb[2:8].decode("ascii", errors="replace")
            serial_clean = "".join(c if c.isalnum() else "-" for c in serial)
            return f"GLULX-{k}-{serial_clean}-{j:04X}"
        else:
            return f"GLULX-{k:08X}-{j:08X}"
