from fastapi import APIRouter, Depends, Response, status

from app.semalar import HesapCikti, HesapGirdi
from app.servisler import ButceServisi, butce_servisi

router = APIRouter(prefix="/hesaplar", tags=["Hesaplar"])


@router.get("", response_model=list[HesapCikti])
def hesaplari_listele(
    servis: ButceServisi = Depends(butce_servisi),
) -> list[HesapCikti]:
    return servis.hesaplari_listele()


@router.get("/{hesap_id}", response_model=HesapCikti)
def hesap_detay(
    hesap_id: int,
    servis: ButceServisi = Depends(butce_servisi),
) -> HesapCikti:
    return servis.hesap_getir(hesap_id)


@router.post("", response_model=HesapCikti, status_code=status.HTTP_201_CREATED)
def hesap_ekle(
    veri: HesapGirdi,
    servis: ButceServisi = Depends(butce_servisi),
) -> HesapCikti:
    return servis.hesap_ekle(veri)


@router.put("/{hesap_id}", response_model=HesapCikti)
def hesap_guncelle(
    hesap_id: int,
    veri: HesapGirdi,
    servis: ButceServisi = Depends(butce_servisi),
) -> HesapCikti:
    return servis.hesap_guncelle(hesap_id, veri)


@router.delete("/{hesap_id}", status_code=status.HTTP_204_NO_CONTENT)
def hesap_sil(
    hesap_id: int,
    servis: ButceServisi = Depends(butce_servisi),
) -> Response:
    servis.hesap_sil(hesap_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
