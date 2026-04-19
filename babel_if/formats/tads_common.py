"""
Shared TADS 2 / TADS 3 resource extraction, GameInfo parsing, and iFiction synthesis.
Mirrors tads.c from the Treaty of Babel reference implementation.
"""
from __future__ import annotations
import hashlib
import re
import struct

T2_SIGNATURE = b"TADS2 bin\x0a\x0d\x1a"
T3_SIGNATURE = b"T3-image\x0d\x0a\x1a"

TREATY_VERSION = "revision 12"


# ---------------------------------------------------------------------------
# Signature check
# ---------------------------------------------------------------------------

def tads_match_sig(data: bytes, sig: bytes) -> bool:
    return data[:len(sig)] == sig


# ---------------------------------------------------------------------------
# Little-endian integer readers (TADS uses LE throughout)
# ---------------------------------------------------------------------------

def _le16(data: bytes, offset: int) -> int:
    return struct.unpack_from("<H", data, offset)[0]


def _le32(data: bytes, offset: int) -> int:
    return struct.unpack_from("<I", data, offset)[0]


# ---------------------------------------------------------------------------
# Resource finders
# ---------------------------------------------------------------------------

def t2_find_res(data: bytes, resname: str) -> bytes | None:
    """Find a named resource in a TADS 2 story file.  Returns bytes or None."""
    # Skip: 13-byte signature, 7-byte version header, 2-byte flags, 26-byte timestamp
    p = 13 + 7 + 2 + 26
    resname_lower = resname.lower().encode("ascii")
    end = len(data)

    while p < end:
        if p + 5 > end:
            break
        type_len = data[p]
        # next-section address is a LE uint32 after the type name
        # layout: <byte> type_len, <bytes * type_len> type_name, <uint32> next_section_addr
        if p + 1 + type_len + 4 > end:
            break
        section_type = data[p + 1:p + 1 + type_len]
        endofs = _le32(data, p + 1 + type_len)

        if type_len == 7 and section_type == b"HTMLRES":
            # HTMLRES section: skip the section block header (1+7+4 = 12 bytes)
            q = p + 12
            if q + 8 > end:
                break
            entry_cnt = _le32(data, q)
            q += 8  # skip count (4) + reserved (4)

            found_ofs: int | None = None
            found_siz: int | None = None

            for _ in range(entry_cnt):
                if q + 10 > end:
                    break
                res_ofs = _le32(data, q)
                res_siz = _le32(data, q + 4)
                name_len = _le16(data, q + 8)
                q += 10
                if q + name_len > end:
                    break
                name = data[q:q + name_len]
                q += name_len

                if name_len == len(resname_lower) and name.lower() == resname_lower:
                    found_ofs = res_ofs
                    found_siz = res_siz

            if found_ofs is not None and found_siz is not None:
                start = q + found_ofs
                if start + found_siz <= end:
                    return data[start:start + found_siz]
            break

        elif type_len == 4 and section_type == b"$EOF":
            break

        # Move to next section
        if endofs == 0 or endofs >= end:
            break
        p = endofs

    return None


def t3_find_res(data: bytes, resname: str) -> bytes | None:
    """Find a named resource in a TADS 3 story file.  Returns bytes or None."""
    # Skip: 11-byte signature, 2-byte format version, 32 reserved, 24-byte timestamp
    p = 11 + 2 + 32 + 24
    resname_lower = resname.lower().encode("ascii")
    end = len(data)

    while p + 10 <= end:
        block_type = data[p:p + 4]
        block_size = _le32(data, p + 4)
        # uint16 flags at p+8, ignored

        if block_type == b"MRES":
            q = p + 10  # skip header
            block_base = q
            if q + 2 > end:
                break
            entry_cnt = _le16(data, q)
            q += 2

            for _ in range(entry_cnt):
                if q + 9 > end:
                    break
                entry_ofs = _le32(data, q)
                entry_siz = _le32(data, q + 4)
                entry_name_len = data[q + 8]
                q += 9
                if q + entry_name_len > end:
                    break
                # Names are XOR'd with 0xFF
                name = bytes(b ^ 0xFF for b in data[q:q + entry_name_len])
                q += entry_name_len

                if len(name) == len(resname_lower) and name.lower() == resname_lower:
                    start = block_base + entry_ofs
                    if start + entry_siz <= end:
                        return data[start:start + entry_siz]

            p = block_base + block_size

        elif block_type == b"EOF ":
            break
        else:
            p += 10 + block_size

    return None


def find_resource(data: bytes, resname: str) -> bytes | None:
    """Find a named resource in a TADS 2 or 3 story file."""
    if tads_match_sig(data, T2_SIGNATURE):
        return t2_find_res(data, resname)
    if tads_match_sig(data, T3_SIGNATURE):
        return t3_find_res(data, resname)
    return None


# ---------------------------------------------------------------------------
# GameInfo.txt parser
# ---------------------------------------------------------------------------

