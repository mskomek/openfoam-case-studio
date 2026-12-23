# W03 — OpenFOAM Registry v2 şeması (ESI/Foundation) ve migration

## 1. Amaç ve başlangıç koşulu
Bağımlılık: W00. `src/openfoam_case_studio/data/command_catalog.json` ve `docs/VERSION_MATRIX.json` yapısını incele.

## 2. Uygulama işleri
- Modüler, SHA-256 manifest doğrulamalı çevrimdışı Registry v2 paket şeması tasarla (`data/packs/<edition>/<release>/`).
- Her kayıt için zorunlu alanlar: `entry_id`, `edition` (`esi` | `foundation`), `release`, `kind` (`solver` | `utility` | `dictionary` | `keyword` | `boundaryCondition` | `functionObject` | `fvScheme` | `fvSolution`), `target_file`, `key_path`, `parameters`, `verification_status` (`unverified` | `documented` | `runtime_verified`), `parameter_status` (`unknown` | `partial` | `complete`), `field_evidence` ve `sources`.
- Eski `command_catalog.json` için geriye dönük uyumlu migration ve şema doğrulama testleri ekle.

## 3. Doğrulama ve kapanış
Şema, checksum, bozuk manifest reddi, ESI/Foundation izolasyon ve migration testleri; Ruff, 450 satır sınırı, full suite ve audit; `reports/case-builder/W03/`.
