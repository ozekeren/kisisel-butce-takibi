from fastapi import APIRouter, Depends, Query, Response, status

from app.semalar import KategoriCikti, KategoriGirdi
from app.servisler import ButceServisi, butce_servisi

router = APIRouter(prefix="/kategoriler", tags=["Kategoriler"])


@router.get("", response_model=list[KategoriCikti])
def kategorileri_listele(
    arsivli: bool = Query(default=False),
    servis: ButceServisi = Depends(butce_servisi),
) -> list[KategoriCikti]:
    return servis.kategorileri_listele(arsivli=arsivli)


@router.post("", response_model=KategoriCikti, status_code=status.HTTP_201_CREATED)
def kategori_ekle(
    veri: KategoriGirdi,
    servis: ButceServisi = Depends(butce_servisi),
) -> KategoriCikti:
    return servis.kategori_ekle(veri)


@router.put("/{kategori_id}", response_model=KategoriCikti)
def kategori_guncelle(
    kategori_id: int,
    veri: KategoriGirdi,
    servis: ButceServisi = Depends(butce_servisi),
) -> KategoriCikti:
    return servis.kategori_guncelle(kategori_id, veri)


@router.delete("/{kategori_id}", status_code=status.HTTP_204_NO_CONTENT)
def kategori_sil(
    kategori_id: int,
    servis: ButceServisi = Depends(butce_servisi),
) -> Response:
    servis.kategori_sil(kategori_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
