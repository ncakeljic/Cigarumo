"""Einmaliger Import der ursprünglichen Excel-Tabelle (app/seed/excel_seed.json).

- läuft beim Start genau einmal (Merker in der Tabelle meta)
- bestehende Einträge werden NICHT verändert: Gibt es eine Zigarre schon, bekommt sie nur den
  historischen Excel-Preis (01.01.2024) als zusätzlichen Punkt im Preisverlauf
- Fakten, Bilder und aktuelle Preise holt danach der Hintergrund-Abgleich von cigarworld
"""
import datetime as dt
import json
import logging
import re
from pathlib import Path

from sqlmodel import Session, func, select

from .aromas import aroma_fields
from .db import engine
from .models import Brand, Cigar, HumidorItem, Meta, Series, SmokeSession, Snapshot
from .scraper.parser import VARIANT_RE

log = logging.getLogger("cigarumo")
SEED_FILE = Path(__file__).parent / "seed" / "excel_seed.json"
META_KEY = "excel_import_v1"
NOT_SMOKED = re.compile(r"nicht geraucht|keine geraucht", re.IGNORECASE)


def _brand(s: Session, name: str) -> Brand:
    b = s.exec(select(Brand).where(func.lower(Brand.name) == name.lower())).first()
    if not b:
        b = Brand(name=name)
        s.add(b)
        s.flush()
    return b


def _series(s: Session, brand: Brand, name: str, cw_series_id: str | None) -> Series:
    if cw_series_id:
        found = s.exec(select(Series).where(Series.cw_series_id == cw_series_id)).first()
        if found:
            return found
    else:
        found = s.exec(
            select(Series).where(Series.brand_id == brand.id, Series.name == name, Series.cw_series_id.is_(None))
        ).first()
        if found:
            return found
    x = Series(brand_id=brand.id, name=name, cw_series_id=cw_series_id)
    s.add(x)
    s.flush()
    return x


def import_excel_seed(seed_file: Path = SEED_FILE) -> dict:
    stats = {"created": 0, "existing": 0, "skipped": False}
    if not seed_file.exists():
        stats["skipped"] = True
        return stats
    with Session(engine) as s:
        if s.get(Meta, META_KEY):
            stats["skipped"] = True
            return stats
        data = json.loads(seed_file.read_text(encoding="utf-8"))
        price_date = dt.datetime.fromisoformat(data["price_date"])

        for row in data["cigars"]:
            series_id = variant_id = None
            if row.get("url"):
                m = VARIANT_RE.search(row["url"])
                series_id, variant_id = m.group(1), f"{m.group(1)}_{m.group(2)}"

            excel_snapshot = Snapshot(
                fetched_at=price_date, source="excel", price_single=row.get("price"),
                **aroma_fields(row.get("aromas")), cigar_id=0,
            )

            existing = variant_id and s.exec(select(Cigar).where(Cigar.cw_variant_id == variant_id)).first()
            if existing:
                # Eintrag gibt es schon (z. B. selbst angelegt): nur den historischen Preis ergänzen
                has_excel = s.exec(
                    select(Snapshot).where(Snapshot.cigar_id == existing.id, Snapshot.source == "excel")
                ).first()
                if not has_excel:
                    excel_snapshot.cigar_id = existing.id
                    s.add(excel_snapshot)
                stats["existing"] += 1
                continue

            brand = _brand(s, row["brand"])
            series = _series(s, brand, row.get("series") or row["brand"], series_id)
            name = " ".join(x for x in (row["brand"], row.get("series"), row.get("format")) if x)
            cigar = Cigar(
                series_id=series.id, name=name, format_name=row.get("format"),
                cw_variant_id=variant_id, cw_url=row.get("url"),
                ring_gauge=row.get("ring_gauge"), length_cm=row.get("length_cm"),
            )
            s.add(cigar)
            s.flush()
            excel_snapshot.cigar_id = cigar.id
            s.add(excel_snapshot)

            comment = row.get("comment")
            if comment and NOT_SMOKED.search(comment):
                note = comment
                if row.get("smoke_minutes"):
                    note += f" (Rauchdauer laut Excel: {row['smoke_minutes']} min)"
            else:
                note = None
                if comment or row.get("smoke_minutes"):
                    s.add(SmokeSession(cigar_id=cigar.id, date=None,
                                       duration_min=row.get("smoke_minutes"), notes=comment))
            if row.get("quantity") or note:
                s.add(HumidorItem(cigar_id=cigar.id, quantity=row.get("quantity") or 0, note=note))
            stats["created"] += 1

        s.add(Meta(key=META_KEY, value=dt.datetime.now().isoformat(timespec="seconds")))
        s.commit()
    log.info("Excel-Import: %s neu, %s schon vorhanden", stats["created"], stats["existing"])
    return stats
