# W00 — Baseline, kapsam ve araç hazırlığı

## 1. Amaç ve başlangıç koşulu
Bağımlılık: Yok. Önce `../EXECUTION_PROTOCOL.md` ve `../RESEARCH_PROTOCOL.md` oku. Yeni feature branch (`codex/openfoam-case-builder-waves`) aç; `main`'e commit yapma.

## 2. Uygulama işleri
- Gerçek repo kökü (`D:\Projeler\openfoam-case-studio-app`), HEAD (`1d0bea8`), Python 3.12+, wxPython, `.venv` ve mevcut 159 testlik baseline'ı doğrula.
- `ruff check .`, `pytest -q`, CLI (`openfoam-case-studio-lint`), `tests/test_architecture_and_i18n.py` (450 satır sınırı, wx bağımsızlığı, network/SSH yasağı, EN/TR eşitliği) ve ikili plugin export (`python -m openfoam_case_studio.plugin_export --out <temp>`) baseline kanıtını kaydet.
- `opencode models` ile `opencode-go/hy4-flash` model kimliğini doğrula ve açık bir `openfoam.com` / `doc.cfd.direct` sayfasıyla read-only web erişimini sına.
- Mevcut `src/openfoam_case_studio/data/command_catalog.json` ve `docs/VERSION_MATRIX.json` envanter baseline'ını ve mevcut GUI katalog filtre performansını (p95) ölç.

## 3. Kapanış
`reports/case-builder/W00/WAVE_REPORT.md` ve `AUDIT.md` oluştur; `STATUS.md` güncelle; kontrollü yerel commit al.
