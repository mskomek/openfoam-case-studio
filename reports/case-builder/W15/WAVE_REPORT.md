# W15 — Cross-file consistency and parameter linter integration (HY4 Flash, round 6)

Status: PASS (cross-file checks and exact-version provenance; no runtime execution)

## Done
- `src/openfoam_case_studio/core/lint_model.py`: extracted `Diagnostic`, `FileResult`, `LintRunResult`, the 10-rule `RULES` catalogue and helpers into a shared leaf module; `core/lint.py` re-exports them so the CLI and GUI contracts are unchanged.
- `src/openfoam_case_studio/core/lint_checks.py`: static cross-file checks with per-diagnostic file, line, severity and exact official source URL from `data/workflow_ontology.json`:
  - `0/` field `boundaryField` patch names vs `constant/polyMesh/boundary` (with `inGroups` patch-group support and `processor` exclusion), falling back to `system/blockMeshDict` boundary patches;
  - `controlDict` `startFrom`, `stopAt`, `writeControl`, positive `endTime`/`deltaT`/`writeInterval` and ESI `foamRun` rejection;
  - `fvSchemes` `ddtSchemes` default against documented examples and solver regime; `fvSolution` documented solver names and SIMPLE/PIMPLE/PISO algorithm block;
  - `decomposeParDict` positive integer `numberOfSubdomains`, edition-specific documented methods, `coeffs`/`simpleCoeffs`/`hierarchicalCoeffs` `n` product, and `Allrun` `mpirun -np` rank agreement;
  - ESI vs Foundation cross-file property/turbulence dictionary mixing.
- `core/lint.py`: single-file checks call the same validators; `lint_case` attaches cross-file diagnostics to their target file; all `OF-CTRL-001`, `OF-SOLVER-001`, `OF-MESH-001`, `OF-BC-001`, `OF-CASE-001` diagnostics now carry exact-version official URLs instead of only the generic documentation root.
- `tests/test_w15_cross_file_lint.py`: 8 tests including clean ESI/Foundation starter cases, negative and positive cases for every check, and CLI JSON provenance/exit-code checks.

## Not done / limits
- `fvSolution` solver names outside the documented example profile (`GAMG`, `PCG`, `smoothSolver`) are reported as `info` ("outside the documented example profile"), not as errors, to avoid false positives for valid site-specific solvers.
- No local OpenFOAM runtime; all checks are static (`OPENFOAM_RUNTIME_NO-GO`).

## Proof
- `bash D:/Projeler/studio-loop-worktrees/_loop/vmtest.sh tests/test_w15_cross_file_lint.py`: 8 passed in the Hyper-V Windows11 VM.
- Full VM gate: GUI 73 passed, core 214 passed, `core rc=0 gui rc=0`; `ruff check .` clean; max Python LOC 445.

## Sources (opened directly, 2026-12-23 UTC; facts and short own-words summaries only)
- ESI v2312: https://doc.openfoam.com/2312/fundamentals/case-structure/{,controldict/,fvschemes/,fvsolution/} , https://doc.openfoam.com/2312/tools/parallel/
- ESI v2312 tutorials: https://gitlab.com/openfoam/core/openfoam/-/raw/OpenFOAM-v2312/tutorials/incompressible/simpleFoam/pitzDaily/system/{fvSchemes,fvSolution}
- Foundation 12: https://doc.cfd.direct/openfoam/user-guide-v12/{case-file-structure,controldict,boundaries,running-applications-parallel}
- Foundation 12 tutorial: https://raw.githubusercontent.com/OpenFOAM/OpenFOAM-12/master/tutorials/incompressibleFluid/pitzDaily/system/fvSolution
