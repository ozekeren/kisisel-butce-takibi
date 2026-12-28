import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router';
import {
  hataMesaji,
  istekGonder,
  istekGonderSayfali,
  type Hesap,
  type Islem,
  type Kategori,
  type SayfaliYanit,
} from '../api/istemci';
import { HataKutusu } from '../bilesenler/HataKutusu';
import { useAuth } from '../context/AuthContext';
import { useYukle } from '../hooks/useYukle';
import { tlBicimle } from '../yardimcilar/para';

const SAYFA_BOYUTU = 10;

export function IslemlerSayfasi() {
  const { token } = useAuth();
  const [parametreler, setParametreler] = useSearchParams();
  const [silHata, setSilHata] = useState<string | null>(null);

  const baslangic = parametreler.get('baslangic') ?? '';
  const bitis = parametreler.get('bitis') ?? '';
  const hesapId = parametreler.get('hesapId') ?? '';
  const kategoriId = parametreler.get('kategoriId') ?? '';
  const tur = parametreler.get('tur') ?? '';
  const hamSayfa = parametreler.get('sayfa');
  const pozitifTamSayi = hamSayfa !== null && /^[1-9]\d*$/.test(hamSayfa);
  const gecerliHamSayfa = hamSayfa === null || pozitifTamSayi;
  const sayfa = pozitifTamSayi
    ? Math.min(Number(hamSayfa), 1_000_000_000)
    : 1;

  // URL'deki geçersiz sayfa değerlerini (0, -5, abc) geçmişi kirletmeden 1'e çek
  useEffect(() => {
    if (!gecerliHamSayfa) {
      const yeni = new URLSearchParams(parametreler);
      yeni.set('sayfa', '1');
      setParametreler(yeni, { replace: true });
    }
  }, [gecerliHamSayfa, parametreler, setParametreler]);

  const hesaplarDurum = useYukle<Hesap[]>(
    (signal) => istekGonder<Hesap[]>('/hesaplar', { token, signal }),
    [token],
  );

  const kategorilerDurum = useYukle<Kategori[]>(
    (signal) =>
      istekGonder<Kategori[]>('/kategoriler?arsivli=true', { token, signal }),
    [token],
  );

  const sorgu = new URLSearchParams();
  if (baslangic) sorgu.set('baslangic', baslangic);
  if (bitis) sorgu.set('bitis', bitis);
  if (hesapId) sorgu.set('hesapId', hesapId);
  if (kategoriId) sorgu.set('kategoriId', kategoriId);
  if (tur) sorgu.set('tur', tur);
  sorgu.set('sayfa', String(sayfa));
  sorgu.set('boyut', String(SAYFA_BOYUTU));
  const sorguAnahtari = sorgu.toString();

  const islemlerDurum = useYukle<
    SayfaliYanit<Islem[]> & { sorguAnahtari: string }
  >(
    async (signal) => {
      const yanit = await istekGonderSayfali<Islem[]>(
        `/islemler?${sorguAnahtari}`,
        { token, signal },
      );
      return { ...yanit, sorguAnahtari };
    },
    [token, sorguAnahtari],
  );

  // Yalnızca aktif sorguya ait yanıt geldikten sonra sıkıştırılan sayfa numarasını URL'ye yansıt
  const guncelYanit =
    islemlerDurum.veri?.sorguAnahtari === sorguAnahtari
      ? islemlerDurum.veri
      : null;
  const sunucuSayfa = guncelYanit?.mevcutSayfa;
  useEffect(() => {
    if (
      sunucuSayfa !== undefined &&
      (sunucuSayfa !== sayfa ||
        (hamSayfa !== null && String(sunucuSayfa) !== hamSayfa))
    ) {
      const yeni = new URLSearchParams(parametreler);
      yeni.set('sayfa', String(sunucuSayfa));
      setParametreler(yeni, { replace: true });
    }
  }, [sunucuSayfa, sayfa, hamSayfa, parametreler, setParametreler]);

  function filtreGuncelle(anahtar: string, deger: string) {
    setSilHata(null);
    const yeni = new URLSearchParams(parametreler);
    if (deger) {
      yeni.set(anahtar, deger);
    } else {
      yeni.delete(anahtar);
    }
    yeni.set('sayfa', '1');
    setParametreler(yeni);
  }

  function sayfaDegistir(yeniSayfa: number) {
    setSilHata(null);
    const yeni = new URLSearchParams(parametreler);
    yeni.set('sayfa', String(yeniSayfa));
    setParametreler(yeni);
  }

  async function islemSil(id: number) {
    if (!window.confirm('Bu işlemi silmek istediğinize emin misiniz?')) return;
    setSilHata(null);
    try {
      await istekGonder(`/islemler/${id}`, { metot: 'DELETE', token });
      islemlerDurum.yenile();
    } catch (err: unknown) {
      setSilHata(hataMesaji(err, 'İşlem silinemedi'));
    }
  }

  const liste = guncelYanit?.veri ?? [];
  const mevcutSayfa = guncelYanit?.mevcutSayfa ?? sayfa;
  const toplamSayfa = guncelYanit?.toplamSayfa ?? 1;
  const toplamKayit = guncelYanit?.toplamKayit ?? 0;
  const listeYukleniyor =
    islemlerDurum.yukleniyor || (!guncelYanit && !islemlerDurum.hata);

  return (
    <div className="sayfa-yigin">
      <div className="sayfa-baslik">
        <div>
          <h1>İşlemler</h1>
          <p className="alt-metin">
            Gelir ve gider kayıtlarınızı tarih, hesap, kategori ve türe göre
            filtreleyin.
          </p>
        </div>
        <Link to="/islemler/yeni" className="dugme-link">
          + Yeni İşlem
        </Link>
      </div>

      <section className="kart">
        <div className="filtre-izgara">
          <label>
            Başlangıç Tarihi
            <input
              type="date"
              value={baslangic}
              onChange={(e) => filtreGuncelle('baslangic', e.target.value)}
            />
          </label>
          <label>
            Bitiş Tarihi
            <input
              type="date"
              value={bitis}
              onChange={(e) => filtreGuncelle('bitis', e.target.value)}
            />
          </label>
          <label>
            Hesap
            <select
              value={hesapId}
              onChange={(e) => filtreGuncelle('hesapId', e.target.value)}
            >
              <option value="">Tümü</option>
              {(hesaplarDurum.veri ?? []).map((h) => (
                <option key={h.id} value={String(h.id)}>
                  {h.ad}
                </option>
              ))}
            </select>
          </label>
          <label>
            Kategori
            <select
              value={kategoriId}
              onChange={(e) => filtreGuncelle('kategoriId', e.target.value)}
            >
              <option value="">Tümü</option>
              {(kategorilerDurum.veri ?? []).map((k) => (
                <option key={k.id} value={String(k.id)}>
                  {k.ad} ({k.tur}
                  {k.aktif ? '' : ' — Arşivli'})
                </option>
              ))}
            </select>
          </label>
          <label>
            Tür
            <select
              value={tur}
              onChange={(e) => filtreGuncelle('tur', e.target.value)}
            >
              <option value="">Tümü</option>
              <option value="gelir">Gelir</option>
              <option value="gider">Gider</option>
            </select>
          </label>
          <div className="filtre-temizle">
            <button
              type="button"
              className="ikincil-dugme"
              onClick={() => {
                setSilHata(null);
                setParametreler({});
              }}
            >
              Filtreleri Temizle
            </button>
          </div>
        </div>
      </section>

      <section className="kart">
        <HataKutusu mesaj={silHata} onKapat={() => setSilHata(null)} />
        {listeYukleniyor && (
          <p className="bilgi-kutu">İşlemler yükleniyor...</p>
        )}
        {islemlerDurum.hata && (
          <p className="hata-kutu" role="alert">
            {islemlerDurum.hata}
          </p>
        )}

        {!listeYukleniyor && !islemlerDurum.hata && (
          <>
            {liste.length === 0 ? (
              <p className="bos-durum">
                Seçilen ölçütlere uygun işlem bulunamadı.
              </p>
            ) : (
              <div className="tablo-kapsayici">
                <table className="tablo">
                  <thead>
                    <tr>
                      <th>#</th>
                      <th>Tarih</th>
                      <th>Hesap</th>
                      <th>Kategori</th>
                      <th>Açıklama</th>
                      <th className="saga-hizali">Tutar</th>
                      <th className="saga-hizali">İşlem</th>
                    </tr>
                  </thead>
                  <tbody>
                    {liste.map((islem) => (
                      <tr key={islem.id}>
                        <td>#{islem.id}</td>
                        <td>{islem.tarih}</td>
                        <td>{islem.hesapAdi}</td>
                        <td>
                          <span className={`tur-etiket ${islem.kategoriTuru}`}>
                            {islem.kategoriAdi}
                          </span>
                        </td>
                        <td>{islem.aciklama || '—'}</td>
                        <td
                          className={`saga-hizali ${
                            islem.kategoriTuru === 'gelir'
                              ? 'gelir-renk'
                              : 'gider-renk'
                          }`}
                        >
                          {islem.kategoriTuru === 'gelir' ? '+' : '-'}
                          {tlBicimle(islem.tutarKurus)}
                        </td>
                        <td className="saga-hizali">
                          <div className="satir-eylemler">
                            <Link
                              to={`/islemler/${islem.id}`}
                              className="kucuk-link"
                            >
                              Düzenle
                            </Link>
                            <button
                              type="button"
                              className="tehlike-dugme"
                              onClick={() => void islemSil(islem.id)}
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

            <div className="sayfalama">
              <button
                type="button"
                className="ikincil-dugme"
                disabled={mevcutSayfa <= 1}
                onClick={() => sayfaDegistir(mevcutSayfa - 1)}
              >
                ← Önceki
              </button>
              <span>
                Sayfa {mevcutSayfa} / {toplamSayfa} ({toplamKayit} kayıt)
              </span>
              <button
                type="button"
                className="ikincil-dugme"
                disabled={mevcutSayfa >= toplamSayfa}
                onClick={() => sayfaDegistir(mevcutSayfa + 1)}
              >
                Sonraki →
              </button>
            </div>
          </>
        )}
      </section>
    </div>
  );
}
