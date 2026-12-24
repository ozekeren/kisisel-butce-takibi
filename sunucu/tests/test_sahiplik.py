from fastapi.testclient import TestClient


def _mehmet_kayitlarini_kur(client: TestClient, hazir_veriler):
    mehmet = hazir_veriler["mehmet_baslik"]
    hesap = client.post(
        "/hesaplar",
        json={"ad": "Mehmet Banka", "tur": "banka", "acilisKurus": 100000},
        headers=mehmet,
    ).json()
    ozel_kat = client.post(
        "/kategoriler",
        json={"ad": "Mehmet Özel", "tur": "gider"},
        headers=mehmet,
    ).json()
    islem = client.post(
        "/islemler",
        json={
            "hesapId": hesap["id"],
            "kategoriId": hazir_veriler["market_id"],
            "tutarKurus": 25000,
            "tarih": "2026-11-10",
            "aciklama": "Mehmet alışveriş",
        },
        headers=mehmet,
    ).json()
    butce = client.post(
        "/butceler",
        json={
            "kategoriId": hazir_veriler["market_id"],
            "ay": "2026-11",
            "sinirKurus": 100000,
        },
        headers=mehmet,
    ).json()
    return hesap, ozel_kat, islem, butce


def test_baskasinin_hesabina_erisim_404(client: TestClient, hazir_veriler):
    hesap, _, _, _ = _mehmet_kayitlarini_kur(client, hazir_veriler)
    ayse = hazir_veriler["ayse_baslik"]

    assert client.get(f"/hesaplar/{hesap['id']}", headers=ayse).status_code == 404
    assert (
        client.put(
            f"/hesaplar/{hesap['id']}",
            json={"ad": "Sızma", "tur": "nakit", "acilisKurus": 0},
            headers=ayse,
        ).status_code
        == 404
    )
    assert client.delete(f"/hesaplar/{hesap['id']}", headers=ayse).status_code == 404


def test_baskasinin_islemine_erisim_404(client: TestClient, hazir_veriler):
    hesap, _, islem, _ = _mehmet_kayitlarini_kur(client, hazir_veriler)
    ayse = hazir_veriler["ayse_baslik"]

    assert client.get(f"/islemler/{islem['id']}", headers=ayse).status_code == 404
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
            headers=ayse,
        ).status_code
        == 404
    )
    assert client.delete(f"/islemler/{islem['id']}", headers=ayse).status_code == 404


def test_baskasinin_hesabina_veya_kategorisine_islem_eklenemez_404(
    client: TestClient, hazir_veriler
):
    mehmet_hesap, mehmet_kat, _, _ = _mehmet_kayitlarini_kur(client, hazir_veriler)
    ayse = hazir_veriler["ayse_baslik"]

    ayse_hesap = client.post(
        "/hesaplar",
        json={"ad": "Ayşe Nakit", "tur": "nakit", "acilisKurus": 50000},
        headers=ayse,
    ).json()

    # Başkasının hesabına işlem ekleme -> 404
    cevap_hesap = client.post(
        "/islemler",
        json={
            "hesapId": mehmet_hesap["id"],
            "kategoriId": hazir_veriler["market_id"],
            "tutarKurus": 1000,
            "tarih": "2026-11-12",
            "aciklama": "Yabancı hesap",
        },
        headers=ayse,
    )
    assert cevap_hesap.status_code == 404

    # Başkasının özel kategorisine işlem ekleme -> 404
    cevap_kat = client.post(
        "/islemler",
        json={
            "hesapId": ayse_hesap["id"],
            "kategoriId": mehmet_kat["id"],
            "tutarKurus": 1000,
            "tarih": "2026-11-12",
            "aciklama": "Yabancı kategori",
        },
        headers=ayse,
    )
    assert cevap_kat.status_code == 404


def test_baskasinin_butcesine_erisim_404(client: TestClient, hazir_veriler):
    _, mehmet_kat, _, butce = _mehmet_kayitlarini_kur(client, hazir_veriler)
    ayse = hazir_veriler["ayse_baslik"]

    assert client.get(f"/butceler/{butce['id']}", headers=ayse).status_code == 404
    assert (
        client.put(
            f"/butceler/{butce['id']}",
            json={"sinirKurus": 99999},
            headers=ayse,
        ).status_code
        == 404
    )
    assert client.delete(f"/butceler/{butce['id']}", headers=ayse).status_code == 404

    # Başkasının özel kategorisine bütçe ekleme -> 404
    assert (
        client.post(
            "/butceler",
            json={
                "kategoriId": mehmet_kat["id"],
                "ay": "2026-11",
                "sinirKurus": 50000,
            },
            headers=ayse,
        ).status_code
        == 404
    )
