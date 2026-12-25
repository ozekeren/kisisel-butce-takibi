import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from 'react';
import { girisIstegi, istekGonder, type Kullanici } from '../api/istemci';

const TOKEN_ANAHTARI = 'butce-token';

interface AuthDeger {
  token: string | null;
  kullanici: Kullanici | null;
  yukleniyor: boolean;
  girisYap: (kullaniciAdi: string, sifre: string) => Promise<Kullanici>;
  cikisYap: () => void;
}

const AuthContext = createContext<AuthDeger | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() =>
    localStorage.getItem(TOKEN_ANAHTARI),
  );
  const [kullanici, setKullanici] = useState<Kullanici | null>(null);
  const [yukleniyor, setYukleniyor] = useState<boolean>(
    () => localStorage.getItem(TOKEN_ANAHTARI) !== null,
  );

  useEffect(() => {
    if (!token) {
      setKullanici(null);
      setYukleniyor(false);
      return;
    }

    const denetleyici = new AbortController();
    setYukleniyor(true);

    istekGonder<Kullanici>('/auth/ben', {
      token,
      signal: denetleyici.signal,
    })
      .then((veri) => {
        if (!denetleyici.signal.aborted) {
          setKullanici(veri);
        }
      })
      .catch((hata: unknown) => {
        if (denetleyici.signal.aborted) return;
        if (hata instanceof DOMException && hata.name === 'AbortError') return;
        localStorage.removeItem(TOKEN_ANAHTARI);
        setToken(null);
        setKullanici(null);
      })
      .finally(() => {
        if (!denetleyici.signal.aborted) {
          setYukleniyor(false);
        }
      });

    return () => denetleyici.abort();
  }, [token]);

  const girisYap = useCallback(async (kullaniciAdi: string, sifre: string) => {
    const yeniToken = await girisIstegi(kullaniciAdi, sifre);
    const profil = await istekGonder<Kullanici>('/auth/ben', {
      token: yeniToken,
    });
    localStorage.setItem(TOKEN_ANAHTARI, yeniToken);
    setToken(yeniToken);
    setKullanici(profil);
    return profil;
  }, []);

  const cikisYap = useCallback(() => {
    localStorage.removeItem(TOKEN_ANAHTARI);
    setToken(null);
    setKullanici(null);
  }, []);

  return (
    <AuthContext.Provider
      value={{ token, kullanici, yukleniyor, girisYap, cikisYap }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthDeger {
  const deger = useContext(AuthContext);
  if (!deger) {
    throw new Error('useAuth yalnızca AuthProvider içinde kullanılabilir');
  }
  return deger;
}
