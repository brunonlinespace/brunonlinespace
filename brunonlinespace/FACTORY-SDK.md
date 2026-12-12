# Factory contract 1

Each factory lives in its own ID-named directory. Required files are `factory.json` and `payload.zip`. No Python module is imported during discovery. The original ZIP is never rewritten. The host snapshots the ZIP, checks its declared SHA-256, safely extracts regular files into a private temporary directory, and runs the declared entrypoint. Extraction rejects traversals, duplicate case-insensitive names, symlinks and special files, and has 512 MiB compressed and uncompressed limits. Existing payloads remain separately usable as original ZIPs.

Required metadata: schema (1), id (lowercase hyphenated, matching directory name), name, version (original factory version), adapter_version, family, description, payload_sha256, payload_root (relative archive root or empty), operations. An empty operations list requires deferred_reason.

Operation: id (lowercase identifier), label, platforms (linux/win32), runner (python/bash/powershell), entry (relative to extracted payload root), fields, args. Optional requires (list of external executable names; `|` indicates alternatives), x64, confirmation (additional review checkbox), env (variable-to-field mapping), show_details (boolean; open execution log by default).

Fields: id, label, kind (`file`, `zip`, `directory`, `source`, `output`, `text`, `choice`, `bool`, `date`, `sha256`, `globs`); optional required, default, choices. `@output` resolves to default output and `@python` to host Python. Globs use semicolon-separated patterns. `source` is a directory or ZIP. Args are literal strings or objects with field, optional flag and style (`value`, `flag`, `repeat`). Empty optional values are omitted. True flag fields emit their flag. Repeat splits glob patterns into individual flag/value pairs. Commands are argv lists, not shell strings. PowerShell is invoked with process-scoped execution policy Bypass and no profile, not a permanent policy change. Environment mappings only override nonempty values; host environment is inherited, with frozen Linux bundle search paths isolated as described below. The review shows the effective mapped settings (including Factory 9 legacy tool aliases) and freezes the inherited environment for execution. Mapped settings are recorded in the execution log; do not map secrets. Metadata collections and field/argument types are checked before discovery acceptance. Boolean argument fields require flag style; repeat style requires a globs field and a flag. No schema bump is needed for the original four packages.

The starter metadata provides working examples. A new compatible declarative factory can be added without modifying the host. Arbitrary graphical plugin loading and interactive terminal transport are deferred; no claim that this initial contract supports arbitrary interactive factories. The host only renders the declared controls and does not infer, implement or replace factory production steps. Factory exit code is the execution result, not independent artifact certification.

## Optional host 0.1.3 integration metadata

Operations may declare `python_modules` (trusted import names probed in the actual Python interpreter at review and launch), `empty_output` (requires an `output` field; validates emptiness and source separation), `runtime_branch_field` (named text field checked for numeric major.minor), and `result_report` (`{"path":"report.json","stage":"export"}`; requires fresh output). The report contract is documented in Factory 4 INTEGRATION.md. Results are bounded, text-only claims, not independently certified artifacts. Fields may declare `remember: false` for per-run consent. Previous adapters remain valid. Frozen hosts resolve external Python on PATH rather than using the frozen executable. New Run proposes a fresh sibling output path without creating directories. Native dependency and runtime checks remain factory-owned.

## Host 0.1.5 approval handling

All fields with `remember: false` are reset to declared defaults after the execution wizard closes, including textual digests, choices and checkboxes. Factory 5 publication requires a manually entered reviewed plan SHA-256 and exact deployment path; neither is persisted. The host never certifies repository signatures or performs publication itself.

Host 0.1.5 refuses linked output roots and writable paths overlapping either side of the immutable factory store. Structured probe and signature-trust evidence is displayed separately from installation or functional acceptance.

## Host 0.1.9

`show_details: true` opens the existing execution log by default. It changes presentation only, not execution or consent. GitHub 0.1.1 provides noninteractive preview/plan-bound publication through the existing declarative controls. No terminal prompt emulation or arbitrary GUI plugin loading.

## Host 0.2.0 — dual factory locations

The package-local `brunonlinespace/factories/` directory is scanned directly (from host 0.2.9; previously source-root). For frozen hosts, the external `factories/` directory beside the real EXE or outer AppImage is scanned, not the temporary extraction folder. Factory schema 1 is unchanged. The default combines the user store and application store, with user-installed IDs taking precedence; invalid preferred packages block fallback. Configuration can select either store alone. Discovery and refresh do not copy packages or create missing stores. Both stores are protected against overlapping declared outputs and mapped output/cache settings. The exact selected folder and payload digest are shown before execution; all previous staging and trust controls remain.

## External process isolation (0.2.4)

Factories are external host processes. Frozen Linux hosts restore `LD_LIBRARY_PATH_ORIG` when available, remove the saved bootloader variable from the child environment and filter search-path entries within the verified bundle or its enclosing AppDir. This includes library, executable, Python and Qt plugin/import paths. The host GUI environment is not mutated. Portable and Windows environment sanitisation is a no-op. Factory environment mappings are applied afterwards; credentials, other user settings and native search paths remain inherited. Dependency probes, command resolution and execution use the same reviewed host environment. No adapter schema or payload changes are required.
