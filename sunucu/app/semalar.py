from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel


class TabanModel(BaseModel):
    """Tüm API şemaları için camelCase JSON ve ORM dönüşümü sağlayan taban model."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )


def _ay_bicimini_denetle(deger: str) -> str:
    if len(deger) != 7 or deger[4] != "-":
        raise ValueError("Ay biçimi YYYY-AA olmalıdır (ör. 2026-11)")
    try:
        yil = int(deger[:4])
        ay = int(deger[5:])
    except ValueError as exc:
        raise ValueError("Ay biçimi YYYY-AA olmalıdır") from exc
    if yil < 2000 or yil > 2100 or not 1 <= ay <= 12:
        raise ValueError("Geçerli bir yıl ve ay (01-12) girin")
    return deger


def _tarih_bicimini_denetle(deger: str) -> str:
    if len(deger) != 10:
        raise ValueError("Tarih biçimi YYYY-AA-GG olmalıdır (ör. 2026-11-23)")
    try:
        date.fromisoformat(deger)
    except ValueError as exc:
        raise ValueError("Geçersiz takvim tarihi; YYYY-AA-GG kullanın") from exc
    return deger


# --- Kimlik Doğrulama ---


class KayitGirdi(TabanModel):
    kullanici_adi: str = Field(min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_.-]+$")
    sifre: str = Field(min_length=6, max_length=128)


class KullaniciCikti(TabanModel):
    id: int
    kullanici_adi: str
    rol: str


class TokenCikti(BaseModel):
    """OAuth2 Password akışı standart yanıt formatı."""

    access_token: str
    token_type: str = "bearer"


class HesapSilmeOnayGirdi(TabanModel):
    """Kullanıcı hesabını kalıcı silmek için mevcut şifre onayı."""

    sifre: str = Field(min_length=1, max_length=128)


def kategori_adi_temizle(ad: str) -> str:
    """Baş/sondaki ve aradaki fazla boşlukları tek boşluğa indirger."""
    return " ".join(ad.strip().split())


def kategori_adi_norm(ad: str) -> str:
    """Türkçe büyük/küçük harf (İ/i, I/ı) duyarsız karşılaştırma anahtarı üretir."""
    return kategori_adi_temizle(ad).replace("İ", "i").replace("I", "ı").lower()


# --- Hesaplar ---


class HesapGirdi(TabanModel):
    ad: str = Field(min_length=1, max_length=100)
    tur: Literal["nakit", "banka", "kredi"]
    acilis_kurus: int = Field(default=0, ge=0)

    @field_validator("ad")
    @classmethod
    def ad_bos_olamaz(cls, v: str) -> str:
        temiz = kategori_adi_temizle(v)
        if not temiz:
            raise ValueError("Hesap adı boş olamaz")
        return temiz


class HesapCikti(TabanModel):
    id: int
    ad: str
    tur: str
    acilis_kurus: int
    guncel_bakiye_kurus: int
    islem_sayisi: int = 0


# --- Kategoriler ---


class KategoriGirdi(TabanModel):
    ad: str = Field(min_length=1, max_length=100)
    tur: Literal["gelir", "gider"]

    @field_validator("ad")
    @classmethod
    def ad_bos_olamaz(cls, v: str) -> str:
        temiz = kategori_adi_temizle(v)
        if not temiz:
            raise ValueError("Kategori adı boş olamaz")
        return temiz


class KategoriCikti(TabanModel):
    id: int
    ad: str
    tur: str
    varsayilan: bool
    aktif: bool = True
    kullanim_sayisi: int = 0


class YonetimKategoriGuncelleGirdi(TabanModel):
    """Varsayılan kategori adı güncellemesi; tür değişikliği gizlilik gereği kapalıdır."""

    ad: str = Field(min_length=1, max_length=100)
    tur: Literal["gelir", "gider"] | None = None

    @field_validator("ad")
    @classmethod
    def ad_bos_olamaz(cls, v: str) -> str:
        temiz = kategori_adi_temizle(v)
        if not temiz:
            raise ValueError("Kategori adı boş olamaz")
        return temiz


class YonetimKategoriCikti(TabanModel):
    """Yönetici kategori yanıtı; kullanıcı kullanım sayısını gizlilik gereği içermez."""

    id: int
    ad: str
    tur: str
    varsayilan: bool = True
    aktif: bool = True


# --- İşlemler ---


class IslemGirdi(TabanModel):
    hesap_id: int = Field(gt=0)
    kategori_id: int = Field(gt=0)
    tutar_kurus: int = Field(gt=0)
    tarih: str = Field(min_length=10, max_length=10)
    aciklama: str = Field(default="", max_length=255)

    @field_validator("tarih")
    @classmethod
    def tarih_gecerli_mi(cls, v: str) -> str:
        return _tarih_bicimini_denetle(v)


class IslemCikti(TabanModel):
    id: int
    hesap_id: int
    hesap_adi: str
    kategori_id: int
    kategori_adi: str
    kategori_turu: str
    tutar_kurus: int
    tarih: str
    aciklama: str


# --- Bütçeler ---


class ButceGirdi(TabanModel):
    kategori_id: int = Field(gt=0)
    ay: str = Field(min_length=7, max_length=7)
    sinir_kurus: int = Field(gt=0)

    @field_validator("ay")
    @classmethod
    def ay_gecerli_mi(cls, v: str) -> str:
        return _ay_bicimini_denetle(v)


class ButceGuncelleGirdi(TabanModel):
    sinir_kurus: int = Field(gt=0)


class ButceCikti(TabanModel):
    id: int
    kategori_id: int
    kategori_adi: str
    ay: str
    sinir_kurus: int


# --- Raporlar ---


class KategoriHarcamaCikti(TabanModel):
    kategori_id: int
    kategori_adi: str
    tur: str
    toplam_kurus: int


class ButceDurumuCikti(TabanModel):
    butce_id: int
    kategori_id: int
    kategori_adi: str
    harcanan_kurus: int
    sinir_kurus: int


class AylikRaporCikti(TabanModel):
    ay: str
    toplam_gelir_kurus: int
    toplam_gider_kurus: int
    net_kurus: int
    kategori_harcamalari: list[KategoriHarcamaCikti]
    butce_durumlari: list[ButceDurumuCikti]


class AylikEgilimSatiriCikti(TabanModel):
    ay: str
    toplam_gelir_kurus: int
    toplam_gider_kurus: int
    net_kurus: int


class HesapAkisCikti(TabanModel):
    hesap_id: int
    hesap_adi: str
    hesap_turu: str
    gelir_kurus: int
    gider_kurus: int
    net_kurus: int


class RaporEgilimCikti(TabanModel):
    ay: str
    onceki_ay: str
    onceki_gelir_kurus: int
    onceki_gider_kurus: int
    onceki_net_kurus: int
    aylik_seri: list[AylikEgilimSatiriCikti]
    hesap_akislari: list[HesapAkisCikti]


# --- Yönetim ---


class AylikIslemSayisiCikti(TabanModel):
    ay: str
    islem_sayisi: int


class YonetimOzetCikti(TabanModel):
    toplam_kullanici: int
    toplam_hesap: int
    toplam_islem: int
    varsayilan_kategori_sayisi: int
    varsayilan_gelir_kategorisi: int
    varsayilan_gider_kategorisi: int
    aylik_islem_sayilari: list[AylikIslemSayisiCikti]
