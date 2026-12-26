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
    kategori_adi_norm,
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


def _varsayilan_kullanim_sayisi(db: Session, kategori_id: int) -> int:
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
    return islem_kullanim + butce_kullanim


def _varsayilan_cakisma_denetle(
    db: Session, ad: str, tur: str, haric_id: int | None = None
) -> None:
    hedef_norm = kategori_adi_norm(ad)
    stmt = select(Kategori).where(
        Kategori.kullanici_id.is_(None),
        Kategori.tur == tur,
    )
    for mevcut in db.execute(stmt).scalars().all():
        if haric_id is not None and mevcut.id == haric_id:
            continue
        if kategori_adi_norm(mevcut.ad) == hedef_norm:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bu türde aynı isimde bir varsayılan kategori zaten mevcut",
            )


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
    kategoriler = list(db.execute(stmt).scalars().all())
    idler = [k.id for k in kategoriler]
    kullanim: dict[int, int] = {}
    if idler:
        for satir in db.execute(
            select(Islem.kategori_id, func.count(Islem.id).label("adet"))
            .where(Islem.kategori_id.in_(idler))
            .group_by(Islem.kategori_id)
        ).all():
            kullanim[satir.kategori_id] = kullanim.get(satir.kategori_id, 0) + int(
                satir.adet
            )
        for satir in db.execute(
            select(Butce.kategori_id, func.count(Butce.id).label("adet"))
            .where(Butce.kategori_id.in_(idler))
            .group_by(Butce.kategori_id)
        ).all():
            kullanim[satir.kategori_id] = kullanim.get(satir.kategori_id, 0) + int(
                satir.adet
            )

    return [
        KategoriCikti(
            id=k.id,
            ad=k.ad,
            tur=k.tur,
            varsayilan=True,
            kullanim_sayisi=kullanim.get(k.id, 0),
        )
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
    _varsayilan_cakisma_denetle(db, veri.ad, veri.tur)

    kategori = Kategori(kullanici_id=None, ad=veri.ad, tur=veri.tur)
    db.add(kategori)
    db.commit()
    db.refresh(kategori)
    return KategoriCikti(
        id=kategori.id,
        ad=kategori.ad,
        tur=kategori.tur,
        varsayilan=True,
        kullanim_sayisi=0,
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

    kullanim = _varsayilan_kullanim_sayisi(db, kategori_id)
    if kullanim > 0 and veri.tur != kategori.tur:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="İşlem veya bütçe geçmişi bulunan kategorinin türü değiştirilemez",
        )

    _varsayilan_cakisma_denetle(db, veri.ad, veri.tur, haric_id=kategori_id)

    kategori.ad = veri.ad
    kategori.tur = veri.tur
    db.commit()
    db.refresh(kategori)
    return KategoriCikti(
        id=kategori.id,
        ad=kategori.ad,
        tur=kategori.tur,
        varsayilan=True,
        kullanim_sayisi=kullanim,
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

    if _varsayilan_kullanim_sayisi(db, kategori_id) > 0:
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
