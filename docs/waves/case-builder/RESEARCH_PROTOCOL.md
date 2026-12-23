# OpenCode HY4 Flash — yalnız internet araştırması (OpenFOAM Case Studio)

## Görev ayrımı
Luna araştırma sorusunu ve resmî public kaynak listesini hazırlar, `opencode-go/hy4-flash` internetten araştırır, Luna birincil resmî kaynakları doğrudan açarak doğrular, normalleştirir, registry/data/code/test ve git işlemlerini gerçekleştirir. HY4 yalnız araştırma çıktısı üretir; repo dosyalarını düzenlemez, komut çalıştırmaz, git kullanmaz, audit yapmaz. Özel repo, yerel dosya, kişisel veri veya credential dış modele aktarılmaz.

## Yerel kurulum doğrulaması
- `opencode --version` ve `opencode models` ile kurulu sürümü ve tam `opencode-go/hy4-flash` model kimliğini doğrula. Başka modele sessiz geçiş yok; erişilemiyorsa `BLOCKED`.
- Ayrı, repo dışı temiz research sandbox (`D:\Projeler\.tmp\openfoam-case-studio\case-builder\...`) kullan; repo path'i, shell, edit, write, patch, external dirs ve gereksiz MCP erişimlerini engelle. Yalnız web search/fetch izni ver.

## Dağıtım (Edition) ayrımı — KRİTİK KURAL
OpenFOAM iki ayrı ana dağıtım ailesine sahiptir ve **birbirinin yerine kullanılamaz**:
1. **ESI-OpenCFD (`openfoam.com`):** `v2312`, `v2406`, `v2412`, `v2506` vb. (birincil kaynak: `https://www.openfoam.com/documentation/`, `https://develop.openfoam.com/Development/openfoam/`).
2. **OpenFOAM Foundation (`openfoam.org`):** `11`, `12`, `13` vb. (birincil kaynak: `https://doc.cfd.direct/openfoam/user-guide-v11/`, `v12`, `v13`, `https://cpp.openfoam.org/`, `https://github.com/OpenFOAM/OpenFOAM-12` vb.).

Bir ESI anahtarını Foundation sürümüne veya Foundation'ın `foamRun`/`physicalProperties`/`momentumTransport` yapısını ESI `v2312` içine kaynak kanıtı olmadan kopyalama. Her kayıt `edition`, `release`, `source_url`, `locator` ve `accessed_utc` taşımalıdır.

## HY4 araştırma prompt şablonu
```
You are a research-only agent. Use actual internet search and fetch public sources.
Scope: <edition (esi/foundation), release, category (utility/solver/dictionary/bc/functionObject), exact entry IDs>.
For each entry identify: exact command/dictionary/keyword name, file path (e.g. system/controlDict, constant/turbulenceProperties, 0/U),
expected type (scalar/vector/tensor/word/switch/list/dimensionedScalar/subdict), units/dimensions, allowed values/choices,
required vs optional, documented defaults (distinguish documented default, runtime/contextual, unknown),
edition/release availability, preconditions, workflow stage, and official URL + anchor/source file path.
Never mix ESI (openfoam.com) and Foundation (openfoam.org) syntax without explicit mapping.
No bulk copying of GPL source files; provide short factual paraphrase and exact locators.
Do not execute commands, modify files, or perform git/audit. Return structured JSON. No invention.
```

## Kaynak hiyerarşisi ve lisans sınırı
1. Sürümle eşleşen resmî OpenFOAM kaynak kodu başlıkları / Doxygen / User Guide (`develop.openfoam.com` tag'li `OpenFOAM-v2312` vb., `openfoam.com`, `doc.cfd.direct`, `cpp.openfoam.org`).
2. Resmî tutorial case dosyaları (`tutorials/` altında sürüm tag'li) — yalnız örnek kullanım kanıtı olarak, tek başına tam şema yerine geçmez.
3. Topluluk/blog/forum örnekleri yalnız ipucudur, doğrulama kanıtı değildir.
4. GPLv3 kaynak kodundan toplu kopyalama yapılmaz; yalnızca kısa olgusal parametre/anahtar/varsayılan özeti ve kaynak URL/dosya yolu/satır referansı kaydedilir.
