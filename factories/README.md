# Factory collection

Repository copies of the five current independent factories. No factory source has been modified. Each `payload.zip` is the original release archive, with its original internal paths and permissions. The four existing adapter packages are copied unchanged; Flatpak has discovery-only metadata.

| Directory | Original archive | Version | GUI operation |
| --- | --- | --- | --- |
| `linspectacles-rpm-factory/` | `linspectacles-applets.zip` | 0.0.4 | Existing adapter |
| `linspectacles-github-release-factory/` | `linspectacles-github-release-factory-0.1.0.zip` | 0.1.0 | Deferred |
| `pythoine-exe-factory/` | `Pythoine-EXE-Factory-8-source.zip` | 8 | Existing adapter |
| `pythoine-appimage-factory/` | `Pythoine-Universal-AppImage-Factory-9.zip` | 9 | Existing adapter |
| `pythoine-flatpak-factory/` | `Pythoine-Universal-Flatpak-Factory-1.zip` | 1 | Deferred |

## Use

For GUI discovery, copy individual factory directories into the existing Factories Folder (open it from the launcher), then refresh. The repository folder itself is not the live factory store and no installation or migration from this folder is automatic. Existing XDG/Windows storage and preferences are unchanged. GitHub publication and Flatpak GUI operation are deferred. Factory 1 supports CLI preparation only. For direct CLI use, extract any `payload.zip` separately and consult its own documentation.

Factory updates remain independent: replace a package only with an authorised new release and matching adapter metadata. The pinned release inventory is not regenerated to accept an altered payload.
