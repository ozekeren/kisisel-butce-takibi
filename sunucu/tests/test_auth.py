from fastapi.testclient import TestClient


def test_kayit_ve_giris_akisi(client: TestClient):
    kayit = client.post(
        "/auth/kayit",
        json={"kullaniciAdi": "zeynep", "sifre": "GucluSifre123"},
    )
    assert kayit.status_code == 201
    govde = kayit.json()
    assert govde["kullaniciAdi"] == "zeynep"
    assert govde["rol"] == "kullanici"
    assert "sifre" not in govde
    assert "sifreOzeti" not in govde

    giris = client.post(
        "/auth/token",
        data={"username": "zeynep", "password": "GucluSifre123"},
    )
    assert giris.status_code == 200
    token = giris.json()["access_token"]
    assert token

    ben = client.get("/auth/ben", headers={"Authorization": f"Bearer {token}"})
    assert ben.status_code == 200
    assert ben.json()["kullaniciAdi"] == "zeynep"


def test_ayni_kullanici_adiyla_kayit_409(client: TestClient, hazir_veriler):
    cevap = client.post(
        "/auth/kayit",
        json={"kullaniciAdi": "ayse", "sifre": "BaskaSifre123"},
    )
    assert cevap.status_code == 409


def test_yanlis_sifre_ile_giris_401(client: TestClient, hazir_veriler):
    cevap = client.post(
        "/auth/token",
        data={"username": "ayse", "password": "YanlisPassword"},
    )
    assert cevap.status_code == 401


def test_tokensiz_korumali_istek_401(client: TestClient):
    assert client.get("/hesaplar").status_code == 401
    assert client.get("/islemler").status_code == 401
    assert client.get("/yonetim/ozet").status_code == 401


def test_normal_kullanici_yonetim_rotalarina_erisemez_403(
    client: TestClient, hazir_veriler
):
    baslik = hazir_veriler["ayse_baslik"]
    assert client.get("/yonetim/ozet", headers=baslik).status_code == 403
    assert (
        client.post(
            "/yonetim/kategoriler",
            json={"ad": "Sağlık", "tur": "gider"},
            headers=baslik,
        ).status_code
        == 403
    )


def test_yonetici_varsayilan_kategori_ekler_ve_anonim_ozet_gorur(
    client: TestClient, hazir_veriler
):
    baslik = hazir_veriler["admin_baslik"]

    ekle = client.post(
        "/yonetim/kategoriler",
        json={"ad": "Sağlık", "tur": "gider"},
        headers=baslik,
    )
    assert ekle.status_code == 201
    kat_id = ekle.json()["id"]
    assert ekle.json()["varsayilan"] is True

    guncelle = client.put(
        f"/yonetim/kategoriler/{kat_id}",
        json={"ad": "Sağlık & İlaç", "tur": "gider"},
        headers=baslik,
    )
    assert guncelle.status_code == 200
    assert guncelle.json()["ad"] == "Sağlık & İlaç"

    ozet = client.get("/yonetim/ozet", headers=baslik)
    assert ozet.status_code == 200
    veri = ozet.json()
    assert veri["toplamKullanici"] == 3
    assert veri["varsayilanKategoriSayisi"] == 4
    assert veri["varsayilanGelirKategorisi"] == 1
    assert veri["varsayilanGiderKategorisi"] == 3
    assert len(veri["aylikIslemSayilari"]) == 6


def test_yonetici_kullanici_rotalarina_erisemez_403(
    client: TestClient, hazir_veriler
):
    admin = hazir_veriler["admin_baslik"]
    assert client.get("/hesaplar", headers=admin).status_code == 403
    assert client.get("/kategoriler", headers=admin).status_code == 403
    assert client.get("/islemler", headers=admin).status_code == 403
    assert client.get("/butceler", headers=admin).status_code == 403
    assert client.get("/raporlar/aylik?ay=2026-12", headers=admin).status_code == 403
    assert client.get("/raporlar/egilim?ay=2026-12", headers=admin).status_code == 403


def test_yonetici_varsayilan_kategori_siler_ve_kullanimdakini_silemez_409(
    client: TestClient, hazir_veriler
):
    admin = hazir_veriler["admin_baslik"]
    ayse = hazir_veriler["ayse_baslik"]

    # Kullanılmayan yeni varsayılan kategori silinebilir (204)
    yeni = client.post(
        "/yonetim/kategoriler",
        json={"ad": "Geçici Kategori", "tur": "gider"},
        headers=admin,
    ).json()
    assert (
        client.delete(f"/yonetim/kategoriler/{yeni['id']}", headers=ayse).status_code
        == 403
    )
    assert (
        client.delete(f"/yonetim/kategoriler/{yeni['id']}", headers=admin).status_code
        == 204
    )

    # Bir kullanıcı işleminde kullanılan varsayılan kategori silinemez (409)
    hesap = client.post(
        "/hesaplar",
        json={"ad": "Nakit", "tur": "nakit", "acilisKurus": 50000},
        headers=ayse,
    ).json()
    client.post(
        "/islemler",
        json={
            "hesapId": hesap["id"],
            "kategoriId": hazir_veriler["market_id"],
            "tutarKurus": 10000,
            "tarih": "2026-12-10",
            "aciklama": "Market",
        },
        headers=ayse,
    )
    sil_deneme = client.delete(
        f"/yonetim/kategoriler/{hazir_veriler['market_id']}",
        headers=admin,
    )
    assert sil_deneme.status_code == 409
