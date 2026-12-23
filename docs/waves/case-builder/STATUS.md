# Wave durum defteri (OpenFOAM Case Studio)

## Round 7 audit checkpoint
- Status: PARTIAL — existing H-item implementations were reviewed and an end-to-end GUI test was added, but the mandatory Hyper-V Windows11 test runner failed before pytest started (`CreateFileMapping ... Win32 error 5`). No test result is claimed for this round.
- GUI review: G3 severity contrast and G12 labels/mnemonics are improved; rule-catalogue explanations are translated but generated finding messages and suggested fixes still need Turkish translations (G8 open). G10 now reports successful saves and retains dialect/release, cursor and encoding/EOL context. O4 is already covered by the formatted, patch-populated starter dictionary. G11 sizing was reduced for a 1024x700 window; DPI screenshots remain unverified. O10 buttons already share an expanding full-width sizer.
- Data audit: 20 provenance records were rechecked across W06–W09 using exact edition/release official URLs; 0 records corrected and 0 removed. The v2406/v2412/v2506 release additions and W09 Foundation 12 structure claims were supported by reopened official pages. No default or order was promoted from a tutorial into a release-wide default.

## Fix pass (2026-12-24)
- Status: PARTIAL — fixed the duplicate diagnostic title, wx app fallback constructor, and locale-dependent workflow assertion; extracted frame text navigation into a focused mixin to bring `frame.py` under the 450-line limit. The targeted Windows11 VM command failed before pytest started on both attempts (`CreateFileMapping ... Win32 error 5`), so the fixes remain unverified by tests.
- Local verification: Ruff passed for the changed Python files, `git diff --check` passed, `frame.py` is 379 lines, and `frame_editing.py` is 34 lines. The gate's earlier 214 core passes and four GUI failures are input evidence, not results from this fix pass.
- Sources: none; this fix pass changed no catalog facts or provenance records.

Başlangıç referansı `main` HEAD `1d0bea8`; R2 sonrası çalışma HEAD'i `a3d5e6d`. R1–R2 (HY4 Flash) W00–W04'ü uyguladı; kanıt `reports/case-builder/W00..W04/`. R3 (HY4 Flash) HC1, HC2, HO1, HO4 ile W05/W06'yı uyguladı; kanıt `reports/case-builder/W05/`, `W06/` ve `_loop/openfoam/r3/report.md`. R4 (HY4 Flash) HO2, HO3 ve W07–W09'u uyguladı; kanıt `reports/case-builder/W07..W09/` ve `_loop/openfoam/r4/report.md`. R5 (HY4 Flash) HC3–HC4, HO5–HO7 ve W10–W12'yi uyguladı; kanıt `reports/case-builder/W10..W12/` ve `_loop/openfoam/r5/report.md`. R6 (HY4 Flash) W13–W15'i uyguladı; kanıt `reports/case-builder/W13..W15/` ve `_loop/openfoam/r6/report.md`. Commit, loop kapısı yeşil olduktan sonra loop betiği tarafından alınır.

| Wave | Görev | Başlangıç bağımlılığı | Durum |
|---|---|---|---|
| W00 | Baseline, kapsam ve araç hazırlığı | Yok | PASS — reports/case-builder/W00/ |
| W01 | New Case / New Dictionary ve güvenli belge yaşam döngüsü | W00 yerel baseline | PASS — reports/case-builder/W01/ |
| W02 | Project Tree ve Command/Dictionary Browser context menu | W00 | PASS — reports/case-builder/W02/ |
| W03 | OpenFOAM Registry v2 şeması (ESI/Foundation) ve migration | W00 | PASS — reports/case-builder/W03/ |
| W04 | Sözlük, CLI ve Allrun render motoru | W03 | PASS — reports/case-builder/W04/ |
| W05 | Insert Entry/Command ve Insert with Edit GUI | W01,W02,W03,W04 | PARTIAL — fix-pass VM GUI tests blocked before pytest; earlier evidence: reports/case-builder/W05/ |
| W06 | ESI OpenFOAM v2312 ön-işleme ve ağ (mesh) envanteri | W03,W04; GUI W05 ile entegrasyon | PARTIAL (4/12 belgelenmiş imza) — fix-pass VM GUI tests blocked before pytest; earlier evidence: reports/case-builder/W06/ |
| W07 | ESI OpenFOAM v2312 çözücüler, fizik ve nümerik envanteri | W03,W04 | PARTIAL — provenance test fix not verified in VM; earlier evidence: reports/case-builder/W07/ |
| W08 | ESI OpenFOAM sürüm farkları (v2312, v2406, v2412, v2506) | W06,W07 | PASS (release-note kapsamı) — reports/case-builder/W08/ |
| W09 | OpenFOAM Foundation sürümleri (11, 12, 13) ve dağıtım farkları | W03,W04 | PASS (incompressibleFluid starter) — reports/case-builder/W09/ |
| W10 | Sınır koşulları (`0/` alanları ve duvar fonksiyonları) envanteri | W03,W04 | PASS (documented ESI/Foundation BC contracts) — reports/case-builder/W10/ |
| W11 | FunctionObjects ve son-işleme (`postProcess`) envanteri | W03,W04 | PASS (documented ESI/Foundation contracts) — reports/case-builder/W11/ |
| W12 | Paralel ayrıştırma, dinamik ağ, `fvOptions`/`fvModels` ve `Allrun` | W03,W04 | PASS (documented contracts, safe Allrun) — reports/case-builder/W12/ |
| W13 | OpenFOAM vaka iş akışı ontolojisi ve kullanım sırası motoru | W03,W06–W12 | PASS — reports/case-builder/W13/ |
| W14 | Workflow / Dictionary Tree / A–Z ve dağıtım/sürüm filtre arayüzü | W02,W05,W13 | PASS — reports/case-builder/W14/ |
| W15 | Çapraz dosya tutarlılığı ve parametre linter entegrasyonu | W04,W13 | PASS — reports/case-builder/W15/ |
| W16 | Büyük katalog performansı, erişilebilirlik, i18n ve offline | W05,W14 | NOT_STARTED |
| W17 | Registry kalite kapısı, kaynak lisansı (GPLv3 sınırı) ve kapsam denetimi | W06–W16 | NOT_STARTED |
| W18 | Paketleme, CLI ve ikili Plugin API v1 (`openfoamlint` & `openfoamcasestudio`) | W03–W17 implemented subset | NOT_STARTED |
| W19 | Gerçek OpenFOAM lokal doğrulama ve uçtan uca tutorial senaryoları | W05,W06–W18 relevant scope | NOT_STARTED |
| W20 | Luna bağımsız final audit, düzeltmeler ve teslim | W00–W19; blockers allowed for reporting not GO | NOT_STARTED |
