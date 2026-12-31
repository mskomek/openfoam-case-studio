# OpenFOAM Case Studio

An unofficial offline wxPython editor, case builder, and linter for OpenFOAM dictionaries and local case folders. The pure Python core and CLI work without wxPython; the desktop interface uses wxPython 4.3.1 or newer.

This project supports both **OpenFOAM.com / ESI (`v2312`–`v2506`)** and **OpenFOAM.org / Foundation (`11`–`13`)** distributions with strict edition separation. It is independent and unaffiliated with OpenCFD, ESI Group, or The OpenFOAM Foundation. OpenFOAM and related marks belong to their owners. No logos are included.

![OpenFOAM Case Studio workflow showcase](docs/media/05_openfoam_full_workflow_v2_short.gif)

📖 **Documentation:** See the [GitHub Wiki](https://github.com/mskomek/openfoam-case-studio/wiki) for user guides, edition compatibility notes, and workflow walkthroughs.

## Highlights (v0.6.0)

- **Dual-Distribution Support:** Explicit support for **ESI (`v2312`, `v2406`, `v2412`, `v2506`)** and **Foundation (`11`, `12`, `13`)** syntax, dictionary layouts (`turbulenceProperties` vs `momentumTransport`, `simpleFoam` vs `foamRun`/`incompressibleFluid`), and cross-file validation.
- **129/129 Verified Catalog (0 Unclassified):** Source-backed inventory of OpenFOAM utilities, solvers, dictionaries, boundary conditions, and `functionObjects`, organized into numbered engineering workflow stages with **0 Unclassified** entries.
- **Auto-Synced Edition/Release Filter:** The Command & Dictionary Catalog automatically tracks the active case or document's Edition and Release so only compatible entries are highlighted.
- **Smart Search:** Description-aware, separator- and camelCase-insensitive search — queries like `surface_feature`, `multi_region`, `check_mesh`, or `heat transfer` resolve immediately across command names, parameters, and descriptions.
- **Insert with Edit:** Parameterized insertion dialog with stock editable `ComboBox` presets plus free-form custom values before writing into the active dictionary or `Allrun` script.
- **7-Step Guided Case Setup:** Docked workflow pane covering **Geometry/Mesh**, **Physics**, **Boundary conditions**, **Numerics**, **Solver/Control**, **Post-processing**, and **Job script** with readiness status, **Preview** diff inspection, and guarded writes. Job scripts remain local drafts and are never executed or submitted.
- **Annotated Example Cases:** Two ready-to-open example cases under [`examples/`](examples/README.md):
  - `examples/esi_v2312_pipe_simpleFoam/` — ESI `v2312` steady incompressible turbulent pipe flow (`simpleFoam`, `kEpsilon` RAS, 4-rank parallel decomposition).
  - `examples/foundation_12_cavity_incompressibleFluid/` — Foundation `12` 2D laminar lid-driven cavity (`foamRun` / `incompressibleFluid`).
- **Offline Workbench UX:** Dockable panes with View menu layout reset, English/Turkish UI, system/light/dark themes, Ctrl+= / Ctrl+- font sizing, brace matching, severity-colored diagnostic markers with hover tooltips, and double-click jump-to-line.

## Distribution & Install

OpenFOAM Case Studio is distributed in two ways:

1. **Standalone Desktop App & CLI**
   - **Windows Release:** Download the standalone `.zip` / `.exe` bundle from [GitHub Releases](https://github.com/mskomek/openfoam-case-studio/releases) — no Python installation required.
   - **From Source (`pip` / `uv`):**
     ```powershell
     uv venv .venv --python 3.12
     uv pip install -e ".[dev,gui]"
     ```
     Or install the pure-Python core and CLI without wxPython via `pip install .`.

2. **HPC Client GUI Declarative Plugins**
   - Exports strictly declarative Plugin API v1 payloads (no executable Python code) for [HPC Client GUI](https://github.com/mskomek/hpc-client-gui-plugins):
     - **`org.hpcclient.openfoamcasestudio`** (`v0.6.0`) — job-template integration
     - **`org.hpcclient.openfoamlint`** (`v0.5.0`) — declarative dictionary completeness lint rules
   - Export locally with:
     ```powershell
     python -m openfoam_case_studio.plugin_export --out .\payload
     ```

## Run

```powershell
openfoam-case-studio
openfoam-case-studio-lint examples\esi_v2312_pipe_simpleFoam --release v2312 --format json
openfoam-case-studio-lint examples\foundation_12_cavity_incompressibleFluid --release 12
python -m openfoam_case_studio path\to\case
```

## Screenshots

![OpenFOAM Case Studio workbench](docs/screenshots/main-window.png)

![Welcome page](docs/screenshots/welcome.png)

![Docked Case Setup forms and diff preview](docs/screenshots/case-setup.png)

![Docked command catalog](docs/screenshots/command-catalog.png)

![Turkish interface](docs/screenshots/turkish-ui.png)

## License and Notices

The project is MIT licensed. Third-party source and data terms are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Real application screenshots are captured by `scripts/capture_screenshots.py` and stored in `docs/screenshots/`.
