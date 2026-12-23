# W01 — New Case / New Dictionary ve güvenli belge yaşam döngüsü

## 1. Amaç ve başlangıç koşulu
Bağımlılık: W00 yerel baseline. `src/openfoam_case_studio/gui/frame.py`, `chrome.py`, `editor.py` ve safe case IO modüllerini gerçek HEAD'de oku.

## 2. Uygulama işleri
- Araç çubuğunda **New Document / New Case** aksiyonunu **Open** butonunun soluna yerleştir; EN/TR dil anahtarlarını eşit tut.
- Kaydedilmemiş (dirty) değişiklik koruması, güvenli yeni sözlük (`FoamFile` başlığı ile) / yeni vaka şablonu oluşturma ve atomik dosya yazımı (path traversal koruması) ekle.
- Mevcut Welcome ekranı, Case Setup ve CLI davranışını bozma.

## 3. Doğrulama ve kapanış
Native wx testleri (toolbar sırası, dirty prompt, yeni belge/vaka oluşturma, iptal/kaydet/vazgeç), Ruff, 450 satır sınırı, full suite ve Luna audit; `reports/case-builder/W01/`.
