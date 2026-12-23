# W00 — Baseline, scope, and tooling

Status: PASS (evidence from this round, UTC 2026-12-23)

## Repository identity
- Worktree root: `D:/Projeler/studio-loop-worktrees/openfoam`
- Branch: `codex/openfoam-case-builder-waves`; HEAD at start: `e78c108` (wave package); base: `1d0bea8`
- Working tree clean at start; no branch/tag/commit operations performed by this round
- Runtime: Python 3.12.4, wxPython 4.3.1 msw (wxWidgets 3.3.3), Windows native

## Baseline evidence
| Check | Command | Result |
|---|---|---|
| Full suite (baseline) | `.venv/Scripts/python.exe -m pytest -q` | 159 passed in 24.14 s, exit 0 |
| Lint | `.venv/Scripts/python.exe -m ruff check .` | All checks passed!, exit 0 |
| Architecture + i18n | included in full suite (`tests/test_architecture_and_i18n.py`) | EN/TR key parity (163 keys), wx-free core, no network/SSH imports, <=450 lines per Python file |
| CLI valid case | `.venv/Scripts/python.exe -c "from openfoam_case_studio.cli import main; ... simple_case --format json"` | 4 files, 0 errors, 2 warnings, 1 info, exit 0 |
| Plugin export | `.venv/Scripts/python.exe -m openfoam_case_studio.plugin_export --out <temp>` | `org.hpcclient.openfoamlint` 0.3.0 and `org.hpcclient.openfoamcasestudio` 0.4.0, both `schema_version: 1` (declarative Plugin API v1) |
| Catalog baseline | `src/openfoam_case_studio/data/command_catalog.json` | 8 command entries, `parameters: []`, `execution: draft-only` |
| Matrix baseline | `docs/VERSION_MATRIX.json` | keys `schema_version`, `primary_target`, `other_editions`, `evidence` |
| GUI catalog filter p95 | native wx, 100 filter iterations over 8 entries | p95 33.778 ms, median 16.117 ms |
| Model identity | `opencode models \| grep hy4-flash` | `opencode-go/hy4-flash` present |
| Read-only web | `ctx_index` on official URLs below | succeeded; no catalog facts inferred from search snippets |

## Provenance (facts used in R1)
- `edition`: ESI/openfoam.com; `release`: OpenFOAM.com User Guide (section 2.2.3, not release-pinned);
  `source_url`: https://www.openfoam.com/documentation/user-guide/2-openfoam-cases/2-2-basic-inputoutput-file-format ;
  `locator`: section 2.2.3 "The data file header", Table 2.1; `accessed_utc`: 2026-12-23T13:57:41Z;
  `summary`: data files begin with a `FoamFile` dictionary whose header keywords include `version` (I/O format version 2.0), `format` (ascii/binary), optional `location`, `class` (typically dictionary or a field class), and `object` (file name). No manual text copied.
- `edition`: local repository fixture (ESI v2312 target); `release`: v2312 fixture;
  `source_url`: repository-local `tests/fixtures/simple_case/system/controlDict`; `locator`: lines 1-7;
  `accessed_utc`: 2026-12-23; `summary`: fixture header uses version 2.0, format ascii, class dictionary, object controlDict.
- Read-only access checks (no catalog claims): https://www.openfoam.com/documentation/ (redirects to `/documentation/overview`), https://doc.cfd.direct/openfoam/user-guide-v11/ .

## Scope boundaries kept
Offline operation; no SSH/cluster/HPC/license operations; no version bumps; no new dependencies; ESI and Foundation kept separate; no GPL source or manual text copied.
