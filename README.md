# Kişisel Bütçe Takibi

IST4017 Web Programlama 2026–2027 Güz dönem projesi, Proje 5.

Kullanıcıların kendi nakit, banka ve kredi hesaplarını tanımlayıp gelir ve giderlerini kategorilere göre kaydedebildiği, kategori başına aylık bütçe sınırı koyup doluluk oranlarını ve 6 aylık nakit akışı eğilimini izleyebildiği kişisel finans web uygulamasıdır. Harcama bütçe sınırının %80'ine ulaşınca çubuk turuncuya, %100'üne ulaşınca kırmızıya döner.

Verinin tamamı kişiseldir: bir kullanıcı başka bir kullanıcının tek bir kaydını bile göremez, değiştiremez veya silemez. Yönetici rolü yalnızca varsayılan kategorileri yönetir ve anonim sistem istatistiklerini görüntüler.

| Katman | Teknoloji |
| :--- | :--- |
| Ön yüz (`istemci/`) | React 19, TypeScript 5.8, React Router 7, Vite 6, düz CSS (Flexbox & Grid) |
| Arka uç (`sunucu/`) | Python 3.12+, FastAPI, Pydantic 2 (`to_camel`), SQLAlchemy 2 (`select()`), SQLite |
| Kimlik doğrulama | `bcrypt`, `PyJWT`, OAuth2 Password akışı, `pydantic-settings` |
| Test ve dağıtım | `pytest` + `TestClient`, `tsc`, Docker Compose, Nginx, GitHub Actions |

## Deneme hesapları

| Rol | Kullanıcı adı | Şifre | Ne yapabilir? |
| :--- | :--- | :--- | :--- |
| Yönetici | `admin` | `Admin123!` | Varsayılan kategorileri yönetir, anonim sistem özetini görür |
| Kullanıcı | `ali` | `Ali123!` | Kendi hesap, kategori, işlem, bütçe ve raporlarını yönetir (3 aylık örnek veri) |
| Kullanıcı | `eren` | `Eren123!` | İkinci standart kullanıcı; sahiplik (`404`) ve rapor izolasyonu denemeleri için |

Yönetici, kullanıcıların kişisel işlemlerini ve hesaplarını göremez; bu bilinçli bir gizlilik kararıdır.

## Kurulum

Önce depoyu indirin:

```bash
git clone https://github.com/ozekeren/kisisel-butce-takibi.git
cd kisisel-butce-takibi
```

Ardından aşağıdaki iki yoldan birini seçin. İki yol da arka uç için `8000` portunu kullandığından aynı anda çalıştırmayın.

### Yol 1: Docker ile

Gereken: Docker Desktop (ya da Docker Engine ve Compose eklentisi).

1. *(İsteğe bağlı ama önerilen)* Depo kökünde rastgele bir `SECRET_KEY` içeren `.env` dosyası oluşturun.

   Windows (PowerShell):

   ```powershell
   "SECRET_KEY=$([guid]::NewGuid().ToString('N'))" | Out-File .env -Encoding ascii
   ```

   macOS / Linux:

   ```bash
   echo "SECRET_KEY=$(openssl rand -hex 32)" > .env
   ```

2. Uygulamayı başlatın. Demo tohum verisi ilk açılışta kendiliğinden yüklenir:

   ```bash
   docker compose up -d --build
   ```

3. Ön yüz <http://localhost:8080>, etkileşimli API dokümanı (Swagger) <http://localhost:8000/docs> adresinde açılır.

Durdurmak için `docker compose stop`, konteynerleri silip SQLite verisini korumak için `docker compose down`, veritabanı hacmiyle birlikte tamamen sıfırlamak için `docker compose down -v` kullanın.

### Yol 2: Python ve Node ile

Gereken: Python 3.12 veya üstü, Node.js 24 LTS (en az Node 22). İki terminal açık kalır.

**1. terminal – sunucu** (depo kökünden başlayın)

Windows (PowerShell):

```powershell
cd sunucu
python -m venv venv
.\venv\Scripts\python -m pip install -r requirements.txt
Copy-Item .env.example .env
# .env içindeki SECRET_KEY değerini en az 32 karakterlik rastgele bir anahtarla değiştirin
.\venv\Scripts\python -m app.tohum
.\venv\Scripts\python -m uvicorn app.main:app --reload
```

