# brunonlinespace 0.1.2 — repository factory collection

Derived from exact 0.1.1 SHA-256 f55d16de5b4717eec4024c12a5024b868841f28e36e4b83ec6499d581772a199. Added five factory package directories. Four existing wrappers match the starter collection; all five payload ZIPs match the original factory releases. Flatpak has new discovery-only metadata; no operation adapter, automatic installation or factory changes. All repository assets and README/logo remain unchanged. Existing application runtime changes are version identity only.

Validation: 44 tests expected (38 executed, 6 Qt skipped); fresh-extraction checks include original payload comparison, five discovered factory packages, tampering rejection, source manifest and protected artwork. No live graphical, Windows or production build testing performed. Actual frozen application size not measured.

## Historical evidence — 0.1.1 and earlier

# brunonlinespace 0.1.1 — protected repository assets

## Scope

Derived from the exact issued 0.1.0 source (SHA-256 f578f67e3f2963e42e726b8c1cbf47324b35fe4c2de02161d6cf1a470212b653). Added only the two user-supplied root asset trees (45 LinSpectacles PNGs, 14 Suite Pythoine PNGs, five directories including the two roots). Original archive SHA-256: 16d65226d3c01ecef570ce01a606435a5bebbb0dacc8d7eac1e53633b2db12f5. All names, contents and directory paths preserved, omitting only the archive's outer GitHub wrapper. Independent pinned inventory and SHA-256 checks reject modified, absent, unexpected or symlink entries. The existing README/logo locks remain unchanged. Version metadata and application documentation are updated; no runtime logic changed. No factory, Suite integration or AppImage profile work included. Repository artwork is not referenced by runtime code; actual packaged executable size has not been tested.

## Validation for 0.1.1

- Baseline suite: 40 tests, 34 passed, six skipped (PyQt6 unavailable). Updated suite: 42 tests, 36 passed, six skipped. Two new asset tests cover exact inventory and six negative cases (modified, deleted, unexpected file, unexpected directory, renamed, symlink).
- Independent comparison with both original input archives: all 59 repository assets, README and logo match byte-for-byte; exact relative directory hierarchy preserved.
- Python syntax, executable main.py, version identity, full source manifest and ZIP integrity checked.
- Native Qt, Windows, full EXE/AppImage builds and Suite integration are not retested by this asset-only release.

## Historical evidence — 0.1.0 (not new tests)

# brunonlinespace 0.1.0 — standalone Intake candidate

## Authorities and scope

Develop Pythoine 0.0.4 (factory host), Suite Pythoine 1.0.6 (Developer Intake and inspection), user-supplied profile README and logo. Suite is not modified. No factory package is modified or bundled. No installation, Recovery or Developer Mode delegation is implemented.

The original Developer Intake dialog, configuration, local catalogue and vault are ported directly; the UI controls, original summary, action and deletion workflow remain. Adaptations: branding, disabled installation handover (including direct callback), own catalogue/config/vault, verified copy, path containment and Windows archive path checks, Windows-safe process existence check for stale vault cleanup. The original archive inspection module, versioning and UI title helper are copied; only archive inspection functions of installer and registry are included. The catalogue is a Suite 1.0.6 snapshot with the new self identity; it is not dynamically linked to an installed Suite. LinSpectacles-specific manifests are deferred. The launcher adds an Intake button, existing four-modifier shortcut, ZIP drag/drop and direct ZIP startup. Factory shell settings, execution and history are preserved with namespace migration. Windows Fusion theme code is unchanged. Root main.py has its shebang and executable permission.

The root README is an exact copy of the supplied 1,316-byte file, hardcoded SHA-256 8297ec4fb6ac37af5d7130f04b382421b2e4e4ce0daa4367f6ebbc03c8a94951. The original logo is likewise copied without editing. The release gate checks both hashes independently of the manifest. Application documentation is in brunonlinespace/README.md.

## Executed checks

- 40 tests discovered, 34 passed, 6 Qt tests skipped (four existing theme tests and two new Intake dialog tests). PyQt6 unavailable; pip installation attempted and failed. The new tests include backend inspection, exact vault, malicious ZIP rejection, self identity, non-destructive migration including log references and history. The two unexecuted Qt tests cover extraction/store-only, deletion combinations, notes, local identities, flat layouts and permanently disabled handover.
- All 21 supplied Suite Recovery source ZIPs recognised by the standalone archive inspector.
- EXE Factory 8 real inspect returned success on the rebranded source candidate, correctly identifying name, ID, version, launcher, package requirements and PNG icon. No actual EXE build performed for 0.1.0.
- Universal AppImage Factory 9 real inspect advanced beyond the old missing desktop_id error, then reported `no factory-owned profile for component 'brunonlinespace'`. The source metadata uses reverse-DNS desktop ID to align with Factory 9's AppStream generation. A separately maintained factory-owned profile is still necessary. No AppImage build performed.
- All four starter factory payload ZIP SHA-256 values matched the four original supplied factory archives; they were not changed.
- Release gate checks the locked README and logo, source manifest and launcher; syntax/ZIP integrity and fresh-extraction checks are required before distribution.

## Pending acceptance / limitations

Live Qt UI, true Windows execution, drop behaviour and all actual Intake filesystem modes must be exercised on a Qt-equipped machine. This is a candidate, not certified graphical parity. The original Suite Intake is not a transactional filesystem rollback engine; on extraction failures it may leave partial development output but original deletion is only attempted after the relevant action succeeds. The private retained ZIP is session-scoped, not durable Recovery. Migration is one-time, non-destructive and copies rather than removes the original files; malformed historical records may be skipped. It should be performed without simultaneous old/new application writes. Existing Suite Developer Mode remains entirely independent until a future integration. No factory or Suite AppImage engine is changed. The desktop entry and AppStream metadata are packaging resources, not an installed desktop entry in portable mode.
