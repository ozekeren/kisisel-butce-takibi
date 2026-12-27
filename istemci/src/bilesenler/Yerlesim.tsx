import { Link, NavLink, Outlet } from 'react-router';
import { useAuth } from '../context/AuthContext';

export function Yerlesim() {
  const { kullanici, cikisYap } = useAuth();
  const yoneticiMi = kullanici?.rol === 'yonetici';

  return (
    <div className="uygulama-kapsayici">
      <header className="ust-cubuk">
        <div className="ust-ic">
          <Link to={yoneticiMi ? '/yonetim' : '/'} className="marka">
            Kişisel Bütçe
          </Link>
          <nav
            className="menu"
            aria-label={yoneticiMi ? 'Yönetici menüsü' : 'Ana menü'}
          >
            {yoneticiMi ? (
              <>
                <NavLink to="/yonetim" end>
                  Genel Bakış
                </NavLink>
                <NavLink to="/yonetim/kategoriler">Kategori Yönetimi</NavLink>
              </>
            ) : (
              <>
                <NavLink to="/" end>
                  Özet
                </NavLink>
                <NavLink to="/islemler">İşlemler</NavLink>
                <NavLink to="/hesaplar">Hesaplar</NavLink>
                <NavLink to="/kategoriler">Kategoriler</NavLink>
                <NavLink to="/butceler">Bütçeler</NavLink>
                <NavLink to="/raporlar">Raporlar</NavLink>
              </>
            )}
          </nav>
          <div className="kullanici-alani">
            <span className="rozet">{kullanici?.kullaniciAdi}</span>
            <button type="button" className="ikincil-dugme" onClick={cikisYap}>
              Çıkış
            </button>
          </div>
        </div>
      </header>

      <main className="ana-icerik">
        <Outlet />
      </main>
    </div>
  );
}
