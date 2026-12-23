# W19 — Gerçek OpenFOAM lokal doğrulama ve uçtan uca tutorial senaryoları

## 1. Amaç ve başlangıç koşulu
Bağımlılık: W05, W06–W18 ilgili kapsam ve **yerelde doğrulanmış izinli OpenFOAM kurulumu** (ör. WSL/yerel Linux OpenFOAM `v2312` veya Foundation).

## 2. Uygulama işleri
- Yalnızca yerelde doğrulanmış OpenFOAM kurulumu varsa (cluster, SSH veya sistem değişikliği olmadan): üretilen örnek vaka üzerinde `blockMesh`, `checkMesh` ve kısa `icoFoam`/`simpleFoam` çalıştırma doğrulaması yap; sürüm çıktısı ve log SHA-256'larını kaydet.
- Yerel OpenFOAM kurulumu yoksa bu wave'i açıkça **`BLOCKED`** ve gerçek çalıştırmayı **`NOT_RUN`** olarak işaretle; sahte runtime PASS üretme.

## 3. Doğrulama ve kapanış
`reports/case-builder/W19/WAVE_REPORT.md` ve `AUDIT.md`; `OPENFOAM_RUNTIME_GO/NO-GO` kararı.
