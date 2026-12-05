import sqlite3
from datetime import datetime

from sqlalchemy import event
from sqlmodel import Session, SQLModel, create_engine

from . import config

engine = create_engine(
    f"sqlite:///{config.DB_PATH}",
    connect_args={"check_same_thread": False},
)


@event.listens_for(engine, "connect")
def _sqlite_pragmas(dbapi_conn, _):
    cur = dbapi_conn.cursor()
    cur.execute("PRAGMA journal_mode=WAL")  # schont die SD-Karte, erlaubt paralleles Lesen
    cur.execute("PRAGMA foreign_keys=ON")
    cur.close()


def init_db() -> None:
    from . import models  # noqa: F401  (registriert die Tabellen)
    from .migrations import migrate
    SQLModel.metadata.create_all(engine)
    migrate(engine)


def get_session():
    with Session(engine) as session:
        yield session


def backup_now() -> str:
    """Konsistente Kopie der Datenbank in DATA_DIR/backups, alte werden gelöscht."""
    target = config.BACKUP_DIR / f"cigarumo-{datetime.now():%Y-%m-%d_%H%M}.db"
    src = sqlite3.connect(config.DB_PATH)
    dst = sqlite3.connect(target)
    with dst:
        src.backup(dst)
    src.close()
    dst.close()
    backups = sorted(config.BACKUP_DIR.glob("cigarumo-*.db"))
    for old in backups[: -config.BACKUP_KEEP]:
        old.unlink(missing_ok=True)
    return target.name
