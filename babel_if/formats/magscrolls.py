from __future__ import annotations

from babel_if.formats.base import FormatHandler
from babel_if.treaty import VALID_STORY_FILE_RV, INVALID_STORY_FILE_RV

# Each entry: (game_version_byte, header_bytes_12_to_31, ifid)
# header is 20 bytes starting at offset 12; gv is sf[13]
# Match rule: if gv < 3 use gv only; else use full header match
_MANIFEST = [
    (0, b"\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00", "MAGNETIC-1"),
    (1, b"\x00\x04\x00\x01\x07\xf8\x00\x00\xe0\x00\x00\x00\x21\x1c\x00\x00\x20\x70\x00\x00", "MAGNETIC-2"),
    (2, b"\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00", "MAGNETIC-3"),
    (4, b"\x00\x04\x00\x01\x25\x60\x00\x01\x00\x00\x00\x00\x71\x0f\x00\x00\x1d\x88\x00\x01", "MAGNETIC-4"),
    (4, b"\x00\x04\x00\x01\x24\xc4\x00\x01\x00\x00\x00\x00\x5c\x5f\x00\x00\x20\x98\x00\x01", "MAGNETIC-5"),
    (4, b"\x00\x03\x00\x00\xff\x00\x00\x00\xe0\x00\x00\x00\x91\x00\x00\x00\x1e\x00\x00\x01", "MAGNETIC-4"),
    (4, b"\x00\x03\x00\x01\x00\x00\x00\x00\xe0\x00\x00\x00\x7d\x00\x00\x00\x1f\x00\x00\x01", "MAGNETIC-5"),
    (4, b"\x00\x03\x00\x00\xdd\x00\x00\x00\x60\x00\x00\x00\x34\x00\x00\x00\x13\x00\x00\x00", "MAGNETIC-6"),
    (4, b"\x00\x04\x00\x01\x52\x3c\x00\x01\x00\x00\x00\x00\x4c\x66\x00\x00\x2f\xa0\x00\x01", "MAGNETIC-7"),
]


class MagScrollsHandler(FormatHandler):
    @classmethod
    def get_format_name(cls) -> str:
        return "magscrolls"

    @classmethod
    def get_file_extensions(cls) -> list[str]:
        return [".mag"]

    @classmethod
    def claim(cls, data: bytes) -> int:
        if len(data) < 42 or data[:4] != b"MaSc":
            return INVALID_STORY_FILE_RV
        return VALID_STORY_FILE_RV

    @classmethod
    def get_ifid(cls, data: bytes) -> str | None:
        if len(data) < 42:
            return None
        gv = data[13]
        header = data[12:32]
        for entry_gv, entry_header, ifid in _MANIFEST:
            if (gv < 3 and entry_gv == gv) or header == entry_header:
                return ifid
        return "MAGNETIC-"  # INCOMPLETE
