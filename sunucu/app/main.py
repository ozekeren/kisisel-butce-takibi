from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.ayarlar import ayarlar
from app.rotalar import auth, butceler, hesaplar, islemler, kategoriler, raporlar, yonetim
from app.veritabani import Base, engine, sema_guncelle


@asynccontextmanager
async def yasam_dongusu(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    sema_guncelle(engine)
    yield


app = FastAPI(
    title="Kişisel Bütçe Takibi API",
    version="1.0.0",
    description="IST4017 Web Programlama Dönem Projesi — Proje 5",
    lifespan=yasam_dongusu,
)


@app.middleware("http")
async def guvenlik_basliklari_ekle(request: Request, call_next):
    """Tüm HTTP yanıtlarına standart güvenlik başlıklarını ekler (E1)."""
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault(
        "Permissions-Policy", "geolocation=(), microphone=(), camera=()"
    )
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=ayarlar.cors_origin_listesi,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Toplam-Kayit", "X-Mevcut-Sayfa", "X-Toplam-Sayfa"],
)

app.include_router(auth.router)
app.include_router(hesaplar.router)
app.include_router(kategoriler.router)
app.include_router(islemler.router)
app.include_router(butceler.router)
app.include_router(raporlar.router)
app.include_router(yonetim.router)


@app.get("/saglik", tags=["Sistem"])
def saglik_kontrolu() -> dict[str, str]:
    return {"durum": "tamam"}
