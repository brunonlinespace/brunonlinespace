# LinSpectacles README Checker Factory 1.1

A read-only local audit of LinSpectacles applet source ZIPs against authoritative catalogue READMEs. Uses the supplied checker 1.1 source text without changing its audit logic. The original raw bytes were not retrievable; the full extracted text was saved as UTF-8 with a terminal newline. The bridge handles UTF-8 output and optional report-directory selection. No network, GitHub authentication or third-party packages required. Python 3.11+ for the bridge.

## GUI

Extract the adapter directory into brunonlinespace's application or user `factories/` folder and refresh. Choose **Check README(s)** or **Check README(s) and Save Report**. Select the authoritative catalogue directory containing `repository-name/README.md` subdirectories, and one source ZIP or a directory of source ZIPs. Checking is recursive by default; enable **Immediate folder only** to disable recursion. For saved reports choose an output directory outside the catalogue and batch source tree. Reports have unique names, and the checker opens them exclusively. All results are also shown in the existing execution log.

The audit permits only the exact `Current release: **X.Y.Z**` version substitution. Identity, manifest version, entrypoint APPLET_VERSION, catalogue identity and README bytes must agree. Source ZIPs and catalogue files are never edited or extracted. Hub/modules/metapackages are not applet ZIPs and are not supported by this checker.

Exit codes: 0 = all exact/release-only matches; 1 = at least one README mismatch with no audit errors; 2 = audit error (or invalid arguments/report failure). brunonlinespace displays nonzero exits as Failed; read the log for individual PASS, PASS (RELEASE ONLY), FAIL and ERROR outcomes. Reports are diagnostic even on exit 1 or 2 if the audit reaches report generation. The tool does not repair READMEs or publish anything.

## CLI

`python readme_factory.py --catalogue /path/to/catalogue --source /path/to/source.zip`

`python readme_factory.py --catalogue /path/to/catalogue --source /path/to/zips --no-recursive --output /path/to/reports`

Original checker CLI: `python linspectacles_readme_checker_1.1.py --catalogue /path/to/catalogue /path/to/source.zip` (optional `--report /path/to/new-report.txt`).
