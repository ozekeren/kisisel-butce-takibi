from collections.abc import Generator

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.ayarlar import ayarlar

baglanti_argumanlari = (
    {"check_same_thread": False}
    if ayarlar.database_url.startswith("sqlite")
    else {}
)

engine = create_engine(ayarlar.database_url, connect_args=baglanti_argumanlari)


@event.listens_for(engine, "connect")
def _sqlite_yabanci_anahtar_ac(dbapi_connection, _connection_record) -> None:
    """SQLite'da FOREIGN KEY ve CASCADE kısıtlarını etkinleştirir."""
    if ayarlar.database_url.startswith("sqlite"):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """SQLAlchemy 2 bildirimsel temel sınıfı."""


def sema_guncelle(baglanti_motoru=engine) -> None:
    """Mevcut SQLite veritabanında eksik kategoriler.aktif sütununu güvenle ekler."""
    with baglanti_motoru.begin() as baglanti:
        sutunlar = {
            satir[1]
            for satir in baglanti.execute(
                text("PRAGMA table_info(kategoriler)")
            ).fetchall()
        }
        if sutunlar and "aktif" not in sutunlar:
            baglanti.execute(
                text(
                    "ALTER TABLE kategoriler ADD COLUMN aktif BOOLEAN NOT NULL DEFAULT 1"
                )
            )


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