macOS / Linux:

```bash
cd sunucu
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
echo "SECRET_KEY=$(openssl rand -hex 32)" > .env
python -m app.tohum
uvicorn app.main:app --reload
```

API <http://localhost:8000>, etkileşimli dokümanı <http://localhost:8000/docs> adresinde açılır.

**2. terminal – istemci** (depo kökünden başlayın)

```bash
cd istemci
npm ci
npm run dev
```

Uygulama <http://localhost:5173> adresinde açılır.

`SECRET_KEY` dışındaki ortam değişkenleri isteğe bağlıdır; tamamı [`sunucu/.env.example`](sunucu/.env.example) dosyasındadır. Tohum betiği (`python -m app.tohum`) yeniden çalıştırılabilir, mevcut kayıtları çoğaltmaz.

### Sorun çıkarsa

- **`8000` portu zaten kullanımda:** Docker sürümü çalışıyorken yerel `uvicorn` başlatmaya çalışıyorsanız çakışma olur; önce `docker compose stop` ile Docker'ı durdurun.
- **`venv\Scripts` klasörü oluşmadı (Windows):** `python` komutu farklı bir dağıtımı (ör. MSYS2) açıyor olabilir. python.org sürümünün tam yoluyla oluşturun; örneğin:
  `& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -m venv venv`
- **Girişte `429` geldi:** Aynı IP'den bir dakika içinde 10'dan fazla giriş isteği gönderilmiştir (başarılı girişler de sayılır). Bir dakika bekleyin veya yanıtın `Retry-After` başlığındaki süre kadar bekleyip tekrar deneyin.
- **Docker'da yerel hesabım görünmüyor:** Docker konteyneri yerel `sunucu/butce.db` dosyasını değil, kendi kalıcı `butce_veri` hacmini kullanır ve temiz tohum hesaplarıyla (`admin`, `ali`, `eren`) başlar.

## Testler ve derleme doğrulaması

`sunucu` klasöründe arka uç testleri:

```powershell
.\venv\Scripts\python -m pytest -v
```

macOS / Linux'ta sanal ortam aktifken `pytest -v`. **33 test** vardır (auth, çift yönlü rol `403`, iki kullanıcılı sahiplik `404`, nakit bakiye `422`, hesap tekillik ve tür/açılış kilidi `409`, kişisel kategori tekillik/düzenleme/silme `409`, varsayılan kategori arşivleme/aktifleştirme ve tür kilidi, sayfalama başlıkları, aylık rapor ve 6 aylık eğilim, bütçe tekilliği `409`, `E1` hız sınırı `429` / güvenlik başlıkları / kaskad hesap silme). Testler bellek içi SQLite kullanır; yerel `butce.db` dosyasına dokunmaz.

`istemci` klasöründe tip denetimi ve üretim derlemesi:

```bash
npm run build
```

## REST Uç Noktası Özeti

Bu uçlar arka uç (`http://localhost:8000`) JSON API adresleridir; tarayıcıda açılan ekran adresleri aşağıdaki **Ön yüz rotaları** tablosundadır.

Tutarlar kuruş cinsinden tam sayıdır (`12,50 TL` → `1250`). Aylar `YYYY-AA` (`2026-12`), tarihler `YYYY-AA-GG` (`2026-12-26`) biçimindedir. Tüm JSON alanları `camelCase` döner.

