# Kişisel Bütçe Takibi (IST4017 — Proje 5)

Kullanıcıların kendi nakit/banka/kredi hesaplarını tanımlayıp gelir ve giderlerini kategorilere göre takip edebildiği, kategori başına aylık bütçe sınırı koyup doluluk oranlarını izleyebildiği kişisel finans web uygulamasıdır.

Verinin tamamı kişiseldir: bir kullanıcı başka bir kullanıcının tek bir kaydını bile göremez, değiştiremez veya silemez (tüm yabancı erişimler bilgi sızdırmamak için `404` döndürür). Yönetici rolü yalnızca varsayılan kategorileri yönetir ve anonim sistem istatistiklerini görüntüler.

## Teknoloji Yığını ve Araç Sürümleri

- **Ön yüz:** React 19, TypeScript 5.8, Vite 6, `react-router` 7, düz CSS (Flexbox & Grid)
- **Arka uç:** Python 3.12+, FastAPI, Pydantic 2 (`to_camel`), SQLAlchemy 2 (`select()`), SQLite
- **Kimlik doğrulama:** `bcrypt`, `PyJWT`, OAuth2 Password akışı, `pydantic-settings`
- **Test:** `pytest` + FastAPI `TestClient`, `npx tsc --noEmit`
- **Çalışma ortamı:** Node.js 24 LTS (en az 22), npm, Python `venv`

## Kurulum

### 1. Arka Uç (`sunucu/`)

```powershell
cd sunucu
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

`.env` dosyasındaki `SECRET_KEY` değerini en az 32 karakterlik rastgele bir anahtarla değiştirin.

### 2. Tohum Verisi Yükleme

```powershell
# sunucu/ dizininde, sanal ortam aktifken:
python -m app.tohum
```

### 3. Ön Yüz (`istemci/`)

```powershell
cd istemci
npm install
```

## Çalıştırma

İki ayrı terminalde arka ucu ve ön yüzü başlatın:

```powershell
# Terminal 1 — Arka uç (http://localhost:8000, Swagger: http://localhost:8000/docs)
cd sunucu
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

```powershell
# Terminal 2 — Ön yüz (http://localhost:5173)
cd istemci
npm run dev
```

## Testler ve Derleme Doğrulaması

```powershell
# Arka uç testleri (30 test: auth, çift yönlü rol 403, 2 kullanıcılı sahiplik 404, bakiye/nakit 422, hesap tekillik ve tür/açılış kilidi 409, kategori tekillik/düzenleme/silme 409, sayfalama başlıkları, rapor/eğilim, bütçe)
cd sunucu
.\venv\Scripts\Activate.ps1
pytest -v
```

```powershell
# Ön yüz tip kontrolü ve üretim derlemesi
cd istemci
npx tsc --noEmit
npm run build
```

## Deneme Hesapları (`python -m app.tohum`)

| Rol | Kullanıcı Adı | Şifre | Açıklama |
| :--- | :--- | :--- | :--- |
| `yonetici` | `admin` | `Admin123!` | Varsayılan kategorileri yönetir, anonim özeti görür |
| `kullanici` | `ayse` | `Ayse123!` | Örnek hesaplar, işlemler ve %85 (turuncu) / %105 (kırmızı) bütçe çubukları |
| `kullanici` | `mehmet` | `Mehmet123!` | İkinci kullanıcı — sahiplik ve rapor izolasyonunu test etmek için |

## REST Uç Noktası Özeti

