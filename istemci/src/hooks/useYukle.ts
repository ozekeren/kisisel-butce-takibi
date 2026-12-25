import { useEffect, useState, type DependencyList } from 'react';
import { hataMesaji } from '../api/istemci';

export interface YuklemeDurumu<T> {
  veri: T | null;
  yukleniyor: boolean;
  hata: string | null;
  yenile: () => void;
}

export function useYukle<T>(
  getirici: (signal: AbortSignal) => Promise<T>,
  bagimliliklar: DependencyList,
): YuklemeDurumu<T> {
  const [veri, setVeri] = useState<T | null>(null);
  const [yukleniyor, setYukleniyor] = useState<boolean>(true);
  const [hata, setHata] = useState<string | null>(null);
  const [yenileSayaci, setYenileSayaci] = useState<number>(0);

  useEffect(() => {
    const denetleyici = new AbortController();
    setYukleniyor(true);
    setHata(null);

    getirici(denetleyici.signal)
      .then((sonuc) => {
        setVeri(sonuc);
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === 'AbortError') return;
        setHata(hataMesaji(err, 'Veri yüklenemedi'));
      })
      .finally(() => {
        if (!denetleyici.signal.aborted) {
          setYukleniyor(false);
        }
      });

    return () => denetleyici.abort();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...bagimliliklar, yenileSayaci]);

  return {
    veri,
    yukleniyor,
    hata,
    yenile: () => setYenileSayaci((s) => s + 1),
  };
}
