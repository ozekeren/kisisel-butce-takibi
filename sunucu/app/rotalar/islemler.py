from fastapi import APIRouter, Depends, Query, Response, status

from app.semalar import IslemCikti, IslemGirdi
from app.servisler import ButceServisi, butce_servisi

router = APIRouter(prefix="/islemler", tags=["İşlemler"])


@router.get("", response_model=list[IslemCikti])
def islemleri_listele(
    baslangic: str | None = Query(default=None),
    bitis: str | None = Query(default=None),
    hesap_id: int | None = Query(default=None, alias="hesapId"),
    kategori_id: int | None = Query(default=None, alias="kategoriId"),
    tur: str | None = Query(default=None),
    sayfa: int = Query(default=1, ge=1),
    boyut: int = Query(default=20, ge=1, le=100),
    servis: ButceServisi = Depends(butce_servisi),
) -> list[IslemCikti]:
    return servis.islemleri_listele(
        baslangic=baslangic,
        bitis=bitis,
        hesap_id=hesap_id,
        kategori_id=kategori_id,
        tur=tur,
        sayfa=sayfa,
        boyut=boyut,
    )


@router.get("/{islem_id}", response_model=IslemCikti)
def islem_detay(
    islem_id: int,
    servis: ButceServisi = Depends(butce_servisi),
) -> IslemCikti:
    return servis.islem_getir(islem_id)


@router.post("", response_model=IslemCikti, status_code=status.HTTP_201_CREATED)
def islem_ekle(
    veri: IslemGirdi,
    servis: ButceServisi = Depends(butce_servisi),
) -> IslemCikti:
    return servis.islem_ekle(veri)


@router.put("/{islem_id}", response_model=IslemCikti)
def islem_guncelle(
    islem_id: int,
    veri: IslemGirdi,
    servis: ButceServisi = Depends(butce_servisi),
) -> IslemCikti:
    return servis.islem_guncelle(islem_id, veri)


@router.delete("/{islem_id}", status_code=status.HTTP_204_NO_CONTENT)
def islem_sil(
    islem_id: int,
    servis: ButceServisi = Depends(butce_servisi),
) -> Response:
    servis.islem_sil(islem_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