| Metot | Yol | Erişim | Açıklama |
| :--- | :--- | :--- | :--- |
| `POST` | `/auth/kayit` | Herkes | Yeni kullanıcı kaydı (`201`) |
| `POST` | `/auth/token` | Herkes | OAuth2 form-encoded giriş (`200`) |
| `GET` | `/auth/ben` | Girişli | Aktif kullanıcı profili |
| `GET/POST` | `/hesaplar` | Kullanıcı | Kendi hesapları (güncel bakiyeli) / hesap ekle (`409` aynı ad+tür) |
| `GET/PUT/DELETE` | `/hesaplar/{hesap_id}` | Sahibi | Hesap detay/güncelle/sil (`404` başkası) |
| `GET/POST` | `/kategoriler` | Kullanıcı | Varsayılan + kişisel kategoriler / özel kategori ekle (`409` aynı ad+tür) |
| `PUT/DELETE` | `/kategoriler/{kategori_id}` | Sahibi | Kişisel kategori düzenle/sil (`403` varsayılan, `404` başkası, `409` kullanımda/çakışma) |
| `GET/POST` | `/islemler` | Kullanıcı | Filtreli & sayfalı liste (`X-Toplam-Kayit`, `X-Mevcut-Sayfa`, `X-Toplam-Sayfa`) / işlem ekle (`422`/`404`) |
| `GET/PUT/DELETE` | `/islemler/{islem_id}` | Sahibi | İşlem detay/güncelle/sil (`404` başkası) |
| `GET/POST` | `/butceler` | Kullanıcı | Aylık bütçe listele / ekle (`409` çift bütçe) |
| `GET/PUT/DELETE` | `/butceler/{butce_id}` | Sahibi | Bütçe detay/güncelle/sil (`404` başkası) |
| `GET` | `/raporlar/aylik?ay=YYYY-AA` | Kullanıcı | Aylık gelir/gider/net, kategori dağılımı ve bütçe doluluğu |
| `GET` | `/raporlar/egilim?ay=YYYY-AA&aySayisi=6` | Kullanıcı | Son `N` aylık gelir/gider eğilimi, önceki ay kıyaslaması ve hesap bazlı nakit akışı |
| `GET/POST/PUT/DELETE` | `/yonetim/kategoriler` | Yönetici | Varsayılan kategori yönetimi (`403` normal kullanıcı; kullanımdaki kategori silinemez `409`) |
| `GET` | `/yonetim/ozet` | Yönetici | Anonim sistem özeti, son 6 aylık işlem adetleri ve varsayılan kategori dağılımı (kişisel veri dönmez) |

*(Not: Rol ayrımı çift yönlüdür — yönetici hesabı kişisel kullanıcı uç noktalarına erişmeye çalışırsa `403`, normal kullanıcı yönetim uç noktalarına erişmeye çalışırsa `403` döner.)*

## Ön Yüz Rotaları

| Rota | Sayfa | Erişim |
| :--- | :--- | :--- |
| `/giris`, `/kayit` | Giriş ve Kayıt | Herkese açık |
| `/` | Aylık Özet (`OzetSayfasi`; yönetici doğrudan `/yonetim`’e yönlenir) | Kullanıcı |
| `/islemler`, `/islemler/yeni`, `/islemler/:id` | İşlem Listesi ve Formu | Kullanıcı |
| `/hesaplar`, `/hesaplar/:id` | Hesaplar ve Hesap Düzenleme | Kullanıcı |
| `/kategoriler` | Varsayılan ve Kişisel Kategoriler | Kullanıcı |
| `/butceler` | Aylık Bütçeler (`?ay=YYYY-AA`) | Kullanıcı |
| `/raporlar` | Aylık Raporlar ve 6 Aylık Eğilim Analizi (`?ay=YYYY-AA`) | Kullanıcı |
| `/yonetim` | Yönetim Genel Bakış (istatistik kartları, 6 aylık işlem grafiği, kategori dağılımı) | Yönetici |
| `/yonetim/kategoriler` | Varsayılan Kategori Yönetimi (ekle, düzenle, sil, ara, tür filtresi) | Yönetici |

## Ek Puan Özelliği (E3: SQL ile Toplama ve Bileşik Kısıt)

- **SQL Toplama:** `GET /raporlar/aylik` uç noktası `sunucu/app/servisler.py` içinde `func.sum(Islem.tutar_kurus)` ve `group_by(...)` ile tek SQL sorgusunda kategori bazlı toplamları hesaplar.
- **Veritabanı Düzeyi Bileşik Kısıt:** `butceler` tablosunda `UniqueConstraint("kullanici_id", "kategori_id", "ay")` tanımlıdır; eşzamanlı isteklerde oluşan `IntegrityError` yakalanıp `409` döndürülür.
- **Nasıl Denenir?** `pytest -v` komutundaki `test_cift_butce_409` ve `test_aylik_rapor_kullanicilari_izole_eder_ve_dogru_toplar` testleri çalıştırılarak veya arayüzde aynı kategori ve ay için iki kez bütçe tanımlamaya çalışılarak doğrulanabilir.

## Bilinen Eksikler

- CSV içe/dışa aktarma (E4), tekrarlayan işlemler (E5) ve Docker Compose dağıtımı (E2) henüz eklenmemiştir; ilerleyen aşamalarda genişletilebilir.
