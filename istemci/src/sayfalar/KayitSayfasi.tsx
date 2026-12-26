import { useState, type FormEvent } from 'react';
import { Link, Navigate, useNavigate } from 'react-router';
import { istekGonder } from '../api/istemci';
import { HataKutusu } from '../bilesenler/HataKutusu';
import { useAuth } from '../context/AuthContext';

export function KayitSayfasi() {
  const { kullanici, girisYap } = useAuth();
  const navigate = useNavigate();

  const [kullaniciAdi, setKullaniciAdi] = useState('');
  const [sifre, setSifre] = useState('');
  const [sifreTekrar, setSifreTekrar] = useState('');
  const [hata, setHata] = useState<string | null>(null);
  const [gonderiliyor, setGonderiliyor] = useState(false);

  if (kullanici) {
    return <Navigate to="/" replace />;
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setHata(null);

    if (kullaniciAdi.trim().length < 3) {
      setHata('Kullanıcı adı en az 3 karakter olmalıdır.');
      return;
    }
    if (sifre.length < 6) {
      setHata('Şifre en az 6 karakter olmalıdır.');
      return;
    }
    if (sifre !== sifreTekrar) {
      setHata('Şifreler birbiriyle eşleşmiyor.');
      return;
    }

    setGonderiliyor(true);
    try {
      await istekGonder('/auth/kayit', {
        metot: 'POST',
        govde: { kullaniciAdi: kullaniciAdi.trim(), sifre },
      });
      await girisYap(kullaniciAdi.trim(), sifre);
      navigate('/', { replace: true });
    } catch (err: unknown) {
      setHata(err instanceof Error ? err.message : 'Kayıt oluşturulamadı');
    } finally {
      setGonderiliyor(false);
    }
  }

  return (
    <div className="kimlik-kapsayici">
      <section className="kart kimlik-kart">
        <h1>Kayıt Ol</h1>
        <p className="alt-metin">Yeni bir kişisel bütçe hesabı oluşturun.</p>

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
              minLength={3}
              autoComplete="username"
            />
          </label>

          <label>
            Şifre (en az 6 karakter)
            <input
              type="password"
              value={sifre}
              onChange={(e) => {
                setSifre(e.target.value);
                setHata(null);
              }}
              required
              minLength={6}
              autoComplete="new-password"
            />
          </label>

          <label>
            Şifre Tekrar
            <input
              type="password"
              value={sifreTekrar}
              onChange={(e) => {
                setSifreTekrar(e.target.value);
                setHata(null);
              }}
              required
              minLength={6}
              autoComplete="new-password"
            />
          </label>

          <button type="submit" disabled={gonderiliyor}>
            {gonderiliyor ? 'Kaydediliyor...' : 'Kayıt Ol'}
          </button>
        </form>

        <p className="alt-baglanti">
          Zaten hesabınız var mı? <Link to="/giris">Giriş yapın</Link>
        </p>
      </section>
    </div>
  );
}
