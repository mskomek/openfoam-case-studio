# W16 — Büyük katalog performansı, erişilebilirlik, i18n ve offline

## 1. Amaç ve başlangıç koşulu
Bağımlılık: W05, W14.

## 2. Uygulama işleri
- Büyük kataloglarda sayfalama, arama indeksi, projeksiyon önbelleği ve debounce ile W00 baseline'ına göre ölçülebilir p95 performans bütçesi doğrula.
- `tests/test_architecture_and_i18n.py` ile %100 EN/TR anahtar eşitliğini, boş çeviri olmamasını, 450 satır Python sınırını, `core` wx bağımsızlığını ve ağ/SSH yasağını doğrula.
- Native wx klavye/odak (Tab/Shift+Tab, erişilebilir adlar) testleri ekle; manuel yüksek DPI ve ekran okuyucu kontrollerini dürüstçe ayrı raporla.

## 3. Doğrulama ve kapanış
Performans ölçümü, i18n/erişilebilirlik testleri, full suite ve audit; `reports/case-builder/W16/`.
