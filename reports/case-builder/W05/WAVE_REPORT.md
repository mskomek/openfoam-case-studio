# W05 — Insert Entry/Command ve Insert with Edit GUI

## Uygulananlar
- `gui/insert_dialog.py`: türlenmiş alan kontrolleri (`switch` → `wx.CheckBox`, `choices` → `wx.Choice`, diğerleri → `wx.TextCtrl`), W04 `validate_value` ile anlık doğrulama, `render_cli_command` / `render_dictionary` üzerinden canlı önizleme ve kanıtı olmayan kayıtlar için açıkça etiketlenmiş `// draft` yorum seçeneği.
- `gui/catalog_pane.py`: Insert ve Insert with Edit aksiyonları, EN/TR etiketler.
- `gui/frame_insert.py` (`FrameInsertMixin`), `gui/frame.py`: etkin dağıtım/sürüm ve hedef dosya türü uyuşmazlığında eklemeyi engelleyen koruyucu uyarılar, tek-adım Undo (`undo_insert`), durum çubuğu bildirimi.
- `locales/en.json`, `locales/tr.json`: yeni görünür dizeler için EN/TR eşitliği (202 anahtar).

## Kanıt
- Kod yolu: kayıt → `Registry.find` → `render_cli_command` / `render_dictionary` (W04); doğrulanmamış kayıt → `// draft` yorumu.
- Testler (Windows11 VM, R3 tam kapı): `tests/test_w05_w06_insert_and_inventory.py` 3 test (türlenmiş kontrol/canlı önizleme/geçersiz girdi/taslak, Insert+Undo+dağıtım/hedef koruması, W06 envanter ve render) dâhil toplam **GUI 37 passed; core 191 passed; 228 passed** (189 temel + 39 yeni), `core rc=0 gui rc=0`; Ruff temiz.
