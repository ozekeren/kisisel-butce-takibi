from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.guvenlik import yonetici_gerekli
from app.modeller import Butce, Hesap, Islem, Kategori, Kullanici
from app.semalar import (
    AylikIslemSayisiCikti,
    KategoriCikti,
    KategoriGirdi,
    YonetimOzetCikti,
)
from app.veritabani import get_db

router = APIRouter(prefix="/yonetim", tags=["Yönetim"])


def _son_alti_ay() -> list[str]:
    """Bugünün ayı dâhil son 6 takvim ayını YYYY-AA biçiminde sırayla döndürür."""
    bugun = date.today()
    toplam_ay = bugun.year * 12 + (bugun.month - 1)
    aylar: list[str] = []
    for fark in range(5, -1, -1):
        hedef = toplam_ay - fark
        yil = hedef // 12
        ay_no = (hedef % 12) + 1
        aylar.append(f"{yil:04d}-{ay_no:02d}")
    return aylar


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
    ad = veri.ad.strip()
    mevcut = db.execute(
        select(Kategori).where(
            Kategori.kullanici_id.is_(None),
            Kategori.ad == ad,
            Kategori.tur == veri.tur,
        )
    ).scalar_one_or_none()
    if mevcut is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu varsayılan kategori zaten mevcut",
        )

    kategori = Kategori(kullanici_id=None, ad=ad, tur=veri.tur)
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

    ad = veri.ad.strip()
    cakisan = db.execute(
        select(Kategori).where(
            Kategori.kullanici_id.is_(None),
            Kategori.ad == ad,
            Kategori.tur == veri.tur,
            Kategori.id != kategori_id,
        )
    ).scalar_one_or_none()
    if cakisan is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu varsayılan kategori zaten mevcut",
        )

    kategori.ad = ad
    kategori.tur = veri.tur
    db.commit()
    db.refresh(kategori)
    return KategoriCikti(
        id=kategori.id, ad=kategori.ad, tur=kategori.tur, varsayilan=True
    )


@router.delete(
    "/kategoriler/{kategori_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def varsayilan_kategori_sil(
    kategori_id: int,
    _yonetici: Kullanici = Depends(yonetici_gerekli),
    db: Session = Depends(get_db),
) -> Response:
    kategori = db.get(Kategori, kategori_id)
    if kategori is None or kategori.kullanici_id is not None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Varsayılan kategori bulunamadı",
        )

    islem_kullanim = int(
        db.scalar(
            select(func.count())
            .select_from(Islem)
            .where(Islem.kategori_id == kategori_id)
        )
        or 0
    )
    butce_kullanim = int(
        db.scalar(
            select(func.count())
            .select_from(Butce)
            .where(Butce.kategori_id == kategori_id)
        )
        or 0
    )
    if islem_kullanim > 0 or butce_kullanim > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu kategori mevcut işlem veya bütçelerde kullanıldığı için silinemez",
        )

    db.delete(kategori)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu kategori mevcut kayıtlarla ilişkili olduğu için silinemez",
        ) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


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
    varsayilan_gelir = int(
        db.scalar(
            select(func.count())
            .select_from(Kategori)
            .where(Kategori.kullanici_id.is_(None), Kategori.tur == "gelir")
        )
        or 0
    )
    varsayilan_gider = int(
        db.scalar(
            select(func.count())
            .select_from(Kategori)
            .where(Kategori.kullanici_id.is_(None), Kategori.tur == "gider")
        )
        or 0
    )

    son_aylar = _son_alti_ay()
    ay_ifadesi = func.substr(Islem.tarih, 1, 7)
    aylik_stmt = (
        select(ay_ifadesi.label("ay"), func.count(Islem.id).label("adet"))
        .where(ay_ifadesi.in_(son_aylar))
        .group_by(ay_ifadesi)
    )
    ay_haritasi = {
        satir.ay: int(satir.adet) for satir in db.execute(aylik_stmt).all()
    }
    aylik_islem_sayilari = [
        AylikIslemSayisiCikti(ay=ay, islem_sayisi=ay_haritasi.get(ay, 0))
        for ay in son_aylar
    ]

    return YonetimOzetCikti(
        toplam_kullanici=toplam_kullanici,
        toplam_hesap=toplam_hesap,
        toplam_islem=toplam_islem,
        varsayilan_kategori_sayisi=varsayilan_gelir + varsayilan_gider,
        varsayilan_gelir_kategorisi=varsayilan_gelir,
        varsayilan_gider_kategorisi=varsayilan_gider,
        aylik_islem_sayilari=aylik_islem_sayilari,
    )
