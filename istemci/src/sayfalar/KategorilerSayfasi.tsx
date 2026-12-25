import { useState, type FormEvent } from 'react';
import { hataMesaji, istekGonder, type Kategori } from '../api/istemci';
import { useAuth } from '../context/AuthContext';
import { useYukle } from '../hooks/useYukle';

export function KategorilerSayfasi() {
  const { token } = useAuth();

  const kategorilerDurum = useYukle<Kategori[]>(
    (signal) => istekGonder<Kategori[]>('/kategoriler', { token, signal }),
    [token],
  );

  const [ad, setAd] = useState('');
  const [tur, setTur] = useState<'gelir' | 'gider'>('gider');
  const [hata, setHata] = useState<string | null>(null);
  const [kaydediliyor, setKaydediliyor] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setHata(null);
    setKaydediliyor(true);
    try {
      await istekGonder('/kategoriler', {
        metot: 'POST',
        govde: { ad: ad.trim(), tur },
        token,
      });
      setAd('');
      kategorilerDurum.yenile();
    } catch (err: unknown) {
      setHata(hataMesaji(err, 'Kategori eklenemedi'));
    } finally {
      setKaydediliyor(false);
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
            Sistemin varsayılan kategorilerini görüntüleyin ve yeni kişisel
            kategoriler ekleyin.
          </p>
        </div>
      </div>

      <section className="kart dar-kart">
        <h2>Kişisel Kategori Ekle</h2>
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
              placeholder="ör. Spor Salonu"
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
          <button type="submit" disabled={kaydediliyor}>
            {kaydediliyor ? 'Ekleniyor...' : 'Kategori Ekle'}
          </button>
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
            {kisiseller.length === 0 ? (
              <p className="bos-durum">
                Henüz kişisel kategori eklemediniz. Yukarıdaki formdan yeni
                kategori ekleyebilirsiniz.
              </p>
            ) : (
              <ul className="kategori-liste">
                {kisiseller.map((k) => (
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
        </div>
      )}
    </div>
  );
}
