from fastapi import APIRouter, Depends, status

from app.semalar import KategoriCikti, KategoriGirdi
from app.servisler import ButceServisi, butce_servisi

router = APIRouter(prefix="/kategoriler", tags=["Kategoriler"])


@router.get("", response_model=list[KategoriCikti])
def kategorileri_listele(
    servis: ButceServisi = Depends(butce_servisi),
) -> list[KategoriCikti]:
    return servis.kategorileri_listele()


@router.post("", response_model=KategoriCikti, status_code=status.HTTP_201_CREATED)
def kategori_ekle(
    veri: KategoriGirdi,
    servis: ButceServisi = Depends(butce_servisi),
) -> KategoriCikti:
    return servis.kategori_ekle(veri)
