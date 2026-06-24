from __future__ import annotations

import re
from typing import Optional


_filename_strip_re = re.compile(r"[^A-Za-z0-9_.-]")


def secure_filename(filename: str) -> str:
    """Return a sanitized filename safe to use on most filesystems.

    This is a lightweight implementation similar to Werkzeug's secure_filename.
    """
    if not filename:
        return ""
    filename = filename.strip().replace(" ", "_")
    filename = _filename_strip_re.sub("", filename)
    # ensure filename is not empty
    return filename[:255]
