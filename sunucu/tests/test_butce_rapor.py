from fastapi.testclient import TestClient


def test_cift_butce_409(client: TestClient, hazir_veriler):
    ali = hazir_veriler["ali_baslik"]
    govde = {
        "kategoriId": hazir_veriler["market_id"],
        "ay": "2026-11",
        "sinirKurus": 100000,
    }
    ilk = client.post("/butceler", json=govde, headers=ali)
    assert ilk.status_code == 201

    ikinci = client.post("/butceler", json=govde, headers=ali)
    assert ikinci.status_code == 409


def test_gecersiz_ay_bicimi_422(client: TestClient, hazir_veriler):
    ali = hazir_veriler["ali_baslik"]
    assert client.get("/raporlar/aylik?ay=2026-1", headers=ali).status_code == 422
    assert client.get("/raporlar/aylik?ay=2026-13", headers=ali).status_code == 422
    assert client.get("/butceler?ay=gecersiz", headers=ali).status_code == 422


def test_gelir_kategorisine_butce_422(client: TestClient, hazir_veriler):
    ali = hazir_veriler["ali_baslik"]
    cevap = client.post(
        "/butceler",
        json={
            "kategoriId": hazir_veriler["burs_id"],
            "ay": "2026-11",
            "sinirKurus": 100000,
        },
        headers=ali,
    )
    assert cevap.status_code == 422


def test_sifir_ve_negatif_butce_siniri_422(client: TestClient, hazir_veriler):
    ali = hazir_veriler["ali_baslik"]

    for gecersiz in (0, -5000):
        cevap = client.post(
            "/butceler",
            json={
                "kategoriId": hazir_veriler["market_id"],
                "ay": "2026-11",
                "sinirKurus": gecersiz,
            },
            headers=ali,
        )
        assert cevap.status_code == 422

    butce = client.post(
        "/butceler",
        json={
            "kategoriId": hazir_veriler["market_id"],
            "ay": "2026-11",
            "sinirKurus": 100000,
        },
        headers=ali,
    ).json()

    for gecersiz in (0, -1):
        guncelle = client.put(
            f"/butceler/{butce['id']}",
            json={"sinirKurus": gecersiz},
            headers=ali,
        )
        assert guncelle.status_code == 422


def test_aylik_rapor_kullanicilari_izole_eder_ve_dogru_toplar(
    client: TestClient, hazir_veriler
):
    ali = hazir_veriler["ali_baslik"]
    eren = hazir_veriler["eren_baslik"]

    ali_hesap = client.post(
        "/hesaplar",
        json={"ad": "Ali", "tur": "banka", "acilisKurus": 0},
        headers=ali,
    ).json()
    eren_hesap = client.post(
        "/hesaplar",
        json={"ad": "Eren", "tur": "banka", "acilisKurus": 0},
        headers=eren,
    ).json()

    # Ali: +3000 TL burs, -850 TL market (2026-11), -500 TL başka ay (2026-10)
    client.post(
        "/islemler",
        json={
            "hesapId": ali_hesap["id"],
            "kategoriId": hazir_veriler["burs_id"],
            "tutarKurus": 300000,
            "tarih": "2026-11-02",
            "aciklama": "Burs",
        },
        headers=ali,
    )
    client.post(
        "/islemler",
        json={
            "hesapId": ali_hesap["id"],
            "kategoriId": hazir_veriler["market_id"],
            "tutarKurus": 85000,
            "tarih": "2026-11-12",
            "aciklama": "Market",
        },
        headers=ali,
    )
    client.post(
        "/islemler",
        json={
            "hesapId": ali_hesap["id"],
            "kategoriId": hazir_veriler["market_id"],
            "tutarKurus": 50000,
            "tarih": "2026-10-20",
            "aciklama": "Geçen ay",
        },
        headers=ali,
    )
    client.post(
        "/butceler",
        json={
            "kategoriId": hazir_veriler["market_id"],
            "ay": "2026-11",
            "sinirKurus": 100000,
        },
        headers=ali,
    )

    # Eren: aynı ayda büyük harcama — Ali'nin raporuna kesinlikle karışmamalı
    client.post(
        "/islemler",
        json={
            "hesapId": eren_hesap["id"],
            "kategoriId": hazir_veriler["market_id"],
            "tutarKurus": 999900,
            "tarih": "2026-11-15",
            "aciklama": "Eren harcama",
        },
        headers=eren,
    )

    rapor = client.get("/raporlar/aylik?ay=2026-11", headers=ali)
    assert rapor.status_code == 200
    veri = rapor.json()
    assert veri["toplamGelirKurus"] == 300000
    assert veri["toplamGiderKurus"] == 85000
    assert veri["netKurus"] == 215000
    assert len(veri["butceDurumlari"]) == 1
    assert veri["butceDurumlari"][0]["harcananKurus"] == 85000
    assert veri["butceDurumlari"][0]["sinirKurus"] == 100000