| Metot ve yol | Yetki | Açıklama |
| :--- | :--- | :--- |
| `POST /auth/kayit` | Herkes | Yeni kullanıcı kaydı (`201`); kullanıcı adı alınmışsa `409` |
| `POST /auth/token` | Herkes | OAuth2 form-encoded giriş, JWT döner (`200`); yanlış bilgide `401`, hız sınırı aşımda `429` |
| `GET /auth/ben` | Girişli | Oturumdaki kullanıcının profil bilgisi |
| `DELETE /auth/ben` | Kullanıcı | Mevcut şifre onayıyla kullanıcı hesabını tüm verileriyle tek işlemde siler (`204`); yanlış şifre `401`, yönetici `403` |
| `GET, POST /hesaplar` | Kullanıcı | Hesapları güncel bakiyeyle listeler / yeni hesap ekler (`201`); aynı ad+türde `409` |
| `GET, PUT, DELETE /hesaplar/{hesap_id}` | Sahibi | Hesap detayı, güncelleme veya işlemleriyle birlikte silme (`204`); işlem geçmişi varsa tür/açılış değişikliği `409` |
| `GET, POST /kategoriler` | Kullanıcı | Aktif varsayılan + kişisel kategoriler (`?arsivli=true` kullanıcının geçmişte kullandığı arşivlileri de döner) / yeni kişisel kategori (`201`, çakışmada `409`) |
| `PUT, DELETE /kategoriler/{kategori_id}` | Sahibi | Kişisel kategori düzenle/sil (`204`); varsayılan kategori `403`, kullanımda/çakışmada `409` |
| `GET /islemler` | Kullanıcı | `baslangic`, `bitis`, `hesapId`, `kategoriId`, `tur`, `sayfa`, `boyut` filtreli liste; başlıklar: `X-Toplam-Kayit`, `X-Mevcut-Sayfa`, `X-Toplam-Sayfa` |
| `POST /islemler` | Kullanıcı | Yeni işlem (`201`); tutar `<= 0`, arşivli kategori veya nakit bakiye `< 0` ise `422`, yabancı hesap/kategori `404` |
| `GET, PUT, DELETE /islemler/{islem_id}` | Sahibi | Tek işlemi okur, günceller veya siler (`204`); nakit bakiyeyi negatife düşüren değişiklik/silme `422` |
| `GET, POST /butceler` | Kullanıcı | `?ay=` ile aylık bütçeleri listeler / yeni bütçe ekler (`201`); gelir kategorisi, arşivli kategori veya sınır `<= 0` için `422`, çift bütçe `409` |
| `GET, PUT, DELETE /butceler/{butce_id}` | Sahibi | Tek bütçeyi okur, sınırını günceller veya siler (`204`) |
| `GET /raporlar/aylik?ay=` | Kullanıcı | Seçili ayın gelir, gider, net toplamı, kategori dağılımı ve bütçe dolulukları |
| `GET /raporlar/egilim?ay=&aySayisi=` | Kullanıcı | Son `N` aylık (`2–12`, varsayılan `6`) gelir/gider/net serisi, önceki ay kıyaslaması ve hesap bazlı nakit akışı |
| `GET, POST /yonetim/kategoriler` | Yönetici | Varsayılan kategorileri (`aktif`/`arşivli`, kullanım sayısı olmadan) listeler / yeni varsayılan kategori ekler (`201`, çakışmada `409`) |
| `PUT /yonetim/kategoriler/{kategori_id}` | Yönetici | Aktif varsayılan kategorinin adını günceller (`200`, tüm kullanıcı geçmişini etkiler); tür değişikliği veya arşivli kategori düzenleme `409` |
| `DELETE /yonetim/kategoriler/{kategori_id}` | Yönetici | Varsayılan kategoriyi fiziksel silmek yerine arşivler/pasife alır (`204`, soft delete — kullanım sorgusu yapmaz, geçmiş kayıtlar korunur) |
| `PATCH /yonetim/kategoriler/{kategori_id}/aktiflestir` | Yönetici | Arşivlenmiş varsayılan kategoriyi yeniden aktifleştirir (`200`) |
| `GET /yonetim/ozet` | Yönetici | Anonim sistem sayıları, son 6 aylık işlem adetleri ve varsayılan kategori dağılımı (kişisel veri dönmez) |
| `GET /saglik` | Herkes | Sunucu sağlık kontrolü (`{"durum": "tamam"}`) |

### HTTP durum ve hata kodları

