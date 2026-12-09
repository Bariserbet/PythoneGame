# Gölge oyunu

Gölge oyunu, Python ve Pygame ile oynanan 10 bölümlük bir platform oyunudur.

Platformlar arasında ilerle, basınç düğmesiyle çıkış kapısını aç ve seni gecikmeli takip eden gölgelerden kaç. Başarılı bir parry, karakteri yukarı fırlatır ve havada kısa süreliğine dash kullanmanı sağlar. Açık kapıya girdiğinde sıradaki bölüm otomatik başlar.

## Kurulum ve çalıştırma

Windows’ta `BASLAT.bat` ile oyunu açabilirsin. Elle kurulum için Python 3 ve Pygame gerekir. Windows'ta terminali `main.py` ve `requirements.txt` dosyalarının bulunduğu klasörde aç:

```powershell
py -m pip install -r requirements.txt
py main.py
```

Windows dışında veya sisteminde `py` komutu yoksa aynı komutlarda `python3` ya da `python` kullan. Ana menüde **Oyna** dediğinde bölümler ilk kez hazırlanırken kısa bir yükleme ekranı görünür.

## Kontroller

| Tuş | İşlev |
| --- | --- |
| `A` / `D` veya `←` / `→` | Hareket et |
| `Z` | Zıpla veya açık eğitim videosunu geç |
| `X` | Parry yap |
| `C` | Başarılı parry sonrasında havada dash yap |
| `R` | Bulunduğun bölümü yeniden başlat |
| `Esc` | Oyunu duraklat veya kaldığın yerden devam et |

## Oyun özellikleri

- 10 bölüm, basınç düğmeleri, parry bombaları ve otomatik bölüm geçişleri.
- Oyuncunun hareketlerini gecikmeli izleyen gölgeler ve başarılı parry sırasında çıkan beyaz şok dalgası.
- Oyun içinde açılan, atlanabilir eğitim videoları.
- Menü ve oyun müzikleri. Ses seviyesi ana menüden veya duraklatma ekranından değiştirilebilir ve kaydedilir.

## Proje yapısı

| Yol | İçerik |
| --- | --- |
| `main.py` | Oyunun giriş noktası |
| `engine/` | Oyun döngüsü ve görüntü ayarları |
| `entities/` | Oyuncu, hareket ve gölge davranışları |
| `scenes/` | Bölüm verileri, menüler ve eğitim pencereleri |
| `systems/` | Varlık yükleme ve ses yönetimi |
| `assets_original/` | Oyun görselleri, müzikler ve eğitim klipleri |
