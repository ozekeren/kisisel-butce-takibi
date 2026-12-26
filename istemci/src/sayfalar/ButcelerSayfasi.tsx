import { useState, type FormEvent } from 'react';
import { useSearchParams } from 'react-router';
import {
  hataMesaji,
  istekGonder,
  type Butce,
  type Kategori,
} from '../api/istemci';
import { HataKutusu } from '../bilesenler/HataKutusu';
import { useAuth } from '../context/AuthContext';
import { useYukle } from '../hooks/useYukle';
import {
  buAy,
  kurusInputMetni,
  kurusaCevir,
  tlBicimle,
} from '../yardimcilar/para';

export function ButcelerSayfasi() {
  const { token } = useAuth();
  const [parametreler, setParametreler] = useSearchParams();
  const ay = parametreler.get('ay') ?? buAy();

  const [kategoriId, setKategoriId] = useState('');
  const [sinirMetin, setSinirMetin] = useState('');
  const [duzenlenen, setDuzenlenen] = useState<Butce | null>(null);
  const [hata, setHata] = useState<string | null>(null);
  const [kaydediliyor, setKaydediliyor] = useState(false);

  const butcelerDurum = useYukle<Butce[]>(
    (signal) => {
      const sorgu = new URLSearchParams({ ay }).toString();
      return istekGonder<Butce[]>(`/butceler?${sorgu}`, { token, signal });
    },
    [token, ay],
  );

  const kategorilerDurum = useYukle<Kategori[]>(
    (signal) => istekGonder<Kategori[]>('/kategoriler', { token, signal }),
    [token],
  );

  const giderKategorileri = (kategorilerDurum.veri ?? []).filter(
    (k) => k.tur === 'gider',
  );

  function duzenlemeBaslat(butce: Butce) {
    setDuzenlenen(butce);
    setKategoriId(String(butce.kategoriId));
    setSinirMetin(kurusInputMetni(butce.sinirKurus));
    setHata(null);
  }

  function duzenlemeIptal() {
    setDuzenlenen(null);
    setKategoriId('');
    setSinirMetin('');
    setHata(null);
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setHata(null);

    const sinirKurus = kurusaCevir(sinirMetin);
    if (sinirKurus === null) {
      setHata('Geçerli bir pozitif sınır girin (ör. 1000,00).');
      return;
    }

    setKaydediliyor(true);
    try {
      if (duzenlenen) {
        await istekGonder(`/butceler/${duzenlenen.id}`, {
          metot: 'PUT',
          govde: { sinirKurus },
          token,
        });
        duzenlemeIptal();
      } else {
        if (!kategoriId) {
          setHata('Lütfen bir gider kategorisi seçin.');
          return;
        }
        await istekGonder('/butceler', {
          metot: 'POST',
          govde: {
            kategoriId: Number(kategoriId),
            ay,
            sinirKurus,
          },
          token,
        });
        setSinirMetin('');
        setKategoriId('');
      }
      butcelerDurum.yenile();
    } catch (err: unknown) {
      setHata(hataMesaji(err, 'Bütçe kaydedilemedi'));
    } finally {
      setKaydediliyor(false);
    }
  }

  async function butceSil(id: number) {
    if (!window.confirm('Bu bütçe sınırını silmek istiyor musunuz?')) return;
    setHata(null);
    try {
      await istekGonder(`/butceler/${id}`, { metot: 'DELETE', token });
      if (duzenlenen?.id === id) {
        duzenlemeIptal();
      }
      butcelerDurum.yenile();
    } catch (err: unknown) {
      setHata(hataMesaji(err, 'Bütçe silinemedi'));
    }
  }

  const liste = butcelerDurum.veri ?? [];

  return (
    <div className="sayfa-yigin">
      <div className="sayfa-baslik">
        <div>
          <h1>Aylık Bütçeler</h1>
          <p className="alt-metin">
            Gider kategorileri için aylık harcama üst sınırı belirleyin.
          </p>
        </div>
        <label className="yatay-etiket">
          Ay:
          <input
            type="month"
            value={ay}
            onChange={(e) => {
              if (e.target.value) {
                duzenlemeIptal();
                setParametreler({ ay: e.target.value });
              }
            }}
          />
        </label>
      </div>

      <div className="iki-sutun">
        <section className="kart">
          <h2>
            {duzenlenen
              ? `Bütçe Sınırını Güncelle (${duzenlenen.kategoriAdi})`
              : 'Yeni Bütçe Sınırı'}
          </h2>
          <HataKutusu mesaj={hata} onKapat={() => setHata(null)} />
          <form onSubmit={handleSubmit} className="form-dikey">
            {!duzenlenen && (
              <label>
                Gider Kategorisi
                <select
                  value={kategoriId}
                  onChange={(e) => {
                    setKategoriId(e.target.value);
                    setHata(null);
                  }}
                  required
                >
                  <option value="">Kategori seçin...</option>
                  {giderKategorileri.map((k) => (
                    <option key={k.id} value={String(k.id)}>
                      {k.ad}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <label>
              Aylık Sınır (TL, ör. 1000,00)
              <input
                type="text"
                inputMode="decimal"
                placeholder="ör. 1000,00"
                value={sinirMetin}
                onChange={(e) => {
                  setSinirMetin(e.target.value);
                  setHata(null);
                }}
                required
              />
            </label>
            <div className="satir-eylemler">
              <button type="submit" disabled={kaydediliyor}>
                {kaydediliyor
                  ? 'Kaydediliyor...'
                  : duzenlenen
                    ? 'Sınırı Güncelle'
                    : 'Bütçe Tanımla'}
              </button>
              {duzenlenen && (
                <button
                  type="button"
                  className="ikincil-dugme"
                  onClick={duzenlemeIptal}
                >
                  İptal
                </button>
              )}
            </div>
          </form>
        </section>

        <section className="kart">
          <h2>{ay} Bütçeleri</h2>
          {butcelerDurum.yukleniyor && (
            <p className="bilgi-kutu">Bütçeler yükleniyor...</p>
          )}
          {butcelerDurum.hata && (
            <p className="hata-kutu" role="alert">
              {butcelerDurum.hata}
            </p>
          )}
          {!butcelerDurum.yukleniyor && !butcelerDurum.hata && (
            <>
              {liste.length === 0 ? (
                <p className="bos-durum">
                  Bu ay için henüz bütçe sınırı tanımlanmadı.
                </p>
              ) : (
                <div className="tablo-kapsayici">
                  <table className="tablo">
                    <thead>
                      <tr>
                        <th>#</th>
                        <th>Kategori</th>
                        <th className="saga-hizali">Sınır</th>
                        <th className="saga-hizali">İşlem</th>
                      </tr>
                    </thead>
                    <tbody>
                      {liste.map((b) => (
                        <tr key={b.id}>
                          <td>#{b.id}</td>
                          <td>{b.kategoriAdi}</td>
                          <td className="saga-hizali">
                            {tlBicimle(b.sinirKurus)}
                          </td>
                          <td className="saga-hizali">
                            <div className="satir-eylemler">
                              <button
                                type="button"
                                className="ikincil-dugme"
                                onClick={() => duzenlemeBaslat(b)}
                              >
                                Düzenle
                              </button>
                              <button
                                type="button"
                                className="tehlike-dugme"
                                onClick={() => void butceSil(b.id)}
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
