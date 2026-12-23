# W13 — OpenFOAM case workflow ontology and usage-order engine (HY4 Flash, round 6)

Status: PASS (sourced declarative ontology and static ordering engine; no runtime execution)

## Done
- `src/openfoam_case_studio/data/workflow_ontology.json`: 7 ordered stages (geometry, mesh, fields, physics, parallel, solve, post), each with EN/TR labels, transitive `requires`, documented commands and files, and 22 exact-version provenance records in the project's `source_id`/`url`/`locator`/`summary`/`accessed_utc` format.
- ESI (openfoam.com, v2312) and Foundation (openfoam.org, 12) contracts stored separately: `application`/`transportProperties`/`turbulenceProperties`/`postProcess` vs `solver`/`physicalProperties`/`momentumTransport`/`foamPostProcess`.
- `src/openfoam_case_studio/core/ontology/workflow_ontology.py`: loader, localised stage labels, provenance lookup, `stages_for_command`, `order_commands`, `validate_sequence`, `classify_entry` and `tree_branch`; `core/ontology/__init__.py` facade keeps the branch public.
- `tests/test_w13_workflow_ontology.py`: 5 tests covering ordering, EN/TR labels, provenance format and edition separation, order-violation detection and Registry record classification.

## Not done / limits
- `createPatch`, `setFields`, `renumberMesh`, `topoSet` and `surfaceFeatureExtract` have no dedicated exact-version v2312 command page found in this round; only `topoSet`, `checkMesh` (command-line tab-completion options) and `surfaceFeatureExtract` (cited by the snappyHexMesh meshing process) carry direct official URLs. `createPatch`, `setFields` and `renumberMesh` are left out of the catalog facts and recorded in the ontology `unresolved` list — no parameters or defaults invented.
- No local OpenFOAM binary: static ontology only (`OPENFOAM_RUNTIME_NO-GO`).

## Proof
- `bash D:/Projeler/studio-loop-worktrees/_loop/vmtest.sh tests/test_w13_workflow_ontology.py`: 5 passed in the Hyper-V Windows11 VM.
- Full VM gate: GUI 73 passed, core 214 passed, `core rc=0 gui rc=0`.
- `.venv/Scripts/python.exe -m ruff check .`: All checks passed; max first-party Python LOC 445 (<450).

## Sources (opened directly, 2026-12-23 UTC; facts and short own-words summaries only)
- ESI v2312: https://doc.openfoam.com/2312/fundamentals/case-structure/ , `.../controldict/` , `.../fvschemes/` , `.../fvsolution/` , `.../command-line/` , https://doc.openfoam.com/2312/tools/parallel/ , `.../post-processing/utilities/postProcess/` , `.../pre-processing/mesh/generation/snappyhexmesh/` , `.../geometry` , `.../manipulation/topoSet/` , `.../processing/solvers/rtm/incompressible/simpleFoam`
- ESI v2312 tutorials (example usage evidence): https://gitlab.com/openfoam/core/openfoam/-/raw/OpenFOAM-v2312/tutorials/incompressible/simpleFoam/pitzDaily/{0/U,system/fvSchemes,system/fvSolution}
- Foundation 12 (openfoam.org): https://doc.cfd.direct/openfoam/user-guide-v12/{case-file-structure,controldict,turbulence,boundaries,running-applications,running-applications-parallel,post-processing-cli}
- Foundation 12 tutorial: https://raw.githubusercontent.com/OpenFOAM/OpenFOAM-12/master/tutorials/incompressibleFluid/pitzDaily/system/fvSolution
