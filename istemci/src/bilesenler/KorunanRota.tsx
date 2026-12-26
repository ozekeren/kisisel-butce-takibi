import { Link, Navigate } from 'react-router';
import type { ReactNode } from 'react';
import { useAuth } from '../context/AuthContext';
import type { Rol } from '../api/istemci';

interface KorunanRotaProps {
  children: ReactNode;
  rol?: Rol;
}

export function KorunanRota({ children, rol }: KorunanRotaProps) {
  const { kullanici, yukleniyor } = useAuth();

  if (yukleniyor) {
    return <p className="bilgi-kutu">Oturum doğrulanıyor...</p>;
  }

  if (!kullanici) {
    return <Navigate to="/giris" replace />;
  }

  if (rol && kullanici.rol !== rol) {
    const hedef = kullanici.rol === 'yonetici' ? '/yonetim' : '/';
    const hedefEtiket =
      kullanici.rol === 'yonetici' ? 'Yönetim Paneline Dön' : 'Ana Sayfaya Dön';
    const aciklama =
      rol === 'yonetici'
        ? 'Bu sayfa yalnızca yönetici rolündeki kullanıcılar içindir.'
        : 'Bu sayfa yalnızca standart kullanıcı hesapları içindir.';

    return (
      <section className="kart sayfa-yigin" role="alert">
        <div className="hata-kutu hata-kutu-blok">
          <h2>Erişim Yetkiniz Yok</h2>
          <p>{aciklama}</p>
        </div>
        <div>
          <Link to={hedef} className="dugme-link">
            {hedefEtiket}
          </Link>
        </div>
      </section>
    );
  }

  return <>{children}</>;
}
