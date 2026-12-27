from fastapi import APIRouter, Depends, Query

from app.semalar import AylikRaporCikti, RaporEgilimCikti
from app.servisler import ButceServisi, butce_servisi

router = APIRouter(prefix="/raporlar", tags=["Raporlar"])


@router.get("/aylik", response_model=AylikRaporCikti)
def aylik_rapor(
    ay: str = Query(..., description="YYYY-AA biçiminde ay (ör. 2026-11)"),
    servis: ButceServisi = Depends(butce_servisi),
) -> AylikRaporCikti:
    return servis.aylik_rapor(ay)


@router.get("/egilim", response_model=RaporEgilimCikti)
def rapor_egilim(
    ay: str = Query(..., description="YYYY-AA biçiminde bitiş ayı (ör. 2026-12)"),
    ay_sayisi: int = Query(default=6, ge=2, le=12, alias="aySayisi"),
    servis: ButceServisi = Depends(butce_servisi),
) -> RaporEgilimCikti:
    return servis.rapor_egilim(ay=ay, ay_sayisi=ay_sayisi)
