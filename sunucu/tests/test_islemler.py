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
        json={"ad": "Nakit", "tur": "nakit", "acilisKurus": 50000},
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
        json={"ad": "Geçici", "tur": "nakit", "acilisKurus": 20000},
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


def test_nakit_hesap_negatife_dusemez_422(client: TestClient, hazir_veriler):
    ayse = hazir_veriler["ayse_baslik"]
    nakit = client.post(
        "/hesaplar",
        json={"ad": "Cüzdan", "tur": "nakit", "acilisKurus": 50000},
        headers=ayse,
    ).json()
    kredi = client.post(
        "/hesaplar",
        json={"ad": "Kredi Kartı", "tur": "kredi", "acilisKurus": 0},
        headers=ayse,
    ).json()

    # Nakit bakiyeyi aşan gider engellenir (422)
    fazla_gider = client.post(
        "/islemler",
        json={
            "hesapId": nakit["id"],
            "kategoriId": hazir_veriler["market_id"],
            "tutarKurus": 60000,
            "tarih": "2026-11-05",
            "aciklama": "Yetersiz nakit",
        },
        headers=ayse,
    )
    assert fazla_gider.status_code == 422

    # Kredi hesabında negatif bakiye serbesttir (201)
    kredi_gider = client.post(
        "/islemler",
        json={
            "hesapId": kredi["id"],
            "kategoriId": hazir_veriler["market_id"],
            "tutarKurus": 60000,
            "tarih": "2026-11-05",
            "aciklama": "Kart harcaması",
        },
        headers=ayse,
    )
    assert kredi_gider.status_code == 201

    # Nakit hesaba gelir ekle (+300 TL -> 800 TL), sonra harcama (-700 TL -> 100 TL)
    gelir = client.post(
        "/islemler",
        json={
            "hesapId": nakit["id"],
            "kategoriId": hazir_veriler["burs_id"],
            "tutarKurus": 30000,
            "tarih": "2026-11-06",
            "aciklama": "Nakit giriş",
        },
        headers=ayse,
    )
    assert gelir.status_code == 201
    gelir_id = gelir.json()["id"]

    gider = client.post(
        "/islemler",
        json={
            "hesapId": nakit["id"],
            "kategoriId": hazir_veriler["market_id"],
            "tutarKurus": 70000,
            "tarih": "2026-11-07",
            "aciklama": "Market",
        },
        headers=ayse,
    )
    assert gider.status_code == 201
    gider_id = gider.json()["id"]

    # Gideri 900 TL'ye çıkarmak bakiyeyi -100 TL yapacağından 422 döner
    assert (
        client.put(
            f"/islemler/{gider_id}",
            json={
                "hesapId": nakit["id"],
                "kategoriId": hazir_veriler["market_id"],
                "tutarKurus": 90000,
                "tarih": "2026-11-07",
                "aciklama": "Fazla güncelleme",
            },
            headers=ayse,
        ).status_code
        == 422
    )

    # 300 TL geliri silmek bakiyeyi -200 TL yapacağından 422 döner
    assert client.delete(f"/islemler/{gelir_id}", headers=ayse).status_code == 422


