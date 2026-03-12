# 🐄 Sığır Yemi Rasyon Optimizasyonu

Doğrusal programlama kullanarak sığır yemi rasyonlarını optimize eden, Python tabanlı bir web uygulaması. Tüm beslenme gereksinimlerini karşılarken toplam yem maliyetini minimize eder.

## Özellikler

- **Doğrusal Programlama Optimizasyonu**: PuLP kütüphanesi ile maliyet minimizasyonu
- **Çoklu İnek Tipi Desteği**: Farklı inek tipleri için optimize edilmiş yem (örn: Süt, Gebe, Besi)
- **Excel Dosyası Yükleme**: Kendi yem ve inek tipi verilerinizi yükleyin
- **Örnek Veri**: Hızlı test için örnek veri seti dahil
- **İnteraktif Görselleştirmeler**: Yem dağılımı ve maliyet analizi için grafikler
- **Sonuçları İndirme**: Sonuçları Excel veya CSV olarak indirin
- **Hata Yönetimi**: Kapsamlı doğrulama ve hata mesajları
- **Temiz Mimari**: Ayrı optimizer ve UI bileşenleri ile modüler kod yapısı
- **Modern Web Arayüzü**: Flask tabanlı, responsive web sitesi

## Gereksinimler

- Python 3.8+
- Gerekli paketler (bkz. `requirements.txt`)

## Kurulum

1. Bu depoyu klonlayın veya indirin
2. Bağımlılıkları yükleyin:
```bash
pip install -r requirements.txt
```

## Kullanım

1. Flask uygulamasını çalıştırın:
```bash
python app.py
```

2. Tarayıcınızda şu adrese gidin:
```
http://localhost:5000
```

3. **Optimizasyon** sayfasına gidin:
   - "Feed types" ve "Cow types" sayfalarına sahip bir Excel dosyası yükleyin
   - Veya "Örnek Veri Kullan" butonuna tıklayarak sağlanan verilerle test edin
   - "Optimizasyonu Çalıştır" butonuna tıklayın
   - Sonuçları görüntüleyin, grafikleri inceleyin ve verileri indirin

## Excel Dosya Formatı

### Feed Types (Yem Türleri) Sayfası
Gerekli kolonlar:
- **Feed**: Yem adı (metin)
- **Cost**: Kg başına maliyet (sayısal, pozitif)
- **Protein**: Protein içeriği (sayısal, pozitif)
- **Energy**: Enerji içeriği (sayısal, pozitif)
- **Calcium**: Kalsiyum içeriği (sayısal, pozitif)

### Cow Types (İnek Türleri) Sayfası
Gerekli kolonlar:
- **Type**: İnek tipi adı (metin)
- **ProteinNeed**: Minimum protein gereksinimi (sayısal, pozitif)
- **EnergyNeed**: Minimum enerji gereksinimi (sayısal, pozitif)
- **CalciumNeed**: Minimum kalsiyum gereksinimi (sayısal, pozitif)
- **TotalFeedKG**: Hayvan başına günlük toplam yem miktarı (kg) (sayısal, pozitif)
- **Count**: Bu tipteki hayvan sayısı (tam sayı, pozitif)

## Proje Yapısı

```
optimizasyon/
├── src/
│   └── optimizer.py      # Doğrusal programlama modeli
├── templates/
│   ├── index.html        # Ana sayfa
│   └── optimization.html # Optimizasyon sayfası
├── static/
│   ├── style.css         # CSS stilleri
│   └── app.js            # JavaScript kodu
├── app.py                # Flask web uygulaması
├── requirements.txt      # Python bağımlılıkları
├── sample_data.xlsx      # Örnek Excel dosyası
└── README.md             # Bu dosya
```

## Nasıl Çalışır

1. **Karar Değişkenleri**: Her inek tipi için yem türü miktarları (kg/gün/hayvan)
2. **Amaç Fonksiyonu**: Tüm sürü için toplam günlük maliyeti minimize et
3. **Kısıtlamalar**:
   - İnek tipi başına toplam yem miktarı (eşitlik kısıtı)
   - Minimum protein gereksinimi (eşitsizlik kısıtı)
   - Minimum enerji gereksinimi (eşitsizlik kısıtı)
   - Minimum kalsiyum gereksinimi (eşitsizlik kısıtı)

## API Endpoints

- `GET /` - Ana sayfa
- `GET /optimization` - Optimizasyon sayfası
- `GET /api/sample-data` - Örnek veriyi döndür
- `POST /api/upload` - Excel dosyası yükle
- `POST /api/optimize` - Optimizasyon çalıştır
- `POST /api/export` - Sonuçları Excel olarak indir

## Notlar

- Tüm beslenme değerleri tutarlı birimlerde olmalıdır
- Maliyet aynı para biriminde olmalıdır
- Tüm sayısal değerler pozitif olmalıdır
- Optimizasyon doğrusal programlama kullanır, bu nedenle tüm kısıtlamalar doğrusal olmalıdır

## Lisans

Bu proje eğitim ve pratik kullanım için sağlanmıştır.
