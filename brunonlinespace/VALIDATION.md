# brunonlinespace 0.2.9 — Source-root consolidation

Exact parent: 0.2.8, SHA-256 `b2e27c02c50b1ddcf61f2970120f7b9f239cd6e5d29b361a86521391a14ecfc1`, verified against its checksum sidecar and release gate. Root contains exactly LICENSE, README.md, main.py, suite-pythoine-component.json and the brunonlinespace directory. The entire factory collection, FACTORY-SDK.md and this validation record move into the package. Portable factory discovery follows the relocated collection; frozen EXE and AppImage external sidecar discovery, user-store paths and precedence are unchanged. All 31 factory files are preserved byte-for-byte, including 10X-05 and 8X-02. No factory upgrades, metadata redesign or application changes beyond the discovery path and release identity. Root README, launcher, licence, logo and desktop file are byte-identical. The source manifest remains package-local with repository-relative paths. The release gate now enforces the exact root layout and retains the original factory digests.

Native GUI and native AppImage/EXE build acceptance are not claimed. The existing Factory 10 obsolete catalogue mapping remains unresolved. Use the existing X-Series build path. Packaged hosts still use an external factories directory beside the outer executable; copy the relocated source collection there when required. No automatic migration or copying of existing factory stores.

## 0.2.9 validation evidence

- Full unittest discovery: 114 tests, 107 passed, 7 skipped (PyQt6 unavailable), zero failures. This includes relocated discovery, execution of an independent Module ZIP factory, frozen-path simulations, user-store precedence, write protection, factory digest and exact root-layout tests.
- Application backend: 10X-05 Inspect and Plan and 8X-02 Inspect completed with exit code 0 against a preliminary 0.2.9 source ZIP, before inserting this validation result. These are source checks, not native builds.
- Complete file comparison against the exact parent: 81 files before and after; 33 files relocated (31 factory files and 2 documentation files), 16 files content-modified including the relocated documents and release checksum manifest; all other 65 files byte-identical after accounting for relocation. No new or deleted files. All original factory digests retained.
- Root README, main.py, LICENSE, canonical logo, desktop file and all other manifest fields remain unchanged. AppStream release version/date synchronized only. Native GUI and AppImage/EXE build qualification remain outstanding.

## Previous release validation (historical, 0.2.8)

# brunonlinespace 0.2.8 — Experimental factory collection refresh

Exact parent: 0.2.7, SHA-256 `66018f87ad0f4c31b8b06b7d6e021bb9dc04dc0611dab60279f7609a0f48040b`, verified against its sidecar and release gate. Replaced only `factories/pythoine-appimage-factory-10x/` with the independently issued 10X-05 adapter (archive SHA-256 `73c06fa94c945426b0c91274186ad8055e9d29cb099bff0f1b547a56ca658507`). Its payload exactly matches the standalone 10X-05 ZIP (`25836deefe362754816b8c503281784f90f8fd25d732fb9006ed5e17a09b70df`). The already-current 8X-02 adapter was independently compared with its issued adapter and standalone ZIP. All nine other packages are unchanged. Canonical AppImage 10, EXE 8 and Flatpak 6 are retained, with no changes to their profiles, engines or metadata. Only the factory collection, release identity, relevant documentation, independent pins and source manifest are revised. The root README, application runtime (except version constant), logo, Intake and screenshot-free policy are unchanged.

The old bundled 10X-02 is superseded in place, not shipped alongside 10X-05. Existing user-store copies are not modified and may take precedence. Use Application folder only or update the user copy. The frozen application still uses an external factories folder beside the executable; this release does not change deployment. The existing Factory 10 obsolete catalogue mapping remains unresolved; use 10X-05 for current brunonlinespace builds. Native Windows, GTK/mixed and cross-distribution qualification remain outstanding.

## Previous release validation (historical, 0.2.7)

# brunonlinespace 0.2.7 - Public profile README organisation link correction

Exact parent: 0.2.6, SHA-256 `8b62e75dee6b3bd64a0a6eed7b8ed7dce7e2ace6b7cd0189e0e4288ac62f2616`, verified against its sidecar and release gate. The sole requested change is the root README Suite Pythoine link from `https://github.com/pythoine/suite` to `https://github.com/pythoine`. All other root README bytes are preserved. Only release identity, README lock, release documentation and source manifest change in addition. All ten bundled factories remain byte-identical to the parent. Native builds and GUI acceptance are not claimed. The separately issued 10X-05 adapter remains the recommended proven build path; bundled 10X-02 and the existing Factory 10 profile limitation remain unchanged.

## Previous release validation (historical, 0.2.6)

# brunonlinespace 0.2.6 - Public profile README link correction

Exact parent: 0.2.5, SHA-256 `3160d2fe78f5036e4c48ba1eec182da566745f0ff46f388eceef7a1873466894`, verified against its sidecar and release gate. The sole requested change is the root README Suite Pythoine link to `https://github.com/pythoine/suite`. Version identity, the README lock, this record and the source manifest are synchronized. No application behaviour or factory changes. All ten bundled factories remain identical to 0.2.5, including the 10X-02 adapter; use the separately issued 10X-05 adapter for the proven X-series build path. The known production Factory 10 obsolete catalogue mapping remains outside this release's scope. Native builds and GUI acceptance are not claimed for 0.2.6.

## Previous release validation (historical, 0.2.5)

# brunonlinespace 0.2.5 — User-managed Developer Intake catalogue

