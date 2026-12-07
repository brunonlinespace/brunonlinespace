# brunonlinespace 0.2.1 — complete factory collection

Baseline: exact issued 0.2.0 source ZIP, SHA-256 `22a0f9662aace8643e1ddbfb63dedaa7b62af611c101a350a05f163c52cc55de`. Its checksum and independent release gate passed.

## Scope

- Add the exact issued Hub & Goodies RPM Factory 0.0.1 adapter and the two X-series adapters (AppImage 10X-02 and EXE 8X-02). All nine new files match the independently issued adapter ZIP members byte-for-byte; each new payload also matches its standalone ZIP. The six earlier packages (18 files) are unchanged. Nine distinct IDs coexist. No auto-copy or new discovery behaviour; user overrides still take precedence in the default mode. Select Application folder only to use exactly the bundled collection.
- Update release identity, collection documentation, independent pinned factory inventory, and source checksum manifest. Add application-only discovery regression for all nine factories. The root profile README, original logo, 14 Suite Pythoine screenshots, Developer Intake, theme engine and runtime logic (apart from release version constant) are unchanged. Removed LinSpectacles screenshot directory remains absent.
- No factory engine, original application source or Suite Pythoine changes. X-series packages remain experimental. Native builds, Qt GUI acceptance and remote publication are not part of this packaging correction. No remote actions performed.

## Validation

- 81 tests executed: 75 passed, 6 skipped (PyQt6 unavailable). New application-only discovery test verifies all nine distinct identities, version and payload digests without creating a user store. Existing factory collection tamper tests and local execution test pass.
- Independent release gate and exact source inventory passed. Source comparison: 71 unchanged, 9 modified, 9 added, 0 removed. The only application code change is the version constant.
- Fresh-extraction validation is required before issue; no native packaging or remote submission is claimed.
