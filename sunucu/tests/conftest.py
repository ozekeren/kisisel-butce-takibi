import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.guvenlik import giris_hiz_sinirlayici, sifre_ozetle, token_olustur
from app.main import app
from app.modeller import Kategori, Kullanici
from app.veritabani import Base, get_db


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _fk_ac(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    TestSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestSession()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session: Session):
    def _override_get_db():
        try:
            yield db_session
        finally:
            pass

    giris_hiz_sinirlayici.sifirla()
    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    giris_hiz_sinirlayici.sifirla()


@pytest.fixture()
def hazir_veriler(db_session: Session):
    """İki normal kullanıcı, bir yönetici ve varsayılan gelir/gider kategorileri oluşturur."""
    admin = Kullanici(
        kullanici_adi="admin",
        sifre_ozeti=sifre_ozetle("Admin123!"),
        rol="yonetici",
    )
    ali = Kullanici(
        kullanici_adi="ali",
        sifre_ozeti=sifre_ozetle("Ali123!"),
        rol="kullanici",
    )
    eren = Kullanici(
        kullanici_adi="eren",
        sifre_ozeti=sifre_ozetle("Eren123!"),
        rol="kullanici",
    )
    db_session.add_all([admin, ali, eren])
    db_session.flush()

    market = Kategori(kullanici_id=None, ad="Market", tur="gider")
    ulasim = Kategori(kullanici_id=None, ad="Ulaşım", tur="gider")
    burs = Kategori(kullanici_id=None, ad="Burs", tur="gelir")
    db_session.add_all([market, ulasim, burs])
    db_session.commit()

    return {
        "admin": admin,
        "ali": ali,
        "eren": eren,
        "admin_baslik": {"Authorization": f"Bearer {token_olustur(admin.id, 'yonetici')}"},
        "ali_baslik": {"Authorization": f"Bearer {token_olustur(ali.id, 'kullanici')}"},
        "eren_baslik": {"Authorization": f"Bearer {token_olustur(eren.id, 'kullanici')}"},
        "market_id": market.id,
        "ulasim_id": ulasim.id,
        "burs_id": burs.id,
    }
