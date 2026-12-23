# W09 — OpenFOAM Foundation sürümleri (11, 12, 13) ve dağıtım farkları

## 1. Amaç ve başlangıç koşulu
Bağımlılık: W03, W04. ESI ile Foundation kesinlikle karıştırılmamalıdır.

## 2. Uygulama işleri
- OpenFOAM Foundation `11`, `12` ve `13` (`doc.cfd.direct`, `cpp.openfoam.org`, `github.com/OpenFOAM/OpenFOAM-*`) için `opencode-go/hy4-flash` + birincil HTTP doğrulaması yap.
- Kritik yapısal farkları kaynak kanıtıyla modelle: modüler `foamRun` + `solver` modülleri (`incompressibleFluid`, `fluid`, `incompressibleVoF` vb.), `constant/physicalProperties` vs `transportProperties`, `constant/momentumTransport` vs `turbulenceProperties`, `fvModels`/`fvConstraints` vs `fvOptions`.
- Dağıtım uyuşmazlığı tespit kuralları ve ayrı Foundation paket/rapor çıktıları oluştur.

## 3. Doğrulama ve kapanış
ESI vs Foundation uyumsuzluk testleri, Foundation render/linter testleri, full suite ve audit; `reports/case-builder/W09/`.
