"""Generic identity text utilities; no catalogue or registry state."""
from __future__ import annotations
import re
def slugify(text: str) -> str:
    value = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return value or "editor"



def normalize_extension(ext: str) -> str:
    ext = ext.strip().lower()
    if not ext:
        return ""
    return ext if ext.startswith(".") else f".{ext}"

