# Ortak yürütme, test, audit ve git protokolü (OpenFOAM Case Studio)

Bu dosya bütün wave'ler için normatiftir. Bir wave'in özel şartları ortak kuralları gevşetmez.

## 1. Çalışma kimliği ve başlangıç
- `git rev-parse --show-toplevel`, `git remote -v` (kimlik bilgisi varsa maskeli), `git status --short`, `git branch --show-current`, `git rev-parse HEAD`, `git log -5 --oneline` çalıştır. Gerçek source ref ve ortamı raporla. Başlangıç referansı `main` HEAD `1d0bea8`. Kaynak dosyaları gerçek HEAD'de yeniden oku.
- Kirli worktree'deki kullanıcı değişikliklerini stash/reset/checkout ile yok etme; gerekirse ayrı worktree/branch aç. Önerilen branch `codex/openfoam-case-builder-waves` (çakışırsa güvenli farklı ad). `main`'e commit yapma.
- Kaynak kodda Python 3.12+, wxPython GUI, core/CLI wx bağımsız, çalışma zamanında network/SSH yok, EN/TR anahtar eşitliği, mevcut **450 satır Python dosya sınırı** (`tests/test_architecture_and_i18n.py`), ve API v1 deklaratif plugin sözleşmeleri (`org.hpcclient.openfoamlint` ve `org.hpcclient.openfoamcasestudio`) korunmalı. Yeni dependency için gerekçe ve offline paketleme testi şart.
- **Kritik güvenlik kuralı:** `hpc-client-gui` şu anda çalıştırılabilir Plugin API v2 Trusted Tool iznini yalnızca `org.hpcclient.ansyslint` için tanır. OpenFOAM plugin'leri (`org.hpcclient.openfoamlint` ve `org.hpcclient.openfoamcasestudio`) **yalnızca deklaratif Plugin API v1** olarak dışa aktarılır; manifesto içinde izinsiz çalıştırılabilir kod veya API v2 beyanı ekleme.
- Wave planı ve raporları `docs/waves/case-builder/`; çalışma kanıtları `reports/case-builder/<wave-id>/<child-id>/` (küçük redakte edilmiş özet commit; büyük ham loglar `D:\Projeler\.tmp\openfoam-case-studio\case-builder\...` altında). Kanıtı silme veya önceki çalışmanın üzerine yazma. Gizli bilgi, token, özel path veya erişim anahtarı commit etme.

## 2. İş döngüsü
1. Wave kapsamı ve dependency gate; gerçek HEAD / dirty state; önceki `STATUS.md` ve rapor.
2. Araştırma gerekiyorsa `RESEARCH_PROTOCOL.md` ile `opencode-go/hy4-flash` paketleri hazırla; Luna birincil resmî kaynakları kendisi açar ve doğrular.
3. Küçük değişiklikler: tercihen 1–3 üretim dosyası ve 80–160 satır; bir child-wave bir sorumluluk. Şema değişiklikleri migration/compat test ile beraber.
4. Kodla, test yaz, negatif/kenar durumları test et, debug et. `git diff --check`, hedefli testler, Ruff, full suite (en az ana wave sonunda ve kapanış öncesi). GUI değişiminde native wx testi zorunlu; Linux core skip GUI PASS değildir.
5. Luna audit: implementasyondan ayrı ikinci geçişte kabul ölçütleri ve diff'i incele; veri doğruluğu, ESI vs Foundation dağıtım ayrımı, kaynaklar, güvenlik, UX, regresyon, packaging, i18n, performans ve yanlış kapsam iddiaları. Bulguları `AUDIT.md` içine yaz. High/Critical açıkken PASS yok. Audit HY4'a devredilemez.
6. Yalnızca wave'e ait dosyaları `git add -- <paths>` ile stage et; `git diff --cached --check`, `git diff --cached --stat` kontrol et. Conventional commit mesajı kullan; AI atfı (`Co-Authored-By`, "Generated with...") ekleme. `git show --stat --oneline HEAD`, `git status --short`, `git rev-parse HEAD` doğrula. Push/PR/merge/release/tag yok.
7. Wave raporu ve `STATUS.md` güncelle.

## 3. Test komutları ve kanıt standardı
- Mevcut CI referansı: Windows native wx + Ubuntu Linux core, Python 3.12 (`pyproject.toml`, `.github/workflows/ci.yml`).
- Yerel doğrulama: `.venv\Scripts\ruff.exe check .`, `.venv\Scripts\python.exe -m pytest -q`, CLI (`openfoam-case-studio-lint`), çevrimdışı wheel build (`--no-index`) + izole kurulum, ve ikili plugin export (`.venv\Scripts\python.exe -m openfoam_case_studio.plugin_export --out <temp>`).
- Test kaydı: command, platform, Python/wx, başlangıç SHA, UTC timestamp, exit code, PASS/FAIL/SKIP/NOT_RUN, count, log yolu ve SHA-256. Mevcut `docs/ACCEPTANCE.md` 159 pass tarihsel başlangıçtır.

## 4. Kapanış ve readiness
Durumlar `NOT_STARTED`, `IN_PROGRESS`, `PASS`, `PARTIAL`, `BLOCKED`, `FAIL`, `NOT_RUN`. `PASS` = scope tamam, zorunlu testler yürütüldü, audit temiz, commit alındı. `PARTIAL` = tamamlanmamış kapsam veya zorunlu kanıt yok. `BLOCKED` = dış bağımlılık erişimi yok. Gerçek OpenFOAM ikili doğrulaması yoksa `OPENFOAM_RUNTIME_NO-GO`; çevrimdışı editör hazırlığı (`OFFLINE_EDITOR_GO/NO-GO`) ayrıca değerlendirilir.
