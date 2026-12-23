# W14 — Workflow / Dictionary Tree / A–Z browser views and filters (HY4 Flash, round 6)

Status: PASS (native wx views, edition/release/category filters, safe preference persistence)

## Done
- `src/openfoam_case_studio/core/ontology/browser_model.py`: `build_records` flattens all 7 verified Registry v2 packs (129 entries) plus unclassified legacy catalog entries; `filter_records` applies edition, exact release, category and text query while keeping records with unknown classification/edition visible in the `Unclassified` group; `group_records` provides ordered Workflow, Dictionary Tree (`0/`, `constant/`, `system/`, `CLI`) and A–Z sections.
- `src/openfoam_case_studio/gui/catalog_filters.py`: `CatalogFilterBar` with localised View, Distribution, Release and Category choices and accessible names.
- `src/openfoam_case_studio/gui/catalog_pane.py`: tree/list browser wired to W13 stages, dictionary branches and A–Z groups; three list columns (Command, Category, Distribution / Release); legacy `set_commands` compatibility retained; details show parameters, plain verification wording and direct official source URL.
- `src/openfoam_case_studio/gui/preferences.py`: separate `read_catalog_preferences` / `write_catalog_preferences` keep view and filter state across sessions in `wx.Config` without altering the core preferences contract; `frame.py` restores and saves browser state and loads full Registry records for `command_catalog()`.
- `src/openfoam_case_studio/locales/{en,tr}.json`: 15 new matched keys (268/268 parity).

## Not done / limits
- Ten v2312 legacy utility stubs have no exact-version source URL in the packs and remain in the `Unclassified` group rather than being given invented citations or hidden.
- No new commands, keywords or defaults added; browser only presents verified Registry data and W13-derived classification.

## Proof
- `tests/test_w14_browser_views.py`: 5 tests (full catalog coverage, filter/group preservation of unclassified records, native wx view switching and `wx.FileConfig` persistence); run in the Hyper-V Windows11 VM.
- Existing GUI browser tests `test_gui_documents_and_trees.py::test_catalog_tree_context_menu_and_filter_state` and `test_gui_smoke.py` browser tests pass unchanged.
- Full VM gate: GUI 73 passed, core 214 passed, `core rc=0 gui rc=0`; `registry_cli validate` PASS; plugin export remains declarative Plugin API v1 (`org.hpcclient.openfoamlint`, `org.hpcclient.openfoamcasestudio`).

## Sources
- Registry v2 packs under `src/openfoam_case_studio/data/packs/` (verified by `registry_cli validate`), classified using W13 official sources listed in `reports/case-builder/W13/WAVE_REPORT.md`.
