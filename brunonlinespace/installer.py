"""Archive-only subset of Suite Pythoine 1.0.6 installer; no installation code."""
from __future__ import annotations
import hashlib, stat, zipfile, os
from .contract import relative as portable_relative
from pathlib import Path, PurePosixPath

MAX_ARCHIVE_MEMBERS = 50_000



MAX_UNCOMPRESSED_BYTES = 2 * 1024 * 1024 * 1024



MAX_MEMBER_BYTES = 512 * 1024 * 1024



class InstallError(RuntimeError):
    pass



def _is_symlink(info: zipfile.ZipInfo) -> bool:
    mode = (info.external_attr >> 16) & 0xFFFF
    return stat.S_ISLNK(mode)



def _read_symlink_target(archive: zipfile.ZipFile, info: zipfile.ZipInfo) -> PurePosixPath:
    try:
        raw_target = archive.read(info).decode("utf-8", errors="strict").strip()
    except Exception as exc:
        raise InstallError(f"Could not read symbolic-link target in archive: {info.filename}") from exc
    pure = PurePosixPath(raw_target.replace("\\", "/"))
    if not raw_target or pure.is_absolute() or ".." in pure.parts or (pure.parts and pure.parts[0].endswith(":")):
        raise InstallError(f"Unsafe symbolic-link target in editor archive: {info.filename}")
    return pure



def validate_zip(path: Path) -> list[zipfile.ZipInfo]:
    try:
        archive = zipfile.ZipFile(path)
    except (OSError, zipfile.BadZipFile) as exc:
        raise InstallError(f"Invalid ZIP archive: {exc}") from exc

    with archive:
        members = archive.infolist()
        if len(members) > MAX_ARCHIVE_MEMBERS:
            raise InstallError("Archive contains too many files.")
        total = sum(max(0, item.file_size) for item in members)
        if total > MAX_UNCOMPRESSED_BYTES:
            raise InstallError("Archive is too large when unpacked.")
        member_names = {PurePosixPath(item.filename.replace("\\", "/")) for item in members}
        seen = set()
        for item in members:
            if os.name == "nt":
                try:
                    safe = portable_relative(item.filename.replace("\\", "/").rstrip("/"))
                except ValueError as exc:
                    raise InstallError(f"Unsafe Windows archive path: {item.filename}") from exc
                key = safe.as_posix().casefold()
                if key in seen:
                    raise InstallError(f"Duplicate Windows archive path: {item.filename}")
                seen.add(key)
            if item.file_size > MAX_MEMBER_BYTES:
                raise InstallError(f"Archive member is too large: {item.filename}")
            raw = item.filename.replace("\\", "/")
            pure = PurePosixPath(raw)
            if pure.is_absolute() or ".." in pure.parts or (pure.parts and pure.parts[0].endswith(":")):
                raise InstallError(f"Unsafe archive path: {item.filename}")
            if _is_symlink(item):
                target = _read_symlink_target(archive, item)
                resolved = PurePosixPath(*pure.parts[:-1], *target.parts)
                if resolved.is_absolute() or ".." in resolved.parts or (resolved.parts and resolved.parts[0].endswith(":")):
                    raise InstallError(f"Unsafe symbolic-link target in editor archive: {item.filename}")
                if resolved not in member_names:
                    raise InstallError(f"Symbolic-link target is missing in editor archive: {item.filename}")
        return members



def archive_editor_root_parts(members: list[zipfile.ZipInfo]) -> tuple[str, ...]:
    """Identify the portable editor root inside an archive without extraction."""
    files = [PurePosixPath(item.filename.replace("\\", "/")) for item in members if not item.is_dir()]
    if not files:
        raise InstallError("Editor archive is empty.")

    # Root-level launchers/manifests mean the archive itself is the editor root.
    root_names = {path.as_posix().casefold() for path in files if len(path.parts) == 1}
    if root_names & {"main.py", "editor.json", "suite-pythoine.json"}:
        return ()

    # The canonical Pad archives all have one enclosing source folder. Prefer it
    # because it also handles two-item layouts whose application package owns
    # the actual implementation beneath the root launcher.
    top_level = {path.parts[0] for path in files if path.parts}
    if len(top_level) == 1:
        return (next(iter(top_level)),)

    # Compatibility fallback for unusual archives containing unrelated top-level
    # material: locate a unique shallow main.py or manifest parent.
    candidates: set[tuple[str, ...]] = set()
    for path in files:
        if path.name.casefold() in {"main.py", "editor.json", "suite-pythoine.json"} and len(path.parts) <= 3:
            candidates.add(tuple(path.parts[:-1]))
    if len(candidates) == 1:
        return next(iter(candidates))
    raise InstallError("Could not identify a single portable editor root. Expected main.py or an editor manifest.")



def archive_source_folder_name(zip_path: Path, members: list[zipfile.ZipInfo] | None = None) -> str:
    members = members if members is not None else validate_zip(zip_path)
    root = archive_editor_root_parts(members)
    return root[-1] if root else zip_path.stem



def _archive_relative_path(info: zipfile.ZipInfo, root_parts: tuple[str, ...]) -> PurePosixPath | None:
    pure = PurePosixPath(info.filename.replace("\\", "/"))
    if root_parts:
        if tuple(pure.parts[: len(root_parts)]) != root_parts:
            return None
        relative = PurePosixPath(*pure.parts[len(root_parts) :])
    else:
        relative = pure
    if not relative.parts:
        return None
    return relative



def archive_expanded_bytes(zip_path: Path, members: list[zipfile.ZipInfo] | None = None) -> int:
    """Estimate bytes written by a direct managed extraction.

    Safe internal symlinks are materialized as ordinary files/directories, so a
    linked file contributes the target's size once more to the estimate.
    """
    members = members if members is not None else validate_zip(zip_path)
    by_path = {PurePosixPath(item.filename.replace("\\", "/")): item for item in members}
    total = sum(max(0, item.file_size) for item in members if not item.is_dir() and not _is_symlink(item))
    with zipfile.ZipFile(zip_path) as archive:
        for item in members:
            if not _is_symlink(item):
                continue
            pure = PurePosixPath(item.filename.replace("\\", "/"))
            target = _read_symlink_target(archive, item)
            resolved = PurePosixPath(*pure.parts[:-1], *target.parts)
            target_info = by_path.get(resolved)
            if target_info is not None and not target_info.is_dir():
                total += max(0, target_info.file_size)
    return total



def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()

