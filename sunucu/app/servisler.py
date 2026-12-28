from dataclasses import dataclass
from datetime import date
import math

from fastapi import Depends, HTTPException, Response
from sqlalchemy import and_, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.guvenlik import kullanici_gerekli
from app.modeller import Butce, Hesap, Islem, Kategori, Kullanici
from app.semalar import (
    AylikEgilimSatiriCikti,
    AylikRaporCikti,
    ButceCikti,
    ButceDurumuCikti,
    ButceGirdi,
    ButceGuncelleGirdi,
    HesapAkisCikti,
    HesapCikti,
    HesapGirdi,
    IslemCikti,
    IslemGirdi,
    KategoriCikti,
    KategoriGirdi,
    KategoriHarcamaCikti,
    RaporEgilimCikti,
    kategori_adi_norm,
)
from app.veritabani import get_db


def ay_dogrula(ay: str) -> str:
    """YYYY-AA biçimini doğrular; geçersizse 422 fırlatır."""
    try:
        if len(ay) != 7 or ay[4] != "-":
            raise ValueError
        yil = int(ay[:4])
        ay_no = int(ay[5:])
        if yil < 2000 or yil > 2100 or not 1 <= ay_no <= 12:
            raise ValueError
    except ValueError:
        raise HTTPException(
            status_code=422,
            detail="Ay biçimi YYYY-AA olmalıdır (ör. 2026-11)",
        ) from None
    return ay


def _ay_kaydir(ay: str, fark: int) -> str:
    """YYYY-AA biçimindeki ayı verilen ay sayısı kadar ileri veya geri kaydırır."""
    yil = int(ay[:4])
    ay_no = int(ay[5:])
    toplam_ay = yil * 12 + (ay_no - 1) + fark
    yeni_yil, yeni_ay_idx = divmod(toplam_ay, 12)
    return f"{yeni_yil:04d}-{yeni_ay_idx + 1:02d}"


def tarih_dogrula(tarih: str, alan_adi: str = "tarih") -> str:
    """YYYY-AA-GG biçimini doğrular; geçersizse 422 fırlatır."""
    try:
        if len(tarih) != 10:
            raise ValueError
        date.fromisoformat(tarih)
    except ValueError:
        raise HTTPException(
            status_code=422,
            detail=f"{alan_adi} biçimi YYYY-AA-GG olmalıdır",
        ) from None
    return tarih


@dataclass(frozen=True)
class SayfalamaBilgisi:
    """Tüm sayfalı liste uç noktalarında ortak kullanılan sayfalama özeti."""

    toplam_kayit: int
    mevcut_sayfa: int
    toplam_sayfa: int
    offset: int


def sayfalama_hesapla(
    istenen_sayfa: int, boyut: int, toplam_kayit: int
) -> SayfalamaBilgisi:
    """İstenen sayfa numarasını [1, toplam_sayfa] aralığına sıkıştırır.

    Toplam kayıt 0 olsa dahi toplam_sayfa ve mevcut_sayfa 1 olarak korunur.
    """
    toplam_sayfa = max(1, math.ceil(toplam_kayit / boyut))
    mevcut_sayfa = min(max(1, istenen_sayfa), toplam_sayfa)
    return SayfalamaBilgisi(
        toplam_kayit=toplam_kayit,
        mevcut_sayfa=mevcut_sayfa,
        toplam_sayfa=toplam_sayfa,
        offset=(mevcut_sayfa - 1) * boyut,
    )


def sayfalama_basliklarini_yaz(
    response: Response, bilgi: SayfalamaBilgisi
) -> None:
    """Standart sayfalama yanıt başlıklarını HTTP yanıtına ekler."""
    response.headers["X-Toplam-Kayit"] = str(bilgi.toplam_kayit)
    response.headers["X-Mevcut-Sayfa"] = str(bilgi.mevcut_sayfa)
    response.headers["X-Toplam-Sayfa"] = str(bilgi.toplam_sayfa)


