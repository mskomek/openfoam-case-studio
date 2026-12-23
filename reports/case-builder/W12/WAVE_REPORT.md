# W12 — Parallel decomposition, dynamic mesh, `fvOptions`/`fvModels` and `Allrun` (HY4 Flash, round 5)

Status: PASS (documented contracts and safe declarative scripts; no runtime execution)

## Done
- ESI v2312 entries: `system/decomposeParDict` dictionary + `numberOfSubdomains` and `method` keywords with documented choices (`none`, `manual`, `simple`, `hierarchical`, `kahip`, `metis`, `scotch`, `structured`, `multiLevel`), `constant/dynamicMeshDict` (`dynamicFvMesh`, `motionSolverLibs`, `motionSolver`), `system/fvOptions`, and utilities `decomposePar`, `reconstructPar`, `redistributePar` (documented `-decompose`, `-reconstruct`, `-decomposeParDict`, `-dry-run`, `-parallel`).
- Foundation 12 entries: `system/decomposeParDict` with documented `simple`/`hierarchical`/`scotch`, `numberOfSubdomains`, `decomposePar`, `reconstructPar`, and `constant/fvModels` (Foundation reads `constant/fvModels`, with legacy `fvOptions` fallback and separate `fvConstraint` types).
- `core/render/catalog.py::render_decompose_par_dict` validates rank count and method against the Registry and emits `coeffs { n (...) }` for `simple`/`hierarchical`.
- `core/studio/run_prep.py`: canonical `build_allrun` writes `Allrun` (HO5) with `set -e`, `blockMesh`, and matching `decomposePar` / `mpirun -np <ranks>` / `reconstructPar`; empty module allowed with a `# TODO: module load <SITE_APPROVED_OPENFOAM_MODULE>` placeholder (HO6). `core/job_script.py` is now a thin facade over the same generator, and `gui/job_dialog.py` delegates to the single `PrepareRunDialog` (HO5).
- Plugin Slurm template `templates/openfoam_v2312_slurm.tpl` invokes `exec bash ./Allrun` and contains no invented account, partition or module values.

## Not done / limits
- No destructive `Allclean` shell command is generated (W12 safety rule forbids destructive/arbitrary shell commands; `runApplication`/`runParallel` standard steps only).
- No local OpenFOAM runtime; parallel execution not verified live.

## Proof
- `tests/test_w10_w12_catalog.py::test_w12_parallel_dynamic_mesh_fvoptions_and_cli` and `test_hc3_path_warnings_and_hc4_hc5_hc6_draft_contract`.
- `tests/test_r5_gui_batch_and_prepare.py` (HO5/HO6/HO7/HC4).
- `registry_cli validate`: PASS.

## Sources (opened directly, 2026-12-23/24; facts only, no copied manual/GPLv3 source)
- https://doc.openfoam.com/2312/tools/parallel/
- https://doc.openfoam.com/2312/tools/parallel/redistributePar/
- https://doc.openfoam.com/2312/tools/processing/mesh-motion/
- https://doc.openfoam.com/2312/fundamentals/case-structure/{,fvoptions/}
- https://doc.cfd.direct/openfoam/user-guide-v12/running-applications-parallel
- https://raw.githubusercontent.com/OpenFOAM/OpenFOAM-12/master/src/finiteVolume/cfdTools/general/fvModels/fvModels.C
