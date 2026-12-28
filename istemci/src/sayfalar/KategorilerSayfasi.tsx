import { useRef, useState, type FormEvent } from 'react';
import { hataMesaji, istekGonder, type Kategori } from '../api/istemci';
import { HataKutusu } from '../bilesenler/HataKutusu';
import { useAuth } from '../context/AuthContext';
import { useYukle } from '../hooks/useYukle';

export function KategorilerSayfasi() {
  const { token } = useAuth();
  const adInputRef = useRef<HTMLInputElement | null>(null);

  const kategorilerDurum = useYukle<Kategori[]>(
    (signal) => istekGonder<Kategori[]>('/kategoriler', { token, signal }),
    [token],
  );

  const [ad, setAd] = useState('');
  const [tur, setTur] = useState<'gelir' | 'gider'>('gider');
  const [duzenlenen, setDuzenlenen] = useState<Kategori | null>(null);
  const [hata, setHata] = useState<string | null>(null);
  const [listeHata, setListeHata] = useState<string | null>(null);
  const [kaydediliyor, setKaydediliyor] = useState(false);

  const turKilitli = (duzenlenen?.kullanimSayisi ?? 0) > 0;

  function duzenlemeBaslat(kategori: Kategori) {
    setDuzenlenen(kategori);
    setAd(kategori.ad);
    setTur(kategori.tur);
    setHata(null);
    setListeHata(null);
    adInputRef.current?.focus();
  }

  function duzenlemeIptal() {
    setDuzenlenen(null);
    setAd('');
    setTur('gider');
    setHata(null);
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setHata(null);
    setListeHata(null);

    const temizAd = ad.trim();
    if (!temizAd) {
      setHata('Kategori adı boş olamaz.');
      return;
    }

    const gonderilecekTur = turKilitli && duzenlenen ? duzenlenen.tur : tur;
    setKaydediliyor(true);
    try {
      if (duzenlenen) {
        await istekGonder(`/kategoriler/${duzenlenen.id}`, {
          metot: 'PUT',
          govde: { ad: temizAd, tur: gonderilecekTur },
          token,
        });
        duzenlemeIptal();
      } else {
        await istekGonder('/kategoriler', {
          metot: 'POST',
          govde: { ad: temizAd, tur },
          token,
        });
        setAd('');
      }
      kategorilerDurum.yenile();
    } catch (err: unknown) {
      setHata(hataMesaji(err, 'Kategori kaydedilemedi'));
    } finally {
      setKaydediliyor(false);
    }
  }

  async function kategoriSil(kategori: Kategori) {
    if (
      !window.confirm(
        `"${kategori.ad}" kişisel kategorisini silmek istediğinize emin misiniz?`,
      )
    ) {
      return;
    }
    setListeHata(null);
    try {
      await istekGonder(`/kategoriler/${kategori.id}`, {
        metot: 'DELETE',
        token,
      });
      if (duzenlenen?.id === kategori.id) {
        duzenlemeIptal();
      }
      kategorilerDurum.yenile();
    } catch (err: unknown) {
      setListeHata(hataMesaji(err, 'Kategori silinemedi'));
    }
  }

  const tumKategoriler = kategorilerDurum.veri ?? [];
  const varsayilanlar = tumKategoriler.filter((k) => k.varsayilan);
  const kisiseller = tumKategoriler.filter((k) => !k.varsayilan);

  return (
    <div className="sayfa-yigin">
      <div className="sayfa-baslik">
        <div>
          <h1>Kategoriler</h1>
          <p className="alt-metin">
            Sistem varsayılan kategorilerini görüntüleyin ve kişisel
            kategorilerinizi yönetin.
          </p>
        </div>
      </div>

      <section className="kart dar-kart">
        <h2>
          {duzenlenen ? 'Kişisel Kategoriyi Düzenle' : 'Kişisel Kategori Ekle'}
        </h2>
        <HataKutusu mesaj={hata} onKapat={() => setHata(null)} />
        <form onSubmit={handleSubmit} className="form-dikey">
          <label>
            Kategori Adı
            <input
              ref={adInputRef}
              type="text"
              value={ad}
              onChange={(e) => {
                setAd(e.target.value);
                setHata(null);
                setListeHata(null);
              }}
              required
              placeholder="ör. Spor Salonu"
            />
          </label>
          <label>
            Tür
            <select
              value={tur}
              onChange={(e) => {
                setTur(e.target.value as 'gelir' | 'gider');
                setHata(null);
                setListeHata(null);
              }}
              disabled={turKilitli}
            >
              <option value="gider">Gider</option>
              <option value="gelir">Gelir</option>
            </select>
            {turKilitli && (
              <span className="alt-metin">
                Bu kategoriye ait bir işlem geçmişi veya bütçe sınırı bulunduğu için türü
                değiştirilemez.
              </span>
            )}
          </label>
          <div className="satir-eylemler">
            <button type="submit" disabled={kaydediliyor}>
              {kaydediliyor
                ? 'Kaydediliyor...'
                : duzenlenen
                  ? 'Değişiklikleri Kaydet'
                  : 'Kategori Ekle'}
            </button>
            {duzenlenen && (
              <button
                type="button"
                className="ikincil-dugme"
                onClick={duzenlemeIptal}
              >
                İptal
              </button>
            )}
          </div>
        </form>
      </section>

      {kategorilerDurum.yukleniyor && (
        <p className="bilgi-kutu">Kategoriler yükleniyor...</p>
      )}
      {kategorilerDurum.hata && (
        <p className="hata-kutu" role="alert">
          {kategorilerDurum.hata}
        </p>
      )}

      {!kategorilerDurum.yukleniyor && !kategorilerDurum.hata && (
        <div className="iki-sutun">
          <section className="kart">
            <h2>Varsayılan Kategoriler</h2>
            {varsayilanlar.length === 0 ? (
              <p className="bos-durum">Varsayılan kategori bulunmuyor.</p>
            ) : (
              <ul className="kategori-liste">
                {varsayilanlar.map((k) => (
                  <li key={k.id} className="kategori-satir">
                    <span>{k.ad}</span>
                    <span className={`tur-etiket ${k.tur}`}>
                      {k.tur === 'gelir' ? 'Gelir' : 'Gider'}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="kart">
            <h2>Kişisel Kategoriler</h2>
            <HataKutusu mesaj={listeHata} onKapat={() => setListeHata(null)} />
            {kisiseller.length === 0 ? (
              <p className="bos-durum">
                Henüz kişisel kategori eklemediniz. Yukarıdaki formdan yeni
                kategori ekleyebilirsiniz.
              </p>
            ) : (
              <ul className="kategori-liste">
                {kisiseller.map((k) => (
                  <li key={k.id} className="kategori-satir">
                    <div className="satir-eylemler">
                      <span>{k.ad}</span>
                      <span className={`tur-etiket ${k.tur}`}>
                        {k.tur === 'gelir' ? 'Gelir' : 'Gider'}
                      </span>
                    </div>
                    <div className="satir-eylemler">
                      <button
                        type="button"
                        className="ikincil-dugme"
                        onClick={() => duzenlemeBaslat(k)}
                      >
                        Düzenle
                      </button>
                      <button
                        type="button"
                        className="tehlike-dugme"
                        onClick={() => void kategoriSil(k)}
                      >
                        Sil
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
