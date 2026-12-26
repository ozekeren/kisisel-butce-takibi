import { useState } from 'react';
import { Link, useSearchParams } from 'react-router';
import {
  hataMesaji,
  istekGonder,
  type Hesap,
  type Islem,
  type Kategori,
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
  const sayfa = Math.max(1, Number(parametreler.get('sayfa') ?? '1') || 1);

  const hesaplarDurum = useYukle<Hesap[]>(
    (signal) => istekGonder<Hesap[]>('/hesaplar', { token, signal }),
    [token],
  );

  const kategorilerDurum = useYukle<Kategori[]>(
    (signal) => istekGonder<Kategori[]>('/kategoriler', { token, signal }),
    [token],
  );

  const islemlerDurum = useYukle<Islem[]>(
    (signal) => {
      const sorgu = new URLSearchParams();
      if (baslangic) sorgu.set('baslangic', baslangic);
      if (bitis) sorgu.set('bitis', bitis);
      if (hesapId) sorgu.set('hesapId', hesapId);
      if (kategoriId) sorgu.set('kategoriId', kategoriId);
      if (tur) sorgu.set('tur', tur);
      sorgu.set('sayfa', String(sayfa));
      sorgu.set('boyut', String(SAYFA_BOYUTU));
      return istekGonder<Islem[]>(`/islemler?${sorgu.toString()}`, {
        token,
        signal,
      });
    },
    [token, baslangic, bitis, hesapId, kategoriId, tur, sayfa],
  );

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

  const liste = islemlerDurum.veri ?? [];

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
                  {k.ad} ({k.tur})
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
        {islemlerDurum.yukleniyor && (
          <p className="bilgi-kutu">İşlemler yükleniyor...</p>
        )}
        {islemlerDurum.hata && (
          <p className="hata-kutu" role="alert">
            {islemlerDurum.hata}
          </p>
        )}

        {!islemlerDurum.yukleniyor && !islemlerDurum.hata && (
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
                disabled={sayfa <= 1}
                onClick={() => sayfaDegistir(sayfa - 1)}
              >
                ← Önceki
              </button>
              <span>Sayfa {sayfa}</span>
              <button
                type="button"
                className="ikincil-dugme"
                disabled={liste.length < SAYFA_BOYUTU}
                onClick={() => sayfaDegistir(sayfa + 1)}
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
