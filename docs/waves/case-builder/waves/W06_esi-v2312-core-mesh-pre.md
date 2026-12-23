# W06 — ESI OpenFOAM v2312 ön-işleme ve ağ (mesh) envanteri

## 1. Amaç ve başlangıç koşulu
Bağımlılık: W03, W04 (GUI entegrasyonu W05 ile). Önce `../RESEARCH_PROTOCOL.md` oku.

## 2. Görev sahibi ve araştırma
İnternet araştırması yalnız `opencode-go/hy4-flash` ile yapılır; Luna birincil `openfoam.com` / `develop.openfoam.com` (`OpenFOAM-v2312`) kaynaklarını doğrudan HTTP ile açıp doğrular.

## 3. Uygulama işleri
- ESI `v2312` ön-işleme ve ağ araçları/sözlükleri için resmî envanter ve tam belgelenmiş imzalar: `blockMesh` (`system/blockMeshDict`), `snappyHexMesh` (`system/snappyHexMeshDict`), `surfaceFeatureExtract` (`system/surfaceFeatureExtractDict`), `checkMesh`, `topoSet` (`system/topoSetDict`), `createPatch` (`system/createPatchDict`), `renumberMesh`, `setFields` (`system/setFieldsDict`), `transformPoints`, `mergeMeshes`, `extrudeMesh`.
- Resmî `OpenFOAM-v2312` yardımcı araç paydası ile yerel katalog karşılaştırmasını kaydet.

## 4. Doğrulama ve kapanış
Kaynaklı imza testleri, golden render, paket checksum, full suite ve audit; `reports/case-builder/W06/`.
