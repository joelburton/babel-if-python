from __future__ import annotations

from babel_if.formats.base import FormatHandler
from babel_if.treaty import VALID_STORY_FILE_RV, INVALID_STORY_FILE_RV

# VB pseudo-random number generator constants
_VB_RAND1 = 0x43FD43FD
_VB_RAND2 = 0x00C39EC3
_VB_RAND3 = 0x00FFFFFF
_VB_INIT  = 0x00A09E86


def _vb_rng_sequence(n: int) -> list[int]:
    """Return n bytes from the VB RNG stream, starting from initial state."""
    state = _VB_INIT
    result = []
    for _ in range(n):
        state = (state * _VB_RAND1 + _VB_RAND2) & _VB_RAND3
        r = (0xFF * state) // (_VB_RAND3 + 1)
        result.append(r & 0xFF)
    return result


def _taf_decrypt(data: bytes, n: int, start: int = 0) -> bytes:
    """Decrypt `n` bytes from `data` starting at `start`, from initial RNG state."""
    rng = _vb_rng_sequence(start + n)
    return bytes(rng[start + i] ^ data[start + i] for i in range(n))


def _find_ifindex(data: bytes) -> bytes | None:
    """Find raw <ifindex>...</ifindex> block in unencrypted data."""
    lower = data.lower()
    start = lower.find(b"<ifindex")
    if start < 0:
        return None
    end = lower.find(b"</ifindex>", start)
    if end < 0 or end <= start:
        return None
    return data[start:end + 10]


def _get_ifid_from_xml(xml: bytes) -> str | None:
    """Extract the first <ifid>…</ifid> value from XML bytes."""
    lower = xml.lower()
    start = lower.find(b"<ifid>")
    if start < 0:
        return None
    content_start = start + 6
    end = lower.find(b"</ifid>", content_start)
    if end < 0:
        return None
    return xml[content_start:end].decode("utf-8", errors="replace").strip()


class AdriftHandler(FormatHandler):
    @classmethod
    def get_format_name(cls) -> str:
        return "adrift"

    @classmethod
    def get_file_extensions(cls) -> list[str]:
        return [".taf"]

    @classmethod
    def claim(cls, data: bytes) -> int:
        if len(data) < 12:
            return INVALID_STORY_FILE_RV
        decrypted = _taf_decrypt(data, 7, start=0)
        if decrypted == b"Version":
            return VALID_STORY_FILE_RV
        return INVALID_STORY_FILE_RV

    @classmethod
    def get_metadata(cls, data: bytes) -> str | None:
        xml = _find_ifindex(data)
        if xml is None:
            return None
        return xml.decode("utf-8", errors="replace")

    @classmethod
    def get_ifid(cls, data: bytes) -> str | None:
        # Try embedded iFiction first
        xml = _find_ifindex(data)
        if xml is not None:
            ifid = _get_ifid_from_xml(xml)
            if ifid:
                return ifid

        if len(data) < 12:
            return None

        # Decrypt bytes 8-11: format is N.NN (version number)
        # Burn first 8 bytes, then decrypt bytes 8, 10, 11
        rng = _vb_rng_sequence(12)
        b8  = rng[8]  ^ data[8]
        b10 = rng[10] ^ data[10]
        b11 = rng[11] ^ data[11]

        # Version is in format N.NN → integer of first digit, then 2 fraction digits
        try:
            version = int(chr(b8)) * 100 + int(chr(b10)) * 10 + int(chr(b11))
        except (ValueError, OverflowError):
            version = 0

        return f"ADRIFT-{version:03d}-"  # INCOMPLETE
