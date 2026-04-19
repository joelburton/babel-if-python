from __future__ import annotations
import struct

from babel_if.formats.base import FormatHandler
from babel_if.treaty import NO_REPLY_RV, INVALID_STORY_FILE_RV

# Blorb chunk type → babel format name mapping
_TRANSLATE_EXEC: dict[bytes, str] = {
    b"ZCOD": "zcode",
    b"GLUL": "glulx",
    b"TAD2": "tads2",
    b"TAD3": "tads3",
    b"HUGO": "hugo",
    b"ALAN": "alan",
    b"ADRI": "adrift",
    b"LEVE": "level9",
    b"AGT ": "agt",
    b"MAGS": "magscrolls",
    b"ADVS": "advsys",
    b"EXEC": "executable",
}

# Reverse: format name → chunk type
_FORMAT_TO_CHUNK: dict[str, bytes] = {v: k for k, v in _TRANSLATE_EXEC.items()}


def _read_uint32_be(data: bytes, offset: int) -> int:
    return struct.unpack_from(">I", data, offset)[0]


def _blorb_get_chunk(data: bytes, chunk_id: bytes) -> tuple[int, int] | None:
    """Return (data_begin, data_length) of the first chunk with the given 4-byte ID, or None."""
    i = 12
    while i < len(data) - 8:
        cid = data[i:i + 4]
        length = _read_uint32_be(data, i + 4)
        if cid == chunk_id:
            if length > len(data):
                return None
            return i + 8, length
        # Advance past chunk (padded to even byte boundary)
        padded = length + (length % 2)
        i += 8 + padded
    return None


def _blorb_get_resource(data: bytes, res_type: bytes, number: int) -> tuple[int, int] | None:
    """Return (data_begin, data_length) of resource (res_type, number), or None.

    The RIdx chunk layout:
      bytes 0-3: number of entries (uint32 BE)
      then N × 12-byte entries:
        bytes 0-3: resource type tag (e.g. b"Exec")
        bytes 4-7: resource number (uint32 BE)
        bytes 8-11: absolute file offset of the resource chunk
    """
    result = _blorb_get_chunk(data, b"RIdx")
    if result is None:
        return None
    ridx_begin, _ = result
    count = _read_uint32_be(data, ridx_begin)
    entries_begin = ridx_begin + 4

    for i in range(count):
        entry_offset = entries_begin + i * 12
        if entry_offset + 12 > len(data):
            break
        entry_type = data[entry_offset:entry_offset + 4]
        entry_num  = _read_uint32_be(data, entry_offset + 4)
        chunk_file_offset = _read_uint32_be(data, entry_offset + 8)

        if entry_type == res_type and entry_num == number:
            # chunk at chunk_file_offset: 4-byte type, 4-byte length, then data
            if chunk_file_offset + 8 > len(data):
                return None
            chunk_len = _read_uint32_be(data, chunk_file_offset + 4)
            data_begin = chunk_file_offset + 8
            if data_begin + chunk_len > len(data):
                return None
            return data_begin, chunk_len
    return None


def _chunk_type_for_format(format_name: str) -> bytes:
    """Return the 4-byte blorb chunk type for a babel format name."""
    if format_name in _FORMAT_TO_CHUNK:
        return _FORMAT_TO_CHUNK[format_name]
    # Generic fallback: uppercase first 4 chars, space-padded
    return format_name[:4].upper().ljust(4).encode("ascii")


class BlorbHandler(FormatHandler):
    """Container handler for IFF/blorb files."""

    @classmethod
    def get_format_name(cls) -> str:
        return "blorb"

    @classmethod
    def get_file_extensions(cls) -> list[str]:
        return [".blorb", ".blb", ".zblorb", ".zlb", ".gblorb", ".glb"]

    @classmethod
    def claim(cls, data: bytes) -> int:
        if len(data) < 16:
            return INVALID_STORY_FILE_RV
        if data[:4] != b"FORM" or data[8:12] != b"IFRS":
            return INVALID_STORY_FILE_RV
        return NO_REPLY_RV  # Confirmed blorb but not a definitive "format" claim

    # ------------------------------------------------------------------
    # Container-specific methods
    # ------------------------------------------------------------------

    @classmethod
    def get_inner_format_name(cls, data: bytes) -> str | None:
        """Return the babel format name of the story inside this blorb."""
        from babel_if.formats import FORMAT_HANDLERS
        for handler in FORMAT_HANDLERS:
            chunk_type = _chunk_type_for_format(handler.get_format_name())
            if _blorb_get_chunk(data, chunk_type) is not None:
                return handler.get_format_name()
        return None

    @classmethod
    def get_story_file(cls, data: bytes) -> bytes | None:
        """Extract and return the Exec resource 0 from the blorb."""
        result = _blorb_get_resource(data, b"Exec", 0)
        if result is None:
            return None
        begin, length = result
        return data[begin:begin + length]

    # ------------------------------------------------------------------
    # Standard FormatHandler methods
    # ------------------------------------------------------------------

    @classmethod
    def get_ifid(cls, data: bytes) -> str | None:
        """Extract IFID from the embedded IFmd metadata chunk."""
        result = _blorb_get_chunk(data, b"IFmd")
        if result is None:
            return None
        begin, length = result
        xml = data[begin:begin + length]
        # Simple extraction: find <ifid>...</ifid>
        lower = xml.lower()
        start = lower.find(b"<ifid>")
        if start < 0:
            return None
        content_start = start + 6
        end = lower.find(b"</ifid>", content_start)
        if end < 0:
            return None
        return xml[content_start:end].decode("utf-8", errors="replace").strip()

    @classmethod
    def get_metadata(cls, data: bytes) -> str | None:
        """Return the IFmd chunk contents as a string."""
        result = _blorb_get_chunk(data, b"IFmd")
        if result is None:
            return None
        begin, length = result
        return data[begin:begin + length].decode("utf-8", errors="replace")

    @classmethod
    def get_cover(cls, data: bytes) -> bytes | None:
        """Return the cover image bytes from the blorb."""
        fspc = _blorb_get_chunk(data, b"Fspc")
        if fspc is None or fspc[1] < 4:
            return None
        begin, _ = fspc
        pic_number = _read_uint32_be(data, begin)
        pict = _blorb_get_resource(data, b"Pict", pic_number)
        if pict is None:
            return None
        pbegin, plength = pict
        return data[pbegin:pbegin + plength]
