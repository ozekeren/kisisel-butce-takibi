import { Link, useSearchParams } from 'react-router';
import {
  istekGonder,
  type AylikRapor,
  type RaporEgilim,
} from '../api/istemci';
import { useAuth } from '../context/AuthContext';
import { useYukle } from '../hooks/useYukle';
import {
  ayKaydir,
  ayKisaEtiket,
  aySonGunu,
  buAy,
  kisaTlBicimle,
  tlBicimle,
} from '../yardimcilar/para';

const HESAP_TURU_ETIKET: Record<'nakit' | 'banka' | 'kredi', string> = {
  nakit: 'Nakit',
  banka: 'Banka',
  kredi: 'Kredi',
};

function degisimOzeti(
  mevcut: number,
  onceki: number,
  tur: 'gelir' | 'gider',
): { metin: string; sinif: string } {
  if (onceki === 0 && mevcut === 0) {
    return { metin: 'Önceki ayla aynı', sinif: 'degisim-notr' };
  }
  if (onceki === 0) {
    return { metin: 'Önceki ayda kayıt yok', sinif: 'degisim-notr' };
  }
  const yuzde = Math.round(((mevcut - onceki) * 100) / onceki);
  if (yuzde === 0) {
    return { metin: 'Önceki ayla aynı (%0)', sinif: 'degisim-notr' };
  }
  const arti = yuzde > 0;
  const olumlu = tur === 'gelir' ? arti : !arti;
  return {
    metin: `Önceki aya göre ${arti ? '+' : ''}%${yuzde}`,
    sinif: olumlu ? 'degisim-olumlu' : 'degisim-olumsuz',
  };
}

function kategoriIslemLinki(
  kategoriId: number,
  ay: string,
  tur: 'gelir' | 'gider',
): string {
  const sorgu = new URLSearchParams({
    kategoriId: String(kategoriId),
    baslangic: `${ay}-01`,
    bitis: aySonGunu(ay),
    tur,
    sayfa: '1',
  });
  return `/islemler?${sorgu.toString()}`;
}

