# brunonlinespace 0.2.3

Standalone development and release management, ported from Develop Pythoine 0.0.4 and Suite Pythoine 1.0.6. Python 3.11+ and PyQt6 are required. The repository-root README is the immutable GitHub profile, not this application's documentation.

## Launch

Linux: `python3 -m pip install -r brunonlinespace/requirements.txt` (prefer a virtual environment on managed distributions), then `./main.py` or `python3 main.py`. Windows PowerShell: `py -m pip install -r brunonlinespace/requirements.txt`, then `py main.py`. To open Intake with a specific source, pass a ZIP path as the first argument. Use `./main.py --version` (Windows: `py main.py --version`) for a dependency-free version query; it does not launch Qt or initialise application storage.

## Developer Intake

Click **Developer Intake…**, press Ctrl+Alt+Shift+D, drop a ZIP onto the launcher, or supply a ZIP at launch. The original Suite Intake dialog identifies sources with a bundled copy of the Suite 1.0.6 catalogue, plus local developer identities. Configure App Roots and Local Components in the dialog. Choose Extract source or Store ZIP only, specify source and notes folders and optional deletion policies, add notes if wanted, then press Action. The version container is named after the incoming ZIP stem. **Install Stored ZIP… remains disabled**: installation is outside this standalone release. If the development ZIP is deleted after extraction, the original Suite session vault retains a verified copy only until the dialog closes or resets. No managed installation or Recovery operation occurs.

## Factories

Existing Develop Pythoine starter packages remain compatible. First launch imports previously installed factory directories and preferences from the old namespace, as well as Suite Intake preferences and local identities if present. Original files are left untouched. Open Factories Folder and choose Application or User to add or remove factory packages independently. Both are scanned by default, with user-installed IDs taking precedence. Original payloads are not altered. See the root FACTORY-SDK.md for the contract. GitHub Release Factory 0.1.1 and Module ZIP Factory 0.0.1 now expose graphical operations. Linux and Windows factory availability depends on the original factory capabilities and installed dependencies.

## Storage

Linux XDG config/data/state/cache: `brunonlinespace/brunonlinespace/` below the respective base directory; Windows APPDATA for preferences and LOCALAPPDATA for data/state/cache. Migration is one-time and non-destructive. Existing new files win, and prior logs are retained; valid history records are imported with new log references. The Suite configuration remains independent.

## AppImage identity

The source component manifest supplies `desktop_id: io.github.brunonlinespace.brunonlinespace` with corresponding desktop and AppStream metadata. The embedded Universal AppImage Factory 10 contains the brunonlinespace profile. The factory is discovered directly from the application folder unless overridden by a user-installed copy or disabled in Configuration. The mandatory `--version` application-side check is supported. The source checksum manifest is located at `brunonlinespace/SOURCE_MANIFEST.sha256`, with paths relative to the repository root so all repository files remain covered. Factory 10 supports this location and root-relative paths. Verify from the repository root with `sha256sum -c brunonlinespace/SOURCE_MANIFEST.sha256` or run `python3 brunonlinespace/qa/check_release.py` for the independent complete-inventory and immutable-content gate. Full AppImage build acceptance remains outstanding. No legacy builder or profile injection. See VALIDATION.md.

## Scope

This is the first standalone Intake/rebrand candidate, not an integrated Suite extension. Suite itself is untouched. F12 delegation, installation handover, managed AppImage production and LinSpectacles Intake recognition are deferred. The original supplied logo and root profile README are locked in the release gate. The GPL licence is retained from Develop Pythoine.

## Screenshot-free source releases

From 0.2.2 onwards, do not ship screenshot folders or demonstration screenshots. Both historical root screenshot collections (`linspectacles/` and `suite-pythoine/`) must remain absent. The release gate rejects these directories, including empty or linked copies, and screenshot-named entries elsewhere in the source tree (case-insensitive, including common separator variants). Functional resources such as the canonical logo, icons and theme assets remain intact. The root profile README remains locked after the explicitly authorised Suite Pythoine GitHub URL correction in 0.2.2. Its updated checksum and the unchanged checksums of the bundled factory packages are independently pinned. The screenshot exclusion applies to brunonlinespace source releases; factory payloads remain immutable.

## Repository factories

The root `factories/` directory contains ten independent factory packages with versioned payload ZIPs. It is now a live discovery location. Portable Python reads the source-root folder; a frozen EXE reads the folder beside the executable, and an AppImage reads the folder beside the outer AppImage file (not its temporary mount). Packaged builds may need that external folder supplied separately. No factory packages are copied automatically. Configure… offers both folders (user takes precedence), application only, or user only. Duplicate IDs appear once; an invalid preferred package blocks fallback until corrected or removed. No XDG factory directory is created merely for scanning. Preferences, logs and caches remain in their existing per-user locations. Outputs and mapped build caches must not overlap either factory store. Flatpak Factory 6 (building on Factory 5) is operational through its external adapter on Linux; GitHub release preview and plan-bound publication are available through the new adapter; live remote acceptance remains pending. Native Flatpak and live Qt acceptance are pending. See `../factories/README.md`.

## Flatpak repositories

Factory 5 introduced repository staging and local promotion. Review the generated plan before entering its exact SHA-256 and deployment directory in the promotion operation. Explicit per-run partial consent is required where applicable. No remote uploads, native build/repository acceptance remains pending. See the factory payload README.

## Module ZIP and GitHub operations

The included `factories/linspectacles-module-zip-factory/` and `factories/linspectacles-github-release-factory/` directories are now discovered directly. The included Hub & Goodies RPM factory (0.0.1), experimental AppImage factory (10X-02) and experimental EXE factory (8X-02) are likewise discoverable directly; the X factories are separate from production. Additional independently issued packages can be placed in either factory folder. The module factory uses an extracted Hub source with populated `modules/` and provides Inspect Modules, Build All Module ZIPs and Build One Module ZIP. Inspect lists the folder and ID to use for single-module selection. Existing files are not overwritten. GitHub requires authenticated `gh`; Preview GitHub Releases writes a read-only plan and SHA-256 to a fresh output directory. Review that plan, then select Publish Reviewed GitHub Releases, select the plan, enter its digest and explicitly authorise remote submission. The bridge scans again and rejects changed plans before writes; blocked rows require fresh partial consent. Release journal is saved outside the temporary workspace. Cancellation cannot undo a remote change; check remote state before retrying. No credentials are stored by these adapters. Both use the existing operation form, review wizard and visible log, not a separate GUI toolkit.

## README checker

The bundled LinSpectacles README Checker Factory 1.1 audits one applet ZIP or a folder of ZIPs against a local authoritative README catalogue. Select Check README(s) or Check README(s) and Save Report. Recursive by default; no source or catalogue edits, no network access. Audit failures retain their original nonzero exit codes and are detailed in the execution log. See `../factories/linspectacles-readme-checker-factory/README.md`.
