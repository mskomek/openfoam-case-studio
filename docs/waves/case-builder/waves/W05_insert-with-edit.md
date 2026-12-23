# W05 — Insert Entry/Command ve Insert with Edit GUI

## 1. Amaç ve başlangıç koşulu
Bağımlılık: W01, W02, W03, W04.

## 2. Uygulama işleri
- Command/Dictionary Browser üzerinden **Insert Entry/Command** ve **Insert with Edit** aksiyonlarını W04 render motoruna bağla.
- Edit dialog'unda türlenmiş alan kontrolleri (scalar, vector, switch, choice, dimensions), canlı önizleme, anlık doğrulama, çözümlenmemiş kayıtlar için açıkça etiketlenmiş **taslak yorum (`// draft`)** seçeneği ve tek-adım Undo desteği sağla.
- Etkin vakanın dağıtımı (`ESI` vs `Foundation`) veya hedef dosya türü uyuşmuyorsa eklemeyi koruyucu uyarı ile engelle.

## 3. Doğrulama ve kapanış
Native wx GUI testleri (Insert, Insert with Edit, önizleme, geçersiz girdi, tek-adım Undo, draft fallback, dağıtım uyuşmazlığı), Ruff, full suite ve audit; `reports/case-builder/W05/`.
