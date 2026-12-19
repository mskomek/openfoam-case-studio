# OpenFOAM Case Studio

OpenFOAM Case Studio, OpenFOAM sozluklerini ve yerel vaka klasorlerini duzenlemek ve denetlemek icin wxPython tabanli, cevrimdisi ve bagimsiz bir masaustu uygulamasidir. Saf Python cekirdegi ve CLI, wxPython olmadan calisir. Masaustu arayuzu wxPython 4.3.1 veya daha yenisini kullanir.

Ilk hedef OpenFOAM.com / ESI v2312 surumudur. Bu proje bagimsizdir ve OpenCFD, ESI Group veya The OpenFOAM Foundation ile baglantili degildir. OpenFOAM adi ve ilgili markalar sahiplerine aittir. Logo kullanilmaz.

## Kurulum

```powershell
uv venv .venv --python 3.12
uv pip install -e ".[dev,gui]"
```

## Calistirma

```powershell
openfoam-case-studio
openfoam-case-studio-lint path\to\case --format json
python -m openfoam_case_studio path\to\case
```

Karşılama sayfasından bir sözlük veya vaka açın; son kullanılan öğelere de buradan
ulaşın. Yerleştirilebilir **Vaka Kurulumu** panelinde Geometri/Ağ, Fizik, Sınır
koşulları, Sayısal yöntemler, Çözücü/Kontrol, Son işleme ve İş betiği adımları
durumlarıyla gösterilir. Her adımda alanlar ve düzenlenebilir içerik bulunur;
**Önizleme** güvenli yama farkını yazmadan önce gösterir. Komut kataloğu da
yerleştirilebilir ve aranabilir. İş betikleri yerel taslak olarak kalır; çalıştırılmaz
veya gönderilmez.

Görünüm menüsü panelleri ve varsayılan yerleşimi yönetir. Tercihler dil, sistem/açık/
koyu tema, yazı boyutu, yazarken lint ve gecikme ayarlarını saklar. Düzenleyicide
Ctrl+= / Ctrl+- yazı boyutu, ayraç eşleştirme, geçerli satır vurgusu, önem renkli
işaretler ve üzerine gelince tanı iletileri bulunur. Tanı tablosu sıralanabilir;
çift tıklama ilgili dosya ve satıra gider. Durum çubuğu imleci, sürümü ve önem sayılarını
gösterir.

## Eklenti ciktisi

```powershell
python -m openfoam_case_studio.plugin_export --out .\payload
```

Disari aktarma araci, mevcut eklenti kimliklerini koruyan Plugin API v1 lint-kural ve is-sablonu paketleri uretir.

## Ekran goruntuleri

![OpenFOAM Case Studio calisma alani](docs/screenshots/main-window.png)

![Karşılama sayfası](docs/screenshots/welcome.png)

![Yerleştirilebilir Vaka Kurulumu formları ve fark önizlemesi](docs/screenshots/case-setup.png)

![Yerleştirilebilir komut kataloğu](docs/screenshots/command-catalog.png)

![Türkçe arayüz](docs/screenshots/turkish-ui.png)

MIT lisans kosullari ve kaynak bilgileri [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) dosyasindadir. Ekran goruntuleri `scripts/capture_screenshots.py` ile gercek uygulamadan alinir.
