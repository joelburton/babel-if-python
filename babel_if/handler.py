"""Format detection and dispatch engine.

Mirrors the two-pass detection algorithm in babel_handler.c:
  Pass 1 (if filename known): try handlers whose extensions match.
  Pass 2: brute-force — first VALID claim wins; first NO_REPLY is fallback.
  Container (blorb) handlers are tried before format handlers.
"""
from __future__ import annotations
from pathlib import Path

from babel_if.treaty import VALID_STORY_FILE_RV, NO_REPLY_RV
from babel_if.utils import md5_ifid
from babel_if.formats.base import FormatHandler


def _try_handlers(
    handlers: list[type[FormatHandler]],
    data: bytes,
    ext: str | None,
) -> tuple[type[FormatHandler] | None, bool]:
    """Return (handler, authoritative).

    authoritative=False means the match was a NO_REPLY fallback.
    """
    best_fallback: type[FormatHandler] | None = None

    if ext:
        # Pass 1: extension-guided
        for h in handlers:
            if ext in h.get_file_extensions():
                rv = h.claim(data)
                if rv >= NO_REPLY_RV:
                    return h, True
    # Pass 2: brute force
    for h in handlers:
        rv = h.claim(data)
        if rv == VALID_STORY_FILE_RV:
            return h, True
        if rv == NO_REPLY_RV and best_fallback is None:
            best_fallback = h
    if best_fallback:
        return best_fallback, False
    return None, False


class BabelHandler:
    """Holds a loaded story file and its detected handler(s)."""

    def __init__(self, data: bytes, filename: str | None = None):
        self._data = data
        self._filename = filename
        self._ext: str | None = None
        self._format_handler: type[FormatHandler] | None = None
        self._container_handler: type[FormatHandler] | None = None
        self._inner_data: bytes | None = None  # extracted from container
        self._format_name: str | None = None
        self._authoritative: bool = False
        self._blorb_mode: bool = False

        self._detect()

    def _detect(self) -> None:
        from babel_if.formats import FORMAT_HANDLERS, CONTAINER_HANDLERS

        if self._filename:
            ext = Path(self._filename).suffix.lower()
            self._ext = ext if ext else None
        else:
            self._ext = None

        # Try container handlers first
        container, auth = _try_handlers(CONTAINER_HANDLERS, self._data, self._ext)
        if container is not None:
            self._container_handler = container
            self._blorb_mode = True
            self._authoritative = auth

            inner_data = container.get_story_file(self._data)
            inner_format_name = container.get_inner_format_name(self._data)
            if inner_data is None or inner_format_name is None:
                self._blorb_mode = False
                self._container_handler = None
            else:
                self._inner_data = inner_data
                # Find matching format handler for the inner format
                for h in FORMAT_HANDLERS:
                    if h.get_format_name() == inner_format_name:
                        if h.claim(inner_data) >= NO_REPLY_RV:
                            self._format_handler = h
                            cname = container.get_format_name()
                            self._format_name = f"{cname}ed {inner_format_name}"
                            return
                # No matching inner handler found
                self._blorb_mode = False
                self._container_handler = None

        # Try plain format handlers
        handler, auth = _try_handlers(FORMAT_HANDLERS, self._data, self._ext)
        self._format_handler = handler
        self._authoritative = auth
        if handler:
            self._format_name = handler.get_format_name()

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def format_name(self) -> str | None:
        return self._format_name

    @property
    def is_blorb(self) -> bool:
        return self._blorb_mode

    @property
    def authoritative(self) -> bool:
        return self._authoritative

    def _story_data(self) -> bytes:
        """The inner story data (extracted from blorb if applicable)."""
        if self._blorb_mode and self._inner_data is not None:
            return self._inner_data
        return self._data

    def _container_data(self) -> bytes:
        return self._data

    # ------------------------------------------------------------------
    # Treaty queries
    # ------------------------------------------------------------------

    def get_ifid(self) -> str | None:
        """Return the IFID, falling back to MD5 if needed."""
        # For blorb: try blorb handler first (reads IFmd chunk), then inner handler
        if self._blorb_mode and self._container_handler is not None:
            result = self._container_handler.get_ifid(self._container_data())
            if result:
                return result

        if self._format_handler is None:
            return None

        result = self._format_handler.get_ifid(self._story_data())

        if result is None:
            # Full MD5 fallback
            return md5_ifid(self._data)

        if result.endswith("-"):
            # INCOMPLETE_REPLY — append MD5 suffix
            suffix = md5_ifid(self._data)
            return result + suffix

        return result

    def get_metadata(self) -> str | None:
        # Blorb handler has the IFmd chunk
        if self._blorb_mode and self._container_handler is not None:
            meta = self._container_handler.get_metadata(self._container_data())
            if meta:
                return meta
        if self._format_handler is not None:
            return self._format_handler.get_metadata(self._story_data())
        return None

    def get_cover(self) -> bytes | None:
        if self._blorb_mode and self._container_handler is not None:
            cover = self._container_handler.get_cover(self._container_data())
            if cover:
                return cover
        if self._format_handler is not None:
            return self._format_handler.get_cover(self._story_data())
        return None

    def get_extension(self) -> str | None:
        if self._format_handler is not None:
            return self._format_handler.get_extension(self._story_data())
        return None
