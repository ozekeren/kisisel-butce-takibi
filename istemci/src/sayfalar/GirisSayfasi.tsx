import { useState, type FormEvent } from 'react';
import { Link, Navigate, useNavigate } from 'react-router';
import { HataKutusu } from '../bilesenler/HataKutusu';
import { useAuth } from '../context/AuthContext';

export function GirisSayfasi() {
  const { kullanici, girisYap } = useAuth();
  const navigate = useNavigate();

  const [kullaniciAdi, setKullaniciAdi] = useState('');
  const [sifre, setSifre] = useState('');
  const [hata, setHata] = useState<string | null>(null);
  const [gonderiliyor, setGonderiliyor] = useState(false);

  if (kullanici) {
    return (
      <Navigate
        to={kullanici.rol === 'yonetici' ? '/yonetim' : '/'}
        replace
      />
    );
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setHata(null);
    setGonderiliyor(true);
    try {
      const profil = await girisYap(kullaniciAdi.trim(), sifre);
      navigate(profil.rol === 'yonetici' ? '/yonetim' : '/', { replace: true });
    } catch (err: unknown) {
      setHata(err instanceof Error ? err.message : 'Giriş başarısız');
    } finally {
      setGonderiliyor(false);
    }
  }

  return (
    <div className="kimlik-kapsayici">
      <section className="kart kimlik-kart">
        <h1>Giriş Yap</h1>
        <p className="alt-metin">Kişisel Bütçe Takibi hesabınıza erişin.</p>

        <HataKutusu mesaj={hata} onKapat={() => setHata(null)} />

        <form onSubmit={handleSubmit} className="form-dikey">
          <label>
            Kullanıcı Adı
            <input
              type="text"
              value={kullaniciAdi}
              onChange={(e) => {
                setKullaniciAdi(e.target.value);
                setHata(null);
              }}
              required
              autoComplete="username"
            />
          </label>

          <label>
            Şifre
            <input
              type="password"
              value={sifre}
              onChange={(e) => {
                setSifre(e.target.value);
                setHata(null);
              }}
              required
              autoComplete="current-password"
            />
          </label>

          <button type="submit" disabled={gonderiliyor}>
            {gonderiliyor ? 'Giriş yapılıyor...' : 'Giriş Yap'}
          </button>
        </form>

        <p className="alt-baglanti">
          Hesabınız yok mu? <Link to="/kayit">Kayıt olun</Link>
        </p>
      </section>
    </div>
  );
}
