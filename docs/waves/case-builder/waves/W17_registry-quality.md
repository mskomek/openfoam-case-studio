# W17 — Registry kalite kapısı, kaynak lisansı (GPLv3 sınırı) ve kapsam denetimi

## 1. Amaç ve başlangıç koşulu
Bağımlılık: W06–W16.

## 2. Uygulama işleri
- Deterministik kapsam raporu (`coverage-*.json`) ve çözümlenmemiş kayıt defteri (`unresolved.jsonl`, LF-only) üreten kalite kapısı script'i ve regresyon testi oluştur.
- Her kaynak için URL, dağıtım, sürüm, erişim tarihi ve lisans/yeniden dağıtım sınırını (`GPLv3` kaynak kodundan kopyalama yapılmadığı, yalnız kısa olgusal şema/meta-veri bulunduğu) denetle.
- Resmî paydalarla yerel katalog kapsamını sayısal olarak karşılaştır.

## 3. Doğrulama ve kapanış
Determinizm, LF satır sonu, checksum ve kalite kapısı testleri; `reports/case-builder/W17/`.
