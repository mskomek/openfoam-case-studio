# ESI vs Foundation Editions

OpenFOAM.com (**ESI / OpenCFD**) and OpenFOAM.org (**The OpenFOAM Foundation**) have diverged significantly in solver architecture, `controlDict` keys, and `constant/` property filenames. OpenFOAM Case Studio treats them as **separate, non-interchangeable distributions** and checks cross-edition mistakes statically.

---

## Supported Releases

| Distribution | Supported Releases | Catalog Entries | Primary Documentation |
| --- | --- | --- | --- |
| **ESI (`openfoam.com`)** | `v2312` *(primary)*, `v2406`, `v2412`, `v2506` | 78 (72 in `v2312`, 6 version-delta entries) | `https://doc.openfoam.com/2312/` |
| **Foundation (`openfoam.org`)** | `11`, `12`, `13` | 51 (39 in `12`, 6 in `11`, 6 in `13`) | `https://doc.cfd.direct/openfoam/user-guide-v12/` |

---

## Key Convention Differences Handled Automatically

| Concept | ESI (`v2312`–`v2506`) | Foundation (`11`–`13`) |
| --- | --- | --- |
| **Solver invocation** | Dedicated solver binaries (`simpleFoam`, `pimpleFoam`, `chtMultiRegionSimpleFoam`, `chtMultiRegionFoam`) | Modular `foamRun` runner with a solver module (`incompressibleFluid`, `fluid`, `incompressibleVoF`, `incompressibleFluidNetwork`) |
| **`system/controlDict` selector** | `application simpleFoam;` | `solver incompressibleFluid;` (run via `foamRun`) |
| **Turbulence dictionary** | `constant/turbulenceProperties` (`simulationType RAS;`) | `constant/momentumTransport` |
| **Transport / physical properties** | `constant/transportProperties` (`transportModel Newtonian;`) | `constant/physicalProperties` |
| **Finite-volume models / sources** | `constant/fvOptions` | `constant/fvModels` and `constant/fvConstraints` |

### Cross-Edition Static Linting

When you select an edition and release in the toolbar (or pass `--release` on the CLI), the linter flags cross-edition mismatches immediately, including:

- Using `application` in a Foundation `controlDict` or `solver` / `foamRun` in an ESI `controlDict`.
- Placing `constant/turbulenceProperties` or `transportModel` inside a Foundation case, or `constant/momentumTransport` / `constant/physicalProperties` inside an ESI case.
- Mixing `fvOptions` (ESI) with `fvModels` (Foundation).
- Version-boundary checks for keywords or utilities introduced after or replaced before the active release.

---

## Included Annotated Example Cases

The repository includes two ready-to-open example cases under `examples/` that illustrate both distributions end to end:

### 1. `examples/esi_v2312_pipe_simpleFoam/` (ESI `v2312`)

- **Solver:** `simpleFoam` (steady incompressible turbulent duct/pipe flow)
- **Turbulence & Transport:** `constant/turbulenceProperties` (`kEpsilon` RAS) and `constant/transportProperties` (`Newtonian`)
- **Fields (`0/`):** `U`, `p`, `k`, `epsilon`, `nut`
- **Parallel setup:** `system/decomposeParDict` configured for 4 MPI ranks, matched with `Allrun`
- **CLI lint command:**
  ```powershell
  python -m openfoam_case_studio.cli --release v2312 examples/esi_v2312_pipe_simpleFoam
  ```

### 2. `examples/foundation_12_cavity_incompressibleFluid/` (Foundation `12`)

- **Solver:** `foamRun` with `solver incompressibleFluid;` in `system/controlDict`
- **Turbulence & Physical Properties:** `constant/momentumTransport` (laminar) and `constant/physicalProperties`
- **Fields (`0/`):** `U`, `p` (2D lid-driven cavity, `Re = 10`)
- **CLI lint command:**
  ```powershell
  python -m openfoam_case_studio.cli --release 12 examples/foundation_12_cavity_incompressibleFluid
  ```

> **Note:** Both example cases are statically validated offline with OpenFOAM Case Studio's linter; running them requires a matching local or HPC OpenFOAM installation.
