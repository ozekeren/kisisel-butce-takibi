import { Link } from 'react-router';
import { istekGonder, type YonetimOzet } from '../api/istemci';
import { useAuth } from '../context/AuthContext';
import { useYukle } from '../hooks/useYukle';

const AY_ADLARI = [
  'Oca',
  'Şub',
  'Mar',
  'Nis',
  'May',
  'Haz',
  'Tem',
  'Ağu',
  'Eyl',
  'Eki',
  'Kas',
  'Ara',
];

function ayEtiketi(ay: string): string {
  const [yil, ayStr] = ay.split('-');
  const idx = Number(ayStr) - 1;
  if (idx >= 0 && idx < AY_ADLARI.length && yil) {
    return `${AY_ADLARI[idx]} ${yil.slice(2)}`;
  }
  return ay;
}

export function YonetimPaneli() {
  const { token } = useAuth();

  const ozetDurum = useYukle<YonetimOzet>(
    (signal) => istekGonder<YonetimOzet>('/yonetim/ozet', { token, signal }),
    [token],
  );

  const veri = ozetDurum.veri;
  const aylikListe = veri?.aylikIslemSayilari ?? [];
  const enYuksekAdet = Math.max(1, ...aylikListe.map((a) => a.islemSayisi));

  const toplamKat = veri?.varsayilanKategoriSayisi ?? 0;
  const gelirKat = veri?.varsayilanGelirKategorisi ?? 0;
  const giderKat = veri?.varsayilanGiderKategorisi ?? 0;
  const gelirYuzde = toplamKat > 0 ? Math.round((gelirKat * 100) / toplamKat) : 0;
  const giderYuzde = toplamKat > 0 ? 100 - gelirYuzde : 0;

  return (
    <div className="sayfa-yigin">
      <div className="sayfa-baslik">
        <div>
          <h1>Genel Bakış</h1>
          <p className="alt-metin">
            Sistemin anonim kullanım özetini ve varsayılan kategori dağılımını
            izleyin.
          </p>
        </div>
      </div>

      {ozetDurum.yukleniyor && (
        <p className="bilgi-kutu">Sistem özeti yükleniyor...</p>
      )}
      {ozetDurum.hata && (
        <p className="hata-kutu" role="alert">
          {ozetDurum.hata}
        </p>
      )}

      {veri && (
        <>
          <div className="ozet-izgara">
            <article className="kart ozet-kart net-kenar">
              <span className="ozet-etiket">Toplam Kullanıcı</span>
              <strong className="ozet-deger">{veri.toplamKullanici}</strong>
            </article>
            <article className="kart ozet-kart">
              <span className="ozet-etiket">Toplam Hesap</span>
              <strong className="ozet-deger">{veri.toplamHesap}</strong>
            </article>
            <article className="kart ozet-kart">
              <span className="ozet-etiket">Toplam İşlem</span>
              <strong className="ozet-deger">{veri.toplamIslem}</strong>
            </article>
            <article className="kart ozet-kart gelir-kenar">
              <span className="ozet-etiket">Varsayılan Kategori</span>
              <strong className="ozet-deger">
                {veri.varsayilanKategoriSayisi}
              </strong>
            </article>
          </div>

          <div className="iki-sutun">
            <section className="kart">
              <h2>Aylık İşlem Sayısı (Son 6 Ay)</h2>
              <div
                className="grafik-izgara"
                role="img"
                aria-label="Son 6 ayda sisteme eklenen aylık işlem sayıları"
              >
                {aylikListe.map((oge) => {
                  const yukseklik =
                    oge.islemSayisi > 0
                      ? Math.max(
                          10,
                          Math.round((oge.islemSayisi * 100) / enYuksekAdet),
                        )
                      : 0;
                  return (
                    <div key={oge.ay} className="grafik-sutun">
                      <span className="grafik-deger">{oge.islemSayisi}</span>
                      <div className="grafik-bar-alani">
                        <div
                          className="grafik-bar"
                          style={{ height: `${yukseklik}%` }}
                          title={`${oge.ay}: ${oge.islemSayisi} işlem`}
                        />
                      </div>
                      <span className="grafik-etiket">{ayEtiketi(oge.ay)}</span>
                    </div>
                  );
                })}
              </div>
            </section>

            <div className="sayfa-yigin">
              <section className="kart">
                <h2>Varsayılan Kategori Dağılımı</h2>
                {toplamKat === 0 ? (
                  <p className="bos-durum">
                    Henüz varsayılan kategori tanımlanmamış.
                  </p>
                ) : (
                  <div className="sayfa-yigin">
                    <div className="dagilim-cubuk" aria-hidden="true">
                      <div
                        className="dagilim-gelir"
                        style={{ width: `${gelirYuzde}%` }}
                      />
                      <div
                        className="dagilim-gider"
                        style={{ width: `${giderYuzde}%` }}
                      />
                    </div>
                    <div className="dagilim-ozet">
                      <div className="dagilim-satir">
                        <span className="tur-etiket gelir">Gelir</span>
                        <strong>
                          {gelirKat} kategori (%{gelirYuzde})
                        </strong>
                      </div>
                      <div className="dagilim-satir">
                        <span className="tur-etiket gider">Gider</span>
                        <strong>
                          {giderKat} kategori (%{giderYuzde})
                        </strong>
                      </div>
                    </div>
                  </div>
                )}
              </section>

              <section className="kart">
                <h2>Hızlı Erişim</h2>
                <p className="alt-metin">
                  Tüm kullanıcıların erişebileceği sistem varsayılan
                  kategorilerini yönetin.
                </p>
                <div className="hizli-erisim">
                  <Link to="/yonetim/kategoriler?yeni=1" className="dugme-link">
                    + Yeni Varsayılan Kategori Ekle
                  </Link>
                  <Link
                    to="/yonetim/kategoriler"
                    className="ikincil-dugme dugme-link dugme-link-ikincil"
                  >
                    Kategorileri Yönet
                  </Link>
                </div>
              </section>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
