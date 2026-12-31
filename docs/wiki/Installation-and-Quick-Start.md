# Installation and Quick Start

You can install OpenFOAM Case Studio as a standalone Windows desktop bundle, as a Python package (`pip` / `uv` / wheel), or as declarative plugins inside **HPC Client GUI**.

---

## Option 1: Standalone Windows Release (`.zip` / `.exe`)

1. Open the repository's **GitHub Releases** page and download:
   - `openfoam-case-studio-<version>-windows-x64.zip`
   - `SHA256SUMS.txt` (optional, recommended for integrity verification)
2. Verify the archive checksum in PowerShell:
   ```powershell
   Get-FileHash .\openfoam-case-studio-v0.5.0-windows-x64.zip -Algorithm SHA256
   ```
   Compare the hash with the matching entry in `SHA256SUMS.txt`.
3. Extract the `.zip` archive to a local folder (for example `C:\Tools\openfoam-case-studio\`).
4. Launch `openfoam-case-studio.exe` inside the extracted directory. No separate Python or wxPython installation is required.

---

## Option 2: Install via `pip`, Wheel, or `uv` (Python 3.12+)

The pure-Python core, static linter, and CLI have **zero runtime dependencies**. The desktop workbench requires `wxPython >= 4.3.1`.

### From a Release Wheel

```powershell
# Desktop app + CLI (Windows / platforms with prebuilt wxPython wheels)
pip install openfoam_case_studio-0.5.0-py3-none-any.whl wxPython>=4.3.1

# Headless core + CLI only (Linux/macOS/CI without wxPython)
pip install openfoam_case_studio-0.5.0-py3-none-any.whl
```

### From Source (Editable Development Install)

```powershell
uv venv .venv --python 3.12
uv pip install -e ".[dev,gui]"   # Windows / desktop GUI
# or on headless Linux:
uv pip install -e ".[dev]"
```

### Entry Points

```powershell
openfoam-case-studio                                  # Launch desktop GUI
openfoam-case-studio-lint path\to\case --format json  # Static CLI linter
python -m openfoam_case_studio path\to\case           # Launch GUI on a case folder
```

---

## Option 3: HPC Client GUI Plugin Manager

If you already use **HPC Client GUI** (`>= 1.5.8`):

1. Open **Plugins → Plugin Manager** in HPC Client GUI.
2. Install **OpenFOAM Linter** (`org.hpcclient.openfoamlint`) for declarative dictionary completeness checks.
3. Install **OpenFOAM Case Studio** (`org.hpcclient.openfoamcasestudio`) for the `New OpenFOAM v2312 Job...` Slurm template action.

See [[HPC Client GUI Integration|HPC-Client-GUI-Integration]] for what is included in the declarative plugins versus the standalone desktop app.

---

## Quick Start: Opening or Creating Your First Case

### Open an Included Example Case

1. Launch `openfoam-case-studio`.
2. On the **Welcome** page, click **Open Case** (or use **File → Open Case Folder**).
3. Select either bundled example folder:
   - `examples/esi_v2312_pipe_simpleFoam` (ESI `v2312`, `simpleFoam`, `kEpsilon`)
   - `examples/foundation_12_cavity_incompressibleFluid` (Foundation `12`, `foamRun` / `incompressibleFluid`)
4. Review the **Case Files** tree on the left, live **Diagnostics** at the bottom, and the docked **Case Setup** and **Command Catalog** panes.

### Create a New Case from Scratch

1. Choose **File → New Case** (or **File → New Dictionary** for a single file).
2. Enter a single-segment case name and pick a parent folder.
3. Select your target OpenFOAM distribution and release in the toolbar (for example `ESI v2312` or `Foundation 12`).
4. In the docked **Case Setup** pane, click **Load starter case** to populate a complete starter structure, or step through each stage with **Build preview** → **Apply reviewed changes**.
5. Run **Lint → Lint Case** (or enable **Lint while typing** in **Preferences**) to verify syntax, required entries, and cross-file consistency.
