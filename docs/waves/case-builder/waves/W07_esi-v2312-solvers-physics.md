# W07 — ESI OpenFOAM v2312 çözücüler, fizik ve nümerik envanteri

## 1. Amaç ve başlangıç koşulu
Bağımlılık: W03, W04. İnternet araştırması yalnız `opencode-go/hy4-flash`; birincil kaynak doğrulaması Luna.

## 2. Uygulama işleri
- ESI `v2312` temel çözücüleri (`icoFoam`, `simpleFoam`, `pimpleFoam`, `interFoam`, `rhoSimpleFoam`, `rhoPimpleFoam`, `buoyantSimpleFoam`, `buoyantPimpleFoam`, `chtMultiRegionFoam`, `potentialFoam`, `laplacianFoam`, `scalarTransportFoam`) ve çekirdek sözlükleri (`system/controlDict`, `system/fvSchemes`, `system/fvSolution`, `constant/transportProperties`, `constant/turbulenceProperties`, `constant/thermophysicalProperties`, `constant/g`) için resmî envanter ve tam belgelenmiş anahtar/varsayılan kayıtları oluştur.
- `fvSchemes` (ddtSchemes, gradSchemes, divSchemes, laplacianSchemes, interpolationSchemes, snGradSchemes) ve `fvSolution` (solvers, SIMPLE/PIMPLE/PISO, relaxationFactors) için kanıtlı seçimler ekle.

## 3. Doğrulama ve kapanış
Kaynaklı çözücü/sözlük testleri, golden render, checksum, full suite ve audit; `reports/case-builder/W07/`.