class ButceServisi:
    """Her sorguyu oturum açmış kullanıcının kimliğiyle sınırlayan veri erişim servisi.

    Başka kullanıcıya ait kayıtlar bilgi sızdırmamak için 403 yerine 404 döndürür.
    """

    def __init__(self, db: Session, kullanici_id: int) -> None:
        self.db = db
        self.kullanici_id = kullanici_id

    # --- Sahiplik yardımcıları ---

    def _hesap_getir(self, hesap_id: int) -> Hesap:
        hesap = self.db.get(Hesap, hesap_id)
        if hesap is None or hesap.kullanici_id != self.kullanici_id:
            raise HTTPException(status_code=404, detail="Hesap bulunamadı")
        return hesap

    def _kategori_erisim_getir(self, kategori_id: int) -> Kategori:
        kategori = self.db.get(Kategori, kategori_id)
        if kategori is None or (
            kategori.kullanici_id is not None
            and kategori.kullanici_id != self.kullanici_id
        ):
            raise HTTPException(status_code=404, detail="Kategori bulunamadı")
        return kategori

    def _islem_getir(self, islem_id: int) -> Islem:
        stmt = (
            select(Islem)
            .options(joinedload(Islem.hesap), joinedload(Islem.kategori))
            .where(Islem.id == islem_id, Islem.kullanici_id == self.kullanici_id)
        )
        islem = self.db.execute(stmt).scalar_one_or_none()
        if islem is None:
            raise HTTPException(status_code=404, detail="İşlem bulunamadı")
        return islem

    def _butce_getir(self, butce_id: int) -> Butce:
        stmt = (
            select(Butce)
            .options(joinedload(Butce.kategori))
            .where(Butce.id == butce_id, Butce.kullanici_id == self.kullanici_id)
        )
        butce = self.db.execute(stmt).scalar_one_or_none()
        if butce is None:
            raise HTTPException(status_code=404, detail="Bütçe bulunamadı")
        return butce

    @staticmethod
    def _islem_cikti(islem: Islem) -> IslemCikti:
        return IslemCikti(
            id=islem.id,
            hesap_id=islem.hesap_id,
            hesap_adi=islem.hesap.ad,
            kategori_id=islem.kategori_id,
            kategori_adi=islem.kategori.ad,
            kategori_turu=islem.kategori.tur,
            tutar_kurus=islem.tutar_kurus,
            tarih=islem.tarih,
            aciklama=islem.aciklama,
        )

    @staticmethod
    def _kategori_cikti(
        kategori: Kategori, kullanim_sayisi: int = 0
    ) -> KategoriCikti:
        return KategoriCikti(
            id=kategori.id,
            ad=kategori.ad,
            tur=kategori.tur,
            varsayilan=kategori.kullanici_id is None,
            aktif=kategori.aktif,
            kullanim_sayisi=kullanim_sayisi,
        )

    # --- Hesaplar ---

    def _hesap_hareket_netleri(self, hesap_id: int | None = None) -> dict[int, int]:
        stmt = (
            select(Islem.hesap_id, Kategori.tur, func.sum(Islem.tutar_kurus))
            .join(Kategori, Islem.kategori_id == Kategori.id)
            .where(Islem.kullanici_id == self.kullanici_id)
            .group_by(Islem.hesap_id, Kategori.tur)
        )
        if hesap_id is not None:
            stmt = stmt.where(Islem.hesap_id == hesap_id)

        netler: dict[int, int] = {}
        for h_id, tur, toplam in self.db.execute(stmt).all():
            tutar = int(toplam or 0)
            fark = tutar if tur == "gelir" else -tutar
            netler[h_id] = netler.get(h_id, 0) + fark
        return netler

    def _hesap_islem_sayilari(self, hesap_id: int | None = None) -> dict[int, int]:
        """Hesap başına kayıtlı işlem sayısını SQL ile hesaplar."""
        stmt = (
            select(Islem.hesap_id, func.count(Islem.id).label("adet"))
            .where(Islem.kullanici_id == self.kullanici_id)
            .group_by(Islem.hesap_id)
        )
        if hesap_id is not None:
            stmt = stmt.where(Islem.hesap_id == hesap_id)
        return {
            satir.hesap_id: int(satir.adet) for satir in self.db.execute(stmt).all()
        }

    def hesaplari_listele(self) -> list[HesapCikti]:
        stmt = (
            select(Hesap)
            .where(Hesap.kullanici_id == self.kullanici_id)
            .order_by(Hesap.id)
        )
        hesaplar = list(self.db.execute(stmt).scalars().all())
        netler = self._hesap_hareket_netleri()
        islem_sayilari = self._hesap_islem_sayilari()
        return [
            HesapCikti(
                id=h.id,
                ad=h.ad,
                tur=h.tur,
                acilis_kurus=h.acilis_kurus,
                guncel_bakiye_kurus=h.acilis_kurus + netler.get(h.id, 0),
                islem_sayisi=islem_sayilari.get(h.id, 0),
            )
            for h in hesaplar
        ]

    def hesap_getir(self, hesap_id: int) -> HesapCikti:
        hesap = self._hesap_getir(hesap_id)
        netler = self._hesap_hareket_netleri(hesap.id)
        islem_sayilari = self._hesap_islem_sayilari(hesap.id)
        return HesapCikti(
            id=hesap.id,
            ad=hesap.ad,
            tur=hesap.tur,
            acilis_kurus=hesap.acilis_kurus,
            guncel_bakiye_kurus=hesap.acilis_kurus + netler.get(hesap.id, 0),
            islem_sayisi=islem_sayilari.get(hesap.id, 0),
        )

    def _hesap_cakisma_denetle(
        self, ad: str, tur: str, haric_id: int | None = None
    ) -> None:
        """Aynı kullanıcının aynı ad ve türde ikinci hesap açmasını/güncellemesini engeller."""
        hedef = kategori_adi_norm(ad)
        stmt = select(Hesap).where(
            Hesap.kullanici_id == self.kullanici_id,
            Hesap.tur == tur,
        )
        for mevcut in self.db.execute(stmt).scalars().all():
            if haric_id is not None and mevcut.id == haric_id:
                continue
            if kategori_adi_norm(mevcut.ad) == hedef:
                raise HTTPException(
                    status_code=409,
                    detail="Bu isim ve türde bir hesabınız zaten var",
                )

    def hesap_ekle(self, veri: HesapGirdi) -> HesapCikti:
        self._hesap_cakisma_denetle(veri.ad, veri.tur)
        hesap = Hesap(
            kullanici_id=self.kullanici_id,
            ad=veri.ad,
            tur=veri.tur,
            acilis_kurus=veri.acilis_kurus,
        )
        self.db.add(hesap)
        self.db.commit()
        self.db.refresh(hesap)
        return HesapCikti(
            id=hesap.id,
            ad=hesap.ad,
            tur=hesap.tur,
            acilis_kurus=hesap.acilis_kurus,
            guncel_bakiye_kurus=hesap.acilis_kurus,
            islem_sayisi=0,
        )

    def _hesap_guncel_bakiye(self, hesap: Hesap) -> int:
        netler = self._hesap_hareket_netleri(hesap.id)
        return hesap.acilis_kurus + netler.get(hesap.id, 0)

    def hesap_guncelle(self, hesap_id: int, veri: HesapGirdi) -> HesapCikti:
        hesap = self._hesap_getir(hesap_id)
        islem_sayisi = self._hesap_islem_sayilari(hesap.id).get(hesap.id, 0)
        if islem_sayisi > 0:
            tur_degisti = veri.tur != hesap.tur
            acilis_degisti = veri.acilis_kurus != hesap.acilis_kurus
            if tur_degisti and acilis_degisti:
                raise HTTPException(
                    status_code=409,
                    detail="İşlem geçmişi bulunan hesabın türü ve açılış bakiyesi değiştirilemez",
                )
            if tur_degisti:
                raise HTTPException(
                    status_code=409,
                    detail="İşlem geçmişi bulunan hesabın türü değiştirilemez",
                )
            if acilis_degisti:
                raise HTTPException(
                    status_code=409,
                    detail="İşlem geçmişi bulunan hesabın açılış bakiyesi değiştirilemez",
                )
        net = self._hesap_hareket_netleri(hesap.id).get(hesap.id, 0)
        if veri.tur == "nakit" and veri.acilis_kurus + net < 0:
            raise HTTPException(
                status_code=422,
                detail="Nakit hesap bakiyesi negatife düşemez",
            )
        self._hesap_cakisma_denetle(veri.ad, veri.tur, haric_id=hesap.id)
        hesap.ad = veri.ad
        hesap.tur = veri.tur
        hesap.acilis_kurus = veri.acilis_kurus
        self.db.commit()
        self.db.refresh(hesap)
        return HesapCikti(
            id=hesap.id,
            ad=hesap.ad,
            tur=hesap.tur,
            acilis_kurus=hesap.acilis_kurus,
            guncel_bakiye_kurus=hesap.acilis_kurus + net,
            islem_sayisi=islem_sayisi,
        )

    def hesap_sil(self, hesap_id: int) -> None:
        hesap = self._hesap_getir(hesap_id)
        self.db.delete(hesap)
        self.db.commit()

    # --- Kategoriler ---

    def _kategori_kullanim_sayisi(self, kategori_id: int) -> int:
        islem_adet = int(
            self.db.scalar(
                select(func.count())
                .select_from(Islem)
                .where(Islem.kategori_id == kategori_id)
            )
            or 0
        )
        butce_adet = int(
            self.db.scalar(
                select(func.count())
                .select_from(Butce)
                .where(Butce.kategori_id == kategori_id)
            )
            or 0
        )
        return islem_adet + butce_adet

    def _kategori_kullanim_haritasi(self, kategori_idleri: list[int]) -> dict[int, int]:
        if not kategori_idleri:
            return {}
        harita: dict[int, int] = {}
        islem_stmt = (
            select(Islem.kategori_id, func.count(Islem.id).label("adet"))
            .where(Islem.kategori_id.in_(kategori_idleri))
            .group_by(Islem.kategori_id)
        )
        for satir in self.db.execute(islem_stmt).all():
            harita[satir.kategori_id] = harita.get(satir.kategori_id, 0) + int(
                satir.adet
            )
        butce_stmt = (
            select(Butce.kategori_id, func.count(Butce.id).label("adet"))
            .where(Butce.kategori_id.in_(kategori_idleri))
            .group_by(Butce.kategori_id)
        )
        for satir in self.db.execute(butce_stmt).all():
            harita[satir.kategori_id] = harita.get(satir.kategori_id, 0) + int(
                satir.adet
            )
        return harita

    def _kisisel_kategori_getir(self, kategori_id: int) -> Kategori:
        kategori = self.db.get(Kategori, kategori_id)
        if kategori is None:
            raise HTTPException(status_code=404, detail="Kategori bulunamadı")
        if kategori.kullanici_id is None:
            raise HTTPException(
                status_code=403,
                detail="Varsayılan kategoriler değiştirilemez veya silinemez",
            )
        if kategori.kullanici_id != self.kullanici_id:
            raise HTTPException(status_code=404, detail="Kategori bulunamadı")
        return kategori

    def _kategori_cakisma_denetle(
        self, ad: str, tur: str, haric_id: int | None = None
    ) -> None:
        hedef_norm = kategori_adi_norm(ad)
        stmt = select(Kategori).where(
            Kategori.tur == tur,
            or_(
                and_(Kategori.kullanici_id.is_(None), Kategori.aktif.is_(True)),
                Kategori.kullanici_id == self.kullanici_id,
            ),
        )
        for mevcut in self.db.execute(stmt).scalars().all():
            if haric_id is not None and mevcut.id == haric_id:
                continue
            if kategori_adi_norm(mevcut.ad) == hedef_norm:
                raise HTTPException(
                    status_code=409,
                    detail="Bu türde aynı isimde bir kategori zaten mevcut",
                )

    def kategorileri_listele(self, arsivli: bool = False) -> list[KategoriCikti]:
        kosul = or_(
            and_(Kategori.kullanici_id.is_(None), Kategori.aktif.is_(True)),
            Kategori.kullanici_id == self.kullanici_id,
        )
        if arsivli:
            kullanilan_islem_kat = select(Islem.kategori_id).where(
                Islem.kullanici_id == self.kullanici_id
            )
            kullanilan_butce_kat = select(Butce.kategori_id).where(
                Butce.kullanici_id == self.kullanici_id
            )
            kosul = or_(
                kosul,
                and_(
                    Kategori.kullanici_id.is_(None),
                    Kategori.aktif.is_(False),
                    or_(
                        Kategori.id.in_(kullanilan_islem_kat),
                        Kategori.id.in_(kullanilan_butce_kat),
                    ),
                ),
            )

        stmt = (
            select(Kategori)
            .where(kosul)
            .order_by(Kategori.aktif.desc(), Kategori.tur, Kategori.ad)
        )
        kategoriler = list(self.db.execute(stmt).scalars().all())
        kisisel_idler = [k.id for k in kategoriler if k.kullanici_id is not None]
        kullanim = self._kategori_kullanim_haritasi(kisisel_idler)
        return [
            self._kategori_cikti(k, kullanim.get(k.id, 0)) for k in kategoriler
        ]

    def kategori_ekle(self, veri: KategoriGirdi) -> KategoriCikti:
        self._kategori_cakisma_denetle(veri.ad, veri.tur)
        kategori = Kategori(
            kullanici_id=self.kullanici_id,
            ad=veri.ad,
            tur=veri.tur,
        )
        self.db.add(kategori)
        self.db.commit()
        self.db.refresh(kategori)
        return self._kategori_cikti(kategori, 0)

    def kategori_guncelle(
        self, kategori_id: int, veri: KategoriGirdi
    ) -> KategoriCikti:
        kategori = self._kisisel_kategori_getir(kategori_id)
        kullanim = self._kategori_kullanim_sayisi(kategori.id)
        if kullanim > 0 and veri.tur != kategori.tur:
            raise HTTPException(
                status_code=409,
                detail="İşlem veya bütçe geçmişi bulunan kategorinin türü değiştirilemez",
            )
        self._kategori_cakisma_denetle(veri.ad, veri.tur, haric_id=kategori.id)
        kategori.ad = veri.ad
        kategori.tur = veri.tur
        self.db.commit()
        self.db.refresh(kategori)
        return self._kategori_cikti(kategori, kullanim)

    def kategori_sil(self, kategori_id: int) -> None:
        kategori = self._kisisel_kategori_getir(kategori_id)
        if self._kategori_kullanim_sayisi(kategori.id) > 0:
            raise HTTPException(
                status_code=409,
                detail="Bu kategori mevcut işlem veya bütçelerde kullanıldığı için silinemez",
            )
        self.db.delete(kategori)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise HTTPException(
                status_code=409,
                detail="Bu kategori mevcut kayıtlarla ilişkili olduğu için silinemez",
            ) from exc

    # --- İşlemler ---

    def islemleri_listele(
        self,
        baslangic: str | None = None,
        bitis: str | None = None,
        hesap_id: int | None = None,
        kategori_id: int | None = None,
        tur: str | None = None,
        sayfa: int = 1,
        boyut: int = 20,
    ) -> tuple[list[IslemCikti], SayfalamaBilgisi]:
        kosullar = [Islem.kullanici_id == self.kullanici_id]
        if baslangic:
            tarih_dogrula(baslangic, "baslangic")
            kosullar.append(Islem.tarih >= baslangic)
        if bitis:
            tarih_dogrula(bitis, "bitis")
            kosullar.append(Islem.tarih <= bitis)
        if hesap_id is not None:
            kosullar.append(Islem.hesap_id == hesap_id)
        if kategori_id is not None:
            kosullar.append(Islem.kategori_id == kategori_id)
        if tur is not None:
            if tur not in ("gelir", "gider"):
                raise HTTPException(
                    status_code=422, detail="Tür yalnızca 'gelir' veya 'gider' olabilir"
                )
            kosullar.append(Kategori.tur == tur)

        sayim_stmt = (
            select(func.count(Islem.id))
            .select_from(Islem)
            .join(Kategori, Islem.kategori_id == Kategori.id)
            .where(*kosullar)
        )
        toplam_kayit = int(self.db.scalar(sayim_stmt) or 0)
        bilgi = sayfalama_hesapla(sayfa, boyut, toplam_kayit)

        stmt = (
            select(Islem)
            .join(Kategori, Islem.kategori_id == Kategori.id)
            .options(joinedload(Islem.hesap), joinedload(Islem.kategori))
            .where(*kosullar)
            .order_by(Islem.tarih.desc(), Islem.id.desc())
            .limit(boyut)
            .offset(bilgi.offset)
        )
        islemler = self.db.execute(stmt).scalars().all()
        return [self._islem_cikti(i) for i in islemler], bilgi

    def islem_getir(self, islem_id: int) -> IslemCikti:
        return self._islem_cikti(self._islem_getir(islem_id))

    def islem_ekle(self, veri: IslemGirdi) -> IslemCikti:
        hesap = self._hesap_getir(veri.hesap_id)
        kategori = self._kategori_erisim_getir(veri.kategori_id)
        if not kategori.aktif:
            raise HTTPException(
                status_code=422,
                detail="Arşivlenmiş kategori ile yeni işlem oluşturulamaz",
            )

        if hesap.tur == "nakit" and kategori.tur == "gider":
            if self._hesap_guncel_bakiye(hesap) - veri.tutar_kurus < 0:
                raise HTTPException(
                    status_code=422,
                    detail="Nakit hesap bakiyesi negatife düşemez",
                )

        islem = Islem(
            kullanici_id=self.kullanici_id,
            hesap_id=veri.hesap_id,
            kategori_id=veri.kategori_id,
            tutar_kurus=veri.tutar_kurus,
            tarih=veri.tarih,
            aciklama=veri.aciklama.strip(),
        )
        self.db.add(islem)
        self.db.commit()
        return self.islem_getir(islem.id)

    def islem_guncelle(self, islem_id: int, veri: IslemGirdi) -> IslemCikti:
        islem = self._islem_getir(islem_id)
        eski_hesap = islem.hesap
        yeni_hesap = self._hesap_getir(veri.hesap_id)
        yeni_kategori = self._kategori_erisim_getir(veri.kategori_id)
        if veri.kategori_id != islem.kategori_id and not yeni_kategori.aktif:
            raise HTTPException(
                status_code=422,
                detail="Arşivlenmiş kategoriye geçiş yapılamaz",
            )

        eski_etki = (
            islem.tutar_kurus if islem.kategori.tur == "gelir" else -islem.tutar_kurus
        )
        yeni_etki = (
            veri.tutar_kurus if yeni_kategori.tur == "gelir" else -veri.tutar_kurus
        )

        if yeni_hesap.id == eski_hesap.id:
            if (
                yeni_hesap.tur == "nakit"
                and self._hesap_guncel_bakiye(yeni_hesap) - eski_etki + yeni_etki < 0
            ):
                raise HTTPException(
                    status_code=422,
                    detail="Nakit hesap bakiyesi negatife düşemez",
                )
        else:
            if (
                eski_hesap.tur == "nakit"
                and self._hesap_guncel_bakiye(eski_hesap) - eski_etki < 0
            ):
                raise HTTPException(
                    status_code=422,
                    detail="Nakit hesap bakiyesi negatife düşemez",
                )
            if (
                yeni_hesap.tur == "nakit"
                and self._hesap_guncel_bakiye(yeni_hesap) + yeni_etki < 0
            ):
                raise HTTPException(
                    status_code=422,
                    detail="Nakit hesap bakiyesi negatife düşemez",
                )

        islem.hesap_id = veri.hesap_id
        islem.kategori_id = veri.kategori_id
        islem.tutar_kurus = veri.tutar_kurus
        islem.tarih = veri.tarih
        islem.aciklama = veri.aciklama.strip()
        self.db.commit()
        return self.islem_getir(islem.id)

    def islem_sil(self, islem_id: int) -> None:
        islem = self._islem_getir(islem_id)
        if islem.hesap.tur == "nakit" and islem.kategori.tur == "gelir":
            if self._hesap_guncel_bakiye(islem.hesap) - islem.tutar_kurus < 0:
                raise HTTPException(
                    status_code=422,
                    detail="Bu gelir silinirse nakit hesap bakiyesi negatife düşer",
                )
        self.db.delete(islem)
        self.db.commit()

    # --- Bütçeler ---

    def butceleri_listele(self, ay: str | None = None) -> list[ButceCikti]:
        stmt = (
            select(Butce)
            .options(joinedload(Butce.kategori))
            .where(Butce.kullanici_id == self.kullanici_id)
            .order_by(Butce.ay.desc(), Butce.id)
        )
        if ay is not None:
            ay_dogrula(ay)
            stmt = stmt.where(Butce.ay == ay)
        butceler = self.db.execute(stmt).scalars().all()
        return [
            ButceCikti(
                id=b.id,
                kategori_id=b.kategori_id,
                kategori_adi=b.kategori.ad,
                ay=b.ay,
                sinir_kurus=b.sinir_kurus,
            )
            for b in butceler
        ]

    def butce_getir(self, butce_id: int) -> ButceCikti:
        butce = self._butce_getir(butce_id)
        return ButceCikti(
            id=butce.id,
            kategori_id=butce.kategori_id,
            kategori_adi=butce.kategori.ad,
            ay=butce.ay,
            sinir_kurus=butce.sinir_kurus,
        )

    def butce_ekle(self, veri: ButceGirdi) -> ButceCikti:
        kategori = self._kategori_erisim_getir(veri.kategori_id)
        if not kategori.aktif:
            raise HTTPException(
                status_code=422,
                detail="Arşivlenmiş kategori için yeni bütçe tanımlanamaz",
            )
        if kategori.tur != "gider":
            raise HTTPException(
                status_code=422,
                detail="Aylık bütçe yalnızca gider kategorileri için tanımlanabilir",
            )

        mevcut_stmt = select(Butce).where(
            Butce.kullanici_id == self.kullanici_id,
            Butce.kategori_id == veri.kategori_id,
            Butce.ay == veri.ay,
        )
        if self.db.execute(mevcut_stmt).scalar_one_or_none() is not None:
            raise HTTPException(
                status_code=409,
                detail="Aynı kategori ve ay için yalnızca bir bütçe oluşturulabilir.",
            )

        butce = Butce(
            kullanici_id=self.kullanici_id,
            kategori_id=veri.kategori_id,
            ay=veri.ay,
            sinir_kurus=veri.sinir_kurus,
        )
        self.db.add(butce)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise HTTPException(
                status_code=409,
                detail="Aynı kategori ve ay için yalnızca bir bütçe oluşturulabilir.",
            ) from exc

        return ButceCikti(
            id=butce.id,
            kategori_id=butce.kategori_id,
            kategori_adi=kategori.ad,
            ay=butce.ay,
            sinir_kurus=butce.sinir_kurus,
        )

    def butce_guncelle(self, butce_id: int, veri: ButceGuncelleGirdi) -> ButceCikti:
        butce = self._butce_getir(butce_id)
        butce.sinir_kurus = veri.sinir_kurus
        self.db.commit()
        return ButceCikti(
            id=butce.id,
            kategori_id=butce.kategori_id,
            kategori_adi=butce.kategori.ad,
            ay=butce.ay,
            sinir_kurus=butce.sinir_kurus,
        )

    def butce_sil(self, butce_id: int) -> None:
        butce = self._butce_getir(butce_id)
        self.db.delete(butce)
        self.db.commit()

    # --- Aylık Rapor (E3: SQL func.sum ve group_by ile tek sorguda toplama) ---

    def aylik_rapor(self, ay: str) -> AylikRaporCikti:
        ay_dogrula(ay)
        baslangic = f"{ay}-01"
        bitis = f"{ay}-31"

        toplam_stmt = (
            select(
                Kategori.id,
                Kategori.ad,
                Kategori.tur,
                func.sum(Islem.tutar_kurus).label("toplam"),
            )
            .join(Kategori, Islem.kategori_id == Kategori.id)
            .where(
                Islem.kullanici_id == self.kullanici_id,
                Islem.tarih >= baslangic,
                Islem.tarih <= bitis,
            )
            .group_by(Kategori.id, Kategori.ad, Kategori.tur)
            .order_by(func.sum(Islem.tutar_kurus).desc())
        )
        satirlar = self.db.execute(toplam_stmt).all()

        toplam_gelir = 0
        toplam_gider = 0
        kategori_harcamalari: list[KategoriHarcamaCikti] = []
        gider_haritasi: dict[int, int] = {}

        for kat_id, kat_ad, kat_tur, toplam in satirlar:
            tutar = int(toplam or 0)
            if kat_tur == "gelir":
                toplam_gelir += tutar
            else:
                toplam_gider += tutar
                gider_haritasi[kat_id] = tutar
            kategori_harcamalari.append(
                KategoriHarcamaCikti(
                    kategori_id=kat_id,
                    kategori_adi=kat_ad,
                    tur=kat_tur,
                    toplam_kurus=tutar,
                )
            )

        butce_stmt = (
            select(Butce)
            .options(joinedload(Butce.kategori))
            .where(Butce.kullanici_id == self.kullanici_id, Butce.ay == ay)
            .order_by(Butce.id)
        )
        butceler = self.db.execute(butce_stmt).scalars().all()
        butce_durumlari = [
            ButceDurumuCikti(
                butce_id=b.id,
                kategori_id=b.kategori_id,
                kategori_adi=b.kategori.ad,
                harcanan_kurus=gider_haritasi.get(b.kategori_id, 0),
                sinir_kurus=b.sinir_kurus,
            )
            for b in butceler
        ]

        return AylikRaporCikti(
            ay=ay,
            toplam_gelir_kurus=toplam_gelir,
            toplam_gider_kurus=toplam_gider,
            net_kurus=toplam_gelir - toplam_gider,
            kategori_harcamalari=kategori_harcamalari,
            butce_durumlari=butce_durumlari,
        )

    def rapor_egilim(self, ay: str, ay_sayisi: int = 6) -> RaporEgilimCikti:
        ay_dogrula(ay)
        aylar = [_ay_kaydir(ay, -(ay_sayisi - 1 - i)) for i in range(ay_sayisi)]
        onceki_ay = _ay_kaydir(ay, -1)
        baslangic = f"{aylar[0]}-01"
        bitis = f"{ay}-31"

        ay_kolonu = func.substr(Islem.tarih, 1, 7)
        seri_stmt = (
            select(
                ay_kolonu.label("ay"),
                Kategori.tur,
                func.sum(Islem.tutar_kurus).label("toplam"),
            )
            .join(Kategori, Islem.kategori_id == Kategori.id)
            .where(
                Islem.kullanici_id == self.kullanici_id,
                Islem.tarih >= baslangic,
                Islem.tarih <= bitis,
            )
            .group_by(ay_kolonu, Kategori.tur)
        )

        ay_haritasi: dict[str, list[int]] = {a: [0, 0] for a in aylar}
        for satir_ay, kat_tur, toplam in self.db.execute(seri_stmt).all():
            if satir_ay not in ay_haritasi:
                continue
            tutar = int(toplam or 0)
            if kat_tur == "gelir":
                ay_haritasi[satir_ay][0] += tutar
            else:
                ay_haritasi[satir_ay][1] += tutar

        aylik_seri = [
            AylikEgilimSatiriCikti(
                ay=a,
                toplam_gelir_kurus=ay_haritasi[a][0],
                toplam_gider_kurus=ay_haritasi[a][1],
                net_kurus=ay_haritasi[a][0] - ay_haritasi[a][1],
            )
            for a in aylar
        ]

        onceki_gelir, onceki_gider = ay_haritasi.get(onceki_ay, [0, 0])

        akis_stmt = (
            select(
                Hesap.id,
                Hesap.ad,
                Hesap.tur,
                Kategori.tur,
                func.sum(Islem.tutar_kurus).label("toplam"),
            )
            .join(Hesap, Islem.hesap_id == Hesap.id)
            .join(Kategori, Islem.kategori_id == Kategori.id)
            .where(
                Islem.kullanici_id == self.kullanici_id,
                Islem.tarih >= f"{ay}-01",
                Islem.tarih <= f"{ay}-31",
            )
            .group_by(Hesap.id, Hesap.ad, Hesap.tur, Kategori.tur)
        )

        hesap_haritasi: dict[int, tuple[str, str, int, int]] = {}
        for h_id, h_ad, h_tur, kat_tur, toplam in self.db.execute(akis_stmt).all():
            tutar = int(toplam or 0)
            eski_ad, eski_tur, eski_gelir, eski_gider = hesap_haritasi.get(
                h_id, (h_ad, h_tur, 0, 0)
            )
            if kat_tur == "gelir":
                eski_gelir += tutar
            else:
                eski_gider += tutar
            hesap_haritasi[h_id] = (eski_ad, eski_tur, eski_gelir, eski_gider)

        hesap_akislari = [
            HesapAkisCikti(
                hesap_id=h_id,
                hesap_adi=h_ad,
                hesap_turu=h_tur,
                gelir_kurus=gelir,
                gider_kurus=gider,
                net_kurus=gelir - gider,
            )
            for h_id, (h_ad, h_tur, gelir, gider) in sorted(
                hesap_haritasi.items(),
                key=lambda item: (-(item[1][2] + item[1][3]), item[0]),
            )
        ]

        return RaporEgilimCikti(
            ay=ay,
            onceki_ay=onceki_ay,
            onceki_gelir_kurus=onceki_gelir,
            onceki_gider_kurus=onceki_gider,
            onceki_net_kurus=onceki_gelir - onceki_gider,
            aylik_seri=aylik_seri,
            hesap_akislari=hesap_akislari,
        )


def butce_servisi(
    db: Session = Depends(get_db),
    kullanici: Kullanici = Depends(kullanici_gerekli),
) -> ButceServisi:
    return ButceServisi(db=db, kullanici_id=kullanici.id)
