# brunonlinespace 0.2.2 — screenshot-free source and authorised profile link correction

Baseline: supplied issued `brunonlinespace-0.2.1-source.zip`, SHA-256 `95dc1fc2e2185fa5bcb102635fdd6e1c036d01459ddb909e1c782d522075f073`. Its independent release gate and complete source manifest passed; no separate 0.2.1 checksum sidecar was available in this session.

## Scope

- Remove the entire root `suite-pythoine/` demonstration screenshot tree (14 PNGs, three screenshot subdirectories). The previously removed root `linspectacles/` collection remains absent.
- Reject reintroduction of either tree and screenshot-named source entries, including empty directories and common case/separator variants. This is a name-based gate, not visual classification of arbitrarily renamed images. Independent factory payloads remain immutable; no screenshot-named members were found in their nine ZIPs.
- Correct only the Suite Pythoine GitHub link in the root profile README; preserve every other byte, the canonical logo, all nine factory packages (including every adapter file), functional assets, Developer Intake, discovery and theme implementation. Only version identity, the authorised profile link, internal documentation, release validation and screenshot-policy tests change. No factory or runtime behaviour changes.
- Regenerate the exact repository-relative source manifest in the existing package-local location.

## Acceptance

Native Qt and packaged-runtime acceptance are outside this source-only correction. No builds or remote submissions are authorised or performed.

## Authorised profile README correction

- Previous URL: `https://github.com/brunonlinespace/suite-pythoine`
- Corrected URL: `https://github.com/suite-pythoine`
- Previous README SHA-256: `8297ec4fb6ac37af5d7130f04b382421b2e4e4ce0daa4367f6ebbc03c8a94951`
- New locked README SHA-256: `ca3a46a581b478a5cd1a736397b57eaa9082dc15d4894ae910d959db8f78defc`
- The original README bytes with only the single URL replaced exactly equal the new README. No other links or prose were edited. The independent release gate pins the new digest.

## Source comparison

- 89 baseline files, 75 release files; 66 unchanged, 9 modified, 0 added, 14 removed. All 28 factory files are byte-for-byte unchanged. All removed files are authorised screenshots.
- Screenshot-only candidate regression tests: 77 passed, 6 skipped (PyQt6 unavailable). Final amended archive requires fresh-extraction tests before issue.
