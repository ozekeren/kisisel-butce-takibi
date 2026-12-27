from fastapi.testclient import TestClient


def test_cift_butce_409(client: TestClient, hazir_veriler):
    ayse = hazir_veriler["ayse_baslik"]
    govde = {
        "kategoriId": hazir_veriler["market_id"],
        "ay": "2026-11",
        "sinirKurus": 100000,
    }
    ilk = client.post("/butceler", json=govde, headers=ayse)
    assert ilk.status_code == 201

    ikinci = client.post("/butceler", json=govde, headers=ayse)
    assert ikinci.status_code == 409


def test_gecersiz_ay_bicimi_422(client: TestClient, hazir_veriler):
    ayse = hazir_veriler["ayse_baslik"]
    assert client.get("/raporlar/aylik?ay=2026-1", headers=ayse).status_code == 422
    assert client.get("/raporlar/aylik?ay=2026-13", headers=ayse).status_code == 422
    assert client.get("/butceler?ay=gecersiz", headers=ayse).status_code == 422


def test_gelir_kategorisine_butce_422(client: TestClient, hazir_veriler):
    ayse = hazir_veriler["ayse_baslik"]
    cevap = client.post(
        "/butceler",
        json={
            "kategoriId": hazir_veriler["burs_id"],
            "ay": "2026-11",
            "sinirKurus": 100000,
        },
        headers=ayse,
    )
    assert cevap.status_code == 422


def test_sifir_ve_negatif_butce_siniri_422(client: TestClient, hazir_veriler):
    ayse = hazir_veriler["ayse_baslik"]

    for gecersiz in (0, -5000):
        cevap = client.post(
            "/butceler",
            json={
                "kategoriId": hazir_veriler["market_id"],
                "ay": "2026-11",
                "sinirKurus": gecersiz,
            },
            headers=ayse,
        )
        assert cevap.status_code == 422

    butce = client.post(
        "/butceler",
        json={
            "kategoriId": hazir_veriler["market_id"],
            "ay": "2026-11",
            "sinirKurus": 100000,
        },
        headers=ayse,
    ).json()

    for gecersiz in (0, -1):
        guncelle = client.put(
            f"/butceler/{butce['id']}",
            json={"sinirKurus": gecersiz},
            headers=ayse,
        )
        assert guncelle.status_code == 422


def test_aylik_rapor_kullanicilari_izole_eder_ve_dogru_toplar(
    client: TestClient, hazir_veriler
):
    ayse = hazir_veriler["ayse_baslik"]
    mehmet = hazir_veriler["mehmet_baslik"]

    ayse_hesap = client.post(
        "/hesaplar",
        json={"ad": "Ayşe", "tur": "banka", "acilisKurus": 0},
        headers=ayse,
    ).json()
    mehmet_hesap = client.post(
        "/hesaplar",
        json={"ad": "Mehmet", "tur": "banka", "acilisKurus": 0},
        headers=mehmet,
    ).json()

    # Ayşe: +3000 TL burs, -850 TL market (2026-11), -500 TL başka ay (2026-10)
    client.post(
        "/islemler",
        json={
            "hesapId": ayse_hesap["id"],
            "kategoriId": hazir_veriler["burs_id"],
            "tutarKurus": 300000,
            "tarih": "2026-11-02",
            "aciklama": "Burs",
        },
        headers=ayse,
    )
    client.post(
        "/islemler",
        json={
            "hesapId": ayse_hesap["id"],
            "kategoriId": hazir_veriler["market_id"],
            "tutarKurus": 85000,
            "tarih": "2026-11-12",
            "aciklama": "Market",
        },
        headers=ayse,
    )
    client.post(
        "/islemler",
        json={
            "hesapId": ayse_hesap["id"],
            "kategoriId": hazir_veriler["market_id"],
            "tutarKurus": 50000,
            "tarih": "2026-10-20",
            "aciklama": "Geçen ay",
        },
        headers=ayse,
    )
    client.post(
        "/butceler",
        json={
            "kategoriId": hazir_veriler["market_id"],
            "ay": "2026-11",
            "sinirKurus": 100000,
        },
        headers=ayse,
    )

    # Mehmet: aynı ayda büyük harcama — Ayşe'nin raporuna kesinlikle karışmamalı
    client.post(
        "/islemler",
        json={
            "hesapId": mehmet_hesap["id"],
            "kategoriId": hazir_veriler["market_id"],
            "tutarKurus": 999900,
            "tarih": "2026-11-15",
            "aciklama": "Mehmet harcama",
        },
        headers=mehmet,
    )

    rapor = client.get("/raporlar/aylik?ay=2026-11", headers=ayse)
    assert rapor.status_code == 200
    veri = rapor.json()
    assert veri["toplamGelirKurus"] == 300000
    assert veri["toplamGiderKurus"] == 85000
    assert veri["netKurus"] == 215000
    assert len(veri["butceDurumlari"]) == 1
    assert veri["butceDurumlari"][0]["harcananKurus"] == 85000
    assert veri["butceDurumlari"][0]["sinirKurus"] == 100000


def test_islem_guncelleme_ve_silme(client: TestClient, hazir_veriler):
    ayse = hazir_veriler["ayse_baslik"]
    hesap = client.post(
        "/hesaplar",
        json={"ad": "Kart", "tur": "kredi", "acilisKurus": 0},
        headers=ayse,
    ).json()

    eklenen = client.post(
        "/islemler",
        json={
            "hesapId": hesap["id"],
            "kategoriId": hazir_veriler["market_id"],
            "tutarKurus": 1250,
            "tarih": "2026-11-05",
            "aciklama": "İlk",
        },
        headers=ayse,
    ).json()

    guncel = client.put(
        f"/islemler/{eklenen['id']}",
        json={
            "hesapId": hesap["id"],
            "kategoriId": hazir_veriler["ulasim_id"],
            "tutarKurus": 2500,
            "tarih": "2026-11-06",
            "aciklama": "Güncel",
        },
        headers=ayse,
    )
    assert guncel.status_code == 200
    assert guncel.json()["tutarKurus"] == 2500
    assert guncel.json()["aciklama"] == "Güncel"

    sil = client.delete(f"/islemler/{eklenen['id']}", headers=ayse)
    assert sil.status_code == 204
    assert client.get(f"/islemler/{eklenen['id']}", headers=ayse).status_code == 404