export function RaporlarSayfasi() {
  const { token } = useAuth();
  const [parametreler, setParametreler] = useSearchParams();
  const ay = parametreler.get('ay') ?? buAy();

  const raporDurum = useYukle<AylikRapor>(
    (signal) => {
      const sorgu = new URLSearchParams({ ay }).toString();
      return istekGonder<AylikRapor>(`/raporlar/aylik?${sorgu}`, {
        token,
        signal,
      });
    },
    [token, ay],
  );

  const egilimDurum = useYukle<RaporEgilim>(
    (signal) => {
      const sorgu = new URLSearchParams({ ay, aySayisi: '6' }).toString();
      return istekGonder<RaporEgilim>(`/raporlar/egilim?${sorgu}`, {
        token,
        signal,
      });
    },
    [token, ay],
  );

  function aySec(yeniAy: string) {
    if (yeniAy) {
      setParametreler({ ay: yeniAy });
    }
  }

  const yukleniyor = raporDurum.yukleniyor || egilimDurum.yukleniyor;
  const hata = raporDurum.hata ?? egilimDurum.hata;
  const rapor = raporDurum.veri;
  const egilim = egilimDurum.veri;

  const giderKategorileri = (rapor?.kategoriHarcamalari ?? []).filter(
    (k) => k.tur === 'gider',
  );
  const gelirKategorileri = (rapor?.kategoriHarcamalari ?? []).filter(
    (k) => k.tur === 'gelir',
  );

  const seri = egilim?.aylikSeri ?? [];
  const enYuksekTutar = Math.max(
    1,
    ...seri.flatMap((s) => [s.toplamGelirKurus, s.toplamGiderKurus]),
  );

  const gelirDegisim =
    rapor && egilim
      ? degisimOzeti(rapor.toplamGelirKurus, egilim.oncekiGelirKurus, 'gelir')
      : null;
  const giderDegisim =
    rapor && egilim
      ? degisimOzeti(rapor.toplamGiderKurus, egilim.oncekiGiderKurus, 'gider')
      : null;
  const netFark =
    rapor && egilim ? rapor.netKurus - egilim.oncekiNetKurus : 0;

  const tasarrufOrani =
    rapor && rapor.toplamGelirKurus > 0
      ? Math.round((rapor.netKurus * 100) / rapor.toplamGelirKurus)
      : null;

  return (
    <div className="sayfa-yigin">
      <div className="sayfa-baslik">
        <div>
          <h1>Raporlar</h1>
          <p className="alt-metin">
            Dönemsel gelir-gider analizi, kategori payları ve son 6 aylık nakit
            akışı eğilimini inceleyin.
          </p>
        </div>

        <div className="donem-gezgini">
          <button
            type="button"
            className="ikincil-dugme donem-ok"
            aria-label="Önceki ay"
            title="Önceki ay"
            onClick={() => aySec(ayKaydir(ay, -1))}
          >
            ←
          </button>
          <input
            type="month"
            aria-label="Rapor ayı"
            value={ay}
            onChange={(e) => aySec(e.target.value)}
          />
          <button
            type="button"
            className="ikincil-dugme donem-ok"
            aria-label="Sonraki ay"
            title="Sonraki ay"
            onClick={() => aySec(ayKaydir(ay, 1))}
          >
            →
          </button>
        </div>
      </div>

      {yukleniyor && <p className="bilgi-kutu">Rapor verileri yükleniyor...</p>}
      {hata && (
        <p className="hata-kutu" role="alert">
          {hata}
        </p>
      )}

      {!yukleniyor && !hata && rapor && egilim && (
        <>
          <div className="ozet-izgara">
            <article className="kart ozet-kart gelir-kenar">
              <span className="ozet-etiket">Aylık Gelir</span>
              <strong className="ozet-deger gelir-renk">
                {tlBicimle(rapor.toplamGelirKurus)}
              </strong>
              {gelirDegisim && (
                <span className={`degisim-etiket ${gelirDegisim.sinif}`}>
                  {gelirDegisim.metin}
                </span>
              )}
            </article>

            <article className="kart ozet-kart gider-kenar">
              <span className="ozet-etiket">Aylık Gider</span>
              <strong className="ozet-deger gider-renk">
                {tlBicimle(rapor.toplamGiderKurus)}
              </strong>
              {giderDegisim && (
                <span className={`degisim-etiket ${giderDegisim.sinif}`}>
                  {giderDegisim.metin}
                </span>
              )}
            </article>

            <article className="kart ozet-kart net-kenar">
              <span className="ozet-etiket">Net Nakit Akışı</span>
              <strong
                className={`ozet-deger ${
                  rapor.netKurus > 0
                    ? 'gelir-renk'
                    : rapor.netKurus < 0
                      ? 'gider-renk'
                      : ''
                }`}
              >
                {rapor.netKurus > 0 ? '+' : ''}
                {tlBicimle(rapor.netKurus)}
              </strong>
              <span
                className={`degisim-etiket ${
                  netFark > 0
                    ? 'degisim-olumlu'
                    : netFark < 0
                      ? 'degisim-olumsuz'
                      : 'degisim-notr'
                }`}
              >
                {netFark === 0
                  ? `${egilim.oncekiAy} ile aynı`
                  : `${egilim.oncekiAy} ayına göre ${netFark > 0 ? '+' : ''}${tlBicimle(netFark)}`}
              </span>
            </article>

            <article className="kart ozet-kart bakiye-kenar">
              <span className="ozet-etiket">Tasarruf Oranı</span>
              <strong
                className={`ozet-deger ${
                  tasarrufOrani === null
                    ? ''
                    : tasarrufOrani >= 0
                      ? 'gelir-renk'
                      : 'gider-renk'
                }`}
              >
                {tasarrufOrani === null ? '—' : `%${tasarrufOrani}`}
              </strong>
              <span className="degisim-etiket degisim-notr">
                {tasarrufOrani === null
                  ? 'Bu ayda gelir kaydı yok'
                  : tasarrufOrani >= 0
                    ? 'Gelirin elde kalan oranı'
                    : 'Gider geliri aştı'}
              </span>
            </article>
          </div>

          <section className="kart">
            <div className="kart-baslik">
              <h2>Son 6 Ay Gelir ve Gider Eğilimi</h2>
              <div className="grafik-lejant" aria-hidden="true">
                <span className="lejant-oge">
                  <i className="lejant-nokta gelir" /> Gelir
                </span>
                <span className="lejant-oge">
                  <i className="lejant-nokta gider" /> Gider
                </span>
              </div>
            </div>

            <div
              className="egilim-izgara"
              role="group"
              aria-label="Son 6 aylık gelir ve gider karşılaştırması"
            >
              {seri.map((oge) => {
                const gelirYukseklik =
                  oge.toplamGelirKurus > 0
                    ? Math.max(
                        6,
                        Math.round(
                          (oge.toplamGelirKurus * 100) / enYuksekTutar,
                        ),
                      )
                    : 0;
                const giderYukseklik =
                  oge.toplamGiderKurus > 0
                    ? Math.max(
                        6,
                        Math.round(
                          (oge.toplamGiderKurus * 100) / enYuksekTutar,
                        ),
                      )
                    : 0;
                const aktifMi = oge.ay === rapor.ay;
                const ipucu = `${oge.ay} — Gelir: ${tlBicimle(oge.toplamGelirKurus)} | Gider: ${tlBicimle(oge.toplamGiderKurus)} | Net: ${tlBicimle(oge.netKurus)}`;

                return (
                  <button
                    key={oge.ay}
                    type="button"
                    className={`egilim-sutun${aktifMi ? ' aktif' : ''}`}
                    title={ipucu}
                    aria-pressed={aktifMi}
                    onClick={() => aySec(oge.ay)}
                  >
                    <span
                      className={`egilim-net ${
                        oge.netKurus > 0
                          ? 'gelir-renk'
                          : oge.netKurus < 0
                            ? 'gider-renk'
                            : 'egilim-sifir'
                      }`}
                    >
                      {oge.netKurus > 0 ? '+' : ''}
                      {kisaTlBicimle(oge.netKurus)}
                    </span>
                    <div className="egilim-cift-bar">
                      <div className="egilim-bar-kapsayici">
                        <div
                          className="egilim-bar gelir"
                          style={{ height: `${gelirYukseklik}%` }}
                        />
                      </div>
                      <div className="egilim-bar-kapsayici">
                        <div
                          className="egilim-bar gider"
                          style={{ height: `${giderYukseklik}%` }}
                        />
                      </div>
                    </div>
                    <span className="egilim-etiket">
                      {ayKisaEtiket(oge.ay)}
                    </span>
                  </button>
                );
              })}
            </div>
            <p className="alt-metin egilim-not">
              Başka bir ayın raporuna geçmek için ilgili ayın sütununa
              tıklayabilirsiniz.
            </p>
          </section>

          <div className="iki-sutun">
            <section className="kart">
              <div className="kart-baslik">
                <h2>Gider Dağılımı ({rapor.ay})</h2>
                <Link
                  to={`/islemler?baslangic=${rapor.ay}-01&bitis=${aySonGunu(rapor.ay)}&tur=gider&sayfa=1`}
                  className="kucuk-link"
                >
                  Tüm Giderler
                </Link>
              </div>
              {giderKategorileri.length === 0 ? (
                <p className="bos-durum">
                  Bu ay için kayıtlı gider işlemi bulunmuyor.
                </p>
              ) : (
                <div className="pay-liste">
                  {giderKategorileri.map((k) => {
                    const pay =
                      rapor.toplamGiderKurus > 0
                        ? Math.round(
                            (k.toplamKurus * 100) / rapor.toplamGiderKurus,
                          )
                        : 0;
                    return (
                      <div key={k.kategoriId} className="pay-satir">
                        <div className="pay-ust">
                          <Link
                            to={kategoriIslemLinki(
                              k.kategoriId,
                              rapor.ay,
                              'gider',
                            )}
                            className="pay-link"
                          >
                            {k.kategoriAdi}
                          </Link>
                          <span className="tek-satir">
                            <strong>{tlBicimle(k.toplamKurus)}</strong>{' '}
                            <span className="pay-yuzde">(%{pay})</span>
                          </span>
                        </div>
                        <div className="pay-cubuk" aria-hidden="true">
                          <div
                            className="pay-dolu gider"
                            style={{ width: `${Math.min(100, pay)}%` }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </section>

            <div className="sayfa-yigin">
              <section className="kart">
                <div className="kart-baslik">
                  <h2>Gelir Dağılımı ({rapor.ay})</h2>
                  <Link
                    to={`/islemler?baslangic=${rapor.ay}-01&bitis=${aySonGunu(rapor.ay)}&tur=gelir&sayfa=1`}
                    className="kucuk-link"
                  >
                    Tüm Gelirler
                  </Link>
                </div>
                {gelirKategorileri.length === 0 ? (
                  <p className="bos-durum">
                    Bu ay için kayıtlı gelir işlemi bulunmuyor.
                  </p>
                ) : (
                  <div className="pay-liste">
                    {gelirKategorileri.map((k) => {
                      const pay =
                        rapor.toplamGelirKurus > 0
                          ? Math.round(
                              (k.toplamKurus * 100) / rapor.toplamGelirKurus,
                            )
                          : 0;
                      return (
                        <div key={k.kategoriId} className="pay-satir">
                          <div className="pay-ust">
                            <Link
                              to={kategoriIslemLinki(
                                k.kategoriId,
                                rapor.ay,
                                'gelir',
                              )}
                              className="pay-link"
                            >
                              {k.kategoriAdi}
                            </Link>
                            <span className="tek-satir">
                              <strong>{tlBicimle(k.toplamKurus)}</strong>{' '}
                              <span className="pay-yuzde">(%{pay})</span>
                            </span>
                          </div>
                          <div className="pay-cubuk" aria-hidden="true">
                            <div
                              className="pay-dolu gelir"
                              style={{ width: `${Math.min(100, pay)}%` }}
                            />
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </section>

              <section className="kart">
                <div className="kart-baslik">
                  <h2>Hesap Bazlı Nakit Akışı ({rapor.ay})</h2>
                  <Link to="/hesaplar" className="kucuk-link">
                    Hesaplar
                  </Link>
                </div>
                {egilim.hesapAkislari.length === 0 ? (
                  <p className="bos-durum">
                    Bu ay hesaplarda hareket bulunmuyor.
                  </p>
                ) : (
                  <div className="tablo-kapsayici">
                    <table className="tablo tablo-kompakt">
                      <thead>
                        <tr>
                          <th>Hesap</th>
                          <th className="saga-hizali">Giriş</th>
                          <th className="saga-hizali">Çıkış</th>
                          <th className="saga-hizali">Net</th>
                        </tr>
                      </thead>
                      <tbody>
                        {egilim.hesapAkislari.map((h) => (
                          <tr key={h.hesapId}>
                            <td>
                              <Link
                                to={`/islemler?hesapId=${h.hesapId}&baslangic=${rapor.ay}-01&bitis=${aySonGunu(rapor.ay)}&sayfa=1`}
                                className="pay-link"
                              >
                                {h.hesapAdi}
                              </Link>{' '}
                              <span className="rozet">
                                {HESAP_TURU_ETIKET[h.hesapTuru]}
                              </span>
                            </td>
                            <td className="saga-hizali tek-satir gelir-renk">
                              +{tlBicimle(h.gelirKurus)}
                            </td>
                            <td className="saga-hizali tek-satir gider-renk">
                              -{tlBicimle(h.giderKurus)}
                            </td>
                            <td
                              className={`saga-hizali tek-satir ${
                                h.netKurus >= 0 ? 'gelir-renk' : 'gider-renk'
                              }`}
                            >
                              {h.netKurus > 0 ? '+' : ''}
                              {tlBicimle(h.netKurus)}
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

          <section className="kart">
            <div className="kart-baslik">
              <h2>Bütçe Performansı ({rapor.ay})</h2>
              <Link to={`/butceler?ay=${rapor.ay}`} className="kucuk-link">
                Bütçeleri Yönet
              </Link>
            </div>
            {rapor.butceDurumlari.length === 0 ? (
              <p className="bos-durum">
                Bu ay için tanımlanmış bütçe sınırı bulunmuyor.
              </p>
            ) : (
              <div className="tablo-kapsayici">
                <table className="tablo">
                  <thead>
                    <tr>
                      <th>Kategori</th>
                      <th className="saga-hizali">Aylık Sınır</th>
                      <th className="saga-hizali">Harcanan</th>
                      <th className="saga-hizali">Kalan / Aşım</th>
                      <th className="saga-hizali">Doluluk</th>
                      <th className="saga-hizali">Durum</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rapor.butceDurumlari.map((b) => {
                      const yuzde =
                        b.sinirKurus > 0
                          ? Math.floor((b.harcananKurus * 100) / b.sinirKurus)
                          : 0;
                      const kalan = b.sinirKurus - b.harcananKurus;
                      const durumSinif =
                        yuzde >= 100
                          ? 'asildi'
                          : yuzde >= 80
                            ? 'uyari'
                            : 'normal';
                      const durumEtiket =
                        yuzde >= 100
                          ? 'Aşıldı'
                          : yuzde >= 80
                            ? 'Uyarı'
                            : 'Normal';

                      return (
                        <tr key={b.butceId}>
                          <td>
                            <Link
                              to={kategoriIslemLinki(
                                b.kategoriId,
                                rapor.ay,
                                'gider',
                              )}
                              className="pay-link"
                            >
                              {b.kategoriAdi}
                            </Link>
                          </td>
                          <td className="saga-hizali tek-satir">
                            {tlBicimle(b.sinirKurus)}
                          </td>
                          <td className="saga-hizali tek-satir">
                            {tlBicimle(b.harcananKurus)}
                          </td>
                          <td
                            className={`saga-hizali tek-satir ${
                              kalan < 0 ? 'gider-renk' : 'gelir-renk'
                            }`}
                          >
                            {kalan < 0
                              ? `${tlBicimle(Math.abs(kalan))} aşım`
                              : `${tlBicimle(kalan)} kaldı`}
                          </td>
                          <td className="saga-hizali tek-satir">%{yuzde}</td>
                          <td className="saga-hizali">
                            <span className={`durum-etiket ${durumSinif}`}>
                              {durumEtiket}
                            </span>
                          </td>
                        </tr>
                      );
                    })}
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
