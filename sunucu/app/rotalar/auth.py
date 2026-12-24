from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.guvenlik import (
    mevcut_kullanici,
    sifre_dogrula,
    sifre_ozetle,
    token_olustur,
)
from app.modeller import Kullanici
from app.semalar import KayitGirdi, KullaniciCikti, TokenCikti
from app.veritabani import get_db

router = APIRouter(prefix="/auth", tags=["Kimlik Doğrulama"])


@router.post("/kayit", response_model=KullaniciCikti, status_code=status.HTTP_201_CREATED)
def kayit_ol(veri: KayitGirdi, db: Session = Depends(get_db)) -> KullaniciCikti:
    mevcut = db.execute(
        select(Kullanici).where(Kullanici.kullanici_adi == veri.kullanici_adi)
    ).scalar_one_or_none()
    if mevcut is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu kullanıcı adı zaten kayıtlı",
        )

    kullanici = Kullanici(
        kullanici_adi=veri.kullanici_adi,
        sifre_ozeti=sifre_ozetle(veri.sifre),
        rol="kullanici",
    )
    db.add(kullanici)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu kullanıcı adı zaten kayıtlı",
        ) from exc
    db.refresh(kullanici)
    return KullaniciCikti.model_validate(kullanici, from_attributes=True)


@router.post("/token", response_model=TokenCikti)
def giris_yap(
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> TokenCikti:
    kullanici = db.execute(
        select(Kullanici).where(Kullanici.kullanici_adi == form.username)
    ).scalar_one_or_none()
    if kullanici is None or not sifre_dogrula(form.password, kullanici.sifre_ozeti):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Kullanıcı adı veya şifre hatalı",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = token_olustur(kullanici.id, kullanici.rol)
    return TokenCikti(access_token=token, token_type="bearer")


@router.get("/ben", response_model=KullaniciCikti)
def profil_bilgim(
    kullanici: Kullanici = Depends(mevcut_kullanici),
) -> KullaniciCikti:
    return KullaniciCikti.model_validate(kullanici, from_attributes=True)
