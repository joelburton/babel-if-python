"""babel-if: Treaty of Babel metadata extractor for interactive fiction files."""
from __future__ import annotations
from pathlib import Path

from babel_if.handler import BabelHandler


class BabelStory:
    """Load an interactive fiction story file and expose its Treaty of Babel metadata."""

    def __init__(self, path: str | Path):
        path = Path(path)
        data = path.read_bytes()
        self._handler = BabelHandler(data, filename=path.name)

    @classmethod
    def from_bytes(cls, data: bytes, filename: str | None = None) -> "BabelStory":
        story = cls.__new__(cls)
        story._handler = BabelHandler(data, filename=filename)
        return story

    @property
    def format(self) -> str | None:
        """Human-readable format name, e.g. 'Z-code' or 'blorbed glulx'."""
        return self._handler.format_name

    @property
    def ifid(self) -> str | None:
        """IFID string, e.g. 'ZCODE-5-001109-1B0F'."""
        return self._handler.get_ifid()

    @property
    def metadata(self) -> str | None:
        """iFiction XML string, or None if not available."""
        return self._handler.get_metadata()

    @property
    def cover(self) -> bytes | None:
        """Cover image bytes (PNG or JPEG), or None."""
        return self._handler.get_cover()

    @property
    def extension(self) -> str | None:
        """Preferred file extension, e.g. '.z5'."""
        return self._handler.get_extension()

    @property
    def is_blorb(self) -> bool:
        """True if the file is a blorb container."""
        return self._handler.is_blorb
