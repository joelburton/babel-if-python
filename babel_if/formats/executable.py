from __future__ import annotations

from babel_if.formats.base import FormatHandler
from babel_if.treaty import VALID_STORY_FILE_RV, INVALID_STORY_FILE_RV, NO_REPLY_RV
from babel_if.utils import find_uuid_ifid_marker

_MAGIC: list[tuple[bytes, str]] = [
    (b"MZ",                          "MZ"),
    (bytes([0x7F, 0x45, 0x4C, 0x46]), "ELF"),
    (bytes([0xCA, 0xFE, 0xBA, 0xBE]), "JAVA"),
    (bytes([0x00, 0x00, 0x03, 0xE7]), "AMIGA"),
    (b"#!",                           "SCRIPT"),
    (bytes([0xFE, 0xED, 0xFA, 0xCE]), "MACHO"),
    (b"APPL",                         "MAC"),
]


def _deduce_magic(data: bytes) -> str | None:
    for magic, name in _MAGIC:
        if len(data) >= len(magic) and data[:len(magic)] == magic:
            return name
    return None


class ExecutableHandler(FormatHandler):
    @classmethod
    def get_format_name(cls) -> str:
        return "executable"

    @classmethod
    def get_file_extensions(cls) -> list[str]:
        return [".exe"]

    @classmethod
    def claim(cls, data: bytes) -> int:
        if _deduce_magic(data):
            return VALID_STORY_FILE_RV
        return NO_REPLY_RV

    @classmethod
    def get_ifid(cls, data: bytes) -> str | None:
        uuid = find_uuid_ifid_marker(data)
        if uuid:
            return uuid
        name = _deduce_magic(data)
        if not name:
            return None
        return f"{name}-"  # INCOMPLETE
