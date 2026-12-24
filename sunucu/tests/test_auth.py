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
