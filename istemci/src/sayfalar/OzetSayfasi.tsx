import { Link, useSearchParams } from 'react-router';
import {
  istekGonder,
  type AylikRapor,
  type Islem,
} from '../api/istemci';
import { ButceCubugu } from '../bilesenler/ButceCubugu';
import { useAuth } from '../context/AuthContext';
import { useYukle } from '../hooks/useYukle';
import { buAy, tlBicimle } from '../yardimcilar/para';

const OZET_ISLEM_SAYISI = 5;

function aySonGunu(ay: string): string {
  const [yilStr, ayStr] = ay.split('-');
  const yil = Number(yilStr);
  const ayNo = Number(ayStr);
  if (
    !Number.isInteger(yil) ||
    !Number.isInteger(ayNo) ||
    ayNo < 1 ||
    ayNo > 12
  ) {
    return `${ay}-28`;
  }
  const sonGun = new Date(yil, ayNo, 0).getDate();
  return `${ay}-${String(sonGun).padStart(2, '0')}`;
}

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

  const sonIslemlerDurum = useYukle<Islem[]>(
    (signal) => {
      const sorgu = new URLSearchParams({
        baslangic: `${ay}-01`,
        bitis: aySonGunu(ay),
        sayfa: '1',
        boyut: String(OZET_ISLEM_SAYISI),
      }).toString();
      return istekGonder<Islem[]>(`/islemler?${sorgu}`, {
        token,
        signal,
      });
    },
    [token, ay],
  );

  const sonIslemler = sonIslemlerDurum.veri ?? [];

  return (
    <div className="sayfa-yigin">
      <div className="sayfa-baslik">
        <div>
          <h1>Aylık Özet</h1>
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
              <h2>Bütçeler ({veri.ay})</h2>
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

          <div className="ozet-alt-izgara">
            <section className="kart">
              <div className="kart-baslik">
                <h2>İşlemler</h2>
                <Link to="/islemler" className="kucuk-link">
                  Tüm İşlemler
                </Link>
              </div>

              {sonIslemlerDurum.yukleniyor && (
                <p className="bilgi-kutu">Son işlemler yükleniyor...</p>
              )}
              {sonIslemlerDurum.hata && (
                <p className="hata-kutu" role="alert">
                  {sonIslemlerDurum.hata}
                </p>
              )}
              {!sonIslemlerDurum.yukleniyor && !sonIslemlerDurum.hata && (
                <>
                  {sonIslemler.length === 0 ? (
                    <p className="bos-durum">
                      Bu ay için kayıtlı işlem bulunmuyor.
                    </p>
                  ) : (
                    <div className="tablo-kapsayici">
                      <table className="tablo tablo-kompakt">
                        <thead>
                          <tr>
                            <th>Tarih</th>
                            <th>Hesap</th>
                            <th>Kategori</th>
                            <th className="saga-hizali">Tutar</th>
                          </tr>
                        </thead>
                        <tbody>
                          {sonIslemler.map((islem) => (
                            <tr
                              key={islem.id}
                              title={islem.aciklama || undefined}
                            >
                              <td className="tek-satir">{islem.tarih}</td>
                              <td>{islem.hesapAdi}</td>
                              <td>
                                <span
                                  className={`tur-etiket ${islem.kategoriTuru}`}
                                >
                                  {islem.kategoriAdi}
                                </span>
                              </td>
                              <td
                                className={`saga-hizali tek-satir ${
                                  islem.kategoriTuru === 'gelir'
                                    ? 'gelir-renk'
                                    : 'gider-renk'
                                }`}
                              >
                                {islem.kategoriTuru === 'gelir' ? '+' : '-'}
                                {tlBicimle(islem.tutarKurus)}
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

            <section className="kart">
              <h2>Kategori Dağılımı</h2>
              {veri.kategoriHarcamalari.length === 0 ? (
                <p className="bos-durum">
                  Bu ay için kayıtlı gelir veya gider işlemi bulunmuyor.
                </p>
              ) : (
                <div className="tablo-kapsayici">
                  <table className="tablo tablo-kompakt">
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
                          <td className="saga-hizali tek-satir">
                            {tlBicimle(k.toplamKurus)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          </div>
        </>
      )}
    </div>
  );
}
