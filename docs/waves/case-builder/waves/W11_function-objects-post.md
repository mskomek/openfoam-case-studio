# W11 — FunctionObjects ve son-işleme (`postProcess`) envanteri

## 1. Amaç ve başlangıç koşulu
Bağımlılık: W03, W04.

## 2. Uygulama işleri
- Resmî OpenFOAM `functionObjects` ve `postProcess` araçlarını (`forces`, `forceCoeffs`, `probes`, `surfaces`, `sets`, `fieldAverage`, `yPlus`, `wallShearStress`, `solverInfo`/`residuals`, `CourantNo`, `Q`, `vorticity`, `surfaceFieldValue`, `volFieldValue`, `streamlines`) `opencode-go/hy4-flash` + birincil kaynak doğrulaması ile envanterle.
- `system/controlDict` `functions { ... }` bloğu ve ayrı `system/` include dosyaları için tam imzalı render şablonları ekle (ESI/Foundation kütüphane farklarını koruyarak).

## 3. Doğrulama ve kapanış
FunctionObject render ve sözlük tutarlılık testleri, full suite ve audit; `reports/case-builder/W11/`.