- **`401 Unauthorized`:** Token eksik, bozuk veya süresi dolmuş; girişte ya da hesap silmede şifre hatalı.
- **`403 Forbidden`:** Token geçerli ama rol/yetki yetersiz (normal kullanıcının `/yonetim/*` uçlarına veya varsayılan kategorileri değiştirme/silme işlemine erişimi; yöneticinin kişisel kullanıcı uçlarına veya `DELETE /auth/ben` ucuna erişimi).
- **`404 Not Found`:** İstenen kayıt yok **ya da başka bir kullanıcıya ait**. Başkasının kaydı için `403` yerine `404` dönülerek kayıt numaralarının varlığının sızdırılması önlenir.
- **`409 Conflict`:** Tekillik veya iş kuralı çakışması (mevcut kullanıcı adı, aynı ad ve türde ikinci hesap/kategori, aynı kategori ve ay için ikinci bütçe, işlem geçmişi olan hesabın türü/açılış bakiyesinin değiştirilmesi, işlem/bütçede kullanılan kişisel kategorinin türünün değiştirilmesi veya silinmesi, varsayılan kategorinin türünün değiştirilmesi veya arşivli varsayılan kategorinin düzenlenmesi).
- **`422 Unprocessable Entity`:** Biçim veya iş kuralı doğrulama hatası (sıfır/negatif tutar veya bütçe sınırı, geçersiz `YYYY-AA` / `YYYY-AA-GG` biçimi, gelir kategorisine bütçe ekleme, arşivlenmiş kategoriyle yeni işlem/bütçe ekleme, nakit hesap bakiyesinin negatife düşmesi, geçersiz `sayfa`/`boyut` değeri).
- **`429 Too Many Requests`:** Giriş uç noktasında (`POST /auth/token`) IP başına hız sınırı aşıldı; yanıtın `Retry-After` başlığı kaç saniye beklenmesi gerektiğini bildirir.

## Ön yüz rotaları

| Rota | Sayfa | Erişim |
| :--- | :--- | :--- |
| `/giris`, `/kayit` | Giriş ve Kayıt | Herkese açık |
| `/` | Aylık Özet (`OzetSayfasi`; yönetici doğrudan `/yonetim`’e yönlenir) | Kullanıcı |
| `/islemler`, `/islemler/yeni`, `/islemler/:id` | İşlem Listesi ve Kontrollü İşlem Formu | Kullanıcı |
| `/hesaplar`, `/hesaplar/:id` | Hesaplar, Hesap Düzenleme ve Kullanıcı Hesabını Silme | Kullanıcı |
| `/kategoriler` | Varsayılan ve Kişisel Kategoriler | Kullanıcı |
| `/butceler` | Aylık Bütçeler (`?ay=YYYY-AA`) | Kullanıcı |
| `/raporlar` | Aylık Raporlar ve 6 Aylık Eğilim Analizi (`?ay=YYYY-AA`) | Kullanıcı |
| `/yonetim` | Yönetim Genel Bakış (anonim kartlar, 6 aylık işlem grafiği, kategori dağılımı) | Yönetici |
| `/yonetim/kategoriler` | Varsayılan Kategori Yönetimi (ekle, ad düzenle, arşivle/aktifleştir, ara, tür/durum filtresi) | Yönetici |

## Ek puan maddeleri nasıl denenir?

### E1 – Güvenlik sertleştirme ve tehdit modeli

- **Hız sınırı (`429`):** Giriş ekranında (`/giris`) bir dakika içinde 10 kez hatalı giriş yapın; 11. denemede `429 Too Many Requests` ve `Retry-After` başlığı döner.
- **Güvenlik başlıkları:** `curl.exe -i http://localhost:8000/saglik` (Docker'da `http://localhost:8080/api/saglik`; macOS/Linux'ta `curl`) çalıştırarak `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy` ve `Permissions-Policy` başlıklarını görün.
- **Hesap silinince tüm verinin silinmesi:** Yeni bir test kullanıcısı kaydedip örnek hesap/işlem/bütçe ekleyin, ardından **Hesaplar** (`/hesaplar`) sayfasının altındaki **Kullanıcı Hesabını Sil** bölümünden şifre onayıyla silin (`DELETE /auth/ben` → `204`). Eski bilgilerle tekrar giriş yapılamaz (`401`) ve ilişkili tüm kayıtlar tek transaction'da silinir.
- **Kısa tehdit modeli:**

