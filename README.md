# OpenFOAM Case Studio

An unofficial offline wxPython editor and linter for OpenFOAM dictionaries and local case folders. The pure Python core and CLI work without wxPython. The desktop interface uses wxPython 4.3.1 or newer.

This project targets OpenFOAM.com / ESI v2312 first. It is independent and unaffiliated with OpenCFD, ESI Group, or The OpenFOAM Foundation. OpenFOAM and related marks belong to their owners. No logos are included.

## Install

```powershell
uv venv .venv --python 3.12
uv pip install -e ".[dev,gui]"
```

## Run

```powershell
openfoam-case-studio
openfoam-case-studio-lint path\to\case --format json
python -m openfoam_case_studio path\to\case
```

The welcome page opens a dictionary or case and lists recent items. The docked
**Case Setup** pane shows Geometry/Mesh, Physics, Boundary conditions, Numerics,
Solver/Control, Post-processing, and Job script steps with status. Each step has
fields and editable content; **Preview** shows the safe patch diff before the
guarded write action. The command catalog is a dockable searchable pane. Job
scripts remain local drafts and are never run or submitted.

The View menu toggles each pane and resets the layout. Preferences persist
language, system/light/dark theme, editor font size, lint-as-you-type, and debounce.
The editor supports Ctrl+= / Ctrl+- font sizing, brace matching, current-line
highlighting, and severity-colored markers with hover messages. Diagnostics are
sortable, double-clicking jumps to a file and line, and status fields show cursor,
release, and severity counts.

## Plugin payload

```powershell
python -m openfoam_case_studio.plugin_export --out .\payload
```

The exporter builds Plugin API v1 declarative lint-rule and job-template payloads with the existing IDs `org.hpcclient.openfoamlint` and `org.hpcclient.openfoamcasestudio`.

## Screenshots

![OpenFOAM Case Studio workbench](docs/screenshots/main-window.png)

![Welcome page](docs/screenshots/welcome.png)

![Docked Case Setup forms and diff preview](docs/screenshots/case-setup.png)

![Docked command catalog](docs/screenshots/command-catalog.png)

![Turkish interface](docs/screenshots/turkish-ui.png)

## Licence and notices

The project is MIT licensed. Third-party source and data terms are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Real application screenshots are captured by `scripts/capture_screenshots.py` and stored in `docs/screenshots/`.
