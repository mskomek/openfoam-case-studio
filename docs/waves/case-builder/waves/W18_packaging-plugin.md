# W18 — Paketleme, CLI ve ikili Plugin API v1 (`openfoamlint` & `openfoamcasestudio`)

## 1. Amaç ve başlangıç koşulu
Bağımlılık: W03–W17 implemented subset.

## 2. Uygulama işleri
- Çevrimdışı wheel build (`--no-index`), izole venv kurulumu (`--no-index --no-deps`), kurulu paketten katalog/iş akışı/CLI (`openfoam-case-studio-lint`) smoke testi yap.
- İkili HPC Client GUI Plugin API v1 deklaratif dışa aktarımını (`python -m openfoam_case_studio.plugin_export --out <temp>`) doğrula:
  - `org.hpcclient.openfoamlint` (yeni sürüm + `CHANGELOG.md`, yalnız deklaratif API v1)
  - `org.hpcclient.openfoamcasestudio` (yeni sürüm + `CHANGELOG.md`, yalnız deklaratif API v1)
- Çalıştırılabilir kod / API v2 beyanı olmadığını, tüm manifest SHA-256 hash'lerinin eşleştiğini ve `hpc-client-gui-plugins` validator sözleşmesiyle uyumlu olduğunu doğrula (yayınlanmış `0.3.0`/`0.4.0` dizinlerine asla dokunma!).

## 3. Doğrulama ve kapanış
Wheel, izole kurulum, CLI, ikili plugin export ve hash doğrulaması; `reports/case-builder/W18/`.