def parse_game_info(text: bytes) -> dict[str, str]:
    """Parse a GameInfo.txt resource into a {key: value} dict (case-insensitive keys)."""
    result: dict[str, str] = {}
    try:
        content = text.decode("utf-8", errors="replace")
    except Exception:
        return result

    lines = content.splitlines(keepends=True)
    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1

        # Strip leading whitespace; skip blank lines and comments
        stripped = line.lstrip()
        if not stripped or stripped.startswith("#"):
            continue

        # Find the colon separating key from value
        colon = stripped.find(":")
        if colon <= 0:
            continue
        key = stripped[:colon].strip()
        value = stripped[colon + 1:].lstrip(" \t")
        # Strip trailing newline from the first value line
        value = value.rstrip("\r\n")

        # Handle continuation lines (line starts with horizontal whitespace)
        while i < len(lines):
            nxt = lines[i]
            if nxt and nxt[0] in (" ", "\t"):
                stripped_nxt = nxt.strip()
                if stripped_nxt:
                    value = value + " " + stripped_nxt
                    i += 1
                    continue
            break

        result[key.lower()] = value

    return result


def parse_sf_game_info(data: bytes) -> dict[str, str] | None:
    """Find and parse GameInfo.txt from a TADS story file."""
    res = find_resource(data, "GameInfo.txt")
    if res is None:
        return None
    return parse_game_info(res)


# ---------------------------------------------------------------------------
# Image dimension helpers
# ---------------------------------------------------------------------------

def get_png_dim(img: bytes) -> tuple[int, int] | None:
    """Return (width, height) from PNG data, or None."""
    if (len(img) < 33 or
            img[:8] != bytes([137, 80, 78, 71, 13, 10, 26, 10]) or
            img[12:16] != b"IHDR"):
        return None
    w = struct.unpack_from(">I", img, 16)[0]
    h = struct.unpack_from(">I", img, 20)[0]
    return w, h


def get_jpeg_dim(img: bytes) -> tuple[int, int] | None:
    """Return (width, height) from JPEG data, or None."""
    if len(img) < 2 or img[0] != 0xFF or img[1] != 0xD8:
        return None

    pos = 2
    while pos < len(img):
        # Find next 0xFF marker
        while pos < len(img) and img[pos] != 0xFF:
            pos += 1
        # Skip all 0xFF bytes
        while pos < len(img) and img[pos] == 0xFF:
            pos += 1
        if pos >= len(img):
            break

        marker = img[pos]
        pos += 1

        # SOF markers: C0-CF except C4, C8, CC
        if (marker & 0xF0) == 0xC0 and marker not in (0xC4, 0xC8, 0xCC):
            pos += 3  # skip length (2) and precision (1)
            if pos + 4 > len(img):
                break
            h = (img[pos] << 8) | img[pos + 1]
            w = (img[pos + 2] << 8) | img[pos + 3]
            return w, h
        elif marker in (0xD8, 0xD9):
            break
        else:
            if pos + 2 > len(img):
                break
            seg_len = (img[pos] << 8) | img[pos + 1]
            pos += seg_len

    return None


# ---------------------------------------------------------------------------
# PCDATA escaping
# ---------------------------------------------------------------------------

def _pcdata(s: str, desc: bool = False) -> str:
    """Escape a string for XML PCDATA.  If desc=True, \\n → <br/>."""
    s = s.strip()
    # Compress interior whitespace
    s = re.sub(r"[ \t]+", " ", s)
    s = s.replace("&", "&amp;")
    s = s.replace("<", "&lt;")
    s = s.replace(">", "&gt;")
    if desc:
        s = s.replace("\\n", "<br/>")
    return s


# ---------------------------------------------------------------------------
# Author name parser
# ---------------------------------------------------------------------------

def _parse_authors(author_str: str) -> list[str]:
    """Parse TADS author string ('Name <email>; Name2') into a list of display names."""
    names = []
    for segment in author_str.split(";"):
        # Strip email addresses
        name = re.sub(r"<[^>]*>", "", segment).strip()
        if name:
            names.append(name)
    return names


def _extract_emails(author_str: str) -> list[str]:
    """Extract email addresses from TADS author string."""
    return re.findall(r"<([^>]+)>", author_str)


# ---------------------------------------------------------------------------
# iFiction synthesizer
# ---------------------------------------------------------------------------

