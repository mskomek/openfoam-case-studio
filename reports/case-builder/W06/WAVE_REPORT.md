# W06 — ESI OpenFOAM v2312 ön-işleme ve ağ (mesh) envanteri

## Resmî kaynaklar (bu turda açılan, tam sürüm `2312`)
- `https://doc.openfoam.com/2312/fundamentals/command-line/` — `blockMesh -help` ve `checkMesh` tamamlama seçenekleri.
- `https://doc.openfoam.com/2312/tools/pre-processing/mesh/generation/blockMesh/blockmesh/` — `blockMeshDict` bölümleri (`points`, `edges`, `blocks`, `patches`).
- `https://doc.openfoam.com/2312/tools/pre-processing/mesh/generation/snappyhexmesh/` — `snappyHexMesh -help`.
- `https://doc.openfoam.com/2312/tools/pre-processing/mesh/generation/snappyhexmesh/quick-reference/` — `snappyHexMeshDict` üst düzey anahtar türleri ve belgelenmiş varsayılanlar.
- `https://doc.openfoam.com/2312/tools/pre-processing/mesh/manipulation/topoSet/` — `topoSet -help`, `topoSetDict` `actions` sözleşmesi.
- `https://doc.openfoam.com/2312/tools/pre-processing/mesh/manipulation/surfaceTransformPoints/` — `surfaceTransformPoints` seçenekleri.
- Erişim tarihi: `2026-12-23`. ESI (`openfoam.com`) ve Foundation (`openfoam.org`) ayrı tutuldu; GPLv3 kaynak/metin kopyalanmadı, yalnızca olgu ve kısa özet kaydedildi.

## Uygulananlar
- `core/openfoam_v2312/pre_mesh_inventory.py`: 12 araçlık envanter (4'ü belgelenmiş imza, 8'i yalnızca hedef/envanter), yerel `command_catalog.json` ile karşılaştırma.
- `data/packs/esi/v2312/entries.json` + `manifest.json`: 25 kayıt, 7 kaynak, SHA-256 doğrulaması; `blockMesh`, `snappyHexMesh`, `topoSet`, `surfaceTransformPoints` için belgelenmiş CLI seçenekleri; `system/snappyHexMeshDict` için 7 belgelenmiş anahtar.
- `data/command_catalog.json`: 18 girdi (W06 araçları dâhil).

## Belirlenmemiş / açık
- `surfaceFeatureExtract`, `createPatch`, `renumberMesh`, `setFields`, `transformPoints`, `mergeMeshes`, `extrudeMesh` için tam sürüm `v2312` imza sayfaları açılmadı; bu kayıtlar `unverified` olarak bırakıldı ve `// draft` ile işaretlenir.
- `checkMesh` için yalnızca tamamlama seçenek adları doğrulandı; türlü imza iddiası yapılmadı.
- Doğrulama (Windows11 VM, R3 tam kapı): `registry_cli validate` PASS (esi.v2312: 25 kayıt / 7 kaynak; foundation.12: 16 / 5), `tests/test_w05_w06_insert_and_inventory.py::test_w06_esi_v2312_pack_render_and_inventory` PASS; tam suite **228 passed** (GUI 37, core 191), Ruff temiz.
