export type Rol = 'kullanici' | 'yonetici';

export interface Kullanici {
  id: number;
  kullaniciAdi: string;
  rol: Rol;
}

export interface Hesap {
  id: number;
  ad: string;
  tur: 'nakit' | 'banka' | 'kredi';
  acilisKurus: number;
  guncelBakiyeKurus: number;
  islemSayisi: number;
}

export interface Kategori {
  id: number;
  ad: string;
  tur: 'gelir' | 'gider';
  varsayilan: boolean;
  aktif: boolean;
  kullanimSayisi: number;
}

export interface YonetimKategori {
  id: number;
  ad: string;
  tur: 'gelir' | 'gider';
  varsayilan: boolean;
  aktif: boolean;
}

export interface Islem {
  id: number;
  hesapId: number;
  hesapAdi: string;
  kategoriId: number;
  kategoriAdi: string;
  kategoriTuru: 'gelir' | 'gider';
  tutarKurus: number;
  tarih: string;
  aciklama: string;
}

export interface Butce {
  id: number;
  kategoriId: number;
  kategoriAdi: string;
  ay: string;
  sinirKurus: number;
}

export interface KategoriHarcama {
  kategoriId: number;
  kategoriAdi: string;
  tur: 'gelir' | 'gider';
  toplamKurus: number;
}

export interface ButceDurumu {
  butceId: number;
  kategoriId: number;
  kategoriAdi: string;
  harcananKurus: number;
  sinirKurus: number;
}

export interface AylikRapor {
  ay: string;
  toplamGelirKurus: number;
  toplamGiderKurus: number;
  netKurus: number;
  kategoriHarcamalari: KategoriHarcama[];
  butceDurumlari: ButceDurumu[];
}

export interface AylikEgilimSatiri {
  ay: string;
  toplamGelirKurus: number;
  toplamGiderKurus: number;
  netKurus: number;
}

export interface HesapAkis {
  hesapId: number;
  hesapAdi: string;
  hesapTuru: 'nakit' | 'banka' | 'kredi';
  gelirKurus: number;
  giderKurus: number;
  netKurus: number;
}

export interface RaporEgilim {
  ay: string;
  oncekiAy: string;
  oncekiGelirKurus: number;
  oncekiGiderKurus: number;
  oncekiNetKurus: number;
  aylikSeri: AylikEgilimSatiri[];
  hesapAkislari: HesapAkis[];
}

export interface AylikIslemSayisi {
  ay: string;
  islemSayisi: number;
}

export interface YonetimOzet {
  toplamKullanici: number;
  toplamHesap: number;
  toplamIslem: number;
  varsayilanKategoriSayisi: number;
  varsayilanGelirKategorisi: number;
  varsayilanGiderKategorisi: number;
  aylikIslemSayilari: AylikIslemSayisi[];
}

export class ApiHatasi extends Error {
  status: number;

  constructor(status: number, mesaj: string) {
    super(mesaj);
    this.status = status;
  }
}

export function hataMesaji(err: unknown, varsayilan: string): string {
  if (err instanceof ApiHatasi) {
    return err.message;
  }
  if (err instanceof Error) {
    return err.message;
  }
  return varsayilan;
}

const API_TABAN =
  (import.meta.env.VITE_API_URL as string | undefined) ?? 'http://localhost:8000';

export async function istekGonder<T>(
  yol: string,
  secenekler: {
    metot?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE';
    govde?: unknown;
    token?: string | null;
    signal?: AbortSignal;
  } = {},
): Promise<T> {
  const { metot = 'GET', govde, token, signal } = secenekler;
  const basliklar: Record<string, string> = {};
  if (token) {
    basliklar.Authorization = `Bearer ${token}`;
  }
  if (govde !== undefined) {
    basliklar['Content-Type'] = 'application/json';
  }

  const cevap = await fetch(`${API_TABAN}${yol}`, {
    method: metot,
    headers: basliklar,
    body: govde !== undefined ? JSON.stringify(govde) : undefined,
    signal,
  });

  if (!cevap.ok) {
    let mesaj = `İstek başarısız oldu. (${cevap.status})`;
    try {
      const veri: unknown = await cevap.json();
      if (
        typeof veri === 'object' &&
        veri !== null &&
        'detail' in veri
      ) {
        const detail = (veri as { detail: unknown }).detail;
        if (typeof detail === 'string') {
          mesaj = detail;
        } else if (Array.isArray(detail) && detail.length > 0) {
          const ilk = detail[0] as { msg?: unknown };
          if (typeof ilk?.msg === 'string') {
            mesaj = ilk.msg;
          }
        }
      }
    } catch {
      // JSON gövdesi yoksa varsayılan mesaj kalır
    }
    throw new ApiHatasi(cevap.status, mesaj);
  }

  if (cevap.status === 204) {
    return undefined as T;
  }
  return (await cevap.json()) as T;
}

export interface SayfaliYanit<T> {
  veri: T;
  toplamKayit: number;
  mevcutSayfa: number;
  toplamSayfa: number;
}

export async function istekGonderSayfali<T>(
  yol: string,
  secenekler: {
    token?: string | null;
    signal?: AbortSignal;
  } = {},
): Promise<SayfaliYanit<T>> {
  const { token, signal } = secenekler;
  const basliklar: Record<string, string> = {};
  if (token) {
    basliklar.Authorization = `Bearer ${token}`;
  }

  const cevap = await fetch(`${API_TABAN}${yol}`, {
    method: 'GET',
    headers: basliklar,
    signal,
  });

  if (!cevap.ok) {
    let mesaj = `İstek başarısız oldu (${cevap.status})`;
    try {
      const veri: unknown = await cevap.json();
      if (typeof veri === 'object' && veri !== null && 'detail' in veri) {
        const detail = (veri as { detail: unknown }).detail;
        if (typeof detail === 'string') {
          mesaj = detail;
        } else if (Array.isArray(detail) && detail.length > 0) {
          const ilk = detail[0] as { msg?: unknown };
          if (typeof ilk?.msg === 'string') {
            mesaj = ilk.msg;
          }
        }
      }
    } catch {
      // JSON gövdesi yoksa varsayılan mesaj kalır
    }
    throw new ApiHatasi(cevap.status, mesaj);
  }

  const veri = (await cevap.json()) as T;
  const toplamKayit = Number(cevap.headers.get('X-Toplam-Kayit') ?? '0') || 0;
  const mevcutSayfa = Math.max(
    1,
    Number(cevap.headers.get('X-Mevcut-Sayfa') ?? '1') || 1,
  );
  const toplamSayfa = Math.max(
    1,
    Number(cevap.headers.get('X-Toplam-Sayfa') ?? '1') || 1,
  );
  return { veri, toplamKayit, mevcutSayfa, toplamSayfa };
}

export async function girisIstegi(
  kullaniciAdi: string,
  sifre: string,
): Promise<string> {
  const form = new URLSearchParams();
  form.set('username', kullaniciAdi);
  form.set('password', sifre);

  const cevap = await fetch(`${API_TABAN}/auth/token`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: form.toString(),
  });

  if (!cevap.ok) {
    let mesaj = 'Giriş yapılamadı.';
    try {
      const veri = (await cevap.json()) as { detail?: unknown };
      if (typeof veri.detail === 'string') {
        mesaj = veri.detail;
      }
    } catch {
      // Yoksay
    }
    throw new ApiHatasi(cevap.status, mesaj);
  }

  const veri = (await cevap.json()) as { access_token: string };
  return veri.access_token;
}
