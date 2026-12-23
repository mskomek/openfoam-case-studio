# W02 — Project Tree ve Command/Dictionary Browser context menu

## 1. Amaç ve başlangıç koşulu
Bağımlılık: W00. `src/openfoam_case_studio/gui/project_tree.py`, `catalog_pane.py`, `catalog_dialog.py` ve `frame_preferences.py` dosyalarını incele.

## 2. Uygulama işleri
- Project Tree ve Command/Dictionary Browser ağaçlarına sağ tık context menüsü ekle: **Expand All**, **Collapse All**, düğüm bazlı genişlet/daralt.
- Ağaç açılma/kapanma durumunun filtreleme ve görünüm değişiminde güvenli korunmasını sağla; EN/TR etiketleri ekle.

## 3. Doğrulama ve kapanış
Native wx ağaç context menu testleri, Ruff, 450 satır sınırı, full suite ve Luna audit; `reports/case-builder/W02/`.
