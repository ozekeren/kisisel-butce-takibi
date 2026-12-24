import { useState, type FormEvent } from 'react';
import { istekGonder, type Hesap, type Kategori } from '../api/istemci';
import { useAuth } from '../context/AuthContext';
import { useYukle } from '../hooks/useYukle';
import { kurusaCevir, tlBicimle } from '../yardimcilar/para';

export function HesaplarSayfasi() {
  const { token } = useAuth();

  const hesaplarDurum = useYukle<Hesap[]>(
    (signal) => istekGonder<Hesap[]>('/hesaplar', { token, signal }),
    [token],
  );
  const kategorilerDurum = useYukle<Kategori[]>(
    (signal) => istekGonder<Kategori[]>('/kategoriler', { token, signal }),
    [token],
  );

  // Yeni hesap formu
  const [ad, setAd] = useState('');
  const [tur, setTur] = useState<'nakit' | 'banka' | 'kredi'>('banka');
  const [acilisMetin, setAcilisMetin] = useState('0,00');
  const [hesapHata, setHesapHata] = useState<string | null>(null);
  const [hesapKaydediliyor, setHesapKaydediliyor] = useState(false);

  // Kullanıcıya özel kategori formu
  const [katAd, setKatAd] = useState('');
  const [katTur, setKatTur] = useState<'gelir' | 'gider'>('gider');
  const [katHata, setKatHata] = useState<string | null>(null);
  const [katKaydediliyor, setKatKaydediliyor] = useState(false);

  async function hesapEkle(e: FormEvent) {
    e.preventDefault();
    setHesapHata(null);
    const acilisKurus = kurusaCevir(acilisMetin, true);
    if (acilisKurus === null) {
      setHesapHata('Geçerli bir açılış bakiyesi girin (ör. 1500,00 veya 0).');
      return;
    }

    setHesapKaydediliyor(true);
    try {
      await istekGonder('/hesaplar', {
        metot: 'POST',
        govde: { ad: ad.trim(), tur, acilisKurus },
        token,
      });
      setAd('');
      setAcilisMetin('0,00');
      hesaplarDurum.yenile();
    } catch (err: unknown) {
      setHesapHata(err instanceof Error ? err.message : 'Hesap eklenemedi');
    } finally {
      setHesapKaydediliyor(false);
    }
  }

  async function hesapSil(id: number) {
    if (
      !window.confirm(
        'Bu hesabı silerseniz hesaba bağlı tüm işlemler de silinir. Devam edilsin mi?',
      )
    ) {
      return;
    }
    await istekGonder(`/hesaplar/${id}`, { metot: 'DELETE', token });
    hesaplarDurum.yenile();
  }

  async function ozelKategoriEkle(e: FormEvent) {
    e.preventDefault();
    setKatHata(null);
    setKatKaydediliyor(true);
    try {
      await istekGonder('/kategoriler', {
        metot: 'POST',
        govde: { ad: katAd.trim(), tur: katTur },
        token,
      });
      setKatAd('');
      kategorilerDurum.yenile();
    } catch (err: unknown) {
      setKatHata(err instanceof Error ? err.message : 'Kategori eklenemedi');
    } finally {
      setKatKaydediliyor(false);
    }
  }

  const hesaplar = hesaplarDurum.veri ?? [];
  const kategoriler = kategorilerDurum.veri ?? [];

  return (
    <div className="sayfa-yigin">
      <div className="sayfa-baslik">
        <div>
          <h1>Hesaplar &amp; Kategoriler</h1>
          <p className="alt-metin">
            Nakit, banka veya kredi hesaplarınızı ve kişisel kategorilerinizi
            yönetin.
          </p>
        </div>
      </div>

      <section className="kart">
        <h2>Hesaplarım</h2>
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
              <p className="bos-durum">Henüz bir hesabınız yok.</p>
            ) : (
              <div className="hesap-izgara">
                {hesaplar.map((h) => (
                  <article key={h.id} className="hesap-kart">
                    <div className="hesap-ust">
                      <strong>{h.ad}</strong>
                      <span className="rozet">{h.tur}</span>
                    </div>
                    <p className="bakiye-deger">
                      {tlBicimle(h.guncelBakiyeKurus)}
                    </p>
                    <p className="alt-metin">
                      Açılış: {tlBicimle(h.acilisKurus)}
                    </p>
                    <button
                      type="button"
                      className="tehlike-dugme"
                      onClick={() => void hesapSil(h.id)}
                    >
                      Hesabı Sil
                    </button>
                  </article>
                ))}
              </div>
            )}
          </>
        )}
      </section>

      <div className="iki-sutun">
        <section className="kart">
          <h2>Yeni Hesap Ekle</h2>
          {hesapHata && (
            <p className="hata-kutu" role="alert">
              {hesapHata}
            </p>
          )}
          <form onSubmit={hesapEkle} className="form-dikey">
            <label>
              Hesap Adı
              <input
                type="text"
                value={ad}
                onChange={(e) => setAd(e.target.value)}
                required
                placeholder="ör. Ziraat Bankası"
              />
            </label>
            <label>
              Tür
              <select
                value={tur}
                onChange={(e) =>
                  setTur(e.target.value as 'nakit' | 'banka' | 'kredi')
                }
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
                onChange={(e) => setAcilisMetin(e.target.value)}
                required
              />
            </label>
            <button type="submit" disabled={hesapKaydediliyor}>
              {hesapKaydediliyor ? 'Ekleniyor...' : 'Hesap Ekle'}
            </button>
          </form>
        </section>

        <section className="kart">
          <h2>Kişisel Kategori Ekle</h2>
          {katHata && (
            <p className="hata-kutu" role="alert">
              {katHata}
            </p>
          )}
          <form onSubmit={ozelKategoriEkle} className="form-dikey">
            <label>
              Kategori Adı
              <input
                type="text"
                value={katAd}
                onChange={(e) => setKatAd(e.target.value)}
                required
                placeholder="ör. Spor Salonu"
              />
            </label>
            <label>
              Tür
              <select
                value={katTur}
                onChange={(e) => setKatTur(e.target.value as 'gelir' | 'gider')}
              >
                <option value="gider">Gider</option>
                <option value="gelir">Gelir</option>
              </select>
            </label>
            <button type="submit" disabled={katKaydediliyor}>
              {katKaydediliyor ? 'Ekleniyor...' : 'Kategori Ekle'}
            </button>
          </form>

          <div className="kategori-etiketler">
            {kategoriler.map((k) => (
              <span key={k.id} className={`tur-etiket ${k.tur}`}>
                {k.ad} {k.varsayilan ? '(varsayılan)' : '(özel)'}
              </span>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
