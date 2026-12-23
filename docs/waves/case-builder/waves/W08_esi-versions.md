# W08 — ESI OpenFOAM sürüm farkları (v2312, v2406, v2412, v2506)

## 1. Amaç ve başlangıç koşulu
Bağımlılık: W06, W07. `v2312` paketini kör kopyalama yasaktır.

## 2. Uygulama işleri
- ESI OpenFOAM `v2312`, `v2406`, `v2412` ve `v2506` (veya güncel resmî ESI sürümleri) için `openfoam.com` release notes ve kaynak etiketlerini `opencode-go/hy4-flash` ile araştır, birincil URL'leri doğrudan HTTP ile doğrula.
- Sürümler arası eklenen/kaldırılan/değişen çözücü, yardımcı araç, anahtar ve varsayılan farklarını `reports/case-builder/W08/official-source-diff.json` içine kaydet.
- Sürüm sınırlarını linter'a bağla (kaldırılan/henüz eklenmemiş anahtar/çözücü uyarıları).

## 3. Doğrulama ve kapanış
Dört sürüm kapsam tablosu, sürüm farkı/availability testleri, full suite ve audit; `reports/case-builder/W08/`.
