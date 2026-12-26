# Wave durum defteri (OpenFOAM Case Studio)

## G8 diagnostic i18n & plugin export check (2026-12-25)
- Status: PARTIAL — implemented G8 Turkish localization for generated linter finding messages and suggested fixes (`src/openfoam_case_studio/gui/diagnostic_i18n.py`, wired into `gui/diagnostics.py` and `gui/details.py`, 69 matched `diag_msg.*` / `diag_fix.*` keys added to both `locales/en.json` and `locales/tr.json`, plus core + native wx tests in `tests/test_diagnostic_i18n.py`). Core linter output stays English and wx-independent for CLI/JSON/SARIF.
- Local static checks: `ruff check .` PASS (`All checks passed!`); `git diff --check` PASS; Python <=450-line limit PASS (150 files across `src/` and `tests/`, max 439 lines).
- Plugin API v1 dry-run export: `python -m openfoam_case_studio.plugin_export --out d:\Projeler\hpc-client-gui-plugins\.tmp\openfoam-export` PASS. Verified both `openfoam-linter` (`org.hpcclient.openfoamlint` 0.3.0, `plugin_api: 1`) and `openfoam-case-studio` (`org.hpcclient.openfoamcasestudio` 0.4.0, `plugin_api: 1`) are strictly declarative (0 Python files, `ruff check` clean, SHA-256 checksums present).
- VM tests: NOT_RUN — submitted full pytest job (`202425-36520.req`) to `D:\Projeler\studio-loop-worktrees\_loop\openfoam\vmq\`; no pickup after 45s. `Windows11` Hyper-V VM is `Running` (uptime 00:17:27), but host watcher `D:\Projeler\studio-loop-worktrees\_loop\watch.ps1` is not running. Stale `.req` removed; no local pytest fallback was run. Commit deferred until VM full suite passes.

## Checksum fix pass (2026-12-24)
- Status: PASS for the reported registry checksum failure — the corrected ESI v2312 `pressureInletOutletVelocity` provenance URL and access date are synchronized in `entries.json` and `manifest.json`, and the manifest SHA-256 now matches the catalog bytes.
- Evidence: `bash D:/Projeler/studio-loop-worktrees/_loop/vmtest.sh tests/test_render_engine.py tests/test_registry_v2.py tests/test_w08_esi_versions.py tests/test_w10_w12_catalog.py` passed 37 tests in the Windows11 VM. This focused result does not establish the full gate.
- Source opened this pass: https://doc.openfoam.com/2312/tools/processing/boundary-conditions/rtm/derived/inletOutlet/pressureInletOutletVelocity/ — official ESI v2312 documentation for the corrected record.
- Open: full gate remains for the loop; W10–W16 wave completion remains partial/unverified as indicated below.

## Round 7 audit checkpoint
- Status: PARTIAL — existing H-item implementations were reviewed and an end-to-end GUI test was added, but the mandatory Hyper-V Windows11 test runner failed before pytest started (`CreateFileMapping ... Win32 error 5`). No test result is claimed for this round.
- GUI review: G3 severity contrast and G12 labels/mnemonics are improved; rule-catalogue explanations are translated but generated finding messages and suggested fixes still need Turkish translations (G8 open). G10 now reports successful saves and retains dialect/release, cursor and encoding/EOL context. O4 is already covered by the formatted, patch-populated starter dictionary. G11 sizing was reduced for a 1024x700 window; DPI screenshots remain unverified. O10 buttons already share an expanding full-width sizer.
- Data audit: 20 provenance records were rechecked across W06–W09 using exact edition/release official URLs; 0 records corrected and 0 removed. The v2406/v2412/v2506 release additions and W09 Foundation 12 structure claims were supported by reopened official pages. No default or order was promoted from a tutorial into a release-wide default.

## Fix pass (2026-12-24)
- Status: PARTIAL — fixed the duplicate diagnostic title, wx app fallback constructor, and locale-dependent workflow assertion; extracted frame text navigation into a focused mixin to bring `frame.py` under the 450-line limit. The targeted Windows11 VM command failed before pytest started on both attempts (`CreateFileMapping ... Win32 error 5`), so the fixes remain unverified by tests.
- Local verification: Ruff passed for the changed Python files, `git diff --check` passed, `frame.py` is 379 lines, and `frame_editing.py` is 34 lines. The gate's earlier 214 core passes and four GUI failures are input evidence, not results from this fix pass.
- Sources: none; this fix pass changed no catalog facts or provenance records.

## Round 8 audit checkpoint (2026-12-24)
- Status: PARTIAL — W10–W15 source samples were reopened from exact ESI v2312 and Foundation 12 pages. One ESI v2312 `pressureInletOutletVelocity` source URL was wrong (`.../derived/outlet/...`); corrected to the official `.../derived/inletOutlet/...` URL. No records were removed. This was a sampled audit, not a complete record-by-record validation of every catalog entry.
- W16: added a precomputed search projection, a 150 ms wx search debounce, a small result projection cache, and linear-time grouping. Added large-catalog search-equivalence and accessible-name tests. The targeted Windows11 VM test command failed before pytest (`CreateFileMapping ... Win32 error 5`), so those tests and registry validation remain NOT_RUN this round.
- Open GUI items: G8 remains partial because dynamic diagnostic messages and suggested fixes can still be English. G11 and G12 remain unverified for manual DPI, screen-reader and keyboard-only acceptance. No desktop GUI or direct VM interaction was performed.
- Local checks: changed-file Ruff passed; `git diff --check` passed with only existing autocrlf notices; Python LOC ceiling passed (all `src` and `tests` files <=450 lines). `codegraph-update` could not run because no successful index exists.
- Performance: p95 was NOT_RUN. W00's 8-entry baseline is not comparable to the current multi-pack registry without a native VM measurement.

## GUI gate repair pass (2026-12-24)
- Status: PARTIAL — fixed lazy evaluation of the diagnostics severity fallback so known severities do not require an active wx system colour lookup. Starter case generation now reruns synchronous lint so workflow step statuses use diagnostics for the newly written files. The smoke-test fixture explicitly registers its wx app before the FileConfig round trip.
- Local verification: Ruff passed for the three changed Python files; `git diff --check` passed. Python files remain below the 450-line limit (`details.py` 152, `workflow_pane.py` 393).
- VM tests: NOT_RUN — `bash D:/Projeler/studio-loop-worktrees/_loop/vmtest.sh tests/test_gui_documents_and_trees.py tests/test_gui_smoke.py tests/test_ho2_ho3_readiness_starter.py` failed before pytest started: Git Bash `CreateFileMapping ... Win32 error 5`. No GUI test result is claimed.
- Sources: none; no catalog facts or provenance records changed.
- Open: all four gate failures still require confirmation through the Windows11 VM runner.

## GUI gate fix pass (2026-12-24)
- Status: PARTIAL — workflow step readiness no longer changes from ready to warning solely because lint reports a diagnostic for a ready step. GUI module fixtures now explicitly register their `wx.App`, addressing stale app-instance failures between module-scoped GUI test groups. Existing assertions were preserved.
- Static verification: Ruff PASS for the changed GUI implementation and test modules; `git diff --check` PASS (existing autocrlf notices only).
- VM tests: NOT_RUN — both required runner attempts failed before pytest started with Git Bash `CreateFileMapping ... Win32 error 5`; pytest count is 0. No VM test result is claimed.
- Sources: none; this pass changed no catalog facts or provenance records.
- Open: rerun the GUI test group through the required Windows11 runner; until then W02, W05, W06, W13, W14 and W16 GUI behavior remains unverified and W20 remains PARTIAL.

## GUI gate fix pass — shared wx lifetime (2026-12-24)
- Status: PARTIAL — GUI tests now share one session-scoped `wx.App`, preventing per-module fixture teardown from leaving later GUI modules without an active app. The starter readiness assertion now checks the localized `workflow.status.ok` value, matching the rendered label in both EN and TR.
- Static verification: Ruff PASS for the seven changed test modules/files; `git diff --check` PASS (existing autocrlf notices only). `tests/conftest.py` is 14 lines.
- VM tests: NOT_RUN — the required `vmtest.sh` command failed before staging or pytest with Git Bash `CreateFileMapping ... Win32 error 5`. No test count is claimed for this pass.
- Open: all affected GUI tests still need execution through the Windows11 runner. The current reported gate remains red pending that evidence.

## Round 9 — final audit and delivery gates (2026-12-24)
- Status: PARTIAL. Added the deterministic offline Registry quality-report generator and regression coverage for stable JSON/LF-only unresolved JSONL. Strengthened plugin payload contract checks for both API v1 IDs, versions, hashes and absence of Python payload files. VM tests could not start: `vmtest.sh` exited before pytest with Git Bash `CreateFileMapping ... Win32 error 5`; tests passed this round: 0.
- Source audit: 18 source-backed claims rechecked across W06, W07, W08, W09, W10, W11, W12, W13 and W15; 0 corrected, 0 removed. One earlier record correction remains the R8 ESI `pressureInletOutletVelocity` path fix. This was a meaningful sample, not a complete audit of every entry. Official exact-version counts remain unresolved where no complete official inventory exists.
- W17: PARTIAL — report generator and test added; the VM test and generated artifact were not verified. The report explicitly uses a null official denominator rather than claiming full release coverage.
- W18: PARTIAL — exporter contract tests strengthened, but offline wheel, isolated install, CLI smoke, plugin export and hashes were not executed in the required VM this round. Existing plugin payload versions remain unchanged per the no-version-bump rule.
- W19: BLOCKED — no permitted OpenFOAM installation was confirmed on this local Windows desktop. Runtime commands were not run; runtime result is NOT_RUN.
- W20: PARTIAL — independent review and evidence summary recorded; overall gate remains NO-GO because the required test runner did not reach pytest and runtime is unavailable. GUI issues G8, G11 and G12 remain open or unverified; prior four GUI test failures remain unresolved by evidence.
- Local static checks: `git diff --check` PASS (with Git autocrlf notices); first-party Python LOC PASS (145 files, max 429); changed-file Ruff PASS using PATH Ruff because `.venv/Scripts/ruff.exe` is absent. No local pytest was run.

Başlangıç referansı `main` HEAD `1d0bea8`; R2 sonrası çalışma HEAD'i `a3d5e6d`. R1–R2 (HY4 Flash) W00–W04'ü uyguladı; kanıt `reports/case-builder/W00..W04/`. R3 (HY4 Flash) HC1, HC2, HO1, HO4 ile W05/W06'yı uyguladı; kanıt `reports/case-builder/W05/`, `W06/` ve `_loop/openfoam/r3/report.md`. R4 (HY4 Flash) HO2, HO3 ve W07–W09'u uyguladı; kanıt `reports/case-builder/W07..W09/` ve `_loop/openfoam/r4/report.md`. R5 (HY4 Flash) HC3–HC4, HO5–HO7 ve W10–W12'yi uyguladı; kanıt `reports/case-builder/W10..W12/` ve `_loop/openfoam/r5/report.md`. R6 (HY4 Flash) W13–W15'i uyguladı; kanıt `reports/case-builder/W13..W15/` ve `_loop/openfoam/r6/report.md`. Commit, loop kapısı yeşil olduktan sonra loop betiği tarafından alınır.

| Wave | Görev | Başlangıç bağımlılığı | Durum |
|---|---|---|---|
| W00 | Baseline, kapsam ve araç hazırlığı | Yok | PASS — reports/case-builder/W00/ |
| W01 | New Case / New Dictionary ve güvenli belge yaşam döngüsü | W00 yerel baseline | PASS — reports/case-builder/W01/ |
| W02 | Project Tree ve Command/Dictionary Browser context menu | W00 | PARTIAL — diagnostics severity crash fix applied; GUI runner still blocked before pytest in this fix pass |
| W03 | OpenFOAM Registry v2 şeması (ESI/Foundation) ve migration | W00 | PASS — reports/case-builder/W03/ |
| W04 | Sözlük, CLI ve Allrun render motoru | W03 | PASS — reports/case-builder/W04/ |
| W05 | Insert Entry/Command ve Insert with Edit GUI | W01,W02,W03,W04 | PARTIAL — app-instance fixture repair applied; fix-pass VM GUI tests blocked before pytest; earlier evidence: reports/case-builder/W05/ |
| W06 | ESI OpenFOAM v2312 ön-işleme ve ağ (mesh) envanteri | W03,W04; GUI W05 ile entegrasyon | PARTIAL (4/12 belgelenmiş imza) — GUI app-instance fixture repair applied; VM tests blocked before pytest; earlier evidence: reports/case-builder/W06/ |
| W07 | ESI OpenFOAM v2312 çözücüler, fizik ve nümerik envanteri | W03,W04 | PARTIAL — provenance test fix not verified in VM; earlier evidence: reports/case-builder/W07/ |
| W08 | ESI OpenFOAM sürüm farkları (v2312, v2406, v2412, v2506) | W06,W07 | PASS (release-note kapsamı) — reports/case-builder/W08/ |
| W09 | OpenFOAM Foundation sürümleri (11, 12, 13) ve dağıtım farkları | W03,W04 | PASS (incompressibleFluid starter) — reports/case-builder/W09/ |
| W10 | Sınır koşulları (`0/` alanları ve duvar fonksiyonları) envanteri | W03,W04 | PARTIAL — corrected ESI v2312 source provenance; checksum and targeted registry/catalog tests passed (37 tests total); full audit remains open |
| W11 | FunctionObjects ve son-işleme (`postProcess`) envanteri | W03,W04 | PARTIAL — targeted catalog regression passed in 37-test VM run; full audit remains open |
| W12 | Paralel ayrıştırma, dinamik ağ, `fvOptions`/`fvModels` ve `Allrun` | W03,W04 | PARTIAL — targeted catalog regression passed in 37-test VM run; full audit remains open |
| W13 | OpenFOAM vaka iş akışı ontolojisi ve kullanım sırası motoru | W03,W06–W12 | PARTIAL — ready step status no longer overridden by diagnostics; VM regression confirmation blocked before pytest |
| W14 | Workflow / Dictionary Tree / A–Z ve dağıtım/sürüm filtre arayüzü | W02,W05,W13 | PARTIAL — indexed/debounced search, diagnostics crash fix and GUI app-instance fixture repair; native VM tests blocked before pytest |
| W15 | Çapraz dosya tutarlılığı ve parametre linter entegrasyonu | W04,W13 | PARTIAL — R8 source sample reopened; regression suite NOT_RUN |
| W16 | Büyük katalog performansı, erişilebilirlik, i18n ve offline | W05,W14 | PARTIAL — implementation added; VM test and p95 evidence NOT_RUN; workflow status and GUI app-instance fixes await VM tests |
| W17 | Registry kalite kapısı, kaynak lisansı (GPLv3 sınırı) ve kapsam denetimi | W06–W16 | PARTIAL — report generator/test added; VM execution blocked |
| W18 | Paketleme, CLI ve ikili Plugin API v1 (`openfoamlint` & `openfoamcasestudio`) | W03–W17 implemented subset | PARTIAL — contract tests extended; wheel/export/hash gate NOT_RUN |
| W19 | Gerçek OpenFOAM lokal doğrulama ve uçtan uca tutorial senaryoları | W05,W06–W18 relevant scope | BLOCKED — no local permitted installation confirmed; runtime NOT_RUN |
| W20 | Luna bağımsız final audit, düzeltmeler ve teslim | W00–W19; blockers allowed for reporting not GO | PARTIAL — see `reports/case-builder/W20/AUDIT-r9.md`; offline/runtime GO not established |
