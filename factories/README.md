# Factory collection

Repository copies of ten independent factories. The 0.2.1 collection additionally includes the Hub & Goodies RPM factory and both experimental X-series factories; the original six packages remain byte-for-byte unchanged. The module ZIP factory preserves the supplied script and adds a CLI bridge. GitHub 0.1.1 preserves the 0.1.0 release engine and adds a plan-bound graphical-host bridge. The other four packages remain byte-for-byte unchanged.

| Directory | Original archive | Version | GUI operation |
| --- | --- | --- | --- |
| `linspectacles-rpm-factory/` | `linspectacles-applets.zip` | 0.0.4 | Existing adapter |
| `linspectacles-github-release-factory/` | `linspectacles-github-release-factory-0.1.1.zip` | 0.1.1 | Preview and approved publication |
| `linspectacles-module-zip-factory/` | `linspectacles-module-zip-factory-0.0.1.zip` | 0.0.1 | Inspect, all modules, single module |
| `pythoine-exe-factory/` | `Pythoine-EXE-Factory-8-source.zip` | 8 | Existing adapter |
| `pythoine-appimage-factory/` | `Pythoine-Universal-AppImage-Factory-10.zip` | 10 | Operational adapter (Linux) |
| `pythoine-flatpak-factory/` | `Pythoine-Universal-Flatpak-Factory-6.zip` | 6 | Operational adapter (Linux) |
| `linspectacles-hub-goodies-rpm-factory/` | `LinSpectacles-Hub-Goodies-RPM-Factory-0.0.1.zip` | 0.0.1 | Discover, prepare, build and explicit Copr submission (Linux) |
| `pythoine-appimage-factory-10x/` | `Pythoine-Universal-AppImage-Factory-10X-02.zip` | 10X-02 | Experimental inspect, plan and build (Linux) |
| `pythoine-exe-factory-8x/` | `Pythoine-Universal-EXE-Factory-8X-02.zip` | 8X-02 | Experimental inspect and build (Windows build; Linux inspection) |
| `linspectacles-readme-checker-factory/` | `LinSpectacles-README-Checker-Factory-1.1.zip` | 1.1 | Read-only applet README check and optional report |

## Use

From host 0.2.0 this directory is scanned directly. The user factory folder is also scanned by default; user-installed copies with the same ID take precedence. Choose application only or user only under Configure… if desired. Factories Folder opens either location. Older hosts require copying desired directories to their user factory folder. No automatic copying from this directory occurs. Existing XDG/Windows storage and preferences are unchanged. GitHub requires authenticated `gh` and an explicitly reviewed plan. The module factory requires an extracted Hub source containing populated `modules/`. Flatpak GUI operation requires brunonlinespace 0.1.5 and its documented Python/native dependencies. For direct CLI use, extract any `payload.zip` separately and consult its own documentation.

The X-series factories are experimental and do not replace the production factories. Hub & Goodies supports either source or both, with explicit Copr submission. Native builds and remote acceptance of the new packages remain outstanding; inclusion does not imply that native packaging was certified.

Factory updates remain independent: replace a package only with an authorised new release and matching adapter metadata. The pinned release inventory is not regenerated to accept an altered payload.
