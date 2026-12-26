from fastapi.testclient import TestClient


def test_kisisel_kategori_tekillik_buyuk_kucuk_harf_ve_tur(
    client: TestClient, hazir_veriler
):
    ayse = hazir_veriler["ayse_baslik"]
    mehmet = hazir_veriler["mehmet_baslik"]

    # Yalnız boşluklardan oluşan ad reddedilir (422)
    assert (
        client.post(
            "/kategoriler",
            json={"ad": "   ", "tur": "gider"},
            headers=ayse,
        ).status_code
        == 422
    )

    # İlk "Gym" (gider) kabul edilir
    ilk = client.post(
        "/kategoriler",
        json={"ad": "Gym", "tur": "gider"},
        headers=ayse,
    )
    assert ilk.status_code == 201

    # Büyük/küçük harf ve boşluk varyantları aynı türde reddedilir (409)
    for varyant in ("GYM", "gym", "  Gym  ", " gYm "):
        assert (
            client.post(
                "/kategoriler",
                json={"ad": varyant, "tur": "gider"},
                headers=ayse,
            ).status_code
            == 409
        )

    # Farklı ad ("Gym Salon") kabul edilir (201)
    assert (
        client.post(
            "/kategoriler",
            json={"ad": "Gym Salon", "tur": "gider"},
            headers=ayse,
        ).status_code
        == 201
    )

    # Aynı ad farklı türde ("Gym", gelir) kabul edilir (201)
    assert (
        client.post(
            "/kategoriler",
            json={"ad": "Gym", "tur": "gelir"},
            headers=ayse,
        ).status_code
        == 201
    )

    # Varsayılan kategorilerle (Türkçe İ/I dâhil) aynı türde çakışma reddedilir (409)
    assert (
        client.post(
            "/kategoriler",
            json={"ad": "MARKET", "tur": "gider"},
            headers=ayse,
        ).status_code
        == 409
    )
    assert (
        client.post(
            "/kategoriler",
            json={"ad": "ULAŞIM", "tur": "gider"},
            headers=ayse,
        ).status_code
        == 409
    )

    # Başka kullanıcı kendi "Gym" (gider) kategorisini oluşturabilir (201)
    assert (
        client.post(
            "/kategoriler",
            json={"ad": "Gym", "tur": "gider"},
            headers=mehmet,
        ).status_code
        == 201
    )


def test_kisisel_kategori_duzenleme_ve_silme_kurallari(
    client: TestClient, hazir_veriler
):
    ayse = hazir_veriler["ayse_baslik"]
    mehmet = hazir_veriler["mehmet_baslik"]

    kat = client.post(
        "/kategoriler",
        json={"ad": "Spor", "tur": "gider"},
        headers=ayse,
    ).json()
    assert kat["kullanimSayisi"] == 0

    # Kullanılmayan kategoride hem ad hem tür güncellenebilir (200)
    guncel = client.put(
        f"/kategoriler/{kat['id']}",
        json={"ad": "  Fitness  ", "tur": "gelir"},
        headers=ayse,
    )
    assert guncel.status_code == 200
    assert guncel.json()["ad"] == "Fitness"
    assert guncel.json()["tur"] == "gelir"

    # Tekrar gider yapıp işlem bağlayalım
    assert (
        client.put(
            f"/kategoriler/{kat['id']}",
            json={"ad": "Gym", "tur": "gider"},
            headers=ayse,
        ).status_code
        == 200
    )

    hesap = client.post(
        "/hesaplar",
        json={"ad": "Banka", "tur": "banka", "acilisKurus": 100000},
        headers=ayse,
    ).json()
    islem = client.post(
        "/islemler",
        json={
            "hesapId": hesap["id"],
            "kategoriId": kat["id"],
            "tutarKurus": 50000,
            "tarih": "2026-12-10",
            "aciklama": "Üyelik",
        },
        headers=ayse,
    ).json()

    # İşlem varken ad değiştirilebilir (200), ama tür değiştirilemez (409) ve silinemez (409)
    ad_degis = client.put(
        f"/kategoriler/{kat['id']}",
        json={"ad": "Spor Salonu", "tur": "gider"},
        headers=ayse,
    )
    assert ad_degis.status_code == 200
    assert ad_degis.json()["ad"] == "Spor Salonu"
    assert ad_degis.json()["kullanimSayisi"] == 1

    assert (
        client.put(
            f"/kategoriler/{kat['id']}",
            json={"ad": "Spor Salonu", "tur": "gelir"},
            headers=ayse,
        ).status_code
        == 409
    )
    assert client.delete(f"/kategoriler/{kat['id']}", headers=ayse).status_code == 409

    # Başka kullanıcı bu kişisel kategoriyi düzenleyemez / silemez (404)
    assert (
        client.put(
            f"/kategoriler/{kat['id']}",
            json={"ad": "Sızma", "tur": "gider"},
            headers=mehmet,
        ).status_code
        == 404
    )
    assert client.delete(f"/kategoriler/{kat['id']}", headers=mehmet).status_code == 404

    # Normal kullanıcı varsayılan kategoriyi düzenleyemez / silemez (403)
    assert (
        client.put(
            f"/kategoriler/{hazir_veriler['market_id']}",
            json={"ad": "Değişmez", "tur": "gider"},
            headers=ayse,
        ).status_code
        == 403
    )
    assert (
        client.delete(
            f"/kategoriler/{hazir_veriler['market_id']}",
            headers=ayse,
        ).status_code
        == 403
    )

    # İşlem silindikten sonra kategori silinebilir (204)
    assert client.delete(f"/islemler/{islem['id']}", headers=ayse).status_code == 204
    assert client.delete(f"/kategoriler/{kat['id']}", headers=ayse).status_code == 204


def test_yonetici_varsayilan_kategori_tekillik_ve_kullanim_korumasi(
    client: TestClient, hazir_veriler
):
    admin = hazir_veriler["admin_baslik"]
    ayse = hazir_veriler["ayse_baslik"]

    # Büyük/küçük harf ve boşluk çakışmaları engellenir (409)
    for varyant in ("MARKET", "  market ", "ULAŞIM"):
        assert (
            client.post(
                "/yonetim/kategoriler",
                json={"ad": varyant, "tur": "gider"},
                headers=admin,
            ).status_code
            == 409
        )

    # Aynı isim farklı türde (Market -> gelir) kabul edilir (201)
    assert (
        client.post(
            "/yonetim/kategoriler",
            json={"ad": "Market", "tur": "gelir"},
            headers=admin,
        ).status_code
        == 201
    )

    # Kullanımda olan varsayılan kategorinin adı değişebilir ama türü değişemez (409)
    hesap = client.post(
        "/hesaplar",
        json={"ad": "Banka", "tur": "banka", "acilisKurus": 100000},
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

    assert (
        client.put(
            f"/yonetim/kategoriler/{hazir_veriler['market_id']}",
            json={"ad": "Market", "tur": "gelir"},
            headers=admin,
        ).status_code
        == 409
    )
    ad_guncelle = client.put(
        f"/yonetim/kategoriler/{hazir_veriler['market_id']}",
        json={"ad": "Süpermarket", "tur": "gider"},
        headers=admin,
    )
    assert ad_guncelle.status_code == 200
    assert ad_guncelle.json()["ad"] == "Süpermarket"