| Tehdit | Saldırı yüzeyi | Uygulanan karşı önlem | Doğrulama |
| :--- | :--- | :--- | :--- |
| Kaba kuvvet (Brute-force) parola denemesi | `POST /auth/token` | IP tabanlı kayan pencere hız sınırlama (`429` + `Retry-After`) + `bcrypt` özetleme | `test_giris_hiz_siniri_429` |
| IDOR / Kayıt varlığı taraması | `/hesaplar/{id}`, `/islemler/{id}`, `/butceler/{id}` | Veri katmanında `kullanici_id` süzgeci; yabancı kayıtta `403` yerine `404` | `tests/test_sahiplik.py` |
| Yetki yükseltme / Yönetici gizlilik ihlali | `/yonetim/*` ve kullanıcı uçları | Çift yönlü sunucu rol denetimi (`kullanici_gerekli` / `yonetici_gerekli` → `403`) | `tests/test_auth.py` |
| Clickjacking, MIME sniffing ve XSS | HTTP yanıtları ve kullanıcı metinleri | Güvenlik başlıkları ara yazılımı + React JSX kaçışlama (`dangerouslySetInnerHTML` yok) | `test_guvenlik_basliklari_tum_yanitlarda_bulunur` |
| Yetim kişisel veri kalması | Hesap silme (`DELETE /auth/ben`) | Şifre onayı + tek transaction içinde ilişkili tüm kayıtların kaskad silinmesi | `test_kullanici_hesabi_silinince_tum_verileri_silinir` |
| Gizli anahtar sızıntısı | Kaynak kodu / Git geçmişi | `SECRET_KEY` `.env` dosyasından okunur; `.env` ve `*.db` `.gitignore` ile dışlanır | `sunucu/.env.example`, `.gitignore` |

### E2 – Docker Compose ve GitHub Actions CI

- **Docker dağıtımı:** Yol 1'deki `docker compose up -d --build` komutu FastAPI arka ucunu (`sunucu`), kalıcı SQLite hacmini (`butce_veri:/veri/butce.db`) ve Nginx arkasındaki derlenmiş React uygulamasını (`istemci`) tek komutla ayağa kaldırır. `docker compose down` ardından tekrar `docker compose up -d` yapıldığında veriler kalıcı hacimde korunur.
- **GitHub Actions CI:** `main` dalına her `push` ve `pull_request` işleminde arka uç `pytest -v` ve ön yüz `npm run build` işleri otomatik çalışır: [`.github/workflows/ci.yml`](.github/workflows/ci.yml) (sonuçlar deponun **Actions** sekmesinde).

### E3 – SQL ile toplama ve bileşik kısıt

- **SQL toplama:** `GET /raporlar/aylik` ve `GET /raporlar/egilim` uçları toplamları `sunucu/app/servisler.py` içinde `func.sum(Islem.tutar_kurus)` ve `group_by(...)` ile veritabanında hesaplar.
- **Bileşik kısıt:** `butceler` tablosunda `UniqueConstraint("kullanici_id", "kategori_id", "ay")` (`uq_butceler_kullanici_kategori_ay`) tanımlıdır; aynı kategori ve ay için ikinci bütçe `409` döner (`test_cift_butce_409`).

## Klasör yapısı

```text
sunucu/
  app/
    main.py            FastAPI girişi, güvenlik/CORS ara yazılımları ve rotalar
    ayarlar.py         pydantic-settings ile .env ayarları
    veritabani.py      SQLAlchemy 2 motoru ve SQLite PRAGMA foreign_keys
    modeller.py        ORM tabloları, ilişkiler ve UniqueConstraint kısıtları
    semalar.py         Pydantic 2 girdi/çıktı modelleri (camelCase)
    guvenlik.py        bcrypt, PyJWT, rol bağımlılıkları ve giriş hız sınırlayıcı
    servisler.py       İş kuralları, sahiplik denetimi, sayfalama ve SQL sorguları
    tohum.py           İdempotent 3 aylık demo verisi
    rotalar/           HTTP uç noktaları (auth, hesaplar, kategoriler, islemler, butceler, raporlar, yonetim)
  tests/               33 pytest testi (auth, sahiplik, bütçe/rapor, işlemler, kategoriler, güvenlik)
  Dockerfile
istemci/
  src/
    api/               fetch istemcisi, tip tanımları ve sayfalı başlık okuyucu
    context/, hooks/   Oturum yönetimi (AuthContext) ve veri çekme hook'u (useYukle)
    bilesenler/        Yerlesim, KorunanRota, ButceCubugu, HataKutusu
    sayfalar/          Ekran bileşenleri (Özet, İşlemler, Hesaplar, Kategoriler, Bütçeler, Raporlar, Yönetim)
    yardimcilar/       Türkçe kuruş/TL ve tarih yardımcıları
    stiller/           Düz CSS (Flexbox & Grid)
  Dockerfile
  nginx.conf
.github/workflows/ci.yml
docker-compose.yml
```

## Bilinçli sapmalar

