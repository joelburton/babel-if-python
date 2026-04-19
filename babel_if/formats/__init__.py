from __future__ import annotations
from babel_if.formats.base import FormatHandler

# Populated at bottom of this file after all imports
FORMAT_HANDLERS: list[type[FormatHandler]] = []
CONTAINER_HANDLERS: list[type[FormatHandler]] = []


def _register() -> None:
    from babel_if.formats.zcode import ZcodeHandler
    from babel_if.formats.glulx import GlulxHandler
    from babel_if.formats.hugo import HugoHandler
    from babel_if.formats.alan import AlanHandler
    from babel_if.formats.adrift import AdriftHandler
    from babel_if.formats.agt import AgtHandler
    from babel_if.formats.level9 import Level9Handler
    from babel_if.formats.magscrolls import MagScrollsHandler
    from babel_if.formats.advsys import AdvsysHandler
    from babel_if.formats.html import HtmlHandler
    from babel_if.formats.executable import ExecutableHandler
    from babel_if.formats.tads2 import Tads2Handler
    from babel_if.formats.tads3 import Tads3Handler
    from babel_if.formats.blorb import BlorbHandler

    FORMAT_HANDLERS.extend([
        ZcodeHandler,
        GlulxHandler,
        Tads2Handler,
        Tads3Handler,
        HugoHandler,
        AlanHandler,
        AdriftHandler,
        Level9Handler,
        AgtHandler,
        MagScrollsHandler,
        AdvsysHandler,
        HtmlHandler,
        ExecutableHandler,
    ])

    CONTAINER_HANDLERS.extend([
        BlorbHandler,
    ])


_register()
