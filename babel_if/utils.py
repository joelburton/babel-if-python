"""Shared utilities used across format handlers."""
from __future__ import annotations
import hashlib


def find_uuid_ifid_marker(data: bytes) -> str | None:
    """Search data for a 'UUID://...//' marker and return the UUID string, or None."""
    marker = b"UUID://"
    i = 0
    while i < len(data) - 7:
        pos = data.find(marker, i)
        if pos == -1:
            break
        j = pos + 7
        while j < len(data):
            ch = data[j]
            # uppercase hex digits, decimal digits, hyphen
            if not (ch in range(ord('0'), ord('9') + 1) or
                    ch in range(ord('A'), ord('Z') + 1) or
                    ch == ord('-')):
                break
            j += 1
        if j < len(data) - 1 and data[j] == ord('/') and data[j + 1] == ord('/'):
            return data[pos + 7:j].decode('ascii', errors='replace')
        i = pos + 1
    return None


def md5_ifid(data: bytes, prefix: str = "") -> str:
    """Generate an MD5-based IFID, optionally with a format prefix."""
    digest = hashlib.md5(data).hexdigest().upper()
    return prefix + digest
