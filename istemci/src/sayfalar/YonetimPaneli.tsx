import { useState, type FormEvent } from 'react';
import {
  istekGonder,
  type Kategori,
  type YonetimOzet,
} from '../api/istemci';
import { useAuth } from '../context/AuthContext';
import { useYukle } from '../hooks/useYukle';

export function YonetimPaneli() {
  const { token } = useAuth();

  const ozetDurum = useYukle<YonetimOzet>(
    (signal) => istekGonder<YonetimOzet>('/yonetim/ozet', { token, signal }),
    [token],
  );
  const kategorilerDurum = useYukle<Kategori[]>(
    (signal) =>
      istekGonder<Kategori[]>('/yonetim/kategoriler', { token, signal }),
    [token],
  );

  const [ad, setAd] = useState('');
  const [tur, setTur] = useState<'gelir' | 'gider'>('gider');
  const [duzenlenenId, setDuzenlenenId] = useState<number | null>(null);
  const [hata, setHata] = useState<string | null>(null);
  const [kaydediliyor, setKaydediliyor] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setHata(null);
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
      ozetDurum.yenile();
    } catch (err: unknown) {
      setHata(err instanceof Error ? err.message : 'İşlem başarısız');
    } finally {
      setKaydediliyor(false);
    }
  }

  return (
    <div className="sayfa-yigin">
      <div className="sayfa-baslik">
        <div>
          <h1>Yönetim Paneli</h1>
          <p className="alt-metin">
            Varsayılan kategorileri yönetin ve anonim sistem istatistiklerini
            izleyin. Gizlilik gereği kullanıcı işlemleri gösterilmez.
          </p>
        </div>
      </div>

      {ozetDurum.yukleniyor && <p className="bilgi-kutu">Özet yükleniyor...</p>}
      {ozetDurum.hata && (
        <p className="hata-kutu" role="alert">
          {ozetDurum.hata}
        </p>
      )}
      {ozetDurum.veri && (
        <div className="ozet-izgara">
          <article className="kart ozet-kart">
            <span className="ozet-etiket">Toplam Kullanıcı</span>
            <strong className="ozet-deger">
              {ozetDurum.veri.toplamKullanici}
            </strong>
          </article>
          <article className="kart ozet-kart">
            <span className="ozet-etiket">Toplam Hesap</span>
            <strong className="ozet-deger">
              {ozetDurum.veri.toplamHesap}
            </strong>
          </article>
          <article className="kart ozet-kart">
            <span className="ozet-etiket">Toplam İşlem</span>
            <strong className="ozet-deger">
              {ozetDurum.veri.toplamIslem}
            </strong>
          </article>
        </div>
      )}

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
          {kategorilerDurum.yukleniyor && (
            <p className="bilgi-kutu">Kategoriler yükleniyor...</p>
          )}
          {kategorilerDurum.veri && (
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
                  {kategorilerDurum.veri.map((k) => (
                    <tr key={k.id}>
                      <td>{k.ad}</td>
                      <td>
                        <span className={`tur-etiket ${k.tur}`}>
                          {k.tur === 'gelir' ? 'Gelir' : 'Gider'}
                        </span>
                      </td>
                      <td className="saga-hizali">
                        <button
                          type="button"
                          className="ikincil-dugme"
                          onClick={() => {
                            setDuzenlenenId(k.id);
                            setAd(k.ad);
                            setTur(k.tur);
                          }}
                        >
                          Düzenle
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
