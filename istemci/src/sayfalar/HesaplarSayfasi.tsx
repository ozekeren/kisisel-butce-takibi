import { useState, type FormEvent } from 'react';
import { Link } from 'react-router';
import { hataMesaji, istekGonder, type Hesap } from '../api/istemci';
import { HataKutusu } from '../bilesenler/HataKutusu';
import { useAuth } from '../context/AuthContext';
import { useYukle } from '../hooks/useYukle';
import { kurusaCevir, tlBicimle } from '../yardimcilar/para';

export function HesaplarSayfasi() {
  const { token, cikisYap } = useAuth();

  const hesaplarDurum = useYukle<Hesap[]>(
    (signal) => istekGonder<Hesap[]>('/hesaplar', { token, signal }),
    [token],
  );

  // Yeni hesap formu
  const [ad, setAd] = useState('');
  const [tur, setTur] = useState<'nakit' | 'banka' | 'kredi'>('banka');
  const [acilisMetin, setAcilisMetin] = useState('0,00');
  const [hesapHata, setHesapHata] = useState<string | null>(null);
  const [hesapKaydediliyor, setHesapKaydediliyor] = useState(false);

  // Kullanıcı hesabını kalıcı silme (E1)
  const [silmeAcik, setSilmeAcik] = useState(false);
  const [silmeSifre, setSilmeSifre] = useState('');
  const [silmeHata, setSilmeHata] = useState<string | null>(null);
  const [silmeYukleniyor, setSilmeYukleniyor] = useState(false);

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
      setHesapHata(hataMesaji(err, 'Hesap eklenemedi'));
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
    try {
      await istekGonder(`/hesaplar/${id}`, { metot: 'DELETE', token });
      hesaplarDurum.yenile();
    } catch (err: unknown) {
      setHesapHata(hataMesaji(err, 'Hesap silinemedi'));
    }
  }

  const hesaplar = hesaplarDurum.veri ?? [];

  return (
    <div className="sayfa-yigin">
      <div className="sayfa-baslik">
        <div>
          <h1>Hesaplar</h1>
          <p className="alt-metin">
            Nakit, banka veya kredi kartı hesaplarınızı ve güncel bakiyelerinizi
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
                      <span className="rozet">
                        #{h.id} · {h.tur}
                      </span>
                    </div>
                    <p className="bakiye-deger">
                      {tlBicimle(h.guncelBakiyeKurus)}
                    </p>
                    <p className="alt-metin">
                      Açılış: {tlBicimle(h.acilisKurus)}
                    </p>
                    <div className="satir-eylemler">
                      <Link to={`/hesaplar/${h.id}`} className="kucuk-link">
                        Düzenle
                      </Link>
                      <button
                        type="button"
                        className="tehlike-dugme"
                        onClick={() => void hesapSil(h.id)}
                      >
                        Hesabı Sil
                      </button>
                    </div>
                  </article>
                ))}
              </div>
            )}
          </>
        )}
      </section>

      <section className="kart dar-kart">
        <h2>Yeni Hesap Ekle</h2>
        <HataKutusu mesaj={hesapHata} onKapat={() => setHesapHata(null)} />
        <form onSubmit={hesapEkle} className="form-dikey">
          <label>
            Hesap Adı
            <input
              type="text"
              value={ad}
              onChange={(e) => {
                setAd(e.target.value);
                setHesapHata(null);
              }}
              required
              placeholder="ör. Ziraat Bankası"
            />
          </label>
          <label>
            Tür
            <select
              value={tur}
              onChange={(e) => {
                setTur(e.target.value as 'nakit' | 'banka' | 'kredi');
                setHesapHata(null);
              }}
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
                setHesapHata(null);
              }}
              required
            />
          </label>
          <button type="submit" disabled={hesapKaydediliyor}>
            {hesapKaydediliyor ? 'Ekleniyor...' : 'Hesap Ekle'}
          </button>
        </form>
      </section>

      <section className="kart dar-kart tehlike-kart">
        <h2>Kullanıcı Hesabını Sil</h2>
        <p className="alt-metin">
          Kullanıcı hesabınızı kalıcı olarak sildiğinizde tüm finansal
          hesaplarınız, kişisel kategorileriniz, işlemleriniz ve bütçeleriniz
          geri alınamaz biçimde silinir.
        </p>
        <HataKutusu mesaj={silmeHata} onKapat={() => setSilmeHata(null)} />

        {!silmeAcik ? (
          <div className="tehlike-aksiyon">
            <button
              type="button"
              className="tehlike-dugme"
              onClick={() => {
                setSilmeAcik(true);
                setSilmeHata(null);
                setSilmeSifre('');
              }}
            >
              Kullanıcı Hesabımı Sil
            </button>
          </div>
        ) : (
          <form
            className="form-dikey tehlike-form"
            onSubmit={async (e: FormEvent) => {
              e.preventDefault();
              setSilmeHata(null);
              if (!silmeSifre) {
                setSilmeHata('Devam etmek için mevcut şifrenizi girin.');
                return;
              }
              if (
                !window.confirm(
                  'Kullanıcı hesabınız ve tüm verileriniz kalıcı olarak silinecek. Onaylıyor musunuz?',
                )
              ) {
                return;
              }
              setSilmeYukleniyor(true);
              try {
                await istekGonder('/auth/ben', {
                  metot: 'DELETE',
                  govde: { sifre: silmeSifre },
                  token,
                });
                cikisYap();
              } catch (err: unknown) {
                setSilmeHata(hataMesaji(err, 'Kullanıcı hesabı silinemedi'));
              } finally {
                setSilmeYukleniyor(false);
              }
            }}
          >
            <label>
              Onay için mevcut şifreniz
              <input
                type="password"
                autoComplete="current-password"
                value={silmeSifre}
                onChange={(e) => {
                  setSilmeSifre(e.target.value);
                  setSilmeHata(null);
                }}
                required
              />
            </label>
            <div className="satir-eylemler">
              <button
                type="submit"
                className="tehlike-dugme-dolu"
                disabled={silmeYukleniyor}
              >
                {silmeYukleniyor
                  ? 'Siliniyor...'
                  : 'Hesabı Kalıcı Olarak Sil'}
              </button>
              <button
                type="button"
                className="ikincil-dugme"
                onClick={() => {
                  setSilmeAcik(false);
                  setSilmeSifre('');
                  setSilmeHata(null);
                }}
              >
                İptal
              </button>
            </div>
          </form>
        )}
      </section>
    </div>
  );
}
