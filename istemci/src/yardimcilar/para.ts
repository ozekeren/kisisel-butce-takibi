export function bugununTarihi(): string {
  const simdi = new Date();
  const yil = simdi.getFullYear();
  const ay = String(simdi.getMonth() + 1).padStart(2, '0');
  const gun = String(simdi.getDate()).padStart(2, '0');
  return `${yil}-${ay}-${gun}`;
}

export function buAy(): string {
  return bugununTarihi().slice(0, 7);
}

const KISA_AY_ADLARI = [
  'Oca',
  'Şub',
  'Mar',
  'Nis',
  'May',
  'Haz',
  'Tem',
  'Ağu',
  'Eyl',
  'Eki',
  'Kas',
  'Ara',
];

export function aySonGunu(ay: string): string {
  const [yilStr, ayStr] = ay.split('-');
  const yil = Number(yilStr);
  const ayNo = Number(ayStr);
  if (
    !Number.isInteger(yil) ||
    !Number.isInteger(ayNo) ||
    ayNo < 1 ||
    ayNo > 12
  ) {
    return `${ay}-28`;
  }
  const sonGun = new Date(yil, ayNo, 0).getDate();
  return `${ay}-${String(sonGun).padStart(2, '0')}`;
}

export function ayKaydir(ay: string, fark: number): string {
  const [yilStr, ayStr] = ay.split('-');
  const yil = Number(yilStr);
  const ayNo = Number(ayStr);
  if (
    !Number.isInteger(yil) ||
    !Number.isInteger(ayNo) ||
    ayNo < 1 ||
    ayNo > 12
  ) {
    return buAy();
  }
  const toplam = yil * 12 + (ayNo - 1) + fark;
  const yeniYil = Math.floor(toplam / 12);
  const yeniAy = ((toplam % 12) + 12) % 12;
  return `${String(yeniYil).padStart(4, '0')}-${String(yeniAy + 1).padStart(2, '0')}`;
}

export function ayKisaEtiket(ay: string): string {
  const [yil, ayStr] = ay.split('-');
  const idx = Number(ayStr) - 1;
  if (idx >= 0 && idx < KISA_AY_ADLARI.length && yil) {
    return `${KISA_AY_ADLARI[idx]} ${yil.slice(2)}`;
  }
  return ay;
}

export function kisaTlBicimle(kurus: number): string {
  const negatif = kurus < 0;
  const tl = Math.abs(kurus) / 100;
  const isaret = negatif ? '-' : '';
  if (tl >= 1_000_000) {
    const m = (tl / 1_000_000).toFixed(1).replace(/\.0$/, '').replace('.', ',');
    return `${isaret}${m} Mn`;
  }
  if (tl >= 1_000) {
    const b = (tl / 1_000).toFixed(1).replace(/\.0$/, '').replace('.', ',');
    return `${isaret}${b} B`;
  }
  return `${isaret}${Math.round(tl).toLocaleString('tr-TR')} TL`;
}

/**
 * Türkçe ondalık tutar girişini ("1200,50" veya "1200") kuruş tam sayısına çevirir.
 * Binlik ayracı kabul edilmez; geçersiz veya sıfır/negatif girişlerde null döner.
 */
export function kurusaCevir(metin: string, sifirIzinli = false): number | null {
  const temiz = metin.trim();
  if (temiz === '') return null;
  const parcalar = temiz.split(',');
  if (parcalar.length > 2) return null;

  const [tlMetin, kurusMetin = ''] = parcalar;
  if (!/^\d+$/.test(tlMetin)) return null;
  if (kurusMetin !== '' && !/^\d{1,2}$/.test(kurusMetin)) return null;

  const kurus = Number(tlMetin) * 100 + Number(kurusMetin.padEnd(2, '0'));
  if (!Number.isSafeInteger(kurus)) return null;
  if (sifirIzinli ? kurus < 0 : kurus <= 0) return null;
  return kurus;
}

/**
 * Kuruş tam sayısını "1200,50 TL" (negatifse "-1200,50 TL") biçimine çevirir.
 */
export function tlBicimle(kurus: number): string {
  const negatif = kurus < 0;
  const mutlak = Math.abs(kurus);
  const tl = Math.floor(mutlak / 100);
  const k = String(mutlak % 100).padStart(2, '0');
  return `${negatif ? '-' : ''}${tl.toLocaleString('tr-TR')},${k} TL`;
}

/**
 * Form inputlarında düzenleme için kuruşu binlik ayracısız "1200,50" biçimine çevirir.
 */
export function kurusInputMetni(kurus: number): string {
  const mutlak = Math.abs(kurus);
  const tl = Math.floor(mutlak / 100);
  const k = String(mutlak % 100).padStart(2, '0');
  return `${tl},${k}`;
}
