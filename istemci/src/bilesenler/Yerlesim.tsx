import { NavLink, Outlet } from 'react-router';
import { useAuth } from '../context/AuthContext';

export function Yerlesim() {
  const { kullanici, cikisYap } = useAuth();

  return (
    <div className="uygulama-kapsayici">
      <header className="ust-cubuk">
        <div className="ust-ic">
          <div className="marka">Kişisel Bütçe</div>
          <nav className="menu" aria-label="Ana menü">
            <NavLink to="/" end>
              Özet
            </NavLink>
            <NavLink to="/islemler">İşlemler</NavLink>
            <NavLink to="/hesaplar">Hesaplar</NavLink>
            <NavLink to="/butceler">Bütçeler</NavLink>
            {kullanici?.rol === 'yonetici' && (
              <NavLink to="/yonetim">Yönetim</NavLink>
            )}
          </nav>
          <div className="kullanici-alani">
            <span className="rozet">
              {kullanici?.kullaniciAdi} ({kullanici?.rol})
            </span>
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
