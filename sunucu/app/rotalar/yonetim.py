from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.guvenlik import yonetici_gerekli
from app.modeller import Hesap, Islem, Kategori, Kullanici
from app.semalar import KategoriCikti, KategoriGirdi, YonetimOzetCikti
from app.veritabani import get_db

router = APIRouter(prefix="/yonetim", tags=["Yönetim"])


@router.get("/kategoriler", response_model=list[KategoriCikti])
def varsayilan_kategoriler(
    _yonetici: Kullanici = Depends(yonetici_gerekli),
    db: Session = Depends(get_db),
) -> list[KategoriCikti]:
    stmt = (
        select(Kategori)
        .where(Kategori.kullanici_id.is_(None))
        .order_by(Kategori.tur, Kategori.ad)
    )
    kategoriler = db.execute(stmt).scalars().all()
    return [
        KategoriCikti(id=k.id, ad=k.ad, tur=k.tur, varsayilan=True)
        for k in kategoriler
    ]


@router.post(
    "/kategoriler",
    response_model=KategoriCikti,
    status_code=status.HTTP_201_CREATED,
)
def varsayilan_kategori_ekle(
    veri: KategoriGirdi,
    _yonetici: Kullanici = Depends(yonetici_gerekli),
    db: Session = Depends(get_db),
) -> KategoriCikti:
    mevcut = db.execute(
        select(Kategori).where(
            Kategori.kullanici_id.is_(None),
            Kategori.ad == veri.ad.strip(),
            Kategori.tur == veri.tur,
        )
    ).scalar_one_or_none()
    if mevcut is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu varsayılan kategori zaten mevcut",
        )

    kategori = Kategori(kullanici_id=None, ad=veri.ad.strip(), tur=veri.tur)
    db.add(kategori)
    db.commit()
    db.refresh(kategori)
    return KategoriCikti(
        id=kategori.id, ad=kategori.ad, tur=kategori.tur, varsayilan=True
    )


@router.put("/kategoriler/{kategori_id}", response_model=KategoriCikti)
def varsayilan_kategori_guncelle(
    kategori_id: int,
    veri: KategoriGirdi,
    _yonetici: Kullanici = Depends(yonetici_gerekli),
    db: Session = Depends(get_db),
) -> KategoriCikti:
    kategori = db.get(Kategori, kategori_id)
    if kategori is None or kategori.kullanici_id is not None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Varsayılan kategori bulunamadı",
        )

    kategori.ad = veri.ad.strip()
    kategori.tur = veri.tur
    db.commit()
    db.refresh(kategori)
    return KategoriCikti(
        id=kategori.id, ad=kategori.ad, tur=kategori.tur, varsayilan=True
    )


@router.get("/ozet", response_model=YonetimOzetCikti)
def sistem_ozeti(
    _yonetici: Kullanici = Depends(yonetici_gerekli),
    db: Session = Depends(get_db),
) -> YonetimOzetCikti:
    """Yalnızca anonim sayısal özetleri döndürür; kişisel işlem veya tutar sızdırmaz."""
    toplam_kullanici = int(
        db.scalar(select(func.count()).select_from(Kullanici)) or 0
    )
    toplam_hesap = int(db.scalar(select(func.count()).select_from(Hesap)) or 0)
    toplam_islem = int(db.scalar(select(func.count()).select_from(Islem)) or 0)
    varsayilan_kategori_sayisi = int(
        db.scalar(
            select(func.count())
            .select_from(Kategori)
            .where(Kategori.kullanici_id.is_(None))
        )
        or 0
    )
    return YonetimOzetCikti(
        toplam_kullanici=toplam_kullanici,
        toplam_hesap=toplam_hesap,
        toplam_islem=toplam_islem,
        varsayilan_kategori_sayisi=varsayilan_kategori_sayisi,
    )
