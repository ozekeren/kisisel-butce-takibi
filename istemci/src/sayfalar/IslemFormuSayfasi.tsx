import { useEffect, useState, type FormEvent } from 'react';
import { Link, useNavigate, useParams } from 'react-router';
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
import {
  bugununTarihi,
  kurusInputMetni,
  kurusaCevir,
} from '../yardimcilar/para';

export function IslemFormuSayfasi() {
  const { id } = useParams();
  const duzenlemeModu = Boolean(id);
  const { token } = useAuth();
  const navigate = useNavigate();

  const [hesapId, setHesapId] = useState('');
  const [kategoriId, setKategoriId] = useState('');
  const [mevcutKategori, setMevcutKategori] = useState<{
    id: number;
    ad: string;
    tur: 'gelir' | 'gider';
  } | null>(null);
  const [tutarMetin, setTutarMetin] = useState('');
  const [tarih, setTarih] = useState(bugununTarihi);
  const [aciklama, setAciklama] = useState('');
  const [detayHata, setDetayHata] = useState<string | null>(null);
  const [hata, setHata] = useState<string | null>(null);
  const [yukleniyorDetay, setYukleniyorDetay] = useState(duzenlemeModu);
  const [kaydediliyor, setKaydediliyor] = useState(false);

  const hesaplarDurum = useYukle<Hesap[]>(
    (signal) => istekGonder<Hesap[]>('/hesaplar', { token, signal }),
    [token],
  );
  const kategorilerDurum = useYukle<Kategori[]>(
    (signal) => istekGonder<Kategori[]>('/kategoriler', { token, signal }),
    [token],
  );

  useEffect(() => {
    if (!duzenlemeModu || !id) {
      setHesapId('');
      setKategoriId('');
      setMevcutKategori(null);
      setTutarMetin('');
      setTarih(bugununTarihi());
      setAciklama('');
      setDetayHata(null);
      setHata(null);
      setYukleniyorDetay(false);
      return;
    }
    const denetleyici = new AbortController();
    setYukleniyorDetay(true);
    setDetayHata(null);
    setHata(null);

    istekGonder<Islem>(`/islemler/${id}`, {
      token,
      signal: denetleyici.signal,
    })
      .then((islem) => {
        if (denetleyici.signal.aborted) return;
        setHesapId(String(islem.hesapId));
        setKategoriId(String(islem.kategoriId));
        setMevcutKategori({
          id: islem.kategoriId,
          ad: islem.kategoriAdi,
          tur: islem.kategoriTuru,
        });
        setTutarMetin(kurusInputMetni(islem.tutarKurus));
        setTarih(islem.tarih);
        setAciklama(islem.aciklama);
      })
      .catch((err: unknown) => {
        if (denetleyici.signal.aborted) return;
        if (err instanceof DOMException && err.name === 'AbortError') return;
        setDetayHata(hataMesaji(err, 'İşlem yüklenemedi'));
      })
      .finally(() => {
        if (!denetleyici.signal.aborted) {
          setYukleniyorDetay(false);
        }
      });

    return () => denetleyici.abort();
  }, [duzenlemeModu, id, token]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setHata(null);

    const tutarKurus = kurusaCevir(tutarMetin);
    if (tutarKurus === null) {
      setHata('Geçerli bir pozitif tutar girin (ör. 1200,50).');
      return;
    }
    if (!hesapId || !kategoriId) {
      setHata('Lütfen hesap ve kategori seçin.');
      return;
    }

    setKaydediliyor(true);
    try {
      const govde = {
        hesapId: Number(hesapId),
        kategoriId: Number(kategoriId),
        tutarKurus,
        tarih,
        aciklama: aciklama.trim(),
      };
      if (duzenlemeModu && id) {
        await istekGonder(`/islemler/${id}`, { metot: 'PUT', govde, token });
      } else {
        await istekGonder('/islemler', { metot: 'POST', govde, token });
      }
      navigate('/islemler');
    } catch (err: unknown) {
      setHata(hataMesaji(err, 'İşlem kaydedilemedi.'));
    } finally {
      setKaydediliyor(false);
    }
  }

  const hesaplar = hesaplarDurum.veri ?? [];
  const kategoriler = kategorilerDurum.veri ?? [];
  const arsivliMevcutKategori =
    duzenlemeModu &&
    mevcutKategori &&
    !kategoriler.some((k) => k.id === mevcutKategori.id)
      ? mevcutKategori
      : null;

  return (
    <div className="sayfa-yigin">
      <div className="sayfa-baslik">
        <h1>
          {duzenlemeModu ? 'İşlemi Düzenle' : 'Yeni İşlem Ekle'}
        </h1>
        <Link to="/islemler" className="ikincil-dugme dugme-link-ikincil">
          ← İşlemlere Dön
        </Link>
      </div>

      <section className="kart dar-kart">
        {yukleniyorDetay || hesaplarDurum.yukleniyor || kategorilerDurum.yukleniyor ? (
          <p className="bilgi-kutu">Form verileri yükleniyor...</p>
        ) : detayHata ? (
          <div className="sayfa-yigin">
            <p className="hata-kutu" role="alert">
              {detayHata}
            </p>
            <Link to="/islemler" className="dugme-link">
              İşlemlere Dön
            </Link>
          </div>
        ) : hesaplar.length === 0 ? (
          <div className="bos-durum">
            <p>İşlem ekleyebilmek için önce en az bir hesap oluşturmalısınız.</p>
            <Link to="/hesaplar" className="dugme-link">
              Hesap Oluştur
            </Link>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="form-dikey">
            <HataKutusu mesaj={hata} onKapat={() => setHata(null)} />

            <label>
              Hesap
              <select
                value={hesapId}
                onChange={(e) => {
                  setHesapId(e.target.value);
                  setHata(null);
                }}
                required
              >
                <option value="">Hesap seçin...</option>
                {hesaplar.map((h) => (
                  <option key={h.id} value={String(h.id)}>
                    {h.ad} ({h.tur})
                  </option>
                ))}
              </select>
            </label>

            <label>
              Kategori
              <select
                value={kategoriId}
                onChange={(e) => {
                  setKategoriId(e.target.value);
                  setHata(null);
                }}
                required
              >
                <option value="">Kategori seçin...</option>
                {arsivliMevcutKategori && (
                  <option value={String(arsivliMevcutKategori.id)}>
                    {arsivliMevcutKategori.ad} —{' '}
                    {arsivliMevcutKategori.tur === 'gelir' ? 'Gelir' : 'Gider'}{' '}
                    (Arşivli)
                  </option>
                )}
                {kategoriler.map((k) => (
                  <option key={k.id} value={String(k.id)}>
                    {k.ad} — {k.tur === 'gelir' ? 'Gelir' : 'Gider'}
                  </option>
                ))}
              </select>
            </label>

            <label>
              Tutar (TL — virgül ile ondalık, ör. 125,50)
              <input
                type="text"
                inputMode="decimal"
                placeholder="ör. 250,00"
                value={tutarMetin}
                onChange={(e) => {
                  setTutarMetin(e.target.value);
                  setHata(null);
                }}
                required
              />
            </label>

            <label>
              Tarih
              <input
                type="date"
                value={tarih}
                onChange={(e) => {
                  setTarih(e.target.value);
                  setHata(null);
                }}
                required
              />
            </label>

            <label>
              Açıklama (isteğe bağlı)
              <input
                type="text"
                maxLength={255}
                value={aciklama}
                onChange={(e) => {
                  setAciklama(e.target.value);
                  setHata(null);
                }}
                placeholder="ör. Haftalık market alışverişi"
              />
            </label>

            <button type="submit" disabled={kaydediliyor}>
              {kaydediliyor
                ? 'Kaydediliyor...'
                : duzenlemeModu
                  ? 'Değişiklikleri Kaydet'
                  : 'İşlemi Kaydet'}
            </button>
          </form>
        )}
      </section>
    </div>
  );
}
