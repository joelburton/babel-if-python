"""iFiction XML parsing and validation utilities."""
from __future__ import annotations
import re
import xml.etree.ElementTree as ET

# Namespace used by iFiction documents
_NS = "http://babel.ifarchive.org/protocol/iFiction/"

# Required tags under each container
_REQUIRED: dict[str, list[str]] = {
    "story": ["identification", "bibliographic"],
    "identification": ["ifid", "format"],
    "bibliographic": ["title", "author"],
}

# Tags that may appear at most once under their parent
_ONE_PER_PARENT: dict[str, list[str]] = {
    "story": [
        "identification", "bibliographic", "resources",
        "contacts", "cover", "colophon",
        "zcode", "glulx", "tads2", "tads3", "hugo", "alan",
        "adrift", "level9", "agt", "magscrolls", "advsys",
        "html", "executable",
    ],
    "cover": ["format", "height", "width", "description"],
    "contacts": ["authoremail", "url"],
    "colophon": ["generator", "generatorversion", "originated"],
}

_VALID_FORGIVENESS = {"Merciful", "Polite", "Tough", "Nasty", "Cruel"}
_DATE_RE = re.compile(r"^\d{4}(-\d{2}-\d{2})?$")


def _strip_ns(tag: str) -> str:
    """Remove namespace prefix from tag name."""
    if tag.startswith("{"):
        return tag[tag.index("}") + 1:]
    return tag


def validate_ifiction(xml_str: str) -> list[str]:
    """Validate an iFiction XML string.  Returns a list of error messages."""
    errors: list[str] = []

    try:
        root = ET.fromstring(xml_str)
    except ET.ParseError as e:
        return [f"XML parse error: {e}"]

    root_tag = _strip_ns(root.tag)
    if root_tag != "ifindex":
        errors.append(f"Root element must be <ifindex>, got <{root_tag}>")
        return errors

    for story in root:
        if _strip_ns(story.tag) != "story":
            continue
        _validate_story(story, errors)

    return errors


def _validate_story(story: ET.Element, errors: list[str]) -> None:
    tag_counts: dict[str, int] = {}
    for child in story:
        name = _strip_ns(child.tag)
        tag_counts[name] = tag_counts.get(name, 0) + 1

    # Required children
    for req in _REQUIRED.get("story", []):
        if req not in tag_counts:
            errors.append(f"<story> is missing required child <{req}>")

    # One-per-parent
    for name, count in tag_counts.items():
        if name in _ONE_PER_PARENT.get("story", []) and count > 1:
            errors.append(f"<story> has multiple <{name}> elements (only one allowed)")

    for child in story:
        name = _strip_ns(child.tag)
        if name == "identification":
            _validate_identification(child, errors)
        elif name == "bibliographic":
            _validate_bibliographic(child, errors)
        elif name == "cover":
            _validate_cover(child, errors)


def _validate_identification(elem: ET.Element, errors: list[str]) -> None:
    for req in _REQUIRED.get("identification", []):
        found = any(_strip_ns(c.tag) == req for c in elem)
        if not found:
            errors.append(f"<identification> is missing required child <{req}>")


def _validate_bibliographic(elem: ET.Element, errors: list[str]) -> None:
    for req in _REQUIRED.get("bibliographic", []):
        found = any(_strip_ns(c.tag) == req for c in elem)
        if not found:
            errors.append(f"<bibliographic> is missing required child <{req}>")

    for child in elem:
        name = _strip_ns(child.tag)
        text = (child.text or "").strip()

        if name == "forgiveness" and text and text not in _VALID_FORGIVENESS:
            errors.append(
                f"<forgiveness> value '{text}' is not one of: "
                + ", ".join(sorted(_VALID_FORGIVENESS))
            )

        if name == "firstpublished" and text and not _DATE_RE.match(text):
            errors.append(
                f"<firstpublished> value '{text}' is not YYYY or YYYY-MM-DD"
            )


def _validate_cover(elem: ET.Element, errors: list[str]) -> None:
    width = height = None
    for child in elem:
        name = _strip_ns(child.tag)
        text = (child.text or "").strip()
        if name == "width":
            try:
                width = int(text)
                if width < 120 or width > 1200:
                    errors.append(f"<cover><width> {width} is out of range [120, 1200]")
            except ValueError:
                errors.append(f"<cover><width> '{text}' is not an integer")
        elif name == "height":
            try:
                height = int(text)
                if height < 120 or height > 1200:
                    errors.append(f"<cover><height> {height} is out of range [120, 1200]")
            except ValueError:
                errors.append(f"<cover><height> '{text}' is not an integer")

    if width and height:
        ratio = max(width, height) / min(width, height)
        if ratio > 2.0:
            errors.append(
                f"<cover> aspect ratio {ratio:.2f}:1 exceeds maximum of 2:1"
            )


def get_ifid_from_xml(xml_str: str) -> str | None:
    """Extract the first <ifid> value from iFiction XML.  Returns None if not found."""
    try:
        root = ET.fromstring(xml_str)
    except ET.ParseError:
        return None

    for elem in root.iter():
        if _strip_ns(elem.tag) == "ifid":
            return (elem.text or "").strip() or None
    return None
