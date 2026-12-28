import { useRef, useState, type FormEvent } from 'react';
import { hataMesaji, istekGonder, type YonetimKategori } from '../api/istemci';
import { HataKutusu } from '../bilesenler/HataKutusu';
import { useAuth } from '../context/AuthContext';
import { useYukle } from '../hooks/useYukle';

export function YonetimKategorilerSayfasi() {
  const { token } = useAuth();
  const adInputRef = useRef<HTMLInputElement | null>(null);

  const kategorilerDurum = useYukle<YonetimKategori[]>(
    (signal) =>
      istekGonder<YonetimKategori[]>('/yonetim/kategoriler', { token, signal }),
    [token],
  );

  const [ad, setAd] = useState('');
  const [tur, setTur] = useState<'gelir' | 'gider'>('gider');
  const [duzenlenen, setDuzenlenen] = useState<YonetimKategori | null>(null);
  const [hata, setHata] = useState<string | null>(null);
  const [listeHata, setListeHata] = useState<string | null>(null);
  const [kaydediliyor, setKaydediliyor] = useState(false);

  // Arama, tür ve durum filtresi
  const [arama, setArama] = useState('');
  const [turFiltre, setTurFiltre] = useState<'tumu' | 'gelir' | 'gider'>(
    'tumu',
  );
  const [durumFiltre, setDurumFiltre] = useState<'tumu' | 'aktif' | 'arsivli'>(
    'tumu',
  );

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setHata(null);
    setListeHata(null);

    const temizAd = ad.trim();
    if (!temizAd) {
      setHata('Kategori adı boş olamaz.');
      return;
    }

    if (duzenlenen) {
      if (
        temizAd !== duzenlenen.ad &&
        !window.confirm(
          `"${duzenlenen.ad}" kategorisinin adını "${temizAd}" olarak değiştirmek tüm kullanıcıların geçmiş işlem ve bütçe kayıtlarını etkileyecektir. Devam etmek istiyor musunuz?`,
        )
      ) {
        return;
      }
    }

    setKaydediliyor(true);
    try {
      if (duzenlenen) {
        await istekGonder(`/yonetim/kategoriler/${duzenlenen.id}`, {
          metot: 'PUT',
          govde: { ad: temizAd, tur: duzenlenen.tur },
          token,
        });
      } else {
        await istekGonder('/yonetim/kategoriler', {
          metot: 'POST',
          govde: { ad: temizAd, tur },
          token,
        });
      }
      setAd('');
      setDuzenlenen(null);
      kategorilerDurum.yenile();
    } catch (err: unknown) {
      setHata(hataMesaji(err, 'İşlem başarısız'));
    } finally {
      setKaydediliyor(false);
    }
  }

  async function kategoriArsivle(kategori: YonetimKategori) {
    if (
      !window.confirm(
        `"${kategori.ad}" varsayılan kategorisini arşivlemek (pasife almak) istediğinize emin misiniz?\n\nYeni işlem ve bütçe formlarında gizlenir; kullanıcıların geçmiş kayıtları korunur.`,
      )
    ) {
      return;
    }
    setListeHata(null);
    try {
      await istekGonder(`/yonetim/kategoriler/${kategori.id}`, {
        metot: 'DELETE',
        token,
      });
      if (duzenlenen?.id === kategori.id) {
        setDuzenlenen(null);
        setAd('');
      }
      kategorilerDurum.yenile();
    } catch (err: unknown) {
      setListeHata(hataMesaji(err, 'Kategori arşivlenemedi'));
    }
  }

  async function kategoriAktiflestir(kategori: YonetimKategori) {
    setListeHata(null);
    try {
      await istekGonder(`/yonetim/kategoriler/${kategori.id}/aktiflestir`, {
        metot: 'PATCH',
        token,
      });
      kategorilerDurum.yenile();
    } catch (err: unknown) {
      setListeHata(hataMesaji(err, 'Kategori aktifleştirilemedi'));
    }
  }

  const aramaKucuk = arama.trim().toLocaleLowerCase('tr-TR');
  const filtrelenmis = (kategorilerDurum.veri ?? []).filter((k) => {
    if (turFiltre !== 'tumu' && k.tur !== turFiltre) return false;
    if (durumFiltre === 'aktif' && !k.aktif) return false;
    if (durumFiltre === 'arsivli' && k.aktif) return false;
    if (aramaKucuk && !k.ad.toLocaleLowerCase('tr-TR').includes(aramaKucuk)) {
      return false;
    }
    return true;
  });

  return (
    <div className="sayfa-yigin">
      <div className="sayfa-baslik">
        <div>
          <h1>Kategori Yönetimi</h1>
          <p className="alt-metin">
            Tüm kullanıcıların erişebildiği varsayılan gelir ve gider
            kategorilerini yönetin. Kullanımdan kaldırılan kategoriler silinmez,
            arşivlenerek geçmiş kayıtlar korunur.
          </p>
        </div>
      </div>

      <div className="iki-sutun">
        <section className="kart">
          <h2>
            {duzenlenen
              ? 'Varsayılan Kategoriyi Düzenle'
              : 'Yeni Varsayılan Kategori'}
          </h2>
          <HataKutusu mesaj={hata} onKapat={() => setHata(null)} />
          {duzenlenen && (
            <p className="uyari-kutu" role="note">
              <strong>Dikkat:</strong> Varsayılan kategorinin adını değiştirmek
              tüm kullanıcıların geçmiş işlem ve bütçe kayıtlarını etkiler.
              Geçmiş kayıtların adını korumak istiyorsanız bunun yerine yeni
              kategori ekleyip bu kategoriyi <strong>arşivleyin</strong>.
            </p>
          )}
          <form onSubmit={handleSubmit} className="form-dikey">
            <label>
              Kategori Adı
              <input
                ref={adInputRef}
                type="text"
                value={ad}
                onChange={(e) => {
                  setAd(e.target.value);
                  setHata(null);
                  setListeHata(null);
                }}
                required
                placeholder="ör. Sağlık"
              />
            </label>
            <label>
              Tür
              <select
                value={tur}
                onChange={(e) => {
                  setTur(e.target.value as 'gelir' | 'gider');
                  setHata(null);
                  setListeHata(null);
                }}
                disabled={Boolean(duzenlenen)}
              >
                <option value="gider">Gider</option>
                <option value="gelir">Gelir</option>
              </select>
              {duzenlenen && (
                <span className="alt-metin">
                  Varsayılan kategorilerin türü sonradan değiştirilemez; farklı
                  tür için yeni kategori ekleyip bu kategoriyi arşivleyin.
                </span>
              )}
            </label>
            <div className="satir-eylemler">
              <button type="submit" disabled={kaydediliyor}>
                {kaydediliyor
                  ? 'Kaydediliyor...'
                  : duzenlenen
                    ? 'Adı Güncelle'
                    : 'Ekle'}
              </button>
              {duzenlenen && (
                <button
                  type="button"
                  className="ikincil-dugme"
                  onClick={() => {
                    setDuzenlenen(null);
                    setAd('');
                    setHata(null);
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

          <div className="yonetim-filtre">
            <label>
              Kategori Ara
              <input
                type="search"
                value={arama}
                onChange={(e) => {
                  setArama(e.target.value);
                  setListeHata(null);
                }}
                placeholder="Ad ile ara..."
              />
            </label>
            <label>
              Tür
              <select
                value={turFiltre}
                onChange={(e) => {
                  setTurFiltre(e.target.value as 'tumu' | 'gelir' | 'gider');
                  setListeHata(null);
                }}
              >
                <option value="tumu">Tümü</option>
                <option value="gelir">Gelir</option>
                <option value="gider">Gider</option>
              </select>
            </label>
            <label>
              Durum
              <select
                value={durumFiltre}
                onChange={(e) => {
                  setDurumFiltre(
                    e.target.value as 'tumu' | 'aktif' | 'arsivli',
                  );
                  setListeHata(null);
                }}
              >
                <option value="tumu">Tümü</option>
                <option value="aktif">Aktif</option>
                <option value="arsivli">Arşivli</option>
              </select>
            </label>
          </div>

          <HataKutusu mesaj={listeHata} onKapat={() => setListeHata(null)} />
          {kategorilerDurum.yukleniyor && (
            <p className="bilgi-kutu">Kategoriler yükleniyor...</p>
          )}
          {kategorilerDurum.hata && (
            <p className="hata-kutu" role="alert">
              {kategorilerDurum.hata}
            </p>
          )}

          {!kategorilerDurum.yukleniyor && !kategorilerDurum.hata && (
            <>
              {filtrelenmis.length === 0 ? (
                <p className="bos-durum">
                  Arama veya filtre ölçütüne uygun varsayılan kategori
                  bulunamadı.
                </p>
              ) : (
                <div className="tablo-kapsayici">
                  <table className="tablo">
                    <thead>
                      <tr>
                        <th>Ad</th>
                        <th>Tür</th>
                        <th>Durum</th>
                        <th className="saga-hizali">İşlem</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filtrelenmis.map((k) => (
                        <tr
                          key={k.id}
                          className={!k.aktif ? 'satir-arsivli' : undefined}
                        >
                          <td>{k.ad}</td>
                          <td>
                            <span className={`tur-etiket ${k.tur}`}>
                              {k.tur === 'gelir' ? 'Gelir' : 'Gider'}
                            </span>
                          </td>
                          <td>
                            <span
                              className={`durum-etiket ${k.aktif ? 'normal' : 'arsivli'}`}
                            >
                              {k.aktif ? 'Aktif' : 'Arşivli'}
                            </span>
                          </td>
                          <td className="saga-hizali">
                            <div className="satir-eylemler">
                              {k.aktif ? (
                                <>
                                  <button
                                    type="button"
                                    className="ikincil-dugme"
                                    onClick={() => {
                                      setDuzenlenen(k);
                                      setAd(k.ad);
                                      setTur(k.tur);
                                      setHata(null);
                                      setListeHata(null);
                                      adInputRef.current?.focus();
                                    }}
                                  >
                                    Düzenle
                                  </button>
                                  <button
                                    type="button"
                                    className="uyari-dugme"
                                    onClick={() => void kategoriArsivle(k)}
                                  >
                                    Arşivle
                                  </button>
                                </>
                              ) : (
                                <button
                                  type="button"
                                  className="ikincil-dugme"
                                  onClick={() => void kategoriAktiflestir(k)}
                                >
                                  Aktifleştir
                                </button>
                              )}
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
