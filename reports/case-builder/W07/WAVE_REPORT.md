# W07 — ESI OpenFOAM v2312 solvers, physics and numerics (HY4 Flash, round 4)

Status: PASS (exact-version documented facts; no runtime execution)

## Done
- `data/version_evidence.json`: 12 ESI v2312 solver contracts (mandatory fields, pressure kind, regime, turbulence/thermophysical/gravity needs, ddt scheme, SIMPLE/PIMPLE/PISO algorithm) with exact-version official source IDs opened directly in this round.
- `src/openfoam_case_studio/data/packs/esi/v2312/{entries.json,manifest.json}`: 48 entries / 33 SHA-256 verified provenance sources, including all 12 documented solver entries and exact-version `fvSchemes`, `fvSolution`, `controlDict`, `transportProperties`, `turbulenceProperties` and `probes` keyword/functionObject entries.
- `src/openfoam_case_studio/core/studio/starter_cases.py`: complete, small, self-consistent starter case generator for all 12 solvers; patch-driven `boundaryField` for every field, readable dictionary formatting, `#includeFunc functions` wiring and probe function object with `fields` + `probeLocations`.
- `src/openfoam_case_studio/core/lint.py`: v2312 static solver profile extended to all 12 evidenced solvers; cross-file checks now include turbulence fields and required turbulence model file, with pressure-dimension awareness for compressible cases.

## Not done / limits
- No local OpenFOAM binary (`OPENFOAM_RUNTIME_NO-GO`); starter cases are statically linted and readiness-checked, not executed.
- Exact-version default values are recorded only where the official v2312 page/tutorial proves them; other defaults stay `unknown`.

## Proof
- `tests/test_w07_v2312_solvers.py`: 14 passed (registry/URL provenance, all 12 starter cases ready and lint-clean, patch-driven BC sync).
- `registry_cli validate`: `esi.v2312` 48 entries / 33 sources; SHA-256 PASS.

## Sources (opened directly, 2026-12-23; facts only, no copied manual/GPLv3 source)
- https://doc.openfoam.com/2312/tools/processing/solvers/rtm/incompressible/{icoFoam,simpleFoam,pimpleFoam}/
- https://doc.openfoam.com/2312/tools/processing/solvers/rtm/multiphase/interFoam/
- https://doc.openfoam.com/2312/tools/processing/solvers/rtm/compressible/{rhoSimpleFoam,rhoPimpleFoam}/
- https://doc.openfoam.com/2312/tools/processing/solvers/rtm/heat-transfer/{buoyantSimpleFoam,buoyantPimpleFoam,chtMultiRegionFoam}/
- https://doc.openfoam.com/2312/tools/processing/solvers/rtm/basic/{potentialFoam,laplacianFoam,scalarTransportFoam}/
- https://doc.openfoam.com/2312/fundamentals/case-structure/{controldict,fvschemes,fvsolution}/
- https://doc.openfoam.com/2312/tools/processing/models/turbulence/
- https://doc.openfoam.com/2312/tools/processing/numerics/schemes/time/rtm/steadyState/
- https://doc.openfoam.com/2312/tools/post-processing/function-objects/ and .../sampling/probes/
- https://gitlab.com/openfoam/core/openfoam/-/raw/OpenFOAM-v2312/tutorials/incompressible/{simpleFoam/pitzDaily,pimpleFoam/RAS/TJunction}/{system,0,constant}/...
