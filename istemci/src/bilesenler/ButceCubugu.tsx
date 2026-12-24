import { tlBicimle } from '../yardimcilar/para';

interface ButceCubuguProps {
  kategoriAdi: string;
  harcanan: number;
  sinir: number;
}

export function ButceCubugu({
  kategoriAdi,
  harcanan,
  sinir,
}: ButceCubuguProps) {
  const yuzde = sinir > 0 ? Math.floor((harcanan * 100) / sinir) : 0;
  const sinif = yuzde >= 100 ? 'asildi' : yuzde >= 80 ? 'uyari' : 'normal';
  const genislik = Math.min(yuzde, 100);

  return (
    <div className="butce-satir">
      <div className="butce-baslik">
        <strong>{kategoriAdi}</strong>
        <span>
          {tlBicimle(harcanan)} / {tlBicimle(sinir)} (%{yuzde})
        </span>
      </div>
      <div
        className="cubuk"
        role="progressbar"
        aria-label={`${kategoriAdi} bütçesinin yüzde ${yuzde} kadarı harcandı`}
        aria-valuenow={yuzde}
        aria-valuemin={0}
        aria-valuemax={100}
      >
        <div
          className={`cubuk-dolu ${sinif}`}
          style={{ width: `${genislik}%` }}
        />
      </div>
    </div>
  );
}
