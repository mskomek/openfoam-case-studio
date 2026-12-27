# OpenFOAM Case Studio Examples

Ready-to-open example OpenFOAM cases demonstrating edition-specific dictionary conventions and static case linting.

## Included Cases

| Directory | Edition / Release | Solver | Physics |
| --- | --- | --- | --- |
| `esi_v2312_pipe_simpleFoam/` | OpenFOAM.com (ESI) `v2312` | `simpleFoam` | Steady incompressible turbulent duct/pipe flow (`kEpsilon` RAS, 4-rank parallel decomposition) |
| `foundation_12_cavity_incompressibleFluid/` | OpenFOAM.org (Foundation) `12` | `foamRun` (`incompressibleFluid`) | 2D laminar lid-driven cavity flow (`Re = 10`) |

## Linting with OpenFOAM Case Studio CLI

```bash
python -m openfoam_case_studio.cli --release v2312 examples/esi_v2312_pipe_simpleFoam
python -m openfoam_case_studio.cli --release 12 examples/foundation_12_cavity_incompressibleFluid
```

> Note: These example cases are statically validated offline with OpenFOAM Case Studio's linter; runtime execution requires a matching local or HPC OpenFOAM installation.
