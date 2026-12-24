"""Tek komutla örnek veritabanı oluşturma (python -m app.tohum).

En az bir yönetici ve iki normal kullanıcı ile örnek hesaplar, kategoriler,
işlemler ve aylık bütçeler ekler. Tekrar çalıştırıldığında aynı kayıtları çoğaltmaz.
"""

from datetime import date

from sqlalchemy import select

from app.guvenlik import sifre_ozetle
from app.modeller import Butce, Hesap, Islem, Kategori, Kullanici
from app.veritabani import Base, SessionLocal, engine


def tohumla() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        mevcut_admin = db.execute(
            select(Kullanici).where(Kullanici.kullanici_adi == "admin")
        ).scalar_one_or_none()
        if mevcut_admin is not None:
            print("Tohum verisi zaten yüklü. Sıfırlamak için .db dosyasını silip tekrar çalıştırın.")
            return

        # 1. Kullanıcılar (her rolden hesap + sahiplik testi için iki normal kullanıcı)
        admin = Kullanici(
            kullanici_adi="admin",
            sifre_ozeti=sifre_ozetle("Admin123!"),
            rol="yonetici",
        )
        ayse = Kullanici(
            kullanici_adi="ayse",
            sifre_ozeti=sifre_ozetle("Ayse123!"),
            rol="kullanici",
        )
        mehmet = Kullanici(
            kullanici_adi="mehmet",
            sifre_ozeti=sifre_ozetle("Mehmet123!"),
            rol="kullanici",
        )
        db.add_all([admin, ayse, mehmet])
        db.flush()

        # 2. Varsayılan kategoriler (kullanici_id = None)
        varsayilanlar = [
            Kategori(kullanici_id=None, ad="Burs", tur="gelir"),
            Kategori(kullanici_id=None, ad="Maaş", tur="gelir"),
            Kategori(kullanici_id=None, ad="Serbest Çalışma", tur="gelir"),
            Kategori(kullanici_id=None, ad="Market", tur="gider"),
            Kategori(kullanici_id=None, ad="Ulaşım", tur="gider"),
            Kategori(kullanici_id=None, ad="Kira", tur="gider"),
            Kategori(kullanici_id=None, ad="Yemek", tur="gider"),
            Kategori(kullanici_id=None, ad="Faturalar", tur="gider"),
        ]
        db.add_all(varsayilanlar)
        db.flush()

        kat = {k.ad: k for k in varsayilanlar}

        # Ayşe'ye özel kategori
        kitap_kat = Kategori(kullanici_id=ayse.id, ad="Kitap & Kırtasiye", tur="gider")
        db.add(kitap_kat)
        db.flush()

        # 3. Hesaplar
        ayse_banka = Hesap(
            kullanici_id=ayse.id, ad="Ziraat Bankası", tur="banka", acilis_kurus=250000
        )
        ayse_nakit = Hesap(
            kullanici_id=ayse.id, ad="Cüzdan (Nakit)", tur="nakit", acilis_kurus=50000
        )
        mehmet_banka = Hesap(
            kullanici_id=mehmet.id, ad="İş Bankası", tur="banka", acilis_kurus=400000
        )
        db.add_all([ayse_banka, ayse_nakit, mehmet_banka])
        db.flush()

        # İçinde bulunulan ay (ör. 2026-12) ile tutarlı örnek tarihler
        bugun = date.today()
        ay_str = bugun.strftime("%Y-%m")

        # 4. İşlemler (Ayşe — bütçe çubuğu renklerini gösterecek tutarlar: %85 turuncu, %105 kırmızı)
        islemler = [
            Islem(
                kullanici_id=ayse.id,
                hesap_id=ayse_banka.id,
                kategori_id=kat["Burs"].id,
                tutar_kurus=300000,
                tarih=f"{ay_str}-02",
                aciklama="Aylık öğrenci bursu",
            ),
            Islem(
                kullanici_id=ayse.id,
                hesap_id=ayse_banka.id,
                kategori_id=kat["Serbest Çalışma"].id,
                tutar_kurus=450000,
                tarih=f"{ay_str}-05",
                aciklama="Web arayüz tasarım ödemesi",
            ),
            Islem(
                kullanici_id=ayse.id,
                hesap_id=ayse_banka.id,
                kategori_id=kat["Market"].id,
                tutar_kurus=85000,
                tarih=f"{ay_str}-07",
                aciklama="Haftalık market alışverişi",
            ),
            Islem(
                kullanici_id=ayse.id,
                hesap_id=ayse_nakit.id,
                kategori_id=kat["Ulaşım"].id,
                tutar_kurus=52500,
                tarih=f"{ay_str}-09",
                aciklama="Otobüs kartı dolumu ve dolmuş",
            ),
            Islem(
                kullanici_id=ayse.id,
                hesap_id=ayse_nakit.id,
                kategori_id=kat["Yemek"].id,
                tutar_kurus=32000,
                tarih=f"{ay_str}-11",
                aciklama="Kampüs yemekhanesi ve kahve",
            ),
            Islem(
                kullanici_id=ayse.id,
                hesap_id=ayse_banka.id,
                kategori_id=kitap_kat.id,
                tutar_kurus=28550,
                tarih=f"{ay_str}-14",
                aciklama="Algoritma ders kitabı",
            ),
            # Mehmet'in işlemleri (Ayşe asla görmemeli)
            Islem(
                kullanici_id=mehmet.id,
                hesap_id=mehmet_banka.id,
                kategori_id=kat["Maaş"].id,
                tutar_kurus=2500000,
                tarih=f"{ay_str}-01",
                aciklama="Aylık maaş",
            ),
            Islem(
                kullanici_id=mehmet.id,
                hesap_id=mehmet_banka.id,
                kategori_id=kat["Kira"].id,
                tutar_kurus=1200000,
                tarih=f"{ay_str}-03",
                aciklama="Ev kirası",
            ),
        ]
        db.add_all(islemler)

        # 5. Aylık bütçeler (Ayşe: Market 1000 TL -> %85 turuncu, Ulaşım 500 TL -> %105 kırmızı, Yemek 800 TL -> %40 yeşil)
        butceler = [
            Butce(
                kullanici_id=ayse.id,
                kategori_id=kat["Market"].id,
                ay=ay_str,
                sinir_kurus=100000,
            ),
            Butce(
                kullanici_id=ayse.id,
                kategori_id=kat["Ulaşım"].id,
                ay=ay_str,
                sinir_kurus=50000,
            ),
            Butce(
                kullanici_id=ayse.id,
                kategori_id=kat["Yemek"].id,
                ay=ay_str,
                sinir_kurus=80000,
            ),
            Butce(
                kullanici_id=mehmet.id,
                kategori_id=kat["Kira"].id,
                ay=ay_str,
                sinir_kurus=1300000,
            ),
        ]
        db.add_all(butceler)

        db.commit()
        print("Tohum verisi başarıyla yüklendi!")
        print("  Yönetici : admin  / Admin123!")
        print("  Kullanıcı: ayse   / Ayse123!")
        print("  Kullanıcı: mehmet / Mehmet123!")
    finally:
        db.close()


if __name__ == "__main__":
    tohumla()
