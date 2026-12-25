"""Tek komutla örnek veritabanı oluşturma (python -m app.tohum).

En az bir yönetici ve iki normal kullanıcı ile son 3 aya (ör. Ekim, Kasım, Aralık)
yayılmış örnek hesaplar, kategoriler, işlemler ve aylık bütçeler ekler.
Tekrar çalıştırıldığında aynı kayıtları çoğaltmaz.
"""

from datetime import date

from sqlalchemy import select

from app.guvenlik import sifre_ozetle
from app.modeller import Butce, Hesap, Islem, Kategori, Kullanici
from app.veritabani import Base, SessionLocal, engine


def _ay_metni(referans: date, ay_farki: int) -> str:
    """Referans tarihten ay_farki kadar ileri/geri (ör. -2, -1, 0) YYYY-AA döndürür."""
    toplam = referans.year * 12 + (referans.month - 1) + ay_farki
    yil = toplam // 12
    ay_no = (toplam % 12) + 1
    return f"{yil:04d}-{ay_no:02d}"


def tohumla() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        mevcut_admin = db.execute(
            select(Kullanici).where(Kullanici.kullanici_adi == "admin")
        ).scalar_one_or_none()
        if mevcut_admin is not None:
            print(
                "Tohum verisi zaten yüklü. Sıfırlamak için .db dosyasını silip tekrar çalıştırın."
            )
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
        kitap_kat = Kategori(
            kullanici_id=ayse.id, ad="Kitap & Kırtasiye", tur="gider"
        )
        db.add(kitap_kat)
        db.flush()

        # 3. Hesaplar
        ayse_banka = Hesap(
            kullanici_id=ayse.id,
            ad="Ziraat Bankası",
            tur="banka",
            acilis_kurus=250000,
        )
        ayse_nakit = Hesap(
            kullanici_id=ayse.id,
            ad="Cüzdan (Nakit)",
            tur="nakit",
            acilis_kurus=50000,
        )
        mehmet_banka = Hesap(
            kullanici_id=mehmet.id,
            ad="İş Bankası",
            tur="banka",
            acilis_kurus=400000,
        )
        db.add_all([ayse_banka, ayse_nakit, mehmet_banka])
        db.flush()

        # Son 3 ay (ör. 2026-10, 2026-11, 2026-12)
        bugun = date.today()
        ay_iki_once = _ay_metni(bugun, -2)
        ay_bir_once = _ay_metni(bugun, -1)
        ay_bu = _ay_metni(bugun, 0)

        # 4. İşlemler (3 ay boyunca gerçekçi ve anlamlı gelir/giderler)
        islemler = [
            # --- Ayşe: 2 ay önce (Ekim) ---
            Islem(
                kullanici_id=ayse.id,
                hesap_id=ayse_banka.id,
                kategori_id=kat["Burs"].id,
                tutar_kurus=300000,
                tarih=f"{ay_iki_once}-03",
                aciklama="Ekim ayı öğrenci bursu",
            ),
            Islem(
                kullanici_id=ayse.id,
                hesap_id=ayse_nakit.id,
                kategori_id=kat["Serbest Çalışma"].id,
                tutar_kurus=100000,
                tarih=f"{ay_iki_once}-05",
                aciklama="Elden özel ders ücreti",
            ),
            Islem(
                kullanici_id=ayse.id,
                hesap_id=ayse_banka.id,
                kategori_id=kat["Serbest Çalışma"].id,
                tutar_kurus=280000,
                tarih=f"{ay_iki_once}-16",
                aciklama="Logo ve afiş tasarımı",
            ),
            Islem(
                kullanici_id=ayse.id,
                hesap_id=ayse_banka.id,
                kategori_id=kat["Market"].id,
                tutar_kurus=72000,
                tarih=f"{ay_iki_once}-06",
                aciklama="Aylık temel gıda ve market",
            ),
            Islem(
                kullanici_id=ayse.id,
                hesap_id=ayse_nakit.id,
                kategori_id=kat["Ulaşım"].id,
                tutar_kurus=41500,
                tarih=f"{ay_iki_once}-10",
                aciklama="Otobüs abonmanı ve dolmuş",
            ),
            Islem(
                kullanici_id=ayse.id,
                hesap_id=ayse_banka.id,
                kategori_id=kat["Yemek"].id,
                tutar_kurus=64000,
                tarih=f"{ay_iki_once}-18",
                aciklama="Kampüs yemekhanesi ve dışarıda akşam yemeği",
            ),
            Islem(
                kullanici_id=ayse.id,
                hesap_id=ayse_banka.id,
                kategori_id=kat["Faturalar"].id,
                tutar_kurus=46000,
                tarih=f"{ay_iki_once}-22",
                aciklama="Telefon ve internet faturası",
            ),
            Islem(
                kullanici_id=ayse.id,
                hesap_id=ayse_banka.id,
                kategori_id=kitap_kat.id,
                tutar_kurus=34500,
                tarih=f"{ay_iki_once}-25",
                aciklama="Dönem başı ders notları ve defter",
            ),
            # --- Ayşe: 1 ay önce (Kasım) ---
            Islem(
                kullanici_id=ayse.id,
                hesap_id=ayse_banka.id,
                kategori_id=kat["Burs"].id,
                tutar_kurus=300000,
                tarih=f"{ay_bir_once}-02",
                aciklama="Kasım ayı öğrenci bursu",
            ),
            Islem(
                kullanici_id=ayse.id,
                hesap_id=ayse_nakit.id,
                kategori_id=kat["Serbest Çalışma"].id,
                tutar_kurus=100000,
                tarih=f"{ay_bir_once}-06",
                aciklama="Elden özel ders ücreti",
            ),
            Islem(
                kullanici_id=ayse.id,
                hesap_id=ayse_banka.id,
                kategori_id=kat["Serbest Çalışma"].id,
                tutar_kurus=375000,
                tarih=f"{ay_bir_once}-14",
                aciklama="Landing page frontend geliştirme",
            ),
            Islem(
                kullanici_id=ayse.id,
                hesap_id=ayse_banka.id,
                kategori_id=kat["Market"].id,
                tutar_kurus=112000,
                tarih=f"{ay_bir_once}-08",
                aciklama="Haftalık market ve temizlik alışverişi",
            ),
            Islem(
                kullanici_id=ayse.id,
                hesap_id=ayse_nakit.id,
                kategori_id=kat["Ulaşım"].id,
                tutar_kurus=39000,
                tarih=f"{ay_bir_once}-12",
                aciklama="Kampüs otobüs kartı dolumu",
            ),
            Islem(
                kullanici_id=ayse.id,
                hesap_id=ayse_banka.id,
                kategori_id=kat["Yemek"].id,
                tutar_kurus=76500,
                tarih=f"{ay_bir_once}-19",
                aciklama="Vize haftası yemek ve kahve",
            ),
            Islem(
                kullanici_id=ayse.id,
                hesap_id=ayse_banka.id,
                kategori_id=kat["Faturalar"].id,
                tutar_kurus=51000,
                tarih=f"{ay_bir_once}-24",
                aciklama="Elektrik ve telefon faturası",
            ),
            # --- Ayşe: Mevcut ay (Aralık — %85 turuncu, %105 kırmızı, %40 yeşil) ---
            Islem(
                kullanici_id=ayse.id,
                hesap_id=ayse_banka.id,
                kategori_id=kat["Burs"].id,
                tutar_kurus=300000,
                tarih=f"{ay_bu}-02",
                aciklama="Aylık öğrenci bursu",
            ),
            Islem(
                kullanici_id=ayse.id,
                hesap_id=ayse_banka.id,
                kategori_id=kat["Serbest Çalışma"].id,
                tutar_kurus=450000,
                tarih=f"{ay_bu}-05",
                aciklama="Web arayüz tasarım ödemesi",
            ),
            Islem(
                kullanici_id=ayse.id,
                hesap_id=ayse_banka.id,
                kategori_id=kat["Market"].id,
                tutar_kurus=85000,
                tarih=f"{ay_bu}-07",
                aciklama="Haftalık market alışverişi",
            ),
            Islem(
                kullanici_id=ayse.id,
                hesap_id=ayse_nakit.id,
                kategori_id=kat["Ulaşım"].id,
                tutar_kurus=52500,
                tarih=f"{ay_bu}-09",
                aciklama="Otobüs kartı dolumu ve dolmuş",
            ),
            Islem(
                kullanici_id=ayse.id,
                hesap_id=ayse_nakit.id,
                kategori_id=kat["Yemek"].id,
                tutar_kurus=32000,
                tarih=f"{ay_bu}-11",
                aciklama="Kampüs yemekhanesi ve kahve",
            ),
            Islem(
                kullanici_id=ayse.id,
                hesap_id=ayse_banka.id,
                kategori_id=kitap_kat.id,
                tutar_kurus=28550,
                tarih=f"{ay_bu}-14",
                aciklama="Algoritma ders kitabı",
            ),
            # --- Mehmet: 2 ay önce (Ekim) ---
            Islem(
                kullanici_id=mehmet.id,
                hesap_id=mehmet_banka.id,
                kategori_id=kat["Maaş"].id,
                tutar_kurus=2500000,
                tarih=f"{ay_iki_once}-01",
                aciklama="Ekim ayı maaşı",
            ),
            Islem(
                kullanici_id=mehmet.id,
                hesap_id=mehmet_banka.id,
                kategori_id=kat["Kira"].id,
                tutar_kurus=1200000,
                tarih=f"{ay_iki_once}-03",
                aciklama="Ev kirası",
            ),
            Islem(
                kullanici_id=mehmet.id,
                hesap_id=mehmet_banka.id,
                kategori_id=kat["Market"].id,
                tutar_kurus=385000,
                tarih=f"{ay_iki_once}-09",
                aciklama="Aylık mutfak alışverişi",
            ),
            Islem(
                kullanici_id=mehmet.id,
                hesap_id=mehmet_banka.id,
                kategori_id=kat["Faturalar"].id,
                tutar_kurus=215000,
                tarih=f"{ay_iki_once}-17",
                aciklama="Doğalgaz, elektrik ve internet",
            ),
            Islem(
                kullanici_id=mehmet.id,
                hesap_id=mehmet_banka.id,
                kategori_id=kat["Ulaşım"].id,
                tutar_kurus=145000,
                tarih=f"{ay_iki_once}-21",
                aciklama="Akaryakıt ödemesi",
            ),
            # --- Mehmet: 1 ay önce (Kasım) ---
            Islem(
                kullanici_id=mehmet.id,
                hesap_id=mehmet_banka.id,
                kategori_id=kat["Maaş"].id,
                tutar_kurus=2500000,
                tarih=f"{ay_bir_once}-01",
                aciklama="Kasım ayı maaşı",
            ),
            Islem(
                kullanici_id=mehmet.id,
                hesap_id=mehmet_banka.id,
                kategori_id=kat["Kira"].id,
                tutar_kurus=1200000,
                tarih=f"{ay_bir_once}-03",
                aciklama="Ev kirası",
            ),
            Islem(
                kullanici_id=mehmet.id,
                hesap_id=mehmet_banka.id,
                kategori_id=kat["Market"].id,
                tutar_kurus=460000,
                tarih=f"{ay_bir_once}-11",
                aciklama="Süpermarket ve kahvaltılık alışverişi",
            ),
            Islem(
                kullanici_id=mehmet.id,
                hesap_id=mehmet_banka.id,
                kategori_id=kat["Yemek"].id,
                tutar_kurus=235000,
                tarih=f"{ay_bir_once}-18",
                aciklama="İş çıkışı akşam yemekleri",
            ),
            Islem(
                kullanici_id=mehmet.id,
                hesap_id=mehmet_banka.id,
                kategori_id=kat["Faturalar"].id,
                tutar_kurus=268000,
                tarih=f"{ay_bir_once}-23",
                aciklama="Kış dönemi doğalgaz ve elektrik",
            ),
            # --- Mehmet: Mevcut ay (Aralık) ---
            Islem(
                kullanici_id=mehmet.id,
                hesap_id=mehmet_banka.id,
                kategori_id=kat["Maaş"].id,
                tutar_kurus=2500000,
                tarih=f"{ay_bu}-01",
                aciklama="Aylık maaş",
            ),
            Islem(
                kullanici_id=mehmet.id,
                hesap_id=mehmet_banka.id,
                kategori_id=kat["Kira"].id,
                tutar_kurus=1200000,
                tarih=f"{ay_bu}-03",
                aciklama="Ev kirası",
            ),
        ]
        db.add_all(islemler)

        # 5. Aylık bütçeler (3 ay için yeşil/turuncu/kırmızı doluluk örnekleri)
        butceler = [
            # Ayşe - Ekim
            Butce(
                kullanici_id=ayse.id,
                kategori_id=kat["Market"].id,
                ay=ay_iki_once,
                sinir_kurus=100000,
            ),
            Butce(
                kullanici_id=ayse.id,
                kategori_id=kat["Ulaşım"].id,
                ay=ay_iki_once,
                sinir_kurus=50000,
            ),
            Butce(
                kullanici_id=ayse.id,
                kategori_id=kat["Yemek"].id,
                ay=ay_iki_once,
                sinir_kurus=75000,
            ),
            # Ayşe - Kasım
            Butce(
                kullanici_id=ayse.id,
                kategori_id=kat["Market"].id,
                ay=ay_bir_once,
                sinir_kurus=100000,
            ),
            Butce(
                kullanici_id=ayse.id,
                kategori_id=kat["Ulaşım"].id,
                ay=ay_bir_once,
                sinir_kurus=50000,
            ),
            Butce(
                kullanici_id=ayse.id,
                kategori_id=kat["Yemek"].id,
                ay=ay_bir_once,
                sinir_kurus=85000,
            ),
            # Ayşe - Aralık
            Butce(
                kullanici_id=ayse.id,
                kategori_id=kat["Market"].id,
                ay=ay_bu,
                sinir_kurus=100000,
            ),
            Butce(
                kullanici_id=ayse.id,
                kategori_id=kat["Ulaşım"].id,
                ay=ay_bu,
                sinir_kurus=50000,
            ),
            Butce(
                kullanici_id=ayse.id,
                kategori_id=kat["Yemek"].id,
                ay=ay_bu,
                sinir_kurus=80000,
            ),
            # Mehmet - Ekim, Kasım, Aralık
            Butce(
                kullanici_id=mehmet.id,
                kategori_id=kat["Kira"].id,
                ay=ay_iki_once,
                sinir_kurus=1300000,
            ),
            Butce(
                kullanici_id=mehmet.id,
                kategori_id=kat["Market"].id,
                ay=ay_iki_once,
                sinir_kurus=450000,
            ),
            Butce(
                kullanici_id=mehmet.id,
                kategori_id=kat["Faturalar"].id,
                ay=ay_iki_once,
                sinir_kurus=250000,
            ),
            Butce(
                kullanici_id=mehmet.id,
                kategori_id=kat["Kira"].id,
                ay=ay_bir_once,
                sinir_kurus=1300000,
            ),
            Butce(
                kullanici_id=mehmet.id,
                kategori_id=kat["Market"].id,
                ay=ay_bir_once,
                sinir_kurus=420000,
            ),
            Butce(
                kullanici_id=mehmet.id,
                kategori_id=kat["Faturalar"].id,
                ay=ay_bir_once,
                sinir_kurus=300000,
            ),
            Butce(
                kullanici_id=mehmet.id,
                kategori_id=kat["Kira"].id,
                ay=ay_bu,
                sinir_kurus=1300000,
            ),
        ]
        db.add_all(butceler)

        db.commit()
        print("Tohum verisi başarıyla yüklendi (son 3 ay)!")
        print("  Yönetici : admin  / Admin123!")
        print("  Kullanıcı: ayse   / Ayse123!")
        print("  Kullanıcı: mehmet / Mehmet123!")
    finally:
        db.close()


if __name__ == "__main__":
    tohumla()
