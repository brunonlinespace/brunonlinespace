# LinSpectacles Hub & Goodies RPM Factory 0.0.1

Independent Fedora factory for the Hub, Hub Modules and dependency-only metapackages. No applet RPM building, no changes to the Applet RPM Factory or to any source tree. Uses source-owned packaging, not a package catalogue. Each package retains its own identity, version, spec, dependencies and ownership boundary.

## Install in brunonlinespace

Extract the **adapter ZIP**, not the standalone factory ZIP, into the Factories Folder. The directory `linspectacles-hub-goodies-rpm-factory/` contains `factory.json`, `payload.zip` and `README.md`. Refresh the launcher. Compatible with brunonlinespace 0.1.9's existing adapter contract; no host changes required. Linux only.

Choose the first Hub or Goodies ZIP (or extracted source directory) in the Source field. Optional second source permits a combined batch. The host accepts one dropped path at a time into the primary field; use Browse/Directory for the second. Choose a fresh output folder (New Run…). Leave package globs empty for all, or use semicolon-separated RPM name globs or `hub`, `module`, `metapackage` for discovery/source stages.

Operations:
- Discover / validate (read-only, no output).
- Prepare RPM inputs (source tarballs and specs, no RPM tools needed).
- Build SRPMs locally.
- Build binary RPMs and SRPMs locally.
- Build SRPMs and submit to Copr (explicit review and remote-submission consent).
- Submit existing SRPMs (explicit review and remote-submission consent; select a directory containing intended SRPMs, e.g. the previous run's `srpms/`). Existing mode filters by actual RPM name rather than package kind.

Default Copr project: `brunonlinespace/linspectacles`, matching the existing Applet RPM Factory. Configure your own authenticated `copr-cli` normally, without copying API tokens into the factory. The factory does not create/change projects or chroots, install RPMs, alter repositories or wait for remote builds. It uses the configured Copr project chroots. A successful CLI response means submitted, not built or published. The factory records response text and logs. Inspect Copr before retrying any interrupted/failed submission; repeat requests may enqueue duplicates. A local cancel cannot retract an accepted remote build.

## Fedora prerequisites

```sh
sudo dnf install python3 rpm-build rpm copr-cli desktop-file-utils appstream
```

Python 3.11+ and Bash. `rpmbuild`, `rpm` required for build; `copr-cli` for submission. Local binary Hub builds additionally need its declared BuildRequires (desktop-file-utils, appstream), plus normal Fedora RPM macros. SRPM-only uses `rpmbuild -bs --nodeps` (does not build binaries; Copr resolves BuildRequires). Binary mode does not bypass dependencies. Use trusted source archives only: source-owned module preparation scripts and RPM specs are executable build instructions, not sandboxed by the factory.

## Standalone CLI

```sh
python3 factory.py Hub.zip Goodies.zip --through discover
python3 factory.py Hub.zip Goodies.zip --through prepare --output ./new-prepare
python3 factory.py Goodies.zip --through build --only 'linspectacles-module-*' --output ./new-srpms
python3 factory.py Hub.zip --through binary --output ./new-rpms
python3 factory.py Hub.zip Goodies.zip --through submit --copr-project brunonlinespace/linspectacles --non-interactive --output ./new-copr-run
python3 factory.py --submit-existing ./new-srpms/srpms --copr-project brunonlinespace/linspectacles --non-interactive --output ./new-submit-run
```

`--non-interactive` explicitly authorises submission when paired with a submit operation. The GUI adds its own fresh confirmation. No submission occurs for discover, prepare, build or binary. The local build batch must succeed in full before any new Copr submissions. Submit failure stops further uploads; completed or ambiguous remote requests are journalled, not rolled back.

## Source contract and preservation

- Hub: root extension manifest, `main.py` and one source-owned `packaging/rpm/*.spec`. Version must match. The Hub's existing RPM script's source allowlist is reproduced; mutable `applets/`, `modules/`, `config/` and build outputs are excluded, as are the portable runtime marker and user data. Original spec unchanged.
- Modules: `module.json`, `LICENSE`, entrypoint and original `packaging/rpm/build-rpm.sh`. The original script is invoked with `--prepare-only` in an isolated copy and private space-free work tree; identity derived from the manifest. Generated specs/tar payloads are checked. No source module code is changed; no installed modules from a Hub's mutable store are discovered.
- Metapackages: discovered under `metapackages/` via their existing literal Name/Version/Release/Source0 specs. Specs copied verbatim. The source tar contains only the existing README and license. All dependency edges remain exactly as specified, including Requires and Recommends. No dependency lists are generated from the current applet or module inventory.
- The supplied Goodies ZIP is a partial repository export with no root LICENSE. If the shared repository LICENSE is missing and **all sibling module declarations are GPL-3.0-or-later and their GPLv3 licence text is byte-identical**, that exact supplied text is used for metapackages with the same declaration. This recovery is explicitly reported with SHA-256. No licence is invented and the original ZIP is unchanged. A missing, different or ambiguous licence otherwise blocks preparation. Prefer including the repository's actual LICENSE in future Goodies exports.
- Supports the existing simple single-tarball source packaging conventions, not arbitrary RPM recipes or multi-source specs. Archives with unsafe paths, non-regular members, duplicate paths or excessive size are rejected. Duplicate selected RPM identities are rejected, even if versions differ. Builds use unique `/var/tmp` work directories. Outputs must be fresh and outside source/factory paths. Directory inputs are copied; ZIPs are privately snapshotted and hashed. Source tar file content and package layout are verified against the staged inputs.

## Output

`packages/<rpm-name>/`: prepared spec, tarball and module preparation log; `srpms/`: newly built or explicitly selected copied SRPMs; `rpms/`: locally built binary RPMs; `logs/`: native tool logs; `report.json`: selected packages, source ZIP digests, artifact paths/hashes, stage and submission journal. No generated files are written to original sources. Reports distinguish prepared, built, submitted and failed/unknown. Never treat partial failed output as a completed batch.

## Validation status

Real input preparation tested for Hub 0.3.2 and the supplied Goodies archive (6 modules + 4 metapackages). Native RPM/Copr executables unavailable in the release environment; RPM header/build and Copr paths exercised using explicitly simulated tools, not real RPM artifacts or remote submissions. Actual Fedora binary/SRPM builds and authenticated Copr submission require native acceptance. Qt graphical rendering was not tested; adapter/backend execution was tested without Qt.

Run `python3 -m unittest discover -s tests -v` for self-contained regression tests.
