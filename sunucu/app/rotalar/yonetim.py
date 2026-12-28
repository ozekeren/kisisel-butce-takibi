from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.guvenlik import yonetici_gerekli
from app.modeller import Hesap, Islem, Kategori, Kullanici
from app.semalar import (
    AylikIslemSayisiCikti,
    KategoriGirdi,
    YonetimKategoriCikti,
    YonetimKategoriGuncelleGirdi,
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
            if mevcut.aktif:
                mesaj = "Bu türde aynı isimde bir varsayılan kategori zaten mevcut"
            else:
                mesaj = (
                    "Bu türde aynı isimde arşivlenmiş bir varsayılan kategori zaten "
                    "mevcut; yenisini eklemek yerine arşivden yeniden aktifleştirebilirsiniz"
                )
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=mesaj,
            )


def _yonetim_kategori_cikti(kategori: Kategori) -> YonetimKategoriCikti:
    return YonetimKategoriCikti(
        id=kategori.id,
        ad=kategori.ad,
        tur=kategori.tur,
        varsayilan=True,
        aktif=kategori.aktif,
    )


@router.get("/kategoriler", response_model=list[YonetimKategoriCikti])
def varsayilan_kategoriler(
    _yonetici: Kullanici = Depends(yonetici_gerekli),
    db: Session = Depends(get_db),
) -> list[YonetimKategoriCikti]:
    """Varsayılan kategorileri döndürür; kullanıcı işlem/bütçe sayılarını sorgulamaz."""
    stmt = (
        select(Kategori)
        .where(Kategori.kullanici_id.is_(None))
        .order_by(Kategori.aktif.desc(), Kategori.tur, Kategori.ad)
    )
    kategoriler = list(db.execute(stmt).scalars().all())
    return [_yonetim_kategori_cikti(k) for k in kategoriler]


@router.post(
    "/kategoriler",
    response_model=YonetimKategoriCikti,
    status_code=status.HTTP_201_CREATED,
)
def varsayilan_kategori_ekle(
    veri: KategoriGirdi,
    _yonetici: Kullanici = Depends(yonetici_gerekli),
    db: Session = Depends(get_db),
) -> YonetimKategoriCikti:
    _varsayilan_cakisma_denetle(db, veri.ad, veri.tur)

    kategori = Kategori(kullanici_id=None, ad=veri.ad, tur=veri.tur, aktif=True)
    db.add(kategori)
    db.commit()
    db.refresh(kategori)
    return _yonetim_kategori_cikti(kategori)


@router.put("/kategoriler/{kategori_id}", response_model=YonetimKategoriCikti)
def varsayilan_kategori_guncelle(
    kategori_id: int,
    veri: YonetimKategoriGuncelleGirdi,
    _yonetici: Kullanici = Depends(yonetici_gerekli),
    db: Session = Depends(get_db),
) -> YonetimKategoriCikti:
    """Varsayılan kategorinin adını günceller; tür değişikliği gizlilik gereği her zaman kapalıdır."""
    kategori = db.get(Kategori, kategori_id)
    if kategori is None or kategori.kullanici_id is not None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Varsayılan kategori bulunamadı",
        )

    if not kategori.aktif:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Arşivlenmiş varsayılan kategori düzenlenemez; önce yeniden aktifleştirin",
        )

    if veri.tur is not None and veri.tur != kategori.tur:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Varsayılan kategorinin türü sonradan değiştirilemez; farklı tür "
                "için yeni kategori ekleyip eskisini arşivleyin"
            ),
        )

    _varsayilan_cakisma_denetle(db, veri.ad, kategori.tur, haric_id=kategori_id)

    kategori.ad = veri.ad
    db.commit()
    db.refresh(kategori)
    return _yonetim_kategori_cikti(kategori)


@router.delete(
    "/kategoriler/{kategori_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def varsayilan_kategori_arsivle(
    kategori_id: int,
    _yonetici: Kullanici = Depends(yonetici_gerekli),
    db: Session = Depends(get_db),
) -> Response:
    """Varsayılan kategoriyi fiziksel silmek yerine pasife alır (soft delete).

    Kullanıcı kayıtlarını hiç sorgulamadığı için gizlilik sızıntısı oluşturmaz
    ve mevcut kullanıcıların geçmiş işlem/bütçelerini bozmaz.
    """
    kategori = db.get(Kategori, kategori_id)
    if kategori is None or kategori.kullanici_id is not None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Varsayılan kategori bulunamadı",
        )

    kategori.aktif = False
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.patch(
    "/kategoriler/{kategori_id}/aktiflestir",
    response_model=YonetimKategoriCikti,
)
def varsayilan_kategori_aktiflestir(
    kategori_id: int,
    _yonetici: Kullanici = Depends(yonetici_gerekli),
    db: Session = Depends(get_db),
) -> YonetimKategoriCikti:
    """Arşivlenmiş bir varsayılan kategoriyi yeniden aktif hâle getirir."""
    kategori = db.get(Kategori, kategori_id)
    if kategori is None or kategori.kullanici_id is not None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Varsayılan kategori bulunamadı",
        )

    _varsayilan_cakisma_denetle(db, kategori.ad, kategori.tur, haric_id=kategori_id)
    kategori.aktif = True
    db.commit()
    db.refresh(kategori)
    return _yonetim_kategori_cikti(kategori)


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
            .where(
                Kategori.kullanici_id.is_(None),
                Kategori.aktif.is_(True),
                Kategori.tur == "gelir",
            )
        )
        or 0
    )
    varsayilan_gider = int(
        db.scalar(
            select(func.count())
            .select_from(Kategori)
            .where(
                Kategori.kullanici_id.is_(None),
                Kategori.aktif.is_(True),
                Kategori.tur == "gider",
            )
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