def test_islem_guncelleme_ve_silme(client: TestClient, hazir_veriler):
    ali = hazir_veriler["ali_baslik"]
    hesap = client.post(
        "/hesaplar",
        json={"ad": "Kart", "tur": "kredi", "acilisKurus": 0},
        headers=ali,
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
        headers=ali,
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
        headers=ali,
    )
    assert guncel.status_code == 200
    assert guncel.json()["tutarKurus"] == 2500
    assert guncel.json()["aciklama"] == "Güncel"

    sil = client.delete(f"/islemler/{eklenen['id']}", headers=ali)
    assert sil.status_code == 204
    assert client.get(f"/islemler/{eklenen['id']}", headers=ali).status_code == 404


def test_rapor_egilim_alti_ay_hesap_akisi_ve_izolasyon(
    client: TestClient, hazir_veriler
):
    ali = hazir_veriler["ali_baslik"]
    eren = hazir_veriler["eren_baslik"]

    ali_banka = client.post(
        "/hesaplar",
        json={"ad": "Ali Banka", "tur": "banka", "acilisKurus": 0},
        headers=ali,
    ).json()
    ali_kart = client.post(
        "/hesaplar",
        json={"ad": "Ali Kart", "tur": "kredi", "acilisKurus": 0},
        headers=ali,
    ).json()
    eren_banka = client.post(
        "/hesaplar",
        json={"ad": "Eren Banka", "tur": "banka", "acilisKurus": 0},
        headers=eren,
    ).json()

    # Ali Kasım 2026: +2000 TL, -600 TL
    client.post(
        "/islemler",
        json={
            "hesapId": ali_banka["id"],
            "kategoriId": hazir_veriler["burs_id"],
            "tutarKurus": 200000,
            "tarih": "2026-11-05",
            "aciklama": "Kasım burs",
        },
        headers=ali,
    )
    client.post(
        "/islemler",
        json={
            "hesapId": ali_kart["id"],
            "kategoriId": hazir_veriler["market_id"],
            "tutarKurus": 60000,
            "tarih": "2026-11-12",
            "aciklama": "Kasım market",
        },
        headers=ali,
    )
    # Ali Aralık 2026: Banka +3000 / -500, Kart -1000
    client.post(
        "/islemler",
        json={
            "hesapId": ali_banka["id"],
            "kategoriId": hazir_veriler["burs_id"],
            "tutarKurus": 300000,
            "tarih": "2026-12-02",
            "aciklama": "Aralık burs",
        },
        headers=ali,
    )
    client.post(
        "/islemler",
        json={
            "hesapId": ali_banka["id"],
            "kategoriId": hazir_veriler["ulasim_id"],
            "tutarKurus": 50000,
            "tarih": "2026-12-08",
            "aciklama": "Aralık ulaşım",
        },
        headers=ali,
    )
    client.post(
        "/islemler",
        json={
            "hesapId": ali_kart["id"],
            "kategoriId": hazir_veriler["market_id"],
            "tutarKurus": 100000,
            "tarih": "2026-12-15",
            "aciklama": "Aralık market",
        },
        headers=ali,
    )
    # Eren Aralık 2026: Ali'nin raporuna kesinlikle karışmamalı
    client.post(
        "/islemler",
        json={
            "hesapId": eren_banka["id"],
            "kategoriId": hazir_veriler["market_id"],
            "tutarKurus": 888800,
            "tarih": "2026-12-10",
            "aciklama": "Eren gider",
        },
        headers=eren,
    )

    cevap = client.get("/raporlar/egilim?ay=2026-12", headers=ali)
    assert cevap.status_code == 200
    veri = cevap.json()
    assert veri["ay"] == "2026-12"
    assert veri["oncekiAy"] == "2026-11"
    assert veri["oncekiGelirKurus"] == 200000
    assert veri["oncekiGiderKurus"] == 60000
    assert veri["oncekiNetKurus"] == 140000

    seri = veri["aylikSeri"]
    assert len(seri) == 6
    assert [s["ay"] for s in seri] == [
        "2026-07",
        "2026-08",
        "2026-09",
        "2026-10",
        "2026-11",
        "2026-12",
    ]
    assert seri[0]["toplamGelirKurus"] == 0
    assert seri[4]["toplamGelirKurus"] == 200000
    assert seri[4]["toplamGiderKurus"] == 60000
    assert seri[5]["toplamGelirKurus"] == 300000
    assert seri[5]["toplamGiderKurus"] == 150000
    assert seri[5]["netKurus"] == 150000

    akislar = {h["hesapAdi"]: h for h in veri["hesapAkislari"]}
    assert set(akislar.keys()) == {"Ali Banka", "Ali Kart"}
    assert akislar["Ali Banka"]["gelirKurus"] == 300000
    assert akislar["Ali Banka"]["giderKurus"] == 50000
    assert akislar["Ali Banka"]["netKurus"] == 250000
    assert akislar["Ali Kart"]["gelirKurus"] == 0
    assert akislar["Ali Kart"]["giderKurus"] == 100000
    assert akislar["Ali Kart"]["netKurus"] == -100000

    # Geçersiz ay veya aySayisi -> 422
    assert client.get("/raporlar/egilim?ay=2026-1", headers=ali).status_code == 422
    assert (
        client.get("/raporlar/egilim?ay=2026-12&aySayisi=1", headers=ali).status_code
        == 422
    )
    assert (
        client.get("/raporlar/egilim?ay=2026-12&aySayisi=13", headers=ali).status_code
        == 422
    )
