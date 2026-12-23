# W04 — Dictionary, CLI and Allrun render engine

Status: PASS (native VM core + GUI verification from this round)
Start SHA: `5672684` (W03 implemented in the same round)

## Implemented
- `src/openfoam_case_studio/core/render/safety.py`: strict token/type validators (`word`, `scalar`, `label`, `switch`, `dimensionSet`, `vector`, `tensor`, `dimensionedScalar`, `dimensionedVector`, `path`, `cli_token`), control-character and length guards, finite scalar check, `positive` option, `choices` enforcement.
- `src/openfoam_case_studio/core/render/dictionary.py`: `render_foam_file_header` and `render_dictionary` with evidence gating, deterministic column alignment, documented defaults only, unknown-key rejection, required-key fail-closed behaviour, and provenance aggregation (`RenderResult.text`, `.provenance`, `.entry_ids`).
- `src/openfoam_case_studio/core/render/cli.py`: `render_cli_command` restricted to documented options with `shlex.quote` on every token; `-case` path validation and fail-closed rejection of unknown flags, values for boolean flags and positional arguments.
- `src/openfoam_case_studio/core/render/allrun.py`: `render_allrun_fragment` emits one evidenced command per line with combined provenance; invents no shebang, redirection or shell control flow.
- `src/openfoam_case_studio/core/registry_cli.py`: `render-dictionary`, `render-cli` and `render-allrun` subcommands returning JSON with text, entry_ids and provenance (or text only with `--format text`).
- All render modules live under `core/`, with no `wx` or network imports.

## Golden renders (deterministic, from evidenced Foundation v12 sources)
- `render_dictionary("foundation", "12", "system/controlDict", {startFrom: latestTime, stopAt: endTime, deltaT: 0.0001, writeInterval: 0.01}, include_header=True)` renders a `FoamFile` header (`version 2.0; format ascii; class dictionary; object controlDict;` from `f12-file-format`) followed by aligned keyword lines including documented defaults (`purgeWrite 0; writeFormat ascii; writePrecision 6; timeFormat general; timePrecision 6;`). 11 provenance records with exact URLs and locators.
- `render_cli_command("foundation", "12", "foamRun", options={"-solver": "incompressibleFluid", "-parallel": None}, case_path="my_case")` → `foamRun -solver incompressibleFluid -parallel -case my_case` with `f12-running` provenance.
- `render_allrun_fragment` with two `foamRun` steps and `case_path="my_case"` → two lines, one provenance record.

## Tests and evidence
- New test file `tests/test_render_engine.py`: golden dictionary/CLI/Allrun renders, header defaults, provenance fields, parametrized injection/invalid-scalar rejection, dimensionSet and positive-scalar validators, missing required/unknown key/unevidenced pack/edition mismatch, unknown CLI flags, path traversal (`../outside`, `/abs`, `C:/win`, shell metachars, newline), CLI subcommand exit codes.
- Local deterministic direct execution of all W04 test functions: PASS.
- `.venv/Scripts/python.exe -m ruff check .`: All checks passed!
- Targeted VM gate (`bash D:/Projeler/studio-loop-worktrees/_loop/vmtest.sh tests/test_registry_v2.py tests/test_render_engine.py`): 21 passed in 0.26 s.
- Full VM gate (`bash D:/Projeler/studio-loop-worktrees/_loop/vmtest.sh`): GUI 30 passed in 19.81 s, core 159 passed in 2.65 s (189 passed total); `core rc=0 gui rc=0`.
- Plugin API v1 export: both declarative payloads unchanged.

## Not done / open problems
- No ESI v2312 keyword or CLI render is possible until W06–W08 provide exact-version ESI evidence; this is intentional fail-closed behaviour, verified by tests.
- `dimensionedScalar`/`dimensionedVector` validation is implemented but no dimensioned entries are seeded in the pack yet; W10 (boundary conditions) will add them.
- GUI review items are outside W04's core/CLI scope; deferred to GUI rounds 5, 7 and 8.

## Audit
`reports/case-builder/W04/AUDIT.md` — 4 findings (High/Medium/Low), all fixed and retested.
