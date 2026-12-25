import { useEffect, useRef, useState, type FormEvent } from 'react';
import { useSearchParams } from 'react-router';
import { hataMesaji, istekGonder, type Kategori } from '../api/istemci';
import { useAuth } from '../context/AuthContext';
import { useYukle } from '../hooks/useYukle';

export function YonetimKategorilerSayfasi() {
  const { token } = useAuth();
  const [searchParams] = useSearchParams();
  const adInputRef = useRef<HTMLInputElement | null>(null);

  const kategorilerDurum = useYukle<Kategori[]>(
    (signal) =>
      istekGonder<Kategori[]>('/yonetim/kategoriler', { token, signal }),
    [token],
  );

  const [ad, setAd] = useState('');
  const [tur, setTur] = useState<'gelir' | 'gider'>('gider');
  const [duzenlenenId, setDuzenlenenId] = useState<number | null>(null);
  const [hata, setHata] = useState<string | null>(null);
  const [listeHata, setListeHata] = useState<string | null>(null);
  const [kaydediliyor, setKaydediliyor] = useState(false);

  // Arama ve tür filtresi
  const [arama, setArama] = useState('');
  const [turFiltre, setTurFiltre] = useState<'tumu' | 'gelir' | 'gider'>(
    'tumu',
  );

  useEffect(() => {
    if (searchParams.get('yeni') === '1') {
      adInputRef.current?.focus();
    }
  }, [searchParams]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setHata(null);
    setListeHata(null);
    setKaydediliyor(true);
    try {
      const govde = { ad: ad.trim(), tur };
      if (duzenlenenId !== null) {
        await istekGonder(`/yonetim/kategoriler/${duzenlenenId}`, {
          metot: 'PUT',
          govde,
          token,
        });
      } else {
        await istekGonder('/yonetim/kategoriler', {
          metot: 'POST',
          govde,
          token,
        });
      }
      setAd('');
      setDuzenlenenId(null);
      kategorilerDurum.yenile();
    } catch (err: unknown) {
      setHata(hataMesaji(err, 'İşlem başarısız'));
    } finally {
      setKaydediliyor(false);
    }
  }

  async function kategoriSil(kategori: Kategori) {
    if (
      !window.confirm(
        `"${kategori.ad}" varsayılan kategorisini silmek istediğinize emin misiniz?`,
      )
    ) {
      return;
    }
    setListeHata(null);
    try {
      await istekGonder(`/yonetim/kategoriler/${kategori.id}`, {
        metot: 'DELETE',
        token,
      });
      if (duzenlenenId === kategori.id) {
        setDuzenlenenId(null);
        setAd('');
      }
      kategorilerDurum.yenile();
    } catch (err: unknown) {
      setListeHata(hataMesaji(err, 'Kategori silinemedi'));
    }
  }

  const aramaKucuk = arama.trim().toLocaleLowerCase('tr-TR');
  const filtrelenmis = (kategorilerDurum.veri ?? []).filter((k) => {
    if (turFiltre !== 'tumu' && k.tur !== turFiltre) return false;
    if (aramaKucuk && !k.ad.toLocaleLowerCase('tr-TR').includes(aramaKucuk)) {
      return false;
    }
    return true;
  });

  return (
    <div className="sayfa-yigin">
      <div className="sayfa-baslik">
        <div>
          <h1>Kategori Yönetimi</h1>
          <p className="alt-metin">
            Tüm kullanıcıların erişebildiği varsayılan gelir ve gider
            kategorilerini ekleyin, düzenleyin veya silin.
          </p>
        </div>
      </div>

      <div className="iki-sutun">
        <section className="kart">
          <h2>
            {duzenlenenId !== null
              ? 'Varsayılan Kategoriyi Düzenle'
              : 'Yeni Varsayılan Kategori'}
          </h2>
          {hata && (
            <p className="hata-kutu" role="alert">
              {hata}
            </p>
          )}
          <form onSubmit={handleSubmit} className="form-dikey">
            <label>
              Kategori Adı
              <input
                ref={adInputRef}
                type="text"
                value={ad}
                onChange={(e) => setAd(e.target.value)}
                required
                placeholder="ör. Sağlık"
              />
            </label>
            <label>
              Tür
              <select
                value={tur}
                onChange={(e) => setTur(e.target.value as 'gelir' | 'gider')}
              >
                <option value="gider">Gider</option>
                <option value="gelir">Gelir</option>
              </select>
            </label>
            <div className="satir-eylemler">
              <button type="submit" disabled={kaydediliyor}>
                {kaydediliyor
                  ? 'Kaydediliyor...'
                  : duzenlenenId !== null
                    ? 'Güncelle'
                    : 'Ekle'}
              </button>
              {duzenlenenId !== null && (
                <button
                  type="button"
                  className="ikincil-dugme"
                  onClick={() => {
                    setDuzenlenenId(null);
                    setAd('');
                    setHata(null);
                  }}
                >
                  İptal
                </button>
              )}
            </div>
          </form>
        </section>

        <section className="kart">
          <h2>Varsayılan Kategoriler</h2>

          <div className="yonetim-filtre">
            <label>
              Kategori Ara
              <input
                type="search"
                value={arama}
                onChange={(e) => setArama(e.target.value)}
                placeholder="Ad ile ara..."
              />
            </label>
            <label>
              Tür Filtresi
              <select
                value={turFiltre}
                onChange={(e) =>
                  setTurFiltre(e.target.value as 'tumu' | 'gelir' | 'gider')
                }
              >
                <option value="tumu">Tümü</option>
                <option value="gelir">Gelir</option>
                <option value="gider">Gider</option>
              </select>
            </label>
          </div>

          {listeHata && (
            <p className="hata-kutu" role="alert">
              {listeHata}
            </p>
          )}
          {kategorilerDurum.yukleniyor && (
            <p className="bilgi-kutu">Kategoriler yükleniyor...</p>
          )}
          {kategorilerDurum.hata && (
            <p className="hata-kutu" role="alert">
              {kategorilerDurum.hata}
            </p>
          )}

          {!kategorilerDurum.yukleniyor && !kategorilerDurum.hata && (
            <>
              {filtrelenmis.length === 0 ? (
                <p className="bos-durum">
                  Arama veya filtre ölçütüne uygun varsayılan kategori
                  bulunamadı.
                </p>
              ) : (
                <div className="tablo-kapsayici">
                  <table className="tablo">
                    <thead>
                      <tr>
                        <th>Ad</th>
                        <th>Tür</th>
                        <th className="saga-hizali">İşlem</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filtrelenmis.map((k) => (
                        <tr key={k.id}>
                          <td>{k.ad}</td>
                          <td>
                            <span className={`tur-etiket ${k.tur}`}>
                              {k.tur === 'gelir' ? 'Gelir' : 'Gider'}
                            </span>
                          </td>
                          <td className="saga-hizali">
                            <div className="satir-eylemler">
                              <button
                                type="button"
                                className="ikincil-dugme"
                                onClick={() => {
                                  setDuzenlenenId(k.id);
                                  setAd(k.ad);
                                  setTur(k.tur);
                                  setHata(null);
                                  adInputRef.current?.focus();
                                }}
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
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </>
          )}
        </section>
      </div>
    </div>
  );
}
