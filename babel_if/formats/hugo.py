from __future__ import annotations
import struct

from babel_if.formats.base import FormatHandler
from babel_if.treaty import VALID_STORY_FILE_RV, INVALID_STORY_FILE_RV


def _is_uuid(s: str) -> bool:
    """Validate 8-4-4-4-12 UUID format (hex digits and hyphens)."""
    def hex_run(part: str, length: int) -> bool:
        return len(part) == length and all(c in "0123456789ABCDEFabcdef" for c in part)

    parts = s.split("-")
    if len(parts) != 5:
        return False
    return (hex_run(parts[0], 8) and hex_run(parts[1], 4) and
            hex_run(parts[2], 4) and hex_run(parts[3], 4) and
            hex_run(parts[4], 12))


class HugoHandler(FormatHandler):
    @classmethod
    def get_format_name(cls) -> str:
        return "hugo"

    @classmethod
    def get_file_extensions(cls) -> list[str]:
        return [".hex"]

    @classmethod
    def claim(cls, data: bytes) -> int:
        if len(data) < 0x28:
            return INVALID_STORY_FILE_RV
        version = data[0]
        if version > 39:
            return INVALID_STORY_FILE_RV
        # Bytes 3-10 must be ASCII printable
        for b in data[3:0x0B]:
            if b < 0x20 or b > 0x7E:
                return INVALID_STORY_FILE_RV
        scale = 4 if version < 34 else 16
        extent = len(data)
        for offset in range(0x0B, 0x18, 2):
            addr = struct.unpack_from("<H", data, offset)[0]
            if addr * scale > extent:
                return INVALID_STORY_FILE_RV
        return VALID_STORY_FILE_RV

    @classmethod
    def get_ifid(cls, data: bytes) -> str | None:
        if len(data) < 0x0B:
            return None

        HYPHEN_ENC = ord("-") + 20  # 0x3E

        for i in range(len(data) - 28):
            if (data[i] == HYPHEN_ENC and i >= 8 and len(data) - i >= 28 and
                    data[i + 5] == HYPHEN_ENC and
                    data[i + 10] == HYPHEN_ENC and
                    data[i + 15] == HYPHEN_ENC):
                candidate = bytes((b - 20) & 0xFF for b in data[i - 8:i - 8 + 36])
                try:
                    s = candidate.decode("ascii")
                except UnicodeDecodeError:
                    continue
                if _is_uuid(s):
                    return s

        # Legacy IFID
        ser = data[0x03:0x0B].decode("ascii", errors="replace")
        ser_clean = "".join(c if c.isalnum() else "-" for c in ser)
        return f"HUGO-{data[0]}-{data[1]:02X}-{data[2]:02X}-{ser_clean}"