def test_islem_gecmisi_olan_hesabin_tur_ve_acilis_bakiyesi_degistirilemez_409(
    client: TestClient, hazir_veriler
):
    ayse = hazir_veriler["ayse_baslik"]
    hesap = client.post(
        "/hesaplar",
        json={"ad": "Banka Hesabım", "tur": "banka", "acilisKurus": 400000},
        headers=ayse,
    ).json()
    assert hesap["islemSayisi"] == 0

    # Henüz işlem yokken tür ve açılış bakiyesi güncellenebilir (200)
    ilk_guncelleme = client.put(
        f"/hesaplar/{hesap['id']}",
        json={"ad": "Banka Hesabım", "tur": "nakit", "acilisKurus": 500000},
        headers=ayse,
    )
    assert ilk_guncelleme.status_code == 200
    assert ilk_guncelleme.json()["tur"] == "nakit"
    assert ilk_guncelleme.json()["acilisKurus"] == 500000

    # Hesaba bir işlem eklenince islemSayisi 1 olur
    islem = client.post(
        "/islemler",
        json={
            "hesapId": hesap["id"],
            "kategoriId": hazir_veriler["burs_id"],
            "tutarKurus": 600000,
            "tarih": "2026-12-05",
            "aciklama": "Burs",
        },
        headers=ayse,
    ).json()

    detay = client.get(f"/hesaplar/{hesap['id']}", headers=ayse).json()
    assert detay["islemSayisi"] == 1
    assert detay["guncelBakiyeKurus"] == 1100000

    # İşlem varken yalnız hesap adını değiştirmek serbesttir (200)
    ad_guncelleme = client.put(
        f"/hesaplar/{hesap['id']}",
        json={"ad": "Ana Cüzdan", "tur": "nakit", "acilisKurus": 500000},
        headers=ayse,
    )
    assert ad_guncelleme.status_code == 200
    assert ad_guncelleme.json()["ad"] == "Ana Cüzdan"

    # İşlem varken açılış bakiyesini değiştirmek engellenir (409)
    assert (
        client.put(
            f"/hesaplar/{hesap['id']}",
            json={"ad": "Ana Cüzdan", "tur": "nakit", "acilisKurus": 600000},
            headers=ayse,
        ).status_code
        == 409
    )

    # İşlem varken hesap türünü değiştirmek engellenir (409)
    assert (
        client.put(
            f"/hesaplar/{hesap['id']}",
            json={"ad": "Ana Cüzdan", "tur": "banka", "acilisKurus": 500000},
            headers=ayse,
        ).status_code
        == 409
    )

    # İşlem varken ikisini birden değiştirmek engellenir (409)
    assert (
        client.put(
            f"/hesaplar/{hesap['id']}",
            json={"ad": "Ana Cüzdan", "tur": "kredi", "acilisKurus": 600000},
            headers=ayse,
        ).status_code
        == 409
    )

    # İşlem silinince (0 işlem) tür ve açılış bakiyesi yeniden değiştirilebilir (200)
    assert client.delete(f"/islemler/{islem['id']}", headers=ayse).status_code == 204
    son_guncelleme = client.put(
        f"/hesaplar/{hesap['id']}",
        json={"ad": "Ana Banka", "tur": "banka", "acilisKurus": 600000},
        headers=ayse,
    )
    assert son_guncelleme.status_code == 200
    assert son_guncelleme.json()["tur"] == "banka"
    assert son_guncelleme.json()["acilisKurus"] == 600000
    assert son_guncelleme.json()["islemSayisi"] == 0


def test_islem_sayfalama_basliklari_ve_sinir_duzeltme(
    client: TestClient, hazir_veriler
):
    ayse = hazir_veriler["ayse_baslik"]
    hesap = client.post(
        "/hesaplar",
        json={"ad": "Banka", "tur": "banka", "acilisKurus": 100000},
        headers=ayse,
    ).json()

    # 0 kayıt varken sayfa=5 istendiğinde toplam_sayfa=1 ve mevcut_sayfa=1 döner
    bos = client.get("/islemler?sayfa=5&boyut=2", headers=ayse)
    assert bos.status_code == 200
    assert bos.json() == []
    assert bos.headers["x-toplam-kayit"] == "0"
    assert bos.headers["x-mevcut-sayfa"] == "1"
    assert bos.headers["x-toplam-sayfa"] == "1"

    # 5 kayıt ekle (1 gelir, 4 gider -> boyut=2 ile 3 sayfa)
    kayitlar = [
        (hazir_veriler["burs_id"], 300000, "2026-11-01"),
        (hazir_veriler["market_id"], 10000, "2026-11-02"),
        (hazir_veriler["market_id"], 20000, "2026-11-03"),
        (hazir_veriler["market_id"], 30000, "2026-11-04"),
        (hazir_veriler["market_id"], 40000, "2026-11-05"),
    ]
    for kat_id, tutar, tarih in kayitlar:
        assert (
            client.post(
                "/islemler",
                json={
                    "hesapId": hesap["id"],
                    "kategoriId": kat_id,
                    "tutarKurus": tutar,
                    "tarih": tarih,
                    "aciklama": "Deneme",
                },
                headers=ayse,
            ).status_code
            == 201
        )

    # Sınırı aşan sayfa (sayfa=99) son geçerli sayfaya (3) sıkıştırılır
    asan = client.get("/islemler?sayfa=99&boyut=2", headers=ayse)
    assert asan.status_code == 200
    assert asan.headers["x-toplam-kayit"] == "5"
    assert asan.headers["x-mevcut-sayfa"] == "3"
    assert asan.headers["x-toplam-sayfa"] == "3"
    assert len(asan.json()) == 1
    assert asan.json()[0]["tarih"] == "2026-11-01"

    # Filtreli istekte de (tur=gelir -> 1 kayıt) sayfa=6 -> mevcut_sayfa=1
    filtreli = client.get("/islemler?sayfa=6&tur=gelir&boyut=2", headers=ayse)
    assert filtreli.status_code == 200
    assert filtreli.headers["x-toplam-kayit"] == "1"
    assert filtreli.headers["x-mevcut-sayfa"] == "1"
    assert filtreli.headers["x-toplam-sayfa"] == "1"
    assert len(filtreli.json()) == 1

    # Geçersiz API sorgu parametreleri (0, negatif, metin) PDF O5 gereği 422 döner
    for gecersiz in ("0", "-5", "abc"):
        assert (
            client.get(f"/islemler?sayfa={gecersiz}", headers=ayse).status_code == 422
        )


