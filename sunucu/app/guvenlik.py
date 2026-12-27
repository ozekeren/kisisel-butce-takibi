from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
import math
from threading import Lock
import time

import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.ayarlar import ayarlar
from app.modeller import Kullanici
from app.veritabani import get_db

oauth2_semasi = OAuth2PasswordBearer(tokenUrl="/auth/token")


class HizSinirlayici:
    """Bellek içi kayan pencereli (sliding window) giriş hız sınırlayıcı (E1)."""

    def __init__(self, limit: int, pencere_saniye: int) -> None:
        self.limit = limit
        self.pencere_saniye = pencere_saniye
        self._kayitlar: dict[str, deque[float]] = defaultdict(deque)
        self._kilit = Lock()

    def denetle(self, anahtar: str) -> None:
        simdi = time.monotonic()
        with self._kilit:
            zamanlar = self._kayitlar[anahtar]
            esik = simdi - self.pencere_saniye
            while zamanlar and zamanlar[0] <= esik:
                zamanlar.popleft()
            if len(zamanlar) >= self.limit:
                kalan = max(1, math.ceil(self.pencere_saniye - (simdi - zamanlar[0])))
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=(
                        f"Çok fazla giriş denemesi. Lütfen {kalan} saniye sonra "
                        "tekrar deneyin."
                    ),
                    headers={"Retry-After": str(kalan)},
                )
            zamanlar.append(simdi)

    def sifirla(self) -> None:
        with self._kilit:
            self._kayitlar.clear()


giris_hiz_sinirlayici = HizSinirlayici(
    limit=ayarlar.giris_hiz_siniri,
    pencere_saniye=ayarlar.giris_pencere_saniye,
)


def istemci_ip_bul(request: Request) -> str:
    """Ters vekil (nginx) arkasında veya doğrudan bağlantıda istemci IP'sini döndürür."""
    iletildi = request.headers.get("x-forwarded-for")
    if iletildi:
        ilk = iletildi.split(",")[0].strip()
        if ilk:
            return ilk
    return request.client.host if request.client else "bilinmeyen"


def sifre_ozetle(sifre: str) -> str:
    """Şifreyi bcrypt ile tuzlayarak özetler."""
    return bcrypt.hashpw(sifre.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def sifre_dogrula(duz_sifre: str, sifre_ozeti: str) -> bool:
    """Düz şifrenin kayıtlı bcrypt özetiyle eşleşip eşleşmediğini kontrol eder."""
    return bcrypt.checkpw(duz_sifre.encode("utf-8"), sifre_ozeti.encode("utf-8"))


def token_olustur(kullanici_id: int, rol: str) -> str:
    """PyJWT ile imzalı erişim token'ı üretir."""
    bitis = datetime.now(timezone.utc) + timedelta(
        minutes=ayarlar.access_token_expire_minutes
    )
    yuk = {
        "sub": str(kullanici_id),
        "rol": rol,
        "exp": bitis,
    }
    return jwt.encode(yuk, ayarlar.secret_key, algorithm=ayarlar.algorithm)


def mevcut_kullanici(
    token: str = Depends(oauth2_semasi),
    db: Session = Depends(get_db),
) -> Kullanici:
    """Bearer token'ı doğrular ve aktif kullanıcıyı döndürür; aksi hâlde 401 fırlatır."""
    kimlik_hatasi = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Kimlik doğrulaması geçersiz veya süresi dolmuş",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        yuk = jwt.decode(token, ayarlar.secret_key, algorithms=[ayarlar.algorithm])
        sub = yuk.get("sub")
        if sub is None:
            raise kimlik_hatasi
        kullanici_id = int(sub)
    except (jwt.PyJWTError, ValueError) as exc:
        raise kimlik_hatasi from exc

    kullanici = db.get(Kullanici, kullanici_id)
    if kullanici is None:
        raise kimlik_hatasi
    return kullanici


def kullanici_gerekli(
    kullanici: Kullanici = Depends(mevcut_kullanici),
) -> Kullanici:
    """Yalnızca standart kullanıcı rolüne izin verir; yöneticiye 403 döner."""
    if kullanici.rol != "kullanici":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu işlem yalnızca kullanıcı hesapları içindir",
        )
    return kullanici


def yonetici_gerekli(
    kullanici: Kullanici = Depends(mevcut_kullanici),
) -> Kullanici:
    """Yalnızca yönetici rolüne izin verir; diğer rollere 403 döner."""
    if kullanici.rol != "yonetici":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu işlem için yönetici yetkisi gereklidir",
        )
    return kullanici
