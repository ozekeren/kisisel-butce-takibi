import { Navigate } from 'react-router';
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
    return (
      <section className="kart hata-kutu" role="alert">
        <h2>Erişim Yetkiniz Yok</h2>
        <p>Bu sayfa yalnızca yönetici rolündeki kullanıcılar içindir.</p>
      </section>
    );
  }

  return <>{children}</>;
}
