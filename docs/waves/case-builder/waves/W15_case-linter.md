# W15 — Çapraz dosya tutarlılığı ve parametre linter entegrasyonu

## 1. Amaç ve başlangıç koşulu
Bağımlılık: W04, W13. Mevcut `openfoam-case-studio-lint` CLI sözleşmesi ve varsayılan davranışı bozulmamalı.

## 2. Uygulama işleri
- Kaynaklı OpenFOAM sözlük ve çapraz dosya tutarlılık denetimlerini linter'a entegre et:
  - `0/` alan dosyalarındaki patch adlarının `constant/polyMesh/boundary` ile uyumu,
  - `system/controlDict` `application` / `startFrom` / `stopAt` / `endTime` / `deltaT` / `writeControl` geçerliliği,
  - `system/fvSchemes` ve `system/fvSolution` zorunlu alt sözlükleri ve bilinen şema/çözücü adları,
  - `system/decomposeParDict` `numberOfSubdomains` / `method` tutarlılığı,
  - ESI vs Foundation dosya/anahtar karışıklığı uyarıları (`transportProperties` vs `physicalProperties`, `turbulenceProperties` vs `momentumTransport`, `foamRun`).
- Her tanı mesajı dosya, satır, önem derecesi ve resmî kaynak URL'si taşımalı.

## 3. Doğrulama ve kapanış
Linter regresyon, negatif/yanlış pozitif testleri, CLI JSON çıkış kodu testleri ve audit; `reports/case-builder/W15/`.
