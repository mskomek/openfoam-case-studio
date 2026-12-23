# Wave durum defteri (OpenFOAM Case Studio)

Başlangıç referansı `main` HEAD `1d0bea8`; çalışma HEAD'i `5672684` (R1 sonrası). R1 (HY4 Flash) W00–W02'yi, R2 (HY4 Flash) W03–W04'ü yerel worktree'de uyguladı; kanıt `reports/case-builder/W00..W04/`. R1 son tam test: 168 passed (159 baseline + 9 yeni), Ruff temiz. Commit, loop kapısı yeşil olduktan sonra loop betiği tarafından alınır.

| Wave | Görev | Başlangıç bağımlılığı | Durum |
|---|---|---|---|
| W00 | Baseline, kapsam ve araç hazırlığı | Yok | PASS — reports/case-builder/W00/ |
| W01 | New Case / New Dictionary ve güvenli belge yaşam döngüsü | W00 yerel baseline | PASS — reports/case-builder/W01/ |
| W02 | Project Tree ve Command/Dictionary Browser context menu | W00 | PASS — reports/case-builder/W02/ |
| W03 | OpenFOAM Registry v2 şeması (ESI/Foundation) ve migration | W00 | PASS — reports/case-builder/W03/ |
| W04 | Sözlük, CLI ve Allrun render motoru | W03 | PASS — reports/case-builder/W04/ |
| W05 | Insert Entry/Command ve Insert with Edit GUI | W01,W02,W03,W04 | NOT_STARTED |
| W06 | ESI OpenFOAM v2312 ön-işleme ve ağ (mesh) envanteri | W03,W04; GUI W05 ile entegrasyon | NOT_STARTED |
| W07 | ESI OpenFOAM v2312 çözücüler, fizik ve nümerik envanteri | W03,W04 | NOT_STARTED |
| W08 | ESI OpenFOAM sürüm farkları (v2312, v2406, v2412, v2506) | W06,W07 | NOT_STARTED |
| W09 | OpenFOAM Foundation sürümleri (11, 12, 13) ve dağıtım farkları | W03,W04 | NOT_STARTED |
| W10 | Sınır koşulları (`0/` alanları ve duvar fonksiyonları) envanteri | W03,W04 | NOT_STARTED |
| W11 | FunctionObjects ve son-işleme (`postProcess`) envanteri | W03,W04 | NOT_STARTED |
| W12 | Paralel ayrıştırma, dinamik ağ, `fvOptions`/`fvModels` ve `Allrun` | W03,W04 | NOT_STARTED |
| W13 | OpenFOAM vaka iş akışı ontolojisi ve kullanım sırası motoru | W03,W06–W12 | NOT_STARTED |
| W14 | Workflow / Dictionary Tree / A–Z ve dağıtım/sürüm filtre arayüzü | W02,W05,W13 | NOT_STARTED |
| W15 | Çapraz dosya tutarlılığı ve parametre linter entegrasyonu | W04,W13 | NOT_STARTED |
| W16 | Büyük katalog performansı, erişilebilirlik, i18n ve offline | W05,W14 | NOT_STARTED |
| W17 | Registry kalite kapısı, kaynak lisansı (GPLv3 sınırı) ve kapsam denetimi | W06–W16 | NOT_STARTED |
| W18 | Paketleme, CLI ve ikili Plugin API v1 (`openfoamlint` & `openfoamcasestudio`) | W03–W17 implemented subset | NOT_STARTED |
| W19 | Gerçek OpenFOAM lokal doğrulama ve uçtan uca tutorial senaryoları | W05,W06–W18 relevant scope | NOT_STARTED |
| W20 | Luna bağımsız final audit, düzeltmeler ve teslim | W00–W19; blockers allowed for reporting not GO | NOT_STARTED |
