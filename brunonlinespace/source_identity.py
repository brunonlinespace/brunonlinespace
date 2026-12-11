"""Read-only family and identity recognition from source manifests, not a trust catalogue."""
from dataclasses import dataclass
import json
from pathlib import Path, PurePosixPath
import re
import stat
import zipfile
from .installer import InstallError, validate_zip
from .contract import relative

PYTHOINE_MANIFESTS = ('suite-pythoine-component.json', 'suite-pythoine-extension.json', 'suite-pythoine.json', 'editor.json')
MANIFEST_NAMES = (*PYTHOINE_MANIFESTS, 'applet.json')
MAX_MANIFEST_BYTES = 256 * 1024

@dataclass(frozen=True, slots=True)
class SourceIdentity:
    component_id: str
    name: str
    version: str
    family: str
    root_parts: tuple[str, ...]
    manifest: dict


def valid_id(value):
    return isinstance(value, str) and re.fullmatch(r'[a-z0-9]+(?:[-_][a-z0-9]+)*', value) is not None


def unique_json(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'Duplicate JSON field: {key}')
        result[key] = value
    return result


def identify_source(path: Path) -> SourceIdentity:
    members = validate_zip(path)
    try:
        with zipfile.ZipFile(path) as archive:
            # A root manifest takes precedence over embedded subprojects, e.g. Hub applets.
            candidates = [(PurePosixPath(i.filename.replace('\\', '/')), i) for i in members if not i.is_dir()]
            manifests = [(p, i) for p, i in candidates if p.name.casefold() in MANIFEST_NAMES and len(p.parts) <= 2]
            if not manifests:
                raise ValueError('No supported root Pythoine or LinSpectacles applet manifest found.')
            depth = min(len(p.parts) for p, _ in manifests)
            selected = [(p, i) for p, i in manifests if len(p.parts) == depth]
            roots = {p.parts[:-1] for p, _ in selected}
            if len(roots) != 1:
                raise ValueError('Archive contains multiple application roots; select a single application source ZIP.')
            root = next(iter(roots))
            names = set()
            found = []
            paths = {p.as_posix() for p, i in candidates if not stat.S_ISLNK(i.external_attr >> 16)}
            for p, info in selected:
                kind = p.name.casefold()
                if kind in names:
                    raise ValueError(f'Duplicate root manifest: {p}')
                names.add(kind)
                if stat.S_ISLNK(info.external_attr >> 16) or info.file_size > MAX_MANIFEST_BYTES:
                    raise ValueError(f'Invalid or oversized root manifest: {p}')
                data = json.loads(archive.read(info).decode('utf-8'), object_pairs_hook=unique_json)
                if not isinstance(data, dict):
                    raise ValueError(f'Invalid manifest object: {p}')
                cid, name, version = (data.get(k) for k in ('id','name','version'))
                if not valid_id(cid) or not isinstance(name, str) or not name.strip() or any(ord(c)<32 for c in name):
                    raise ValueError(f'Manifest {p} requires a valid ID and name.')
                if not isinstance(version, str) or not re.fullmatch(r'[0-9]+(?:\.[0-9]+)*(?:[-+][A-Za-z0-9][A-Za-z0-9._+-]*)?', version):
                    raise ValueError(f'Manifest {p} requires a valid release version.')
                family = 'Pythoine'
                if kind == 'applet.json':
                    family = 'LinSpectacles'
                    if type(data.get('schema')) is not int or data['schema'] != 1 or not cid.startswith('linspectacles-') or not cid[len('linspectacles-'):]:
                        raise ValueError('Invalid LinSpectacles applet schema or ID.')
                    if data.get('organization_id', 'linspectacles') != 'linspectacles':
                        raise ValueError('Applet organisation is not LinSpectacles.')
                    entry = relative(data.get('entrypoint'))
                    if entry.suffix != '.py' or PurePosixPath(*root, entry).as_posix() not in paths:
                        raise ValueError('LinSpectacles applet entrypoint is missing or invalid.')
                elif kind == 'editor.json':
                    # Generic legacy filename alone cannot establish Pythoine membership.
                    if not (data.get('publisher_id') == 'brunonlinespace' or data.get('publisher') == 'brunonlinespace' or data.get('family') == 'pythoine'):
                        raise ValueError('Legacy editor.json lacks Pythoine family metadata.')
                if kind != 'applet.json' and data.get('organization_id') == 'linspectacles':
                    family = 'LinSpectacles'  # Hub may use a Pythoine extension manifest.
                found.append(SourceIdentity(cid, name.strip(), version, family, root, data))
            if len({(x.component_id, x.version, x.family) for x in found}) != 1:
                raise ValueError('Conflicting application identities in root manifests.')
            # Preserve the existing preference order for compatible legacy manifests.
            return min(zip(selected, found), key=lambda x: MANIFEST_NAMES.index(x[0][0].name.casefold()))[1]
    except (ValueError, TypeError, OSError, RuntimeError, UnicodeError, zipfile.BadZipFile, RecursionError) as exc:
        raise InstallError(f'Source identity rejected: {exc}') from exc
