"""Excel-Import und Migration gegen eine eigene, temporäre Datenbank."""
import os
import sqlite3
import tempfile
from pathlib import Path

os.environ.setdefault("DATA_DIR", tempfile.mkdtemp())
os.environ.setdefault("DISABLE_JOBS", "1")

from sqlalchemy import text  # noqa: E402
from sqlmodel import Session, SQLModel, create_engine, select  # noqa: E402

from app import importer, services  # noqa: E402
from app.migrations import migrate  # noqa: E402
from app.models import Cigar, HumidorItem, Meta, SmokeSession, Snapshot  # noqa: E402
from app.scraper.parser import parse_product  # noqa: E402

FIXTURE = (Path(__file__).parent / "fixtures" / "edge_maduro_toro.html").read_text(encoding="utf-8")
TORO = "https://www.cigarworld.de/zigarren/honduras/rocky-patel-the-edge-maduro-toro-90009612_21468"


def fresh_engine(monkeypatch):
    path = Path(tempfile.mkdtemp()) / "t.db"
    eng = create_engine(f"sqlite:///{path}")
    SQLModel.metadata.create_all(eng)
    monkeypatch.setattr(importer, "engine", eng)
    monkeypatch.setattr(services, "engine", eng)
    return eng, path


def test_migration_makes_session_date_optional(monkeypatch):
    eng, path = fresh_engine(monkeypatch)
    # alte Tabelle nachbauen: date NOT NULL, ohne Spalte "occasion"
    with eng.begin() as c:
        c.execute(text("DROP TABLE smokesession"))
        c.execute(text(
            "CREATE TABLE smokesession (id INTEGER PRIMARY KEY, cigar_id INTEGER NOT NULL, date DATE NOT NULL, "
            "duration_min INTEGER, overall INTEGER, notes VARCHAR, created_at DATETIME NOT NULL)"))
        c.execute(text("CREATE INDEX ix_smokesession_cigar_id ON smokesession (cigar_id)"))
        c.execute(text("INSERT INTO smokesession VALUES (1, 1, '2026-12-05', 90, 8, 'alt', '2026-12-05 10:00:00')"))
    migrate(eng)
    migrate(eng)  # idempotent
    con = sqlite3.connect(path)
    cols = {r[1]: r for r in con.execute("PRAGMA table_info(smokesession)")}
    assert cols["date"][3] == 0 and "occasion" in cols and "aroma_kaffee" in cols
    assert con.execute("SELECT notes, overall FROM smokesession").fetchall() == [("alt", 8)]
    con.execute("INSERT INTO smokesession (cigar_id, created_at) VALUES (1, '2026-12-05')")


def test_import_keeps_existing_entry(monkeypatch):
    eng, _ = fresh_engine(monkeypatch)
    # Eigener Eintrag vor dem Import
    with Session(eng) as s:
        mine = services.store_product(s, parse_product(FIXTURE, TORO))
        s.add(SmokeSession(cigar_id=mine.id, overall=9, notes="mein Eintrag"))
        s.commit()
        mine_id, mine_name = mine.id, mine.name

    stats = importer.import_excel_seed()
    assert stats == {"created": 46, "existing": 1, "skipped": False}
    assert importer.import_excel_seed()["skipped"] is True

    with Session(eng) as s:
        assert len(s.exec(select(Cigar)).all()) == 47
        mine = s.get(Cigar, mine_id)
        assert mine.name == mine_name
        sessions = s.exec(select(SmokeSession).where(SmokeSession.cigar_id == mine_id)).all()
        assert [x.notes for x in sessions] == ["mein Eintrag"]
        snaps = s.exec(select(Snapshot).where(Snapshot.cigar_id == mine_id)).all()
        assert sorted(x.source for x in snaps) == ["cigarworld", "excel"]
        excel = next(x for x in snaps if x.source == "excel")
        assert excel.price_single == 8.8 and excel.fetched_at.year == 2024 and excel.aroma_kaffee == 6

        blue = s.exec(select(Cigar).where(Cigar.cw_variant_id == "90006388_16172")).one()
        assert blue.name == "Mustique BLUE Robusto"
        sess = s.exec(select(SmokeSession).where(SmokeSession.cigar_id == blue.id)).one()
        assert sess.date is None and sess.duration_min == 55 and "Domenican" in sess.notes
        assert s.exec(select(HumidorItem).where(HumidorItem.cigar_id == blue.id)).one().quantity == 1

        unlinked = s.exec(select(Cigar).where(Cigar.cw_url.is_(None))).all()
        assert sorted(c.name for c in unlinked) == ["Mustique Amber Robusto", "Rocky Patel Decade Robusto"]

        # "Nicht geraucht" wird Notiz im Humidor statt Session
        churchill = s.exec(select(Cigar).where(Cigar.cw_variant_id == "01700201_8061")).one()
        assert not s.exec(select(SmokeSession).where(SmokeSession.cigar_id == churchill.id)).all()
        assert "Nicht geraucht" in s.exec(select(HumidorItem).where(HumidorItem.cigar_id == churchill.id)).one().note
        assert s.get(Meta, importer.META_KEY)


def test_enrich_renames_series(monkeypatch):
    eng, _ = fresh_engine(monkeypatch)
    importer.import_excel_seed()
    # Abruf der B52 (Excel: "The Edge Maduro B52") mit cigarworld-Daten
    b52 = TORO.replace("toro-90009612_21468", "b52-gordito-90009612_31705")
    html = FIXTURE.replace("Rocky Patel The Edge Maduro Toro", "Rocky Patel The Edge Maduro B52 (Gordito)")
    with Session(eng) as s:
        c = services.store_product(s, parse_product(html, b52))
        s.commit()
        assert c.name == "Rocky Patel The Edge Maduro B52 (Gordito)"
        snaps = s.exec(select(Snapshot).where(Snapshot.cigar_id == c.id)).all()
        assert sorted(x.source for x in snaps) == ["cigarworld", "excel"]
