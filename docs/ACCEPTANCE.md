# Acceptance verification

All commands below were run on Windows from this repository root with Python 3.12.4 and the repository virtual environment.

## Environment and quality

```powershell
uv venv .venv --python 3.12
uv pip install -e ".[dev,gui]"
.venv\Scripts\ruff.exe check .
.venv\Scripts\python.exe -m pytest -q
```

The UI polish rerun reported `All checks passed!` from Ruff and `159 passed in 22.14s` from pytest. The suite includes GUI smoke, severity marker mapping and colours, status counts, locale parity, offline/import architecture, source line limits, CLI JSON/error exits, OpenFOAM parity fixtures, safe case IO, and both exported plugin payload contracts.

## CLI

```powershell
.venv\Scripts\openfoam-case-studio-lint.exe tests\fixtures\simple_case --format json
.venv\Scripts\openfoam-case-studio-lint.exe tests\fixtures\broken.dict --format json
```

The valid case produced JSON for four files with zero errors and two warnings, exit code `0`. The malformed dictionary produced JSON with one error and exit code `1`.

## GUI and screenshot

```powershell
.venv\Scripts\python.exe -m openfoam_case_studio
.venv\Scripts\python.exe scripts\capture_screenshots.py
```

The module launch remained alive as a GUI process during the launch check and was then stopped. The GUI smoke test opened a fixture dictionary, linted it, displayed diagnostics and a severity icon, switched English and Turkish, and closed the frame. The screenshot script captured a selected detail card, welcome page, docked Case Setup and command catalog, and Turkish interface in `docs/screenshots/`.

## Plugin export and validator

```powershell
.venv\Scripts\python.exe -m openfoam_case_studio.plugin_export --out <output-dir>
```

The export contains the existing IDs with OpenFOAM Linter `0.3.0` and OpenFOAM Case Studio `0.4.0`. Both use Plugin API v1 declarative payloads. The plugin repository only approves the ANSYS ID for executable Plugin API v2 engines, and the host loader also gates executable tools through that policy. The standalone application retains the complete local case editor and linter.

The payloads were staged in `hpc-client-gui-plugins/plugins\openfoam-linter\0.3.0` and `hpc-client-gui-plugins/plugins\openfoam-case-studio\0.4.0` on a feature branch of the plugins repository. In that checkout, `python -m pytest -q` reported `188 passed in 446.45s`, and `python scripts/validate_registry.py` reported `OK: registry is valid.`

## Offline and architecture checks

`tests/test_architecture_and_i18n.py` checks import syntax and parses imports to reject `hpc_gui`, wx imports under `core`, and network/SSH modules. It also verifies English/Turkish key parity and that Python files under `src` and `tests` stay at or below 450 lines. The full-suite result above includes those checks.

## Scope notes

No OpenFOAM binary, HPC service, SSH connection, or remote operation was run. The PyInstaller spec is included for a later Windows one-directory build. No commit or push was made.

## Reviewer UI polish

```powershell
.venv\Scripts\ruff.exe check .
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe scripts\capture_screenshots.py
```

Ruff reported `All checks passed!`; pytest reported `159 passed in 22.14s`. The screenshot command wrote `main-window.png`, `welcome.png`, `case-setup.png`, `command-catalog.png`, and `turkish-ui.png`. The Case Setup capture includes configured form fields and an uncommitted diff preview; the Turkish capture shows localized toolbar and filter labels.
