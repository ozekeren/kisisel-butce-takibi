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
        json={"kullaniciAdi": "ali", "sifre": "BaskaSifre123"},
    )
    assert cevap.status_code == 409


def test_yanlis_sifre_ile_giris_401(client: TestClient, hazir_veriler):
    cevap = client.post(
        "/auth/token",
        data={"username": "ali", "password": "YanlisPassword"},
    )
    assert cevap.status_code == 401


def test_tokensiz_korumali_istek_401(client: TestClient):
    assert client.get("/hesaplar").status_code == 401
    assert client.get("/islemler").status_code == 401
    assert client.get("/yonetim/ozet").status_code == 401


def test_normal_kullanici_yonetim_rotalarina_erisemez_403(
    client: TestClient, hazir_veriler
):
    baslik = hazir_veriler["ali_baslik"]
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
    assert ekle.json()["aktif"] is True
    assert "kullanimSayisi" not in ekle.json()

    guncelle = client.put(
        f"/yonetim/kategoriler/{kat_id}",
        json={"ad": "Sağlık & İlaç", "tur": "gider"},
        headers=baslik,
    )
    assert guncelle.status_code == 200
    assert guncelle.json()["ad"] == "Sağlık & İlaç"
    assert "kullanimSayisi" not in guncelle.json()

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


def test_yonetici_varsayilan_kategori_arsivler_ve_gecmis_korunur(
    client: TestClient, hazir_veriler
):
    admin = hazir_veriler["admin_baslik"]
    ali = hazir_veriler["ali_baslik"]
    eren = hazir_veriler["eren_baslik"]

    # Yönetici kategori listesi kullanım sayısı sızdırmaz
    yonetim_liste = client.get("/yonetim/kategoriler", headers=admin)
    assert yonetim_liste.status_code == 200
    assert all("kullanimSayisi" not in k for k in yonetim_liste.json())

    # Normal kullanıcı arşivleme / aktifleştirme yapamaz (403)
    assert (
        client.delete(
            f"/yonetim/kategoriler/{hazir_veriler['market_id']}", headers=ali
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/yonetim/kategoriler/{hazir_veriler['market_id']}/aktiflestir",
            headers=ali,
        ).status_code
        == 403
    )

    # Ali Market kategorisinde işlem ve bütçe oluşturur
    hesap = client.post(
        "/hesaplar",
        json={"ad": "Nakit", "tur": "nakit", "acilisKurus": 50000},
        headers=ali,
    ).json()
    islem = client.post(
        "/islemler",
        json={
            "hesapId": hesap["id"],
            "kategoriId": hazir_veriler["market_id"],
            "tutarKurus": 10000,
            "tarih": "2026-12-10",
            "aciklama": "Market alışverişi",
        },
        headers=ali,
    ).json()
    diger_islem = client.post(
        "/islemler",
        json={
            "hesapId": hesap["id"],
            "kategoriId": hazir_veriler["ulasim_id"],
            "tutarKurus": 5000,
            "tarih": "2026-12-11",
            "aciklama": "Otobüs",
        },
        headers=ali,
    ).json()
    butce = client.post(
        "/butceler",
        json={
            "kategoriId": hazir_veriler["market_id"],
            "ay": "2026-12",
            "sinirKurus": 30000,
        },
        headers=ali,
    ).json()

    # Kullanımda olan varsayılan kategori de her zaman başarıyla arşivlenir (204, gizlilik sızıntısı yok)
    arsiv = client.delete(
        f"/yonetim/kategoriler/{hazir_veriler['market_id']}",
        headers=admin,
    )
    assert arsiv.status_code == 204

    # Yönetim özetinde aktif varsayılan kategori sayısı düşer
    ozet = client.get("/yonetim/ozet", headers=admin).json()
    assert ozet["varsayilanKategoriSayisi"] == 2
    assert ozet["varsayilanGiderKategorisi"] == 1

    # Arşivli kategori düzenlenemez (409)
    assert (
        client.put(
            f"/yonetim/kategoriler/{hazir_veriler['market_id']}",
            json={"ad": "Yeni Market"},
            headers=admin,
        ).status_code
        == 409
    )

    # Yeni işlem/bütçe formları için varsayılan /kategoriler listesinde gizlenir
    ali_aktif_kat = client.get("/kategoriler", headers=ali).json()
    assert all(k["id"] != hazir_veriler["market_id"] for k in ali_aktif_kat)

    # ?arsivli=true yalnızca o kullanıcının geçmişte kullandığı arşivli kategoriyi getirir
    ali_arsivli_kat = client.get("/kategoriler?arsivli=true", headers=ali).json()
    assert any(
        k["id"] == hazir_veriler["market_id"] and k["aktif"] is False
        for k in ali_arsivli_kat
    )
    eren_arsivli_kat = client.get("/kategoriler?arsivli=true", headers=eren).json()
    assert all(k["id"] != hazir_veriler["market_id"] for k in eren_arsivli_kat)

    # Arşivli kategori ile yeni işlem veya bütçe oluşturulamaz (422)
    assert (
        client.post(
            "/islemler",
            json={
                "hesapId": hesap["id"],
                "kategoriId": hazir_veriler["market_id"],
                "tutarKurus": 5000,
                "tarih": "2026-12-12",
                "aciklama": "Engellenmeli",
            },
            headers=ali,
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/butceler",
            json={
                "kategoriId": hazir_veriler["market_id"],
                "ay": "2026-11",
                "sinirKurus": 20000,
            },
            headers=ali,
        ).status_code
        == 422
    )

    # Mevcut geçmiş kayıtlar, bütçeler ve aylık rapor bozulmadan korunur
    ali_islemler = client.get("/islemler", headers=ali).json()
    assert any(
        i["id"] == islem["id"] and i["kategoriAdi"] == "Market" for i in ali_islemler
    )
    ali_butceler = client.get("/butceler?ay=2026-12", headers=ali).json()
    assert any(
        b["id"] == butce["id"] and b["kategoriAdi"] == "Market" for b in ali_butceler
    )
    rapor = client.get("/raporlar/aylik?ay=2026-12", headers=ali).json()
    assert rapor["toplamGiderKurus"] == 15000
    assert rapor["butceDurumlari"][0]["harcananKurus"] == 10000

    # Arşivli kategorideki mevcut işlem kendi kategorisini koruyarak düzenlenebilir (200)
    assert (
        client.put(
            f"/islemler/{islem['id']}",
            json={
                "hesapId": hesap["id"],
                "kategoriId": hazir_veriler["market_id"],
                "tutarKurus": 12000,
                "tarih": "2026-12-10",
                "aciklama": "Güncel tutar",
            },
            headers=ali,
        ).status_code
        == 200
    )
    # Başka bir işlem arşivli kategoriye geçirilemez (422)
    assert (
        client.put(
            f"/islemler/{diger_islem['id']}",
            json={
                "hesapId": hesap["id"],
                "kategoriId": hazir_veriler["market_id"],
                "tutarKurus": 5000,
                "tarih": "2026-12-11",
                "aciklama": "Geçiş yasak",
            },
            headers=ali,
        ).status_code
        == 422
    )

    # Yönetici kategoriyi yeniden aktifleştirebilir (200)
    aktif = client.patch(
        f"/yonetim/kategoriler/{hazir_veriler['market_id']}/aktiflestir",
        headers=admin,
    )
    assert aktif.status_code == 200
    assert aktif.json()["aktif"] is True
    assert any(
        k["id"] == hazir_veriler["market_id"]
        for k in client.get("/kategoriler", headers=ali).json()
    )
