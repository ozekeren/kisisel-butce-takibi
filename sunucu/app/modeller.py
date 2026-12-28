from sqlalchemy import Boolean, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.veritabani import Base


class Kullanici(Base):
    __tablename__ = "kullanicilar"

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_adi: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    sifre_ozeti: Mapped[str] = mapped_column(String(255))
    rol: Mapped[str] = mapped_column(String(20), default="kullanici")

    hesaplar: Mapped[list["Hesap"]] = relationship(
        back_populates="kullanici", cascade="all, delete-orphan"
    )
    kategoriler: Mapped[list["Kategori"]] = relationship(
        back_populates="kullanici", cascade="all, delete-orphan"
    )
    islemler: Mapped[list["Islem"]] = relationship(
        back_populates="kullanici", cascade="all, delete-orphan"
    )
    butceler: Mapped[list["Butce"]] = relationship(
        back_populates="kullanici", cascade="all, delete-orphan"
    )


class Hesap(Base):
    __tablename__ = "hesaplar"

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id"), index=True)
    ad: Mapped[str] = mapped_column(String(100))
    tur: Mapped[str] = mapped_column(String(20))  # nakit | banka | kredi
    acilis_kurus: Mapped[int] = mapped_column(Integer, default=0)

    kullanici: Mapped["Kullanici"] = relationship(back_populates="hesaplar")
    islemler: Mapped[list["Islem"]] = relationship(
        back_populates="hesap", cascade="all, delete-orphan"
    )


class Kategori(Base):
    __tablename__ = "kategoriler"

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int | None] = mapped_column(
        ForeignKey("kullanicilar.id"), nullable=True, index=True
    )  # NULL ise sistem varsayılan kategorisidir
    ad: Mapped[str] = mapped_column(String(100))
    tur: Mapped[str] = mapped_column(String(20))  # gelir | gider
    aktif: Mapped[bool] = mapped_column(Boolean, default=True, server_default="1")

    kullanici: Mapped["Kullanici | None"] = relationship(back_populates="kategoriler")
    islemler: Mapped[list["Islem"]] = relationship(back_populates="kategori")
    butceler: Mapped[list["Butce"]] = relationship(back_populates="kategori")


class Islem(Base):
    __tablename__ = "islemler"

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id"), index=True)
    hesap_id: Mapped[int] = mapped_column(ForeignKey("hesaplar.id"), index=True)
    kategori_id: Mapped[int] = mapped_column(ForeignKey("kategoriler.id"), index=True)
    tutar_kurus: Mapped[int] = mapped_column(Integer)
    tarih: Mapped[str] = mapped_column(String(10), index=True)  # YYYY-MM-DD
    aciklama: Mapped[str] = mapped_column(String(255), default="")

    kullanici: Mapped["Kullanici"] = relationship(back_populates="islemler")
    hesap: Mapped["Hesap"] = relationship(back_populates="islemler")
    kategori: Mapped["Kategori"] = relationship(back_populates="islemler")


class Butce(Base):
    __tablename__ = "butceler"
    __table_args__ = (
        UniqueConstraint(
            "kullanici_id",
            "kategori_id",
            "ay",
            name="uq_butceler_kullanici_kategori_ay",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id"), index=True)
    kategori_id: Mapped[int] = mapped_column(ForeignKey("kategoriler.id"), index=True)
    ay: Mapped[str] = mapped_column(String(7), index=True)  # YYYY-AA
    sinir_kurus: Mapped[int] = mapped_column(Integer)

    kullanici: Mapped["Kullanici"] = relationship(back_populates="butceler")
    kategori: Mapped["Kategori"] = relationship(back_populates="butceler")
