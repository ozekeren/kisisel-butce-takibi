from pydantic_settings import BaseSettings, SettingsConfigDict


class Ayarlar(BaseSettings):
    """Uygulama ayarlarını .env dosyasından veya ortam değişkenlerinden okur."""

    secret_key: str = "gelistirme-icin-gecici-anahtar-env-ile-degistirin-32chr"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 120
    database_url: str = "sqlite:///./butce.db"
    cors_origins: str = "http://localhost:5173"
    giris_hiz_siniri: int = 10
    giris_pencere_saniye: int = 60

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_listesi(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


ayarlar = Ayarlar()
