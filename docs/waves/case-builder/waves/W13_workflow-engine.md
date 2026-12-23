# W13 — OpenFOAM vaka iş akışı ontolojisi ve kullanım sırası motoru

## 1. Amaç ve başlangıç koşulu
Bağımlılık: W03, W06–W12 (kısmi veri ile geliştirilebilir).

## 2. Uygulama işleri
- Gerçek OpenFOAM vaka yürütme sırasına göre kaynaklı iş akışı ontolojisi oluştur:
  1. Geometri & Hazırlık (`constant/triSurface`, `surfaceFeatureExtract`)
  2. Ağ Oluşturma & Kontrol (`blockMesh`, `snappyHexMesh`, `checkMesh`, `topoSet`, `createPatch`)
  3. Başlangıç & Sınır Koşulları (`0/` alanları, `setFields`)
  4. Fizik, Türbülans & Nümerik (`transportProperties`/`physicalProperties`, `turbulenceProperties`/`momentumTransport`, `fvSchemes`, `fvSolution`, `controlDict`)
  5. Paralel Ayrıştırma (`decomposeParDict`, `decomposePar`, `renumberMesh`)
  6. Çözüm (`simpleFoam`/`pimpleFoam`/`interFoam`/`foamRun`)
  7. Birleştirme & Son-İşleme (`reconstructPar`, `postProcess`, `functionObjects`)
- ESI ve Foundation iş akış adımlarını açık kaynak bağlantıları ve EN/TR etiketlerle ayır.

## 3. Doğrulama ve kapanış
İş akışı sıralama, kaynak bağlama ve EN/TR projeksiyon testleri; `reports/case-builder/W13/`.
