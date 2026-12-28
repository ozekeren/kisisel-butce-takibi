from fastapi.testclient import TestClient


def _eren_kayitlarini_kur(client: TestClient, hazir_veriler):
    eren = hazir_veriler["eren_baslik"]
    hesap = client.post(
        "/hesaplar",
        json={"ad": "Eren Banka", "tur": "banka", "acilisKurus": 100000},
        headers=eren,
    ).json()
    ozel_kat = client.post(
        "/kategoriler",
        json={"ad": "Eren Özel", "tur": "gider"},
        headers=eren,
    ).json()
    islem = client.post(
        "/islemler",
        json={
            "hesapId": hesap["id"],
            "kategoriId": hazir_veriler["market_id"],
            "tutarKurus": 25000,
            "tarih": "2026-11-10",
            "aciklama": "Eren alışveriş",
        },
        headers=eren,
    ).json()
    butce = client.post(
        "/butceler",
        json={
            "kategoriId": hazir_veriler["market_id"],
            "ay": "2026-11",
            "sinirKurus": 100000,
        },
        headers=eren,
    ).json()
    return hesap, ozel_kat, islem, butce


def test_baskasinin_hesabina_erisim_404(client: TestClient, hazir_veriler):
    hesap, _, _, _ = _eren_kayitlarini_kur(client, hazir_veriler)
    ali = hazir_veriler["ali_baslik"]

    assert client.get(f"/hesaplar/{hesap['id']}", headers=ali).status_code == 404
    assert (
        client.put(
            f"/hesaplar/{hesap['id']}",
            json={"ad": "Sızma", "tur": "nakit", "acilisKurus": 0},
            headers=ali,
        ).status_code
        == 404
    )
    assert client.delete(f"/hesaplar/{hesap['id']}", headers=ali).status_code == 404


def test_baskasinin_islemine_erisim_404(client: TestClient, hazir_veriler):
    hesap, _, islem, _ = _eren_kayitlarini_kur(client, hazir_veriler)
    ali = hazir_veriler["ali_baslik"]

    assert client.get(f"/islemler/{islem['id']}", headers=ali).status_code == 404
    assert (
        client.put(
            f"/islemler/{islem['id']}",
            json={
                "hesapId": hesap["id"],
                "kategoriId": hazir_veriler["market_id"],
                "tutarKurus": 500,
                "tarih": "2026-11-11",
                "aciklama": "Değiştir",
            },
            headers=ali,
        ).status_code
        == 404
    )
    assert client.delete(f"/islemler/{islem['id']}", headers=ali).status_code == 404


def test_baskasinin_hesabina_veya_kategorisine_islem_eklenemez_404(
    client: TestClient, hazir_veriler
):
    eren_hesap, eren_kat, _, _ = _eren_kayitlarini_kur(client, hazir_veriler)
    ali = hazir_veriler["ali_baslik"]

    ali_hesap = client.post(
        "/hesaplar",
        json={"ad": "Ali Nakit", "tur": "nakit", "acilisKurus": 50000},
        headers=ali,
    ).json()

    # Başkasının hesabına işlem ekleme -> 404
    cevap_hesap = client.post(
        "/islemler",
        json={
            "hesapId": eren_hesap["id"],
            "kategoriId": hazir_veriler["market_id"],
            "tutarKurus": 1000,
            "tarih": "2026-11-12",
            "aciklama": "Yabancı hesap",
        },
        headers=ali,
    )
    assert cevap_hesap.status_code == 404

    # Başkasının özel kategorisine işlem ekleme -> 404
    cevap_kat = client.post(
        "/islemler",
        json={
            "hesapId": ali_hesap["id"],
            "kategoriId": eren_kat["id"],
            "tutarKurus": 1000,
            "tarih": "2026-11-12",
            "aciklama": "Yabancı kategori",
        },
        headers=ali,
    )
    assert cevap_kat.status_code == 404


def test_baskasinin_butcesine_erisim_404(client: TestClient, hazir_veriler):
    _, eren_kat, _, butce = _eren_kayitlarini_kur(client, hazir_veriler)
    ali = hazir_veriler["ali_baslik"]

    assert client.get(f"/butceler/{butce['id']}", headers=ali).status_code == 404
    assert (
        client.put(
            f"/butceler/{butce['id']}",
            json={"sinirKurus": 99999},
            headers=ali,
        ).status_code
        == 404
    )
    assert client.delete(f"/butceler/{butce['id']}", headers=ali).status_code == 404

    # Başkasının özel kategorisine bütçe ekleme -> 404
    assert (
        client.post(
            "/butceler",
            json={
                "kategoriId": eren_kat["id"],
                "ay": "2026-11",
                "sinirKurus": 50000,
            },
            headers=ali,
        ).status_code
        == 404
    )
