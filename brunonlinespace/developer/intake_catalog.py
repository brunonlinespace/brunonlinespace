"""User-owned developer catalogue and exact manifest recognition. No Qt or Suite catalogue dependency."""
from __future__ import annotations
from copy import deepcopy
from dataclasses import dataclass
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from ..source_identity import identify_source, valid_id, unique_json
from ..installer import InstallError

DEVELOPER_CONFIG_SCHEMA = 1
LOCAL_CATALOG_SCHEMA = 2
DEFAULT_SOURCE_RELATIVE = "1 Source"
DEFAULT_NOTES_RELATIVE = "2 Release Notes"
DEFAULT_README_FILENAME = "README.md"
LOCAL_ID_PREFIX = "local:"  # migration only

@dataclass(frozen=True, slots=True)
class DeveloperIdentity:
    component_id: str
    name: str
    official: bool = False  # Intake registration never grants installation authority

@dataclass(frozen=True, slots=True)
class LocalDeveloperComponent:
    component_id: str
    name: str


class DeveloperIntakeConfig:
    """Separate, deliberately tiny persistence store for Developer Intake.

    This file is intentionally not part of Suite Pythoine's normal ConfigService.
    Development destinations and layout preferences stay separate from the
    user-managed developer catalogue.
    """

    def __init__(self, path: Path) -> None:
        self.path = path.expanduser().resolve(strict=False)
        self.data = self._defaults()
        self.load()

    @staticmethod
    def _defaults() -> dict:
        return {
            "schema": DEVELOPER_CONFIG_SCHEMA,
            "enabled": False,
            "app_roots": {},
            "source_relative": DEFAULT_SOURCE_RELATIVE,
            "notes_relative": DEFAULT_NOTES_RELATIVE,
            "delete_zip_after_success": False,
            "delete_original_after_success": False,
            "store_zip_only": False,
            "readme_filename": DEFAULT_README_FILENAME,
        }

    def load(self) -> None:
        defaults = self._defaults()
        self.load_error = ""
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8")) if self.path.is_file() else {}
        except (OSError, ValueError, TypeError) as exc:
            self.load_error = str(exc)
            raw = {}
        if not isinstance(raw, dict) or raw.get("schema", DEVELOPER_CONFIG_SCHEMA) != DEVELOPER_CONFIG_SCHEMA:
            self.load_error = "Unsupported Developer Intake settings schema."
            raw = {}
        roots = raw.get("app_roots")
        if not isinstance(roots, dict):
            roots = {}
        clean_roots: dict[str, str] = {}
        for key, value in roots.items():
            component_id = str(key).strip().casefold()
            text = str(value).strip() if isinstance(value, str) else ""
            if component_id and text:
                clean_roots[component_id] = text
        for key in list(clean_roots):
            if key.startswith(LOCAL_ID_PREFIX):
                cid = key[len(LOCAL_ID_PREFIX):]
                if cid and (cid not in clean_roots or clean_roots[cid] == clean_roots[key]):
                    clean_roots.setdefault(cid, clean_roots[key])
                    clean_roots.pop(key)
        defaults.update({
            "enabled": bool(raw.get("enabled", False)),
            "app_roots": clean_roots,
            "source_relative": str(raw["source_relative"]) if isinstance(raw.get("source_relative"), str) else DEFAULT_SOURCE_RELATIVE,
            "notes_relative": str(raw["notes_relative"]) if isinstance(raw.get("notes_relative"), str) else DEFAULT_NOTES_RELATIVE,
            "delete_zip_after_success": bool(raw.get("delete_zip_after_success", False)),
            "delete_original_after_success": bool(raw.get("delete_original_after_success", False)),
            "store_zip_only": bool(raw.get("store_zip_only", False)),
            "readme_filename": str(raw["readme_filename"]) if isinstance(raw.get("readme_filename"), str) else DEFAULT_README_FILENAME,
        })
        self.data = defaults

    def migrate_historical_roots(self, registered_ids: set[str], *, initial: bool = False) -> None:
        """Retain pre-0.2.5 renamed destinations without reserving any IDs.

        These are historical settings migrations, not recognition rules. Once
        a user has registered an exact old ID it is never remapped.
        """
        roots = self.data["app_roots"]
        for old, new in (("gitten-pad", "gitten"), ("linspector-suite", "linspectacles"), ("linspector", "linspectacles")):
            if old in roots and old not in registered_ids and (initial or new in registered_ids):
                roots.setdefault(new, roots[old])
                roots.pop(old)

    @property
    def enabled(self) -> bool:
        return bool(self.data.get("enabled", False))

    def set_enabled(self, value: bool, *, save: bool = True) -> bool:
        self.data["enabled"] = bool(value)
        return self.save() if save else True

    def app_root(self, component_id: str) -> Path | None:
        roots = self.data.get("app_roots", {})
        raw = roots.get(str(component_id).casefold()) if isinstance(roots, dict) else None
        if not isinstance(raw, str) or not raw.strip():
            return None
        return Path(raw).expanduser().resolve(strict=False)

    def set_app_root(self, component_id: str, root: Path | None) -> None:
        roots = self.data.setdefault("app_roots", {})
        if not isinstance(roots, dict):
            roots = {}
            self.data["app_roots"] = roots
        key = str(component_id).strip().casefold()
        if root is None:
            roots.pop(key, None)
        else:
            roots[key] = str(root.expanduser().resolve(strict=False))

    def save(self) -> bool:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary: Path | None = None
        try:
            payload = dict(self.data)
            payload["schema"] = DEVELOPER_CONFIG_SCHEMA
            with NamedTemporaryFile("w", encoding="utf-8", dir=self.path.parent, prefix=f".{self.path.name}.", suffix=".tmp", delete=False) as handle:
                json.dump(payload, handle, indent=2, sort_keys=True)
                handle.write("\n")
                temporary = Path(handle.name)
            temporary.replace(self.path)
            return True
        except OSError:
            return False
        finally:
            if temporary is not None and temporary.exists():
                try:
                    temporary.unlink()
                except OSError:
                    pass


