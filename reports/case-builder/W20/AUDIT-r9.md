# W20 final audit — round 9

Status: PARTIAL. The current worktree is not a green delivery gate.

## Source audit sample

Reopened **18 source-backed claims** across the data batches W06, W07, W08, W09, W10, W11, W12, W13 and W15. The sample included ESI v2312 `blockMesh` structure, `simpleFoam` and `rhoSimpleFoam` inputs, `fvSchemes`, `pressureInletOutletVelocity`, `postProcess`, function-object configuration and case structure; ESI release identity/change claims for v2312, v2406, v2412 and v2506; Foundation 11 and 13 release facts; and Foundation 12 case structure, derived boundary conditions, post-processing and parallel workflow. Search-page retrieval was used for some ESI pages because direct opens returned an internal web-tool error. The accessible page content supported the sampled claims. **18 claims rechecked, 0 corrected, 0 removed.** The prior R8 URL correction remains in place. This is not a full per-entry re-audit, and no unsupported default or official denominator was added.

Opened sources: [ESI blockMesh](https://doc.openfoam.com/2312/tools/pre-processing/mesh/generation/blockMesh/blockmesh/), [ESI simpleFoam](https://doc.openfoam.com/2312/tools/processing/solvers/rtm/incompressible/simpleFoam/), [ESI fvSchemes](https://doc.openfoam.com/2312/fundamentals/case-structure/fvschemes/), [ESI pressureInletOutletVelocity](https://doc.openfoam.com/2312/tools/processing/boundary-conditions/rtm/derived/inletOutlet/pressureInletOutletVelocity/), [ESI postProcess](https://doc.openfoam.com/2312/tools/post-processing/utilities/postProcess/), [ESI function objects](https://doc.openfoam.com/2312/tools/post-processing/function-objects/), [ESI case structure](https://doc.openfoam.com/2312/fundamentals/case-structure/), [ESI v2312 release](https://www.openfoam.com/news/main-news/openfoam-v2312), [ESI v2406 release](https://www.openfoam.com/news/main-news/openfoam-v2406), [ESI v2412 release](https://www.openfoam.com/news/main-news/openfoam-v2412), [ESI v2506 release](https://www.openfoam.com/news/main-news/openfoam-v2506), [Foundation 11 release](https://openfoam.org/release/11/), [Foundation 13 release](https://openfoam.org/version/13/), [Foundation 12 boundary conditions](https://doc.cfd.direct/openfoam/user-guide-v12/derived-boundary-conditions), [Foundation 12 post-processing](https://doc.cfd.direct/openfoam/user-guide-v12/post-processing-functionality), [Foundation 12 parallel workflow](https://doc.cfd.direct/openfoam/user-guide-v12/running-applications-parallel), and [Foundation 12 case structure](https://doc.cfd.direct/openfoam/user-guide-v12/case-file-structure).

## GUI review and previous gate

The prior gate reported four GUI failures and 214 core passes; these are prior input evidence, not round 9 test results. Last-round code fixes have not received VM confirmation. G8 dynamic-message translation, G11 scale/layout checks and G12 full keyboard/screen-reader acceptance remain open or unverified. The R9 test command failed before pytest began with Git Bash `CreateFileMapping ... Win32 error 5`; tests passed this round: 0.

## Wave outcomes

- W17 PARTIAL: deterministic local-scope coverage and unresolved report implementation plus regression test; test/artifact generation NOT_RUN.
- W18 PARTIAL: API v1 contract tests strengthened; offline wheel/install/CLI/export/hash/host-validator execution NOT_RUN. Plugin versions remain 0.3.0 and 0.4.0 by instruction.
- W19 BLOCKED: no permitted local OpenFOAM installation confirmed; runtime NOT_RUN.
- W20 PARTIAL: audit recorded; no GO decision.

## Delivery decisions

- `OFFLINE_EDITOR_NO-GO`: the required GUI test gate has not passed in this round, and the previous gate had four GUI failures.
- `OPENFOAM_RUNTIME_NO-GO`: no local runtime was available or run.
- Static checks: first-party Python LOC PASS (145 files, maximum 429 lines); `git diff --check` PASS with Git autocrlf notices; changed-file Ruff PASS (`All checks passed!`). The project `.venv/Scripts/ruff.exe` was absent, so the available PATH Ruff was used. No test suite was run locally.