- **Aylık özet toplamının SQL ile hesaplanması (Z7 / E3):** Zorunlu gereksinim `Z7`, ayın işlemlerinin çekilip Python'da toplanmasını tarif eder. Bu projede `E3` ek puan maddesi gereği `GET /raporlar/aylik` toplamları doğrudan SQL `func.sum` ve `group_by` ile hesaplar; üretilen sonuç birebir aynıdır ve veritabanından daha az satır taşınır.
- **Özet (`/`) ve Raporlar (`/raporlar`) ayrımı:** Önerilen React yapısında özet ve rapor tek sayfada (`OzetSayfasi`) gösterilirken, operasyonel görünüm (`/` — anlık toplam bakiye, ay özeti, bütçe çubukları, son 5 işlem ve hesap bakiyeleri) ile analitik inceleme (`/raporlar` — dönem gezgini, önceki aya kıyas, 6 aylık düz CSS eğilim grafiği, kategori yüzdeleri ve hesap nakit akışı) iki ayrı sayfaya ayrıldı. `/` sayfasında `?ay=` seçici ve `ButceCubugu` korunduğu için PDF `5.7` kontrol noktasıyla tam uyumludur.
- **Yönetici panelinin iki sayfaya ayrılması, çift yönlü rol koruması ve arşivleme (Soft Delete):** `/yonetim/ozet` yalnızca arka uç JSON ucu olarak bırakıldı; yönetici arayüzü ayrı üst menüyle `/yonetim` (Genel Bakış) ve `/yonetim/kategoriler` (Varsayılan Kategori Yönetimi) olarak ayrıldı. Yöneticinin kişisel kullanıcı uçlarına erişimi sunucuda `403` ile kapatıldı. Ayrıca varsayılan kategorilerde fiziksel silme ve kullanım sayısı sorgulaması yerine **arşivleme (`aktif=False`, soft delete)** benimsendi: silme/arşivleme her zaman `204` ile başarılı olur, yöneticiye hiçbir kategorinin kullanıcılar tarafından kullanılıp kullanılmadığı bilgisi sızdırılmaz ve geçmiş işlem/bütçe kayıtları bozulmaz. Varsayılan kategori türü sonradan değiştirilemez (`409`); ad değişikliğinde yöneticiye tüm kullanıcıların geçmiş kayıtlarını etkileyeceğine dair açık uyarı ve onay gösterilir.
- **Ek veri tutarlılığı kuralları:** İşlem geçmişi bulunan hesapların türü ve açılış bakiyesinin değiştirilmesi (`409`), işlem/bütçede kullanılan kategorilerin türünün değiştirilmesi veya silinmesi (`409`), aynı ad ve türde ikinci hesap/kategori oluşturulması (`409`) ve `nakit` hesap bakiyesinin negatife düşmesi (`422`) sunucu tarafında engellendi.
- **Sayfalama sınır sıkıştırması (`GET /islemler`):** Geçersiz `sayfa` değerleri (`0`, `-5`, `abc`) API'de `422` döndürürken, toplam sayfayı aşan pozitif sayfa numaraları son geçerli sayfaya sıkıştırılır; toplam kayıt ve geçerli sayfa `X-Toplam-Kayit`, `X-Mevcut-Sayfa`, `X-Toplam-Sayfa` başlıklarıyla istemciye bildirilir ve URL `{ replace: true }` ile düzeltilir.

## Bilinen eksikler

Zorunlu gereksinimlerin (`Z1–Z8` ve `O1–O10`) tamamı ile `E1`, `E2` ve `E3` ek puan maddeleri yapılmıştır. Aşağıdakiler proje belgesinde isteğe bağlı olan veya kapsam dışı bırakılan özelliklerdir:

- Ek puan maddelerinden CSV dışa/içe aktarma (`E4`) ve tekrarlayan işlemler (`E5`) eklenmemiştir.
- Şifre değiştirme ve şifre sıfırlama ("şifremi unuttum") akışı yoktur.
- Tek para birimi (`TL`) desteklenir; hesaplar arası transfer ayrı bir işlem türü olarak modellenmemiştir.
- Kredi hesapları için ayrı kredi limiti veya hesap kesim tarihi takibi yoktur.
- Giriş hız sınırlayıcı bellek içi (`in-memory`) çalışır; çoklu sunucu (multi-worker) dağıtımında paylaşımlı bir depo (ör. Redis) gerektirir.
