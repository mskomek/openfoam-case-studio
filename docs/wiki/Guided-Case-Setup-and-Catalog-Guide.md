# Guided Case Setup and Catalog Guide

OpenFOAM Case Studio combines a docked **Case Setup** workflow with a searchable, 129-entry **Command Catalog** and typed **Insert with Edit** dialog so you can assemble and verify cases without memorizing dictionary boilerplate.

---

## 1. Guided `Case Setup` (7 Steps)

Open or toggle the **Case Setup** pane from the **View** menu. Each step maps to a real case file, shows a live readiness badge (`missing`, `warning`, or `ready`), and lets you edit structured fields before writing anything to disk.

| Step | Default File | Structured Form Fields |
| --- | --- | --- |
| 1. **Geometry and mesh** | `system/blockMeshDict` | `Length X / Y / Z`, `Cells X / Y / Z` (also parses existing mesh patches for downstream BC sync) |
| 2. **Physics** | `constant/transportProperties` *(or Foundation `physicalProperties`)* | `Transport model`, `Kinematic viscosity` |
| 3. **Boundary conditions** | `0/U` | `Boundary patch name`, `Velocity value` |
| 4. **Numerics** | `system/fvSchemes` | `Time derivative scheme` |
| 5. **Solver and controlDict** | `system/controlDict` | `Solver`, `End time`, `Time step`, `Write interval` |
| 6. **Post-processing** | `system/functions` | `Function name`, `Function type` |
| 7. **Job script** | `Allrun` | `Solver`, `Environment module`, `MPI ranks`, `Wall time (minutes)` |

### Safe Edit & Preview Flow

1. Adjust the structured form fields for the active step and click **Use fields** to patch only the edited entries in the step's dictionary text (preserving your surrounding comments and formatting).
2. Alternatively, click **Load starter case** to seed a complete starter case for the selected solver.
3. Click **Build preview** (or **Preview all**) to inspect the unified diff before modifying any file.
4. Click **Apply reviewed changes** (or **Apply all (7 files)**) to perform the guarded write. **Apply** stays disabled until a fresh preview is built.

> **Draft-only guarantee:** Step 7 (`Allrun` / Slurm job script) generates local drafts only. OpenFOAM Case Studio never executes solvers or submits jobs to a cluster.

---

## 2. `Command Catalog` Pane

The docked **Command Catalog** exposes all **129 verified entries** across OpenFOAM.com (ESI) and OpenFOAM.org (Foundation) with **0 Unclassified** records.

### Views and Filters

- **View selector:** Switch between **Workflow** (grouped by CFD workflow stage), **Dictionary Tree** (`0/`, `constant/`, `system/`, `CLI`), and **A-Z** (flat alphabetical list).
- **Auto-synced Distribution & Release filters:** When you open a case or change the active OpenFOAM release in the main toolbar, the catalog's **Distribution** and **Release** filters automatically sync to match your active case so you only see compatible solvers, utilities, and dictionary keywords. If you manually pick a different filter, your override is preserved until you change it again.
- **Category filter:** Narrow down by functional category (solvers, mesh utilities, boundary conditions, function objects, decomposition, etc.).
- **`Verified / Ready only` checkbox:** Restricts the list to entries backed by verified official documentation (`documented` / `runtime_verified`) and shows a live match counter (`Showing X of Y`).

---

## 3. Smart Search

The catalog search bar uses a pre-built, description-aware, camelCase- and separator-tolerant index across entry names, `entry_id`, stage labels (EN/TR), target files, descriptions, documentation URL paths, and parameter metadata.

You do not need exact camelCase spelling to find what you need:

| Query | Matches | Why It Works |
| --- | --- | --- |
| `surface_feature` or `surface feature` | `surfaceFeatureExtract` | Splits camelCase boundaries and normalizes `_` / spaces |
| `multi_region` | `chtMultiRegionSimpleFoam`, `chtMultiRegionFoam` | Matches multi-word camelCase solver names |
| `heat transfer` or `heatTransfer` | `chtMultiRegionFoam` | Matches both description text and normalized camelCase tokens |
| `check_mesh` | `checkMesh` | Separator-tolerant matching for CLI utilities |
| `write_control` | `writeControl` | Matches `controlDict` keywords without exact casing |
| `turbulence` | `momentumTransport`, `turbulenceProperties.RAS` | Matches across both ESI and Foundation terminology |

---

## 4. `Insert with Edit` (Stock Choices + Custom Values)

Select any entry in the **Command Catalog** and click **Insert with Edit** (instead of raw **Insert command**) to open the typed insertion dialog:

- **Context header & target check:** Displays the entry name, active distribution/release, and expected target dictionary file, warning if the entry belongs to a different edition or target file.
- **Typed parameter controls:**
  - Documented enum/choice parameters render as editable **ComboBox** controls pre-populated with official stock choices.
  - **Custom values supported:** You can type a custom value outside the stock ComboBox list; the dialog marks it clearly (`Custom value (outside stock choices)`) while keeping live preview and validation active.
  - Boolean switches use `(not written)` / `yes` / `no`, and CLI solvers/utilities expose both documented option flags and an **Extra CLI arguments** field (e.g., `-case myCase -parallel`).
- **Live Insertion Preview & Draft Fallback:** Every keystroke updates the monospace **Insertion preview** in real time. Use **Copy** to copy the snippet, **Reset** to restore defaults, or check **Insert as draft comment (`// draft`)** when you want to insert an unverified or work-in-progress snippet safely.
- **Undo support:** Any insertion can be reverted cleanly via **Edit → Undo last insert**.