def test_ayni_isim_ve_turde_hesap_engellenir_409(client: TestClient, hazir_veriler):
    ayse = hazir_veriler["ayse_baslik"]
    mehmet = hazir_veriler["mehmet_baslik"]

    ilk = client.post(
        "/hesaplar",
        json={"ad": "Vakıfbank", "tur": "banka", "acilisKurus": 10000},
        headers=ayse,
    )
    assert ilk.status_code == 201
    ilk_id = ilk.json()["id"]

    # Aynı kullanıcıda aynı türde büyük/küçük harf, Türkçe I/ı ve boşluk farkıyla tekrar -> 409
    for tekrar_ad in ("Vakıfbank", "VAKIFBANK", "vakıfbank", "  Vakıfbank  "):
        assert (
            client.post(
                "/hesaplar",
                json={"ad": tekrar_ad, "tur": "banka", "acilisKurus": 0},
                headers=ayse,
            ).status_code
            == 409
        )

    # Boşluktan ibaret ad -> 422
    assert (
        client.post(
            "/hesaplar",
            json={"ad": "   ", "tur": "banka", "acilisKurus": 0},
            headers=ayse,
        ).status_code
        == 422
    )

    # Aynı isim farklı hesap türünde (kredi) açılabilir -> 201
    farkli_tur = client.post(
        "/hesaplar",
        json={"ad": "Vakıfbank", "tur": "kredi", "acilisKurus": 0},
        headers=ayse,
    )
    assert farkli_tur.status_code == 201

    # Farklı kullanıcı aynı isim ve türde hesap açabilir -> 201
    assert (
        client.post(
            "/hesaplar",
            json={"ad": "Vakıfbank", "tur": "banka", "acilisKurus": 0},
            headers=mehmet,
        ).status_code
        == 201
    )

    # İkinci bir banka hesabı açıp adını ilk hesabın adına çevirme -> 409
    ikinci = client.post(
        "/hesaplar",
        json={"ad": "Ziraat", "tur": "banka", "acilisKurus": 0},
        headers=ayse,
    ).json()
    assert (
        client.put(
            f"/hesaplar/{ikinci['id']}",
            json={"ad": "  vakıfbank ", "tur": "banka", "acilisKurus": 0},
            headers=ayse,
        ).status_code
        == 409
    )

    # Hesabın kendi adını (harf değişikliğiyle bile) güncellemesi serbest -> 200
    assert (
        client.put(
            f"/hesaplar/{ilk_id}",
            json={"ad": "VAKIFBANK", "tur": "banka", "acilisKurus": 20000},
            headers=ayse,
        ).status_code
        == 200
    )
