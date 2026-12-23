# W01 — New Case / New Dictionary and safe document lifecycle

Status: PASS (native wx evidence from this round)

## Implemented
- Toolbar and File menu: `action.new_dictionary` and `action.new_case` placed immediately left of `action.open` (`src/openfoam_case_studio/gui/chrome.py`), with matched EN/TR keys in `locales/en.json` and `locales/tr.json`.
- `src/openfoam_case_studio/core/document.py`: `safe_document_name` (single segment, no traversal/drive/reserved names), `foam_file_header` (version 2.0, format ascii, class dictionary, object; provenance in `W00/WAVE_REPORT.md`), `new_dictionary_text` (header only — no invented solver/physics/default entries), `create_dictionary`, `create_case` (`0/`, `constant/`, `system/`, header-only `system/controlDict`).
- `src/openfoam_case_studio/core/case_io.py`: atomic sibling-temp + `os.replace` write, symlink refusal, parent-symlink refusal, size and SHA-256 checks, path-traversal guard retained.
- `src/openfoam_case_studio/gui/new_document_dialog.py`: `NewDocumentDialog` for kind, name, and existing parent folder.
- `src/openfoam_case_studio/gui/frame_documents.py`: `FrameDocumentsMixin` with dirty-change Yes/No/Cancel guard, atomic `save_current`, vetoable `_close_page` and `_on_close`, clean-state `SetSavePoint()` after loading a file in `frame.open_file`.
- Existing Welcome screen, Case Setup workflow, and CLI untouched.

## Tests (native wx + core)
- New file `tests/test_gui_documents_and_trees.py` (W01 cases): header/safe-name validation; dictionary/case creation, traversal and overwrite rejection; atomic write preserves existing content on failed precondition and leaves no `.tmp`; toolbar order and TR labels; dialog validation; new dictionary/case lifecycle; dirty guard Cancel/Yes/No plus close veto.
- Updated `tests/test_gui_smoke.py` to explicitly discard its deliberate dirty buffer before closing (new intended guard behavior).
- Targeted: `.venv/Scripts/python.exe -m pytest -q tests/test_gui_documents_and_trees.py` -> 9 passed in 57.33 s.
- Full suite after R1: `.venv/Scripts/python.exe -m pytest -q` -> 168 passed (159 baseline + 9 new) in 161.92 s.
- `.venv/Scripts/python.exe -m ruff check .` -> All checks passed!; `git diff --check` clean; `scripts/capture_screenshots.py` completed with all five captures (screenshots restored to baseline afterwards).

## Open notes
New case scaffold is intentionally header-only; run-control/physics defaults are deferred to the verified registry/workflow waves so no values are invented.
