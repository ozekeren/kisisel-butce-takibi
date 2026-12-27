import { Link, useSearchParams } from 'react-router';
import {
  istekGonder,
  type AylikRapor,
  type Hesap,
  type Islem,
} from '../api/istemci';
import { ButceCubugu } from '../bilesenler/ButceCubugu';
import { useAuth } from '../context/AuthContext';
import { useYukle } from '../hooks/useYukle';
import { aySonGunu, buAy, tlBicimle } from '../yardimcilar/para';

const OZET_ISLEM_SAYISI = 5;

const HESAP_TURU_ETIKET: Record<Hesap['tur'], string> = {
  nakit: 'Nakit',
  banka: 'Banka',
  kredi: 'Kredi',
};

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

  const hesaplarDurum = useYukle<Hesap[]>(
    (signal) => istekGonder<Hesap[]>('/hesaplar', { token, signal }),
    [token],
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
  const hesaplar = hesaplarDurum.veri ?? [];
  const toplamBakiyeKurus = hesaplar.reduce(
    (toplam, h) => toplam + h.guncelBakiyeKurus,
    0,
  );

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
            <article className="kart ozet-kart bakiye-kenar">
              <span className="ozet-etiket">Toplam Bakiye</span>
              <strong
                className={`ozet-deger ${
                  hesaplarDurum.yukleniyor || hesaplarDurum.hata
                    ? ''
                    : toplamBakiyeKurus < 0
                      ? 'gider-renk'
                      : ''
                }`}
              >
                {hesaplarDurum.yukleniyor || hesaplarDurum.hata
                  ? '—'
                  : tlBicimle(toplamBakiyeKurus)}
              </strong>
            </article>
          </div>

          <section className="kart">
            <div className="kart-baslik">
              <h2>Bütçeler ({veri.ay})</h2>
              <div className="kart-baslik-eylemler">
                <Link to={`/raporlar?ay=${veri.ay}`} className="kucuk-link">
                  Detaylı Rapor
                </Link>
                <Link to={`/butceler?ay=${veri.ay}`} className="kucuk-link">
                  Bütçeleri Yönet
                </Link>
              </div>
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
              <div className="kart-baslik">
                <h2>Hesaplarım</h2>
                <Link to="/hesaplar" className="kucuk-link">
                  Hesapları Yönet
                </Link>
              </div>

              {hesaplarDurum.yukleniyor && (
                <p className="bilgi-kutu">Hesaplar yükleniyor...</p>
              )}
              {hesaplarDurum.hata && (
                <p className="hata-kutu" role="alert">
                  {hesaplarDurum.hata}
                </p>
              )}
              {!hesaplarDurum.yukleniyor && !hesaplarDurum.hata && (
                <>
                  {hesaplar.length === 0 ? (
                    <p className="bos-durum">
                      Henüz tanımlı hesabınız bulunmuyor.
                    </p>
                  ) : (
                    <ul className="hesap-ozet-liste">
                      {hesaplar.map((h) => (
                        <li key={h.id} className="hesap-ozet-satir">
                          <div className="hesap-ozet-bilgi">
                            <Link
                              to={`/hesaplar/${h.id}`}
                              className="pay-link"
                            >
                              {h.ad}
                            </Link>
                            <span className="rozet">
                              {HESAP_TURU_ETIKET[h.tur]}
                            </span>
                          </div>
                          <strong
                            className={`tek-satir ${
                              h.guncelBakiyeKurus < 0 ? 'gider-renk' : ''
                            }`}
                          >
                            {tlBicimle(h.guncelBakiyeKurus)}
                          </strong>
                        </li>
                      ))}
                    </ul>
                  )}
                </>
              )}
            </section>
          </div>
        </>
      )}
    </div>
  );
}
