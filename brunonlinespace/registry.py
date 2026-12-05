"""Catalogue inspection subset of Suite Pythoine 1.0.6; no registry state."""
from __future__ import annotations
import re
from .catalogue.component_catalog import COMPONENT_PROFILES

MANIFEST_NAMES = ("suite-pythoine-component.json", "suite-pythoine-extension.json", "suite-pythoine.json", "editor.json")



def builtin_profiles() -> dict[str, dict]:
    """Return a compatibility profile view over the live component catalogue."""
    return {
        component_id: {
            "name": profile.name,
            "aliases": profile.identity_hints,
            "extensions": profile.extensions,
            "description": profile.description,
            "publisher_id": profile.publisher_id,
            "component_kind": profile.kind,
            "appimage_prefixes": profile.appimage_prefixes,
            "repository": profile.repository,
            "capabilities": profile.capabilities,
        }
        for component_id, profile in COMPONENT_PROFILES.items()
    }



def slugify(text: str) -> str:
    value = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return value or "editor"



def normalize_extension(ext: str) -> str:
    ext = ext.strip().lower()
    if not ext:
        return ""
    return ext if ext.startswith(".") else f".{ext}"

