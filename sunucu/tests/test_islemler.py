from fastapi.testclient import TestClient


def test_hesap_guncel_bakiye_sunucuda_hesaplanir(client: TestClient, hazir_veriler):
    ayse = hazir_veriler["ayse_baslik"]
    hesap = client.post(
        "/hesaplar",
        json={"ad": "Banka", "tur": "banka", "acilisKurus": 100000},
        headers=ayse,
    ).json()

    # +500 TL gelir
    assert (
        client.post(
            "/islemler",
            json={
                "hesapId": hesap["id"],
                "kategoriId": hazir_veriler["burs_id"],
                "tutarKurus": 50000,
                "tarih": "2026-11-01",
                "aciklama": "Burs",
            },
            headers=ayse,
        ).status_code
        == 201
    )
    # -125,50 TL gider
    assert (
        client.post(
            "/islemler",
            json={
                "hesapId": hesap["id"],
                "kategoriId": hazir_veriler["market_id"],
                "tutarKurus": 12550,
                "tarih": "2026-11-02",
                "aciklama": "Market",
            },
            headers=ayse,
        ).status_code
        == 201
    )

    liste = client.get("/hesaplar", headers=ayse).json()
    assert len(liste) == 1
    assert liste[0]["guncelBakiyeKurus"] == 100000 + 50000 - 12550


def test_sifir_ve_negatif_tutar_422(client: TestClient, hazir_veriler):
    ayse = hazir_veriler["ayse_baslik"]
    hesap = client.post(
        "/hesaplar",
        json={"ad": "Nakit", "tur": "nakit", "acilisKurus": 0},
        headers=ayse,
    ).json()

    for gecersiz_tutar in (0, -500):
        cevap = client.post(
            "/islemler",
            json={
                "hesapId": hesap["id"],
                "kategoriId": hazir_veriler["market_id"],
                "tutarKurus": gecersiz_tutar,
                "tarih": "2026-11-05",
                "aciklama": "Geçersiz",
            },
            headers=ayse,
        )
        assert cevap.status_code == 422


def test_islem_filtreleme_ve_sayfalama(client: TestClient, hazir_veriler):
    ayse = hazir_veriler["ayse_baslik"]
    h1 = client.post(
        "/hesaplar",
        json={"ad": "Banka", "tur": "banka", "acilisKurus": 0},
        headers=ayse,
    ).json()
    h2 = client.post(
        "/hesaplar",
        json={"ad": "Nakit", "tur": "nakit", "acilisKurus": 0},
        headers=ayse,
    ).json()

    kayitlar = [
        (h1["id"], hazir_veriler["burs_id"], 300000, "2026-11-01", "Burs"),
        (h1["id"], hazir_veriler["market_id"], 10000, "2026-11-03", "Market 1"),
        (h2["id"], hazir_veriler["ulasim_id"], 5000, "2026-11-05", "Dolmuş"),
        (h2["id"], hazir_veriler["market_id"], 15000, "2026-11-10", "Market 2"),
    ]
    for h_id, k_id, tutar, tarih, aciklama in kayitlar:
        res = client.post(
            "/islemler",
            json={
                "hesapId": h_id,
                "kategoriId": k_id,
                "tutarKurus": tutar,
                "tarih": tarih,
                "aciklama": aciklama,
            },
            headers=ayse,
        )
        assert res.status_code == 201

    # Tarih aralığı filtresi
    aralik = client.get(
        "/islemler?baslangic=2026-11-02&bitis=2026-11-06", headers=ayse
    ).json()
    assert len(aralik) == 2

    # Tür filtresi
    gelirler = client.get("/islemler?tur=gelir", headers=ayse).json()
    assert len(gelirler) == 1
    assert gelirler[0]["aciklama"] == "Burs"

    # Hesap filtresi
    h2_list = client.get(f"/islemler?hesapId={h2['id']}", headers=ayse).json()
    assert len(h2_list) == 2

    # Sayfalama (tarihe göre azalan)
    sayfa1 = client.get("/islemler?sayfa=1&boyut=2", headers=ayse).json()
    sayfa2 = client.get("/islemler?sayfa=2&boyut=2", headers=ayse).json()
    assert len(sayfa1) == 2
    assert len(sayfa2) == 2
    assert sayfa1[0]["tarih"] == "2026-11-10"
    assert sayfa2[1]["tarih"] == "2026-11-01"


def test_hesap_silinince_islemler_de_silinir(client: TestClient, hazir_veriler):
    ayse = hazir_veriler["ayse_baslik"]
    hesap = client.post(
        "/hesaplar",
        json={"ad": "Geçici", "tur": "nakit", "acilisKurus": 0},
        headers=ayse,
    ).json()
    client.post(
        "/islemler",
        json={
            "hesapId": hesap["id"],
            "kategoriId": hazir_veriler["market_id"],
            "tutarKurus": 5000,
            "tarih": "2026-11-08",
            "aciklama": "Test",
        },
        headers=ayse,
    )

    assert client.delete(f"/hesaplar/{hesap['id']}", headers=ayse).status_code == 204
    assert client.get("/islemler", headers=ayse).json() == []
