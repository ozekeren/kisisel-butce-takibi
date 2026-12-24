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
