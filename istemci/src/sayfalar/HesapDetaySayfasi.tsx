import { useEffect, useState, type FormEvent } from 'react';
import { Link, useNavigate, useParams } from 'react-router';
import { hataMesaji, istekGonder, type Hesap } from '../api/istemci';
import { HataKutusu } from '../bilesenler/HataKutusu';
import { useAuth } from '../context/AuthContext';
import {
  kurusInputMetni,
  kurusaCevir,
  tlBicimle,
} from '../yardimcilar/para';

export function HesapDetaySayfasi() {
  const { id } = useParams();
  const { token } = useAuth();
  const navigate = useNavigate();

  const [hesap, setHesap] = useState<Hesap | null>(null);
  const [ad, setAd] = useState('');
  const [tur, setTur] = useState<'nakit' | 'banka' | 'kredi'>('banka');
  const [acilisMetin, setAcilisMetin] = useState('0,00');
  const [yukleniyor, setYukleniyor] = useState(true);
  const [detayHata, setDetayHata] = useState<string | null>(null);
  const [formHata, setFormHata] = useState<string | null>(null);
  const [kaydediliyor, setKaydediliyor] = useState(false);

  useEffect(() => {
    if (!id) return;
    const denetleyici = new AbortController();
    setYukleniyor(true);
    setDetayHata(null);

    istekGonder<Hesap>(`/hesaplar/${id}`, {
      token,
      signal: denetleyici.signal,
    })
      .then((veri) => {
        if (denetleyici.signal.aborted) return;
        setHesap(veri);
        setAd(veri.ad);
        setTur(veri.tur);
        setAcilisMetin(kurusInputMetni(veri.acilisKurus));
      })
      .catch((err: unknown) => {
        if (denetleyici.signal.aborted) return;
        if (err instanceof DOMException && err.name === 'AbortError') return;
        setDetayHata(hataMesaji(err, 'Hesap yüklenemedi'));
      })
      .finally(() => {
        if (!denetleyici.signal.aborted) {
          setYukleniyor(false);
        }
      });

    return () => denetleyici.abort();
  }, [id, token]);

  const alanlarKilitli = (hesap?.islemSayisi ?? 0) > 0;

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!id) return;
    setFormHata(null);

    const gonderilecekTur = alanlarKilitli && hesap ? hesap.tur : tur;
    const acilisKurus =
      alanlarKilitli && hesap
        ? hesap.acilisKurus
        : kurusaCevir(acilisMetin, true);
    if (acilisKurus === null) {
      setFormHata('Geçerli bir açılış bakiyesi girin (ör. 1500,00 veya 0).');
      return;
    }

    setKaydediliyor(true);
    try {
      await istekGonder(`/hesaplar/${id}`, {
        metot: 'PUT',
        govde: { ad: ad.trim(), tur: gonderilecekTur, acilisKurus },
        token,
      });
      navigate('/hesaplar');
    } catch (err: unknown) {
      setFormHata(hataMesaji(err, 'Hesap güncellenemedi'));
    } finally {
      setKaydediliyor(false);
    }
  }

  async function hesapSil() {
    if (!id) return;
    if (
      !window.confirm(
        'Bu hesabı silerseniz hesaba bağlı tüm işlemler de silinir. Devam edilsin mi?',
      )
    ) {
      return;
    }
    setFormHata(null);
    try {
      await istekGonder(`/hesaplar/${id}`, { metot: 'DELETE', token });
      navigate('/hesaplar');
    } catch (err: unknown) {
      setFormHata(hataMesaji(err, 'Hesap silinemedi'));
    }
  }

  return (
    <div className="sayfa-yigin">
      <div className="sayfa-baslik">
        <div>
          <h1>Hesabı Düzenle</h1>
          {hesap && (
            <p className="alt-metin">
              Güncel bakiye: <strong>{tlBicimle(hesap.guncelBakiyeKurus)}</strong>
            </p>
          )}
        </div>
        <Link to="/hesaplar" className="ikincil-dugme dugme-link-ikincil">
          ← Hesaplara Dön
        </Link>
      </div>

      <section className="kart dar-kart">
        {yukleniyor ? (
          <p className="bilgi-kutu">Hesap bilgileri yükleniyor...</p>
        ) : detayHata ? (
          <div className="sayfa-yigin">
            <p className="hata-kutu" role="alert">
              {detayHata}
            </p>
            <Link to="/hesaplar" className="dugme-link">
              Hesaplarıma Dön
            </Link>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="form-dikey">
            <HataKutusu mesaj={formHata} onKapat={() => setFormHata(null)} />

            <label>
              Hesap Adı
              <input
                type="text"
                value={ad}
                onChange={(e) => {
                  setAd(e.target.value);
                  setFormHata(null);
                }}
                required
              />
            </label>

            <label>
              Tür
              <select
                value={tur}
                onChange={(e) => {
                  setTur(e.target.value as 'nakit' | 'banka' | 'kredi');
                  setFormHata(null);
                }}
                disabled={alanlarKilitli}
              >
                <option value="banka">Banka</option>
                <option value="nakit">Nakit</option>
                <option value="kredi">Kredi</option>
              </select>
            </label>

            <label>
              Açılış Bakiyesi (TL, ör. 1500,00)
              <input
                type="text"
                inputMode="decimal"
                value={acilisMetin}
                onChange={(e) => {
                  setAcilisMetin(e.target.value);
                  setFormHata(null);
                }}
                disabled={alanlarKilitli}
                required
              />
              {alanlarKilitli && (
                <span className="alt-metin">
                  Bu hesapta işlem geçmişi bulunduğu için hesap türü ve açılış
                  bakiyesi değiştirilemez.
                </span>
              )}
            </label>

            <div className="satir-eylemler">
              <button type="submit" disabled={kaydediliyor}>
                {kaydediliyor ? 'Kaydediliyor...' : 'Değişiklikleri Kaydet'}
              </button>
              <button
                type="button"
                className="tehlike-dugme"
                onClick={() => void hesapSil()}
              >
                Hesabı Sil
              </button>
            </div>
          </form>
        )}
      </section>
    </div>
  );
}
