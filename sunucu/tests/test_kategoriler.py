from fastapi.testclient import TestClient


def test_kisisel_kategori_tekillik_buyuk_kucuk_harf_ve_tur(
    client: TestClient, hazir_veriler
):
    ali = hazir_veriler["ali_baslik"]
    eren = hazir_veriler["eren_baslik"]

    # Yalnız boşluklardan oluşan ad reddedilir (422)
    assert (
        client.post(
            "/kategoriler",
            json={"ad": "   ", "tur": "gider"},
            headers=ali,
        ).status_code
        == 422
    )

    # İlk "Gym" (gider) kabul edilir
    ilk = client.post(
        "/kategoriler",
        json={"ad": "Gym", "tur": "gider"},
        headers=ali,
    )
    assert ilk.status_code == 201

    # Büyük/küçük harf ve boşluk varyantları aynı türde reddedilir (409)
    for varyant in ("GYM", "gym", "  Gym  ", " gYm "):
        assert (
            client.post(
                "/kategoriler",
                json={"ad": varyant, "tur": "gider"},
                headers=ali,
            ).status_code
            == 409
        )

    # Farklı ad ("Gym Salon") kabul edilir (201)
    assert (
        client.post(
            "/kategoriler",
            json={"ad": "Gym Salon", "tur": "gider"},
            headers=ali,
        ).status_code
        == 201
    )

    # Aynı ad farklı türde ("Gym", gelir) kabul edilir (201)
    assert (
        client.post(
            "/kategoriler",
            json={"ad": "Gym", "tur": "gelir"},
            headers=ali,
        ).status_code
        == 201
    )

    # Varsayılan kategorilerle (Türkçe İ/I dâhil) aynı türde çakışma reddedilir (409)
    assert (
        client.post(
            "/kategoriler",
            json={"ad": "MARKET", "tur": "gider"},
            headers=ali,
        ).status_code
        == 409
    )
    assert (
        client.post(
            "/kategoriler",
            json={"ad": "ULAŞIM", "tur": "gider"},
            headers=ali,
        ).status_code
        == 409
    )

    # Başka kullanıcı kendi "Gym" (gider) kategorisini oluşturabilir (201)
    assert (
        client.post(
            "/kategoriler",
            json={"ad": "Gym", "tur": "gider"},
            headers=eren,
        ).status_code
        == 201
    )


def test_kisisel_kategori_duzenleme_ve_silme_kurallari(
    client: TestClient, hazir_veriler
):
    ali = hazir_veriler["ali_baslik"]
    eren = hazir_veriler["eren_baslik"]

    kat = client.post(
        "/kategoriler",
        json={"ad": "Spor", "tur": "gider"},
        headers=ali,
    ).json()
    assert kat["kullanimSayisi"] == 0

    # Kullanılmayan kategoride hem ad hem tür güncellenebilir (200)
    guncel = client.put(
        f"/kategoriler/{kat['id']}",
        json={"ad": "  Fitness  ", "tur": "gelir"},
        headers=ali,
    )
    assert guncel.status_code == 200
    assert guncel.json()["ad"] == "Fitness"
    assert guncel.json()["tur"] == "gelir"

    # Tekrar gider yapıp işlem bağlayalım
    assert (
        client.put(
            f"/kategoriler/{kat['id']}",
            json={"ad": "Gym", "tur": "gider"},
            headers=ali,
        ).status_code
        == 200
    )

    hesap = client.post(
        "/hesaplar",
        json={"ad": "Banka", "tur": "banka", "acilisKurus": 100000},
        headers=ali,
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
        headers=ali,
    ).json()

    # İşlem varken ad değiştirilebilir (200), ama tür değiştirilemez (409) ve silinemez (409)
    ad_degis = client.put(
        f"/kategoriler/{kat['id']}",
        json={"ad": "Spor Salonu", "tur": "gider"},
        headers=ali,
    )
    assert ad_degis.status_code == 200
    assert ad_degis.json()["ad"] == "Spor Salonu"
    assert ad_degis.json()["kullanimSayisi"] == 1

    assert (
        client.put(
            f"/kategoriler/{kat['id']}",
            json={"ad": "Spor Salonu", "tur": "gelir"},
            headers=ali,
        ).status_code
        == 409
    )
    assert client.delete(f"/kategoriler/{kat['id']}", headers=ali).status_code == 409

    # Başka kullanıcı bu kişisel kategoriyi düzenleyemez / silemez (404)
    assert (
        client.put(
            f"/kategoriler/{kat['id']}",
            json={"ad": "Sızma", "tur": "gider"},
            headers=eren,
        ).status_code
        == 404
    )
    assert client.delete(f"/kategoriler/{kat['id']}", headers=eren).status_code == 404

    # Normal kullanıcı varsayılan kategoriyi düzenleyemez / silemez (403)
    assert (
        client.put(
            f"/kategoriler/{hazir_veriler['market_id']}",
            json={"ad": "Değişmez", "tur": "gider"},
            headers=ali,
        ).status_code
        == 403
    )
    assert (
        client.delete(
            f"/kategoriler/{hazir_veriler['market_id']}",
            headers=ali,
        ).status_code
        == 403
    )

    # İşlem silindikten sonra kategori silinebilir (204)
    assert client.delete(f"/islemler/{islem['id']}", headers=ali).status_code == 204
    assert client.delete(f"/kategoriler/{kat['id']}", headers=ali).status_code == 204


def test_yonetici_varsayilan_kategori_tekillik_ve_tur_kilidi(
    client: TestClient, hazir_veriler
):
    admin = hazir_veriler["admin_baslik"]
    ali = hazir_veriler["ali_baslik"]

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
    yeni_gelir = client.post(
        "/yonetim/kategoriler",
        json={"ad": "Market", "tur": "gelir"},
        headers=admin,
    )
    assert yeni_gelir.status_code == 201

    # Gizlilik gereği hiç kullanılmamış varsayılan kategoride bile tür değiştirilemez (409)
    assert (
        client.put(
            f"/yonetim/kategoriler/{yeni_gelir.json()['id']}",
            json={"ad": "Market", "tur": "gider"},
            headers=admin,
        ).status_code
        == 409
    )

    # Kullanımda olan varsayılan kategoride de aynı kural geçerlidir: tür 409, ad güncelleme 200
    hesap = client.post(
        "/hesaplar",
        json={"ad": "Banka", "tur": "banka", "acilisKurus": 100000},
        headers=ali,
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
        headers=ali,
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
        json={"ad": "Süpermarket"},
        headers=admin,
    )
    assert ad_guncelle.status_code == 200
    assert ad_guncelle.json()["ad"] == "Süpermarket"
    assert "kullanimSayisi" not in ad_guncelle.json()

    # Arşivlenen varsayılan kategoriyle aynı ad+türde yeni varsayılan ekleme 409 verir
    assert (
        client.delete(
            f"/yonetim/kategoriler/{hazir_veriler['market_id']}",
            headers=admin,
        ).status_code
        == 204
    )
    assert (
        client.post(
            "/yonetim/kategoriler",
            json={"ad": "Süpermarket", "tur": "gider"},
            headers=admin,
        ).status_code
        == 409
    )

    # Standart kullanıcı gizlenmiş (arşivli) varsayılan adıyla kendi kişisel kategorisini açabilir
    assert (
        client.post(
            "/kategoriler",
            json={"ad": "Süpermarket", "tur": "gider"},
            headers=ali,
        ).status_code
        == 201
    )
