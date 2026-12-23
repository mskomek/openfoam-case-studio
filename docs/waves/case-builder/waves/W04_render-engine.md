# W04 — Sözlük, CLI ve Allrun render motoru

## 1. Amaç ve başlangıç koşulu
Bağımlılık: W03. Core/CLI katmanı kesinlikle `wx` bağımsız olmalı.

## 2. Uygulama işleri
- OpenFOAM sözlük blokları (`FoamFile`, anahtar-değer çiftleri, alt sözlükler `{ ... }`, boyutlar `[M L T ...]`, vektör/tensör `(x y z)`, listeler, `word`/`switch`/`scalar`/`label`), CLI komut satırları ve `Allrun` parçacıkları için kanıt kapılı (evidence-gated) çevrimdışı render motoru geliştir.
- Eksik kanıt, doğrulanmamış varsayılan veya dağıtım/sürüm uyumsuzluğunda fail-closed davran; güvensiz karakterleri (satır sonu, enjeksiyon, path traversal) reddet.
- Her render çıktısında kaynak kanıtı (`provenance`) döndür.

## 3. Doğrulama ve kapanış
Deterministik golden render testleri, sınır/negatif testler (geçersiz boyut, eksik zorunlu alan, kanıtsız varsayılan), Ruff, full suite ve audit; `reports/case-builder/W04/`.
