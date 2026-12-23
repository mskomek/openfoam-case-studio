# W10 — Sınır koşulları (`0/` alanları ve duvar fonksiyonları) envanteri

## 1. Amaç ve başlangıç koşulu
Bağımlılık: W03, W04.

## 2. Uygulama işleri
- Temel `0/` alan dosyaları (`U`, `p`, `p_rgh`, `T`, `k`, `omega`, `epsilon`, `nut`, `alphat`, `alpha.water`) için resmî boyutlar (`dimensions`) ve sınır koşulu tiplerini (`fixedValue`, `zeroGradient`, `noSlip`, `slip`, `inletOutlet`, `pressureInletOutletVelocity`, `totalPressure`, `fixedFluxPressure`, `symmetry`, `symmetryPlane`, `empty`, `wedge`, `cyclic`, `cyclicAMI`, `kqRWallFunction`, `omegaWallFunction`, `epsilonWallFunction`, `nutkWallFunction`) ESI ve Foundation ayrımıyla belgele.
- Her sınır koşulu için zorunlu anahtarları (`value`, `inletValue`, `p0`, `U`, vb.) ve kanıtlı varsayılanları kaydet.

## 3. Doğrulama ve kapanış
Sınır koşulu render/boyut doğrulama testleri, full suite ve audit; `reports/case-builder/W10/`.
