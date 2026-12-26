interface HataKutusuProps {
  mesaj: string | null;
  onKapat?: () => void;
}

export function HataKutusu({ mesaj, onKapat }: HataKutusuProps) {
  if (!mesaj) return null;

  return (
    <div className="hata-kutu" role="alert">
      <span>{mesaj}</span>
      {onKapat && (
        <button
          type="button"
          className="hata-kapat"
          onClick={onKapat}
          aria-label="Hata mesajını kapat"
          title="Kapat"
        >
          ×
        </button>
      )}
    </div>
  );
}
