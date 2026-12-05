# brunonlinespace 0.1.2

Standalone development and release management, ported from Develop Pythoine 0.0.4 and Suite Pythoine 1.0.6. Python 3.11+ and PyQt6 are required. The repository-root README is the immutable GitHub profile, not this application's documentation.

## Launch

Linux: `python3 -m pip install -r brunonlinespace/requirements.txt` (prefer a virtual environment on managed distributions), then `./main.py` or `python3 main.py`. Windows PowerShell: `py -m pip install -r brunonlinespace/requirements.txt`, then `py main.py`. To open Intake with a specific source, pass a ZIP path as the first argument.

## Developer Intake

Click **Developer Intake…**, press Ctrl+Alt+Shift+D, drop a ZIP onto the launcher, or supply a ZIP at launch. The original Suite Intake dialog identifies sources with a bundled copy of the Suite 1.0.6 catalogue, plus local developer identities. Configure App Roots and Local Components in the dialog. Choose Extract source or Store ZIP only, specify source and notes folders and optional deletion policies, add notes if wanted, then press Action. The version container is named after the incoming ZIP stem. **Install Stored ZIP… remains disabled**: installation is outside this standalone release. If the development ZIP is deleted after extraction, the original Suite session vault retains a verified copy only until the dialog closes or resets. No managed installation or Recovery operation occurs.

## Factories

Existing Develop Pythoine starter packages remain compatible. First launch imports previously installed factory directories and preferences from the old namespace, as well as Suite Intake preferences and local identities if present. Original files are left untouched. Open Factories Folder to add or remove factory packages independently. Existing factory payloads are not included or altered. See the root FACTORY-SDK.md for the contract. GitHub Release Factory remains deferred. Linux and Windows factory availability depends on the original factory capabilities and installed dependencies.

## Storage

Linux XDG config/data/state/cache: `brunonlinespace/brunonlinespace/` below the respective base directory; Windows APPDATA for preferences and LOCALAPPDATA for data/state/cache. Migration is one-time and non-destructive. Existing new files win, and prior logs are retained; valid history records are imported with new log references. The Suite configuration remains independent.

## AppImage identity

The source manifest now supplies `desktop_id: io.github.brunonlinespace.brunonlinespace` with corresponding desktop and AppStream metadata. Factory 9 also requires a factory-owned profile for the new component ID, which must be issued independently. There is no legacy builder or profile injection. See VALIDATION.md.

## Scope

This is the first standalone Intake/rebrand candidate, not an integrated Suite extension. Suite itself is untouched. F12 delegation, installation handover, managed AppImage production and LinSpectacles Intake recognition are deferred. The original supplied logo and root profile README are locked in the release gate. The GPL licence is retained from Develop Pythoine.

## Protected repository artwork

The root `linspectacles/` and `suite-pythoine/` directories contain the 59 original repository PNG assets supplied for 0.1.1. They are not runtime resources. Their exact file and directory inventory and individual SHA-256 digests are pinned in the release gate, independently of `SOURCE_MANIFEST.sha256`. Do not modify, rename, optimise or regenerate these assets without explicit authorisation.

## Repository factories

The root `factories/` directory contains five independent factory packages with original payload ZIPs. It is not the live factory store; copy desired package directories into the existing Factories Folder. Flatpak Factory 1 and GitHub publication are deferred in the GUI. See `../factories/README.md`.
