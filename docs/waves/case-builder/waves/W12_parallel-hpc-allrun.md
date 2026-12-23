# W12 — Paralel ayrıştırma, dinamik ağ, `fvOptions`/`fvModels` ve `Allrun`

## 1. Amaç ve başlangıç koşulu
Bağımlılık: W03, W04.

## 2. Uygulama işleri
- `system/decomposeParDict` (`numberOfSubdomains`, `method`: `scotch`, `hierarchical`, `simple`, `metis`, `kahip`), `decomposePar`, `reconstructPar`, `redistributePar`, `constant/dynamicMeshDict`, `system/fvOptions` (ESI) / `constant/fvModels` & `fvConstraints` (Foundation) ve güvenli `Allrun`/`Allclean` betik şablonlarını resmî kaynaklarla doğrula.
- Destructive veya keyfi kabuk komutu üretme yasağını koru; yalnızca standart OpenFOAM vaka yürütme adımları (`runApplication`, `runParallel`) kullan.

## 3. Doğrulama ve kapanış
Paralel sözlük ve güvenli `Allrun` render/lint testleri, full suite ve audit; `reports/case-builder/W12/`.
