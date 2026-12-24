from fastapi import APIRouter, Depends, Query, Response, status

from app.semalar import ButceCikti, ButceGirdi, ButceGuncelleGirdi
from app.servisler import ButceServisi, butce_servisi

router = APIRouter(prefix="/butceler", tags=["Bütçeler"])


@router.get("", response_model=list[ButceCikti])
def butceleri_listele(
    ay: str | None = Query(default=None),
    servis: ButceServisi = Depends(butce_servisi),
) -> list[ButceCikti]:
    return servis.butceleri_listele(ay=ay)


@router.get("/{butce_id}", response_model=ButceCikti)
def butce_detay(
    butce_id: int,
    servis: ButceServisi = Depends(butce_servisi),
) -> ButceCikti:
    return servis.butce_getir(butce_id)


@router.post("", response_model=ButceCikti, status_code=status.HTTP_201_CREATED)
def butce_ekle(
    veri: ButceGirdi,
    servis: ButceServisi = Depends(butce_servisi),
) -> ButceCikti:
    return servis.butce_ekle(veri)


@router.put("/{butce_id}", response_model=ButceCikti)
def butce_guncelle(
    butce_id: int,
    veri: ButceGuncelleGirdi,
    servis: ButceServisi = Depends(butce_servisi),
) -> ButceCikti:
    return servis.butce_guncelle(butce_id, veri)


@router.delete("/{butce_id}", status_code=status.HTTP_204_NO_CONTENT)
def butce_sil(
    butce_id: int,
    servis: ButceServisi = Depends(butce_servisi),
) -> Response:
    servis.butce_sil(butce_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