class DeveloperComponentCatalog:
    """Persistent editable registration data; never consults the Suite catalogue.

    Schema 1 local registrations and configured roots are migrated once. An
    existing schema 2 file, even an empty one, is always authoritative.
    """
    def __init__(self, path: Path, config: DeveloperIntakeConfig | None = None) -> None:
        self.path = path.expanduser().resolve(strict=False)
        self.components: list[LocalDeveloperComponent] = []
        self.error = ""
        self._snapshot: bytes | None = None
        self._migration_config = config
        self.load(config)

    @staticmethod
    def validate_component(component: LocalDeveloperComponent, *, existing=None) -> None:
        if not valid_id(component.component_id):
            raise ValueError("Enter the exact application manifest ID (lowercase letters, digits, hyphens or underscores).")
        if not isinstance(component.name, str) or not component.name.strip() or any(ord(c) < 32 for c in component.name):
            raise ValueError("Application name must be nonempty text.")
        if any(other.component_id == component.component_id for other in existing or []):
            raise ValueError(f"Duplicate application ID: {component.component_id}")

    @classmethod
    def _entries(cls, entries, *, legacy=False):
        if not isinstance(entries, list):
            raise ValueError("Catalogue components must be a list.")
        result = []
        for item in entries:
            if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not isinstance(item.get("name"), str):
                raise ValueError("Invalid catalogue entry; expected id and name.")
            cid = item["id"]
            if legacy and cid.startswith(LOCAL_ID_PREFIX):
                cid = cid[len(LOCAL_ID_PREFIX):]
            entry = LocalDeveloperComponent(cid, item["name"].strip())
            cls.validate_component(entry, existing=result)
            result.append(entry)
        return result

    def load(self, config: DeveloperIntakeConfig | None = None) -> None:
        self.components = []
        self.error = ""
        config = config if config is not None else self._migration_config
        try:
            current = self.path.read_bytes() if self.path.exists() else None
            self._snapshot = current
            if current is None and config is None:
                return
            raw = json.loads(current, object_pairs_hook=unique_json) if current is not None else {"schema": 1, "scope": "developer-only", "components": []}
            if not isinstance(raw, dict) or raw.get("scope") != "developer-only":
                raise ValueError("Invalid developer catalogue scope.")
            schema = raw.get("schema")
            if type(schema) is not int or schema not in (1, LOCAL_CATALOG_SCHEMA):
                raise ValueError("Unsupported developer catalogue schema.")
            if schema == LOCAL_CATALOG_SCHEMA:
                self.components = self._entries(raw.get("components"))
                if config is not None:
                    config.migrate_historical_roots({item.component_id for item in self.components})
                self._migration_config = None
                return
            if config is None:
                raise ValueError("Legacy developer catalogue requires migration with Intake settings.")
            if config.load_error:
                raise ValueError(f"Existing Intake settings cannot be migrated: {config.load_error}")
            entries = self._entries(raw.get("components"), legacy=True)
            config.migrate_historical_roots({item.component_id for item in entries}, initial=True)
            roots = config.data.get("app_roots", {})
            for cid in roots:
                if cid.startswith(LOCAL_ID_PREFIX):
                    # Only conflicting legacy and canonical destinations remain after config normalization.
                    raise ValueError(f"Conflicting legacy destination for {cid}; resolve it in developer-intake.json before migration.")
                if not any(item.component_id == cid for item in entries):
                    entry = LocalDeveloperComponent(cid, cid)
                    self.validate_component(entry, existing=entries)
                    entries.append(entry)
            if current is not None:
                backup = self.path.with_name(self.path.name + ".schema1.bak")
                if not backup.exists():
                    with backup.open("xb") as handle:
                        handle.write(current)
                elif backup.read_bytes() != current:
                    raise ValueError(f"Existing migration backup differs: {backup}")
            self.save_components(entries)
            self._migration_config = None
        except (OSError, ValueError, TypeError, RecursionError) as exc:
            self.components = []
            self.error = f"Cannot read or migrate developer catalogue {self.path}: {exc}"

    def save_components(self, components: list[LocalDeveloperComponent]) -> None:
        if self.error:
            raise ValueError(self.error)
        clean = []
        for component in components:
            entry = LocalDeveloperComponent(component.component_id, component.name.strip())
            self.validate_component(entry, existing=clean)
            clean.append(entry)
        current = self.path.read_bytes() if self.path.exists() else None
        if current != self._snapshot:
            raise ValueError("Developer catalogue changed on disk. Reopen configuration before saving.")
        payload = {"schema": LOCAL_CATALOG_SCHEMA, "scope": "developer-only", "components": [
            {"id": item.component_id, "name": item.name} for item in clean]}
        data = (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with NamedTemporaryFile("wb", dir=self.path.parent, prefix=f".{self.path.name}.", suffix=".tmp", delete=False) as handle:
                temporary = Path(handle.name)
                handle.write(data)
            temporary.replace(self.path)
            self._snapshot = data
            self.components = clean
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

    def identity_for_zip(self, zip_path: Path) -> DeveloperIdentity:
        self.load()
        if self.error:
            raise InstallError(self.error)
        source = identify_source(zip_path)
        for component in self.components:
            if component.component_id == source.component_id:
                return DeveloperIdentity(component.component_id, source.name)
        raise InstallError(
            f"Recognised {source.family} application {source.name} (ID: {source.component_id}, version: {source.version}). "
            "Register this exact ID in Configure… (Applications), with an optional App Root, or choose a folder when prompted after registration."
        )


def save_application_settings(config: DeveloperIntakeConfig, catalog: DeveloperComponentCatalog,
                              components: list[LocalDeveloperComponent], roots: dict[str, str],
                              initial_ids: set[str]) -> None:
    """Commit the combined dialogue using the existing separate stores.

    Resolve and validate changes before writing; restore the previous catalogue
    on an ordinary settings-write failure. No development directory is touched.
    This is rollback on reported errors, not a crash-atomic two-file transaction.
    """
    if config.load_error:
        raise ValueError(f"Cannot save unreadable Developer Intake settings: {config.load_error}")
    clean = []
    for component in components:
        catalog.validate_component(component, existing=clean)
        clean.append(component)
    valid_ids = {item.component_id for item in clean}
    previous_data = config.data
    proposed_data = deepcopy(previous_data)
    proposed_roots = proposed_data["app_roots"]
    for cid in initial_ids - valid_ids:
        proposed_roots.pop(cid, None)
    for cid in valid_ids:
        text = roots.get(cid, "").strip()
        if not text:
            proposed_roots.pop(cid, None)
        elif text != proposed_roots.get(cid):
            proposed_roots[cid] = str(Path(text).expanduser().resolve(strict=False))
    # The catalogue writer checks its on-disk snapshot before replacement.
    old_snapshot = catalog._snapshot
    old_components = list(catalog.components)
    catalog.save_components(clean)
    config.data = proposed_data
    try:
        if not config.save():
            raise OSError(f"Could not save Developer Intake settings to {config.path}")
    except (OSError, ValueError, RuntimeError) as exc:
        config.data = previous_data
        temporary = None
        try:
            # Do not overwrite an external edit made after our first write.
            if catalog.path.read_bytes() != catalog._snapshot:
                raise OSError("Developer catalogue changed during save; refusing to overwrite it.")
            if old_snapshot is None:
                catalog.path.unlink()
            else:
                with NamedTemporaryFile("wb", dir=catalog.path.parent, prefix=f".{catalog.path.name}.", suffix=".tmp", delete=False) as handle:
                    temporary = Path(handle.name)
                    handle.write(old_snapshot)
                temporary.replace(catalog.path)
            catalog._snapshot = old_snapshot
            catalog.components = old_components
        except OSError as rollback_error:
            catalog.error = f"Configuration save failed and catalogue rollback failed: {rollback_error}. Reopen configuration and inspect both settings files."
            raise OSError(catalog.error) from exc
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
        raise
