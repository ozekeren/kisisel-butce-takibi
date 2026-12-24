from fastapi import APIRouter, Depends, Query

from app.semalar import AylikRaporCikti
from app.servisler import ButceServisi, butce_servisi

router = APIRouter(prefix="/raporlar", tags=["Raporlar"])


@router.get("/aylik", response_model=AylikRaporCikti)
def aylik_rapor(
    ay: str = Query(..., description="YYYY-AA biçiminde ay (ör. 2026-11)"),
    servis: ButceServisi = Depends(butce_servisi),
) -> AylikRaporCikti:
    return servis.aylik_rapor(ay)
