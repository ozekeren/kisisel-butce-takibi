import { Link, useSearchParams } from 'react-router';
import { istekGonder, type AylikRapor } from '../api/istemci';
import { ButceCubugu } from '../bilesenler/ButceCubugu';
import { useAuth } from '../context/AuthContext';
import { useYukle } from '../hooks/useYukle';
import { buAy, tlBicimle } from '../yardimcilar/para';

export function OzetSayfasi() {
  const { token } = useAuth();
  const [parametreler, setParametreler] = useSearchParams();
  const ay = parametreler.get('ay') ?? buAy();

  const { veri, yukleniyor, hata } = useYukle<AylikRapor>(
    (signal) => {
      const sorgu = new URLSearchParams({ ay }).toString();
      return istekGonder<AylikRapor>(`/raporlar/aylik?${sorgu}`, {
        token,
        signal,
      });
    },
    [token, ay],
  );

  return (
    <div className="sayfa-yigin">
      <div className="sayfa-baslik">
        <div>
          <h1>Aylık Özet</h1>
          <p className="alt-metin">
            Seçili aydaki gelir, gider ve bütçe doluluk durumunuz.
          </p>
        </div>

        <div className="baslik-eylemler">
          <label className="yatay-etiket">
            Ay Seçin:
            <input
              type="month"
              value={ay}
              onChange={(e) => {
                if (e.target.value) {
                  setParametreler({ ay: e.target.value });
                }
              }}
            />
          </label>
          <Link to="/islemler/yeni" className="dugme-link">
            + Yeni İşlem
          </Link>
        </div>
      </div>

      {yukleniyor && <p className="bilgi-kutu">Aylık özet yükleniyor...</p>}
      {hata && (
        <p className="hata-kutu" role="alert">
          {hata}
        </p>
      )}

      {!yukleniyor && !hata && veri && (
        <>
          <div className="ozet-izgara">
            <article className="kart ozet-kart gelir-kenar">
              <span className="ozet-etiket">Toplam Gelir</span>
              <strong className="ozet-deger gelir-renk">
                {tlBicimle(veri.toplamGelirKurus)}
              </strong>
            </article>
            <article className="kart ozet-kart gider-kenar">
              <span className="ozet-etiket">Toplam Gider</span>
              <strong className="ozet-deger gider-renk">
                {tlBicimle(veri.toplamGiderKurus)}
              </strong>
            </article>
            <article className="kart ozet-kart net-kenar">
              <span className="ozet-etiket">Net Durum</span>
              <strong className="ozet-deger">
                {tlBicimle(veri.netKurus)}
              </strong>
            </article>
          </div>

          <section className="kart">
            <div className="kart-baslik">
              <h2>Bütçe Doluluk Durumu ({veri.ay})</h2>
              <Link to="/butceler" className="kucuk-link">
                Bütçeleri Yönet
              </Link>
            </div>
            {veri.butceDurumlari.length === 0 ? (
              <p className="bos-durum">
                Bu ay için henüz bütçe sınırı tanımlanmadı.
              </p>
            ) : (
              <div className="butce-liste">
                {veri.butceDurumlari.map((b) => (
                  <ButceCubugu
                    key={b.butceId}
                    kategoriAdi={b.kategoriAdi}
                    harcanan={b.harcananKurus}
                    sinir={b.sinirKurus}
                  />
                ))}
              </div>
            )}
          </section>

          <section className="kart">
            <h2>Kategori Dağılımı</h2>
            {veri.kategoriHarcamalari.length === 0 ? (
              <p className="bos-durum">
                Bu ay için kayıtlı gelir veya gider işlemi bulunmuyor.
              </p>
            ) : (
              <div className="tablo-kapsayici">
                <table className="tablo">
                  <thead>
                    <tr>
                      <th>Kategori</th>
                      <th>Tür</th>
                      <th className="saga-hizali">Toplam</th>
                    </tr>
                  </thead>
                  <tbody>
                    {veri.kategoriHarcamalari.map((k) => (
                      <tr key={k.kategoriId}>
                        <td>{k.kategoriAdi}</td>
                        <td>
                          <span className={`tur-etiket ${k.tur}`}>
                            {k.tur === 'gelir' ? 'Gelir' : 'Gider'}
                          </span>
                        </td>
                        <td className="saga-hizali">
                          {tlBicimle(k.toplamKurus)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
