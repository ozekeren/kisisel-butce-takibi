from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ayarlar import ayarlar
from app.modeller import Butce, Hesap, Islem, Kategori, Kullanici


def test_guvenlik_basliklari_tum_yanitlarda_bulunur(client: TestClient):
    cevap = client.get("/saglik")
    assert cevap.status_code == 200
    assert cevap.headers["x-content-type-options"] == "nosniff"
    assert cevap.headers["x-frame-options"] == "DENY"
    assert cevap.headers["referrer-policy"] == "strict-origin-when-cross-origin"
    assert "geolocation=()" in cevap.headers["permissions-policy"]


def test_giris_hiz_siniri_429(client: TestClient, hazir_veriler):
    limit = ayarlar.giris_hiz_siniri
    for _ in range(limit):
        cevap = client.post(
            "/auth/token",
            data={"username": "ayse", "password": "YanlisPassword"},
        )
        assert cevap.status_code == 401

    sinirli = client.post(
        "/auth/token",
        data={"username": "ayse", "password": "Ayse123!"},
    )
    assert sinirli.status_code == 429
    assert int(sinirli.headers["retry-after"]) >= 1
    assert "Çok fazla giriş denemesi" in sinirli.json()["detail"]

    # Farklı bir IP (X-Forwarded-For) kendi penceresine sahiptir
    baska_ip = client.post(
        "/auth/token",
        data={"username": "ayse", "password": "Ayse123!"},
        headers={"X-Forwarded-For": "203.0.113.55"},
    )
    assert baska_ip.status_code == 200


def test_kullanici_hesabi_silinince_tum_verileri_silinir(
    client: TestClient, db_session: Session, hazir_veriler
):
    ayse = hazir_veriler["ayse_baslik"]
    ayse_id = hazir_veriler["ayse"].id
    mehmet = hazir_veriler["mehmet_baslik"]
    mehmet_id = hazir_veriler["mehmet"].id
    admin = hazir_veriler["admin_baslik"]

    # Ayşe için hesap, kişisel kategori, işlem ve bütçe oluştur
    ayse_hesap = client.post(
        "/hesaplar",
        json={"ad": "Ayşe Banka", "tur": "banka", "acilisKurus": 50000},
        headers=ayse,
    ).json()
    ayse_kat = client.post(
        "/kategoriler",
        json={"ad": "Hobi", "tur": "gider"},
        headers=ayse,
    ).json()
    assert (
        client.post(
            "/islemler",
            json={
                "hesapId": ayse_hesap["id"],
                "kategoriId": ayse_kat["id"],
                "tutarKurus": 10000,
                "tarih": "2026-12-10",
                "aciklama": "Hobi harcaması",
            },
            headers=ayse,
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/butceler",
            json={
                "kategoriId": ayse_kat["id"],
                "ay": "2026-12",
                "sinirKurus": 30000,
            },
            headers=ayse,
        ).status_code
        == 201
    )

    # Mehmet'in verisi de olsun; Ayşe silinince Mehmet'e dokunulmamalı
    mehmet_hesap = client.post(
        "/hesaplar",
        json={"ad": "Mehmet Banka", "tur": "banka", "acilisKurus": 80000},
        headers=mehmet,
    ).json()
    assert (
        client.post(
            "/islemler",
            json={
                "hesapId": mehmet_hesap["id"],
                "kategoriId": hazir_veriler["market_id"],
                "tutarKurus": 5000,
                "tarih": "2026-12-11",
                "aciklama": "Mehmet market",
            },
            headers=mehmet,
        ).status_code
        == 201
    )

    # Yönetici hesabı DELETE /auth/ben ile silinemez -> 403
    assert (
        client.request(
            "DELETE",
            "/auth/ben",
            json={"sifre": "Admin123!"},
            headers=admin,
        ).status_code
        == 403
    )

    # Yanlış şifre -> 401 ve veriler korunur
    assert (
        client.request(
            "DELETE",
            "/auth/ben",
            json={"sifre": "YanlisSifre"},
            headers=ayse,
        ).status_code
        == 401
    )
    assert db_session.get(Kullanici, ayse_id) is not None

    # Doğru şifre -> 204 ve Ayşe'nin tüm kayıtları veritabanından silinir
    sil = client.request(
        "DELETE",
        "/auth/ben",
        json={"sifre": "Ayse123!"},
        headers=ayse,
    )
    assert sil.status_code == 204

    # Eski token artık geçersiz -> 401
    assert client.get("/auth/ben", headers=ayse).status_code == 401
    assert client.get("/hesaplar", headers=ayse).status_code == 401

    # DB'de Ayşe'ye ait tek bir kayıt bile kalmamış olmalı
    db_session.expire_all()
    assert db_session.get(Kullanici, ayse_id) is None
    assert (
        db_session.scalar(
            select(func.count()).select_from(Hesap).where(Hesap.kullanici_id == ayse_id)
        )
        == 0
    )
    assert (
        db_session.scalar(
            select(func.count())
            .select_from(Kategori)
            .where(Kategori.kullanici_id == ayse_id)
        )
        == 0
    )
    assert (
        db_session.scalar(
            select(func.count()).select_from(Islem).where(Islem.kullanici_id == ayse_id)
        )
        == 0
    )
    assert (
        db_session.scalar(
            select(func.count()).select_from(Butce).where(Butce.kullanici_id == ayse_id)
        )
        == 0
    )

    # Varsayılan kategoriler ve Mehmet'in verileri eksiksiz korunur
    assert (
        db_session.scalar(
            select(func.count())
            .select_from(Kategori)
            .where(Kategori.kullanici_id.is_(None))
        )
        == 3
    )
    assert (
        db_session.scalar(
            select(func.count())
            .select_from(Islem)
            .where(Islem.kullanici_id == mehmet_id)
        )
        == 1
    )
