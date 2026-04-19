from __future__ import annotations
from abc import ABC, abstractmethod

from babel_if.treaty import (
    VALID_STORY_FILE_RV,
    NO_REPLY_RV,
    INVALID_STORY_FILE_RV,
    INCOMPLETE_REPLY_RV,
)


class FormatHandler(ABC):
    """Abstract base for all Treaty of Babel format handlers."""

    @classmethod
    @abstractmethod
    def get_format_name(cls) -> str:
        """Human-readable format name, e.g. 'Z-code'."""

    @classmethod
    @abstractmethod
    def get_file_extensions(cls) -> list[str]:
        """Canonical file extensions, e.g. ['.z3', '.z4', '.z5']."""

    @classmethod
    @abstractmethod
    def claim(cls, data: bytes) -> int:
        """
        Return VALID_STORY_FILE_RV  if this is definitely our format.
        Return NO_REPLY_RV          if we don't recognise it (but won't rule it out).
        Return INVALID_STORY_FILE_RV if this is definitely NOT our format.
        """

    @classmethod
    @abstractmethod
    def get_ifid(cls, data: bytes) -> str | None:
        """
        Return the IFID string, or None / INCOMPLETE_REPLY_RV sentinel to
        signal that the caller should fall back to MD5.
        """

    @classmethod
    def get_metadata(cls, data: bytes) -> str | None:
        """Return iFiction XML string, or None."""
        return None

    @classmethod
    def get_metadata_extent(cls, data: bytes) -> int:
        meta = cls.get_metadata(data)
        return len(meta.encode()) + 1 if meta else 0

    @classmethod
    def get_cover(cls, data: bytes) -> bytes | None:
        """Return cover image bytes (PNG or JPEG), or None."""
        return None

    @classmethod
    def get_cover_format(cls, data: bytes) -> str | None:
        """Return 'PNG' or 'JPEG', or None."""
        return None

    @classmethod
    def get_extension(cls, data: bytes) -> str | None:
        """Return the preferred file extension for this specific story."""
        exts = cls.get_file_extensions()
        return exts[0] if exts else None

    # ------------------------------------------------------------------
    # Container-only methods (blorb etc.) — default None for plain formats
    # ------------------------------------------------------------------

    @classmethod
    def get_story_file(cls, data: bytes) -> bytes | None:
        """Extract and return the inner story file from a container, or None."""
        return None

    @classmethod
    def get_inner_format_name(cls, data: bytes) -> str | None:
        """Return the format name of the story inside the container, or None."""
        return None