Source baseline: exact 0.2.4 archive, verified against its supplied SHA-256 sidecar and release gate. This release changes Intake identity recognition and its existing Local Components/App Roots configuration only, plus the required release identity, documentation, and tests. The bundled Suite catalogue and obsolete catalogue loader are removed. The separate developer catalogue is schema 2. Existing registered local entries and configured roots migrate without moving source files; schema-1 catalogue bytes are backed up. Manual additions/removals are data operations, exact manifest IDs replace filename guesses. Existing historical root aliases are confined to migration, not recognition. No installation handover is enabled.

The original Intake main-dialog methods are structurally identical except `_identity_for_zip` and `_configure`. All extraction, storage, notes, version folder naming, deletion, vault and install-disabled paths are unchanged. All ten bundled factories (31 files), host process isolation, root profile README and logo remain unchanged. Native Qt/AppImage/Windows acceptance remains pending.

## Validation evidence

- Baseline archive SHA-256: `44730820e49a272cb1cf56a0f50994c38b0cf5e5f1b97d3dbe369432305d07b2`.
- Full working-tree regression run: 112 tests, 105 passed, 7 skipped (PyQt6 unavailable); 14 new dependency-light tests and one new Qt-only test; the focused tests were rerun after the final migration-error and root-preservation refinements.
- Actual identity inputs: 44/44 individually repackaged applet directories from the supplied LinSpectacles applets collection, plus 5/5 actual ZIPs (Absqonte 0.0.8, Store Pythoine 0.0.4, LinSpectacles Hub 0.3.0 and 0.3.2, brunonlinespace 0.2.4). Original inputs were not altered. Recognition is not installation validation.
- 21/23 existing Intake dialog methods structurally unchanged; only recognition and configuration entry changed.
- Existing factories, including the embedded 10X-02 adapter, remain exactly as in 0.2.4; separately issued X adapters are not bundled by this release.

## Source inventory

81 to 81 files: 66 unchanged, 12 modified, 3 added, 3 removed. Retained file permissions unchanged.

### Modified
- `VALIDATION.md`
- `brunonlinespace/README.md`
- `brunonlinespace/SOURCE_MANIFEST.sha256`
- `brunonlinespace/__init__.py`
- `brunonlinespace/app.py`
- `brunonlinespace/assets/io.github.brunonlinespace.brunonlinespace.metainfo.xml`
- `brunonlinespace/developer/developer_intake.py`
- `brunonlinespace/install_inspection.py`
- `brunonlinespace/qa/check_release.py`
- `brunonlinespace/qa/test_intake_port.py`
- `brunonlinespace/registry.py`
- `suite-pythoine-component.json`

### Added
- `brunonlinespace/developer/intake_catalog.py`
- `brunonlinespace/qa/test_intake_catalog.py`
- `brunonlinespace/source_identity.py`

### Removed
- `brunonlinespace/catalogue/__init__.py`
- `brunonlinespace/catalogue/component_catalog.py`
- `brunonlinespace/components.json`

## Migration and scope limitations

New profiles begin empty. Existing configured roots and local registrations are migrated, not the unconfigured bundled list. Root-only entries use the ID as initial display name. Legacy hints are retained in the schema-1 backup but cannot route source ZIPs. Register the true manifest ID manually if the old experiment was matched by a different hint. Remove entries without deleting files; GUI removal forgets that registered root, manual catalogue edits leave old root settings inert until re-registration. Keep an empty schema-2 catalogue rather than deleting it. The family and identity check requires root manifests; legacy filename-only ZIP recognition is intentionally retired. Installation policy remains with the destination application in a future release. Native Qt (including the new configuration dialog test), native AppImage/EXE builds and installation handover were not exercised.


## 0.3.0 — Suite handoff candidate

Reuses the installed Linux Suite control bridge, with explicit protocol negotiation and original Intake SHA-256. The Intake dialog stays alive while the external wizard runs. No factory payload, logo, installation authority or public README content change other than release version. See accompanying validation report for executed tests and limits.

## 0.3.1 — Unified Developer Intake application configuration

Exact user-designated canonical parent: `brunonlinespace-0.3.0-source(1).zip`, SHA-256 `ff382cc1c06ff54d4a00ed2dad6ec3eaa4661d1ba809273cf96f9e01f4b0ed9a`; parent release gate passed. Replaces Local Components and App Roots with one table and Add/Edit dialogs containing Name, Application ID and optional App Root. Save commits the existing two stores, Cancel discards changes; on ordinary settings-write failures, the prior catalogue is restored or rollback failure is reported. No config schema migration, source-folder modification, factory change or Suite handoff change. The root README changes only release version. Existing native GUI and binary build acceptance remain separate.

Validation: full working-tree unittest discovery: 122 tests, 114 passed, 8 skipped (PyQt6 unavailable), zero failures. Five new backend tests passed; the revised GUI test and additional GUI test are included but not executed. Dependency-free version CLI and complete release gate passed. Inventory: 83 files, 71 byte-identical, 12 modified (two functional modules, two test files and eight release/documentation/integrity files), no additions or deletions. All 31 factory files are byte-identical. All 26 other DeveloperIntakeDialog methods are structurally unchanged; Suite handoff implementation is byte-identical. This correction does not provide crash-atomic persistence across both settings files or protect against every possible concurrent external settings edit. Native GUI and native AppImage/EXE builds remain unverified.


## 0.3.2 — Delegated Developer Intake

Linux protocol query `--developer-intake-protocol-version` returns `1` without importing Qt or creating storage. `--developer-intake [ZIP]` opens the existing Intake dialog directly using the normal configuration, theme and private vault lifecycle. Existing factory launcher and checksum-bound Suite installation handoff are unchanged. Native desktop and AppImage qualification required.