def synth_ifiction(vals: dict[str, str], tads_version: int,
                   data: bytes) -> str:
    """Build an iFiction XML string from parsed GameInfo values."""
    format_id = "tads2" if tads_version == 2 else "tads3"

    # IFID: use explicit value or fall back to MD5
    ifid_raw = vals.get("ifid", "")
    if ifid_raw:
        ifids = [s.strip() for s in ifid_raw.split(",") if s.strip()]
    else:
        md5 = hashlib.md5(data).hexdigest().upper()
        ifids = [f"TADS{tads_version}-{md5}"]

    lines: list[str] = []
    lines.append('<?xml version="1.0" encoding="UTF-8"?>')
    lines.append('<ifindex version="1.0" '
                 'xmlns="http://babel.ifarchive.org/protocol/iFiction/">')
    lines.append('  <!-- Bibliographic data translated from TADS GameInfo -->')
    lines.append('  <story>')
    lines.append('    <colophon>')
    lines.append('     <generator>Babel</generator>')
    lines.append(f'     <generatorversion>{TREATY_VERSION}</generatorversion>')
    lines.append('      <originated>2006-04-14</originated>')
    lines.append('     </colophon>')
    lines.append('    <identification>')
    for ifid in ifids:
        lines.append(f'      <ifid>{ifid}</ifid>')
    lines.append(f'      <format>{format_id}</format>')
    lines.append('    </identification>')
    lines.append('    <bibliographic>')

    def _tag(indent: int, key: str, xml_tag: str, default: str | None = None,
             desc: bool = False) -> None:
        v = vals.get(key.lower(), default)
        if v is not None:
            escaped = _pcdata(v, desc=desc)
            lines.append(" " * indent + f"<{xml_tag}>{escaped}</{xml_tag}>")

    _tag(6, "Name", "title", "An Interactive Fiction")
    _tag(6, "Headline", "headline")
    _tag(6, "Desc", "description", desc=True)
    _tag(6, "Genre", "genre")
    _tag(6, "Forgiveness", "forgiveness")
    _tag(6, "Series", "series")
    _tag(6, "SeriesNumber", "seriesnumber")
    _tag(6, "Language", "language")
    _tag(6, "FirstPublished", "firstpublished")

    # Author list
    author_str = vals.get("authoremail", "")
    if not author_str:
        author_str = vals.get("author", "")
    if author_str:
        names = _parse_authors(author_str)
        if names:
            if len(names) == 1:
                author_display = _pcdata(names[0])
            elif len(names) == 2:
                author_display = f"{_pcdata(names[0])} and {_pcdata(names[1])}"
            else:
                parts = [_pcdata(n) for n in names]
                author_display = ", ".join(parts[:-1]) + ", and " + parts[-1]
            lines.append(f"      <author>{author_display}</author>")
    else:
        lines.append("      <author>Anonymous</author>")

    lines.append("    </bibliographic>")

    # Cover art
    cover_data, cover_fmt = find_cover(data)
    if cover_data and cover_fmt:
        if cover_fmt == "jpg":
            dim = get_jpeg_dim(cover_data)
        else:
            dim = get_png_dim(cover_data)
        if dim:
            w, h = dim
            lines.append("    <cover>")
            lines.append(f"        <format>{cover_fmt}</format>")
            lines.append(f"        <height>{h}</height>")
            lines.append(f"        <width>{w}</width>")
            lines.append("    </cover>")

    # Contacts
    emails = _extract_emails(vals.get("authoremail", ""))
    url = vals.get("url", "")
    if emails or url:
        lines.append("    <contacts>")
        if emails:
            lines.append(f"      <authoremail>{','.join(emails)}</authoremail>")
        if url:
            lines.append(f"      <url>{url}</url>")
        lines.append("    </contacts>")

    # TADS-specific section
    lines.append(f"    <{format_id}>")
    _tag(6, "Version", "version")
    _tag(6, "ReleaseDate", "releasedate")
    _tag(6, "PresentationProfile", "presentationprofile")
    _tag(6, "Byline", "byline")
    lines.append(f"    </{format_id}>")

    lines.append("  </story>")
    lines.append("</ifindex>")
    lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Cover art
# ---------------------------------------------------------------------------

def find_cover(data: bytes) -> tuple[bytes | None, str | None]:
    """Return (cover_bytes, 'jpg'|'png') or (None, None)."""
    jpg = find_resource(data, ".system/CoverArt.jpg")
    if jpg and get_jpeg_dim(jpg):
        return jpg, "jpg"
    png = find_resource(data, ".system/CoverArt.png")
    if png and get_png_dim(png):
        return png, "png"
    return None, None


# ---------------------------------------------------------------------------
# IFID generation
# ---------------------------------------------------------------------------

def get_tads_ifid(data: bytes) -> str:
    """Return the IFID from GameInfo.txt or fall back to MD5."""
    vals = parse_sf_game_info(data)
    if vals and "ifid" in vals:
        return vals["ifid"]
    version = 2 if tads_match_sig(data, T2_SIGNATURE) else 3
    md5 = hashlib.md5(data).hexdigest().upper()
    return f"TADS{version}-{md5}"


def get_tads_metadata(data: bytes) -> str | None:
    """Return synthesized iFiction XML or None."""
    vals = parse_sf_game_info(data)
    if not vals:
        return None
    version = 2 if tads_match_sig(data, T2_SIGNATURE) else 3
    return synth_ifiction(vals, version, data)
