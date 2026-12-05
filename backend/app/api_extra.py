"""Weitere API-Bereiche: ähnliche Zigarren, Aroma-Spiel, Einstellungen, Status, Komplett-Backup, Jobs."""
import asyncio
import datetime as dt
import json
import shutil
import tempfile
import zipfile
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel
from sqlmodel import Session, func, select
from starlette.background import BackgroundTask

from . import config, db, services
from .aromas import AROMA_KEYS, aroma_fields, aroma_from_row
from .models import (Brand, CatalogEntry, Cigar, GameRound, HumidorItem, Meta,
                     Review, Series, SmokeSession, Snapshot)

router = APIRouter(prefix="/api")
SessionDep = Depends(db.get_session)


def _profile(s: Session, cigar_id: int) -> tuple[Optional[dict], Optional[int], Optional[str]]:
    """Aromaprofil, Stärke und Quelle aus dem neuesten Snapshot mit Aromen."""
    snaps = s.exec(
        select(Snapshot).where(Snapshot.cigar_id == cigar_id)
        .order_by(Snapshot.fetched_at.desc(), Snapshot.id.desc())
    ).all()
    for snap in snaps:
        a = aroma_from_row(snap)
        if a and all(v is not None for v in a.values()):
            return a, snap.prop_staerke, snap.source
    return None, None, None


# ---------------------------------------------------------------- Ähnliche Zigarren

def similarity(a: dict, b: dict, sa: Optional[int] = None, sb: Optional[int] = None) -> float:
    """0..1 – mittlere Abweichung der 12 Aromen (Skala 0-8), Stärke fließt mit 25 % ein."""
    mad = sum(abs(a[k] - b[k]) for k in AROMA_KEYS) / len(AROMA_KEYS)
    sim = 1 - mad / 8
    if sa is not None and sb is not None:
        sim = 0.75 * sim + 0.25 * (1 - abs(sa - sb) / 8)
    return max(0.0, sim)


@router.get("/cigars/{cigar_id}/similar")
def similar(cigar_id: int, limit: int = 6, s: Session = SessionDep):
    me, my_strength, _ = _profile(s, cigar_id)
    if not me:
        return []
    out = []
    for c in s.exec(select(Cigar).where(Cigar.id != cigar_id)).all():
        prof, strength, _ = _profile(s, c.id)
        if not prof:
            continue
        sim = similarity(me, prof, my_strength, strength)
        common = sorted(AROMA_KEYS, key=lambda k: abs(me[k] - prof[k]) - (me[k] + prof[k]) / 16)[:3]
        out.append({"id": c.id, "name": c.name, "format": c.format_name,
                    "image": f"/images/{c.image_file}" if c.image_file else None,
                    "similarity": round(sim * 100), "aromas": prof, "shared": common})
    out.sort(key=lambda x: -x["similarity"])
    return out[:limit]


# ---------------------------------------------------------------- Aroma-Spiel

# Zigarren von cigarworld, die nicht in der Sammlung sind: Vergleichswerte kurz im Speicher halten
_remote_cache: dict[str, dict] = {}


@router.get("/game/candidates")
def game_candidates(s: Session = SessionDep):
    """Zigarren der Sammlung mit vollständigem Aromaprofil – ohne die Werte zu verraten."""
    out = []
    for c in s.exec(select(Cigar).order_by(Cigar.name)).all():
        prof, _, source = _profile(s, c.id)
        if prof:
            played = s.exec(select(func.count(GameRound.id)).where(GameRound.cigar_id == c.id)).one()
            out.append({"id": c.id, "name": c.name, "format": c.format_name,
                        "image": f"/images/{c.image_file}" if c.image_file else None,
                        "source": source, "played": played})
    return out


class RemoteIn(BaseModel):
    url: str


@router.post("/game/remote")
async def game_remote(body: RemoteIn, s: Session = SessionDep):
    """Beliebige Zigarre von cigarworld zum Spielen vorbereiten, ohne sie in die Sammlung aufzunehmen."""
    from .scraper import client
    from .scraper.parser import ParseError, ids_from_url, normalize_url, parse_product, url_kind
    try:
        url = normalize_url(body.url)
        if url_kind(url) != "variant":
            raise ValueError("Bitte ein einzelnes Format wählen (keine Serie, kein Sampler)")
        _, variant_id = ids_from_url(url)
    except ValueError as e:
        raise HTTPException(400, str(e))
    # Schon in der Sammlung? Dann normal spielen
    existing = s.exec(select(Cigar).where(Cigar.cw_variant_id == variant_id)).first()
    if existing and _profile(s, existing.id)[0]:
        return {"kind": "collection", "id": existing.id, "name": existing.name,
                "image": f"/images/{existing.image_file}" if existing.image_file else None}
    try:
        p = parse_product(await client.fetch(url), url)
    except FileNotFoundError:
        raise HTTPException(404, "Seite bei cigarworld nicht gefunden")
    except ParseError as e:
        raise HTTPException(502, f"Seite konnte nicht gelesen werden: {e}")
    if not p.aromas:
        raise HTTPException(422, "Für diese Zigarre gibt es bei cigarworld (noch) kein Aromaprofil")
    _remote_cache[variant_id] = {"name": p.name, "url": url, "aromas": p.aromas, "image": p.image_url,
                                 "count": p.aroma_count}
    played = s.exec(select(func.count(GameRound.id)).where(GameRound.cw_variant_id == variant_id)).one()
    return {"kind": "remote", "key": variant_id, "name": p.name, "image": p.image_url, "url": url,
            "played": played}


class GuessIn(BaseModel):
    aromas: dict[str, int]


def _score_round(s: Session, truth: dict, source: str, guess_in: dict, prev_filter, round_fields: dict) -> dict:
    guess = {k: max(0, min(8, int(guess_in.get(k, 0)))) for k in AROMA_KEYS}
    diffs = {k: guess[k] - truth[k] for k in AROMA_KEYS}
    mad = sum(abs(v) for v in diffs.values()) / len(AROMA_KEYS)
    score = round(max(0.0, 1 - mad / 4) * 100)  # 0 Abweichung = 100, Ø 4 Punkte daneben = 0
    best = s.exec(select(func.max(GameRound.score)).where(prev_filter)).one()
    s.add(GameRound(score=score, truth_json=json.dumps(truth), **round_fields, **aroma_fields(guess)))
    s.commit()
    return {"truth": truth, "source": source, "guess": guess, "diffs": diffs, "score": score,
            "hits": [k for k, v in diffs.items() if abs(v) <= 1], "previous_best": best,
            "dominant": sorted(AROMA_KEYS, key=lambda k: -truth[k])[:3]}


@router.post("/game/{cigar_id}/guess")
def game_guess(cigar_id: int, body: GuessIn, s: Session = SessionDep):
    truth, _, source = _profile(s, cigar_id)
    if not truth:
        raise HTTPException(404, "Für diese Zigarre gibt es kein Aromaprofil")
    c = s.get(Cigar, cigar_id)
    return _score_round(s, truth, source, body.aromas, GameRound.cigar_id == cigar_id,
                        {"cigar_id": cigar_id, "cw_variant_id": c.cw_variant_id, "name": c.name})


@router.post("/game/remote/{variant_id}/guess")
def game_remote_guess(variant_id: str, body: GuessIn, s: Session = SessionDep):
    info = _remote_cache.get(variant_id)
    if not info:
        raise HTTPException(410, "Bitte die Zigarre neu laden (Server wurde neu gestartet)")
    return _score_round(s, info["aromas"], "cigarworld", body.aromas, GameRound.cw_variant_id == variant_id,
                        {"cw_variant_id": variant_id, "name": info["name"]})


@router.get("/game/stats")
def game_stats(s: Session = SessionDep):
    rounds = s.exec(select(GameRound).order_by(GameRound.played_at.desc(), GameRound.id.desc())).all()
    if not rounds:
        return {"rounds": 0, "avg": None, "best": None, "recent": [], "per_aroma": {}}
    names = {c.id: c.name for c in s.exec(select(Cigar)).all()}

    def truth_of(r):
        if r.truth_json:
            return json.loads(r.truth_json)
        return _profile(s, r.cigar_id)[0] if r.cigar_id else None

    truths = {r.id: truth_of(r) for r in rounds}
    per_aroma = {}  # positiv = Du überschätzt dieses Aroma
    for k in AROMA_KEYS:
        vals = [getattr(r, f"aroma_{k}") - truths[r.id][k]
                for r in rounds if truths.get(r.id) and getattr(r, f"aroma_{k}") is not None]
        per_aroma[k] = round(sum(vals) / len(vals), 1) if vals else None
    return {
        "rounds": len(rounds),
        "avg": round(sum(r.score for r in rounds) / len(rounds)),
        "best": max(r.score for r in rounds),
        "recent": [{"cigar_id": r.cigar_id, "name": r.name or names.get(r.cigar_id), "score": r.score,
                    "remote": r.cigar_id is None, "played_at": r.played_at} for r in rounds[:10]],
        "per_aroma": per_aroma,
    }


# ---------------------------------------------------------------- Humidor-Statistik

def _price_info(s: Session, cigar_id: int) -> tuple[Optional[float], Optional[str]]:
    """Neuester bekannter Preis und seine Herkunft ('cigarworld' oder 'excel')."""
    snap = s.exec(
        select(Snapshot).where(Snapshot.cigar_id == cigar_id, Snapshot.price_single.is_not(None))
        .order_by(Snapshot.fetched_at.desc(), Snapshot.id.desc())
    ).first()
    return (snap.price_single, snap.source) if snap else (None, None)


def _strength_bucket(v: Optional[int]) -> Optional[str]:
    return None if v is None else "mild" if v <= 3 else "mittel" if v <= 5 else "kräftig"


def _price_bucket(v: Optional[float]) -> Optional[str]:
    if v is None:
        return None
    return "unter 5 €" if v < 5 else "5–10 €" if v < 10 else "10–15 €" if v < 15 else "ab 15 €"


UNKNOWN = "unbekannt"


def _distribution(rows: list[dict], key, split: bool = False, order: list[str] | None = None) -> list[dict]:
    """Anteile nach Stückzahl. Fehlende Angaben landen als 'unbekannt' am Ende.
    split=True: Werte wie 'Honduras, Nicaragua' werden auf die Länder gleichmäßig verteilt."""
    counts: dict[str, float] = {}
    total = sum(r["qty"] for r in rows)
    for r in rows:
        raw = key(r)
        parts = [p.strip() for p in raw.split(",") if p.strip()] if (split and raw) else ([raw] if raw else [])
        if not parts:
            counts[UNKNOWN] = counts.get(UNKNOWN, 0) + r["qty"]
            continue
        for p in parts:
            counts[p] = counts.get(p, 0) + r["qty"] / len(parts)
    items = sorted(counts.items(), key=lambda x: (x[0] == UNKNOWN, -x[1]))
    if order:
        items = sorted(items, key=lambda x: order.index(x[0]) if x[0] in order else len(order))
    return [{"label": k, "pieces": round(v, 1), "share": round(100 * v / total, 1) if total else 0}
            for k, v in items]


@router.get("/stats/humidor")
def humidor_stats(s: Session = SessionDep):
    items = s.exec(select(HumidorItem).where(HumidorItem.quantity > 0)).all()
    wish = s.exec(select(func.count(HumidorItem.id)).where(HumidorItem.wish == True)).one()  # noqa: E712
    rows = []
    for h in items:
        c = s.get(Cigar, h.cigar_id)
        if not c:
            continue
        series = s.get(Series, c.series_id)
        brand = s.get(Brand, series.brand_id) if series else None
        price, price_source = _price_info(s, c.id)
        prof, strength, _ = _profile(s, c.id)
        rows.append({"cigar": c, "qty": h.quantity, "price": price, "price_source": price_source,
                     "paid": h.purchase_price, "strength": strength, "brand": brand.name if brand else None})

    pieces = sum(r["qty"] for r in rows)
    priced = [r for r in rows if r["price"] is not None]
    value = sum(r["qty"] * r["price"] for r in priced)
    paid_known = [r for r in rows if r["paid"] is not None]
    no_price = [{"id": r["cigar"].id, "name": r["cigar"].name, "qty": r["qty"]} for r in rows if r["price"] is None]
    old_price = [{"id": r["cigar"].id, "name": r["cigar"].name} for r in rows if r["price_source"] == "excel"]
    not_linked = [{"id": r["cigar"].id, "name": r["cigar"].name} for r in rows if not r["cigar"].cw_url]
    top = sorted(priced, key=lambda r: -r["qty"] * r["price"])[:5]

    c = lambda r: r["cigar"]  # noqa: E731
    return {
        "pieces": pieces,
        "kinds": len(rows),
        "wish": wish,
        "value": round(value, 2),
        "value_pieces": sum(r["qty"] for r in priced),  # wie viele Stück im Wert stecken
        "avg_price": round(value / sum(r["qty"] for r in priced), 2) if priced else None,
        "paid": round(sum(r["qty"] * r["paid"] for r in paid_known), 2) if paid_known else None,
        "paid_pieces": sum(r["qty"] for r in paid_known),
        "top": [{"id": c(r).id, "name": c(r).name, "qty": r["qty"], "value": round(r["qty"] * r["price"], 2)}
                for r in top],
        "issues": {"no_price": no_price, "old_price": old_price, "not_linked": not_linked},
        "distributions": [
            {"key": "country", "label": "Herkunftsland", "items": _distribution(rows, lambda r: c(r).country)},
            {"key": "wrapper_property", "label": "Deckblatt-Art", "items": _distribution(rows, lambda r: c(r).wrapper_property)},
            {"key": "wrapper_variety", "label": "Deckblatt-Sorte", "items": _distribution(rows, lambda r: c(r).wrapper_variety)},
            {"key": "wrapper_country", "label": "Deckblatt-Land", "items": _distribution(rows, lambda r: c(r).wrapper_country, split=True)},
            {"key": "binder_country", "label": "Umblatt-Land", "items": _distribution(rows, lambda r: c(r).binder_country, split=True)},
            {"key": "filler_country", "label": "Einlage-Länder", "items": _distribution(rows, lambda r: c(r).filler_country, split=True)},
            {"key": "strength", "label": "Stärke", "items": _distribution(rows, lambda r: _strength_bucket(r["strength"]), order=["mild", "mittel", "kräftig", UNKNOWN])},
            {"key": "format", "label": "Format", "items": _distribution(rows, lambda r: c(r).format_name)},
            {"key": "manufacture", "label": "Herstellungsart", "items": _distribution(rows, lambda r: c(r).manufacture)},
            {"key": "price", "label": "Preisklasse (Stückpreis)", "items": _distribution(rows, lambda r: _price_bucket(r["price"]), order=["unter 5 €", "5–10 €", "10–15 €", "ab 15 €", UNKNOWN])},
            {"key": "brand", "label": "Marke", "items": _distribution(rows, lambda r: r["brand"])},
        ],
    }


# ---------------------------------------------------------------- Einstellungen

DEFAULT_SETTINGS = {"theme": "system", "preview": "dynamic", "take_from_humidor": True}


@router.get("/settings")
def get_settings(s: Session = SessionDep):
    out = dict(DEFAULT_SETTINGS)
    for m in s.exec(select(Meta).where(Meta.key.startswith("setting."))).all():
        out[m.key[8:]] = json.loads(m.value)
    return out


@router.put("/settings")
def put_settings(body: dict, s: Session = SessionDep):
    for k, v in body.items():
        if k in DEFAULT_SETTINGS:
            s.merge(Meta(key=f"setting.{k}", value=json.dumps(v)))
    s.commit()
    return get_settings(s)


# ---------------------------------------------------------------- Status

@router.get("/status")
def status(s: Session = SessionDep):
    def meta(key):
        m = s.get(Meta, key)
        return m.value if m else None

    count = lambda model: s.exec(select(func.count()).select_from(model)).one()  # noqa: E731
    backups = sorted(config.BACKUP_DIR.glob("cigarumo-*.db"))
    hum = s.exec(select(HumidorItem)).all()
    pending = len(services_pending(s))
    return {
        "counts": {
            "cigars": count(Cigar), "brands": count(Brand), "series": count(Series),
            "snapshots": count(Snapshot), "reviews": count(Review), "sessions": count(SmokeSession),
            "humidor": sum(h.quantity for h in hum), "catalog": count(CatalogEntry),
            "game_rounds": count(GameRound),
        },
        "catalog_updated": meta("catalog_updated"),
        "prices_last_run": meta("prices_last_run"),
        "prices_last_result": meta("prices_last_result"),
        "excel_import": meta("excel_import_v1"),
        "last_error": meta("last_error"),
        "pending": pending,
        "last_backup": backups[-1].name if backups else None,
        "backups": len(backups),
        "db_size_kb": round(config.DB_PATH.stat().st_size / 1024) if config.DB_PATH.exists() else 0,
        "images": len(list(config.IMAGE_DIR.glob("*"))),
        "version": _version(),
    }


def services_pending(s: Session) -> list[int]:
    fetched = select(Snapshot.cigar_id).where(Snapshot.source == "cigarworld")
    return s.exec(select(Cigar.id).where(Cigar.cw_url.is_not(None), Cigar.id.not_in(fetched))).all()


def _version() -> Optional[str]:
    f = config.SOURCE_DIR / "VERSION"
    return f.read_text().strip() if f.exists() else None


# ---------------------------------------------------------------- Jobs

_running: dict[str, bool] = {}


def _start(name: str, coro) -> dict:
    if _running.get(name):
        return {"started": False, "message": "läuft bereits"}
    _running[name] = True

    async def run():
        try:
            await coro
        except Exception as e:
            services.remember_error(f"{name}: {e}")
        finally:
            _running[name] = False

    asyncio.create_task(run())
    return {"started": True}


@router.post("/jobs/{name}")
async def start_job(name: str):
    jobs = {"prices": services.refresh_all, "catalog": services.refresh_catalog,
            "enrich": services.enrich_missing}
    if name == "backup":
        return {"file": db.backup_now()}
    if name not in jobs:
        raise HTTPException(404, "Unbekannter Job")
    return _start(name, jobs[name]())


@router.get("/jobs")
def jobs_running():
    return {k: v for k, v in _running.items() if v}


# ---------------------------------------------------------------- Komplett-Backup

SOURCE_SKIP = {".git", "node_modules", "build", ".svelte-kit", "__pycache__", ".pytest_cache",
               ".venv", "data", "cigarumo-data"}


def _stand_md(s: Session) -> str:
    st = status(s)
    c = st["counts"]
    return f"""# Stand des Exports

- Exportiert am: {dt.datetime.now():%d.%m.%Y %H:%M}
- Version: {st['version'] or 'unbekannt'}
- Zigarren: {c['cigars']} · Marken: {c['brands']} · Serien: {c['series']}
- Sessions: {c['sessions']} · Humidor: {c['humidor']} Stück · Spielrunden: {c['game_rounds']}
- Preis-/Datenabrufe (Snapshots): {c['snapshots']} · Rezensionen: {c['reviews']}
- Suchindex: {c['catalog']} Formate, Stand {st['catalog_updated'] or 'noch nie'}
- Letzter Preisabgleich: {st['prices_last_run'] or 'noch keiner'}{f" ({st['prices_last_result']})" if st['prices_last_result'] else ''}

## Inhalt dieses Archivs

- `PROJECT.md` – vollständige Beschreibung von Funktion, Architektur, Datenmodell und Weiterentwicklung
- `data/cigarumo.db` – SQLite-Datenbank (konsistente Kopie)
- `data/images/` – Zigarrenbilder
- `source/` – kompletter Quellcode (Backend, Frontend, Docker, Deploy-Skripte)

## Wiederherstellen

1. `source/` als Projektordner verwenden (z. B. in ein neues Git-Repository legen).
2. `data/` auf dem Pi nach `~/cigarumo-data/` kopieren (Container vorher stoppen).
3. `docker compose up -d --build` im Projektordner.
"""


@router.get("/backup/full")
def full_backup(s: Session = SessionDep):
    db_copy = config.BACKUP_DIR / db.backup_now()
    tmp = Path(tempfile.mkdtemp())
    name = f"cigarumo-komplett-{dt.datetime.now():%Y-%m-%d_%H%M}.zip"
    archive = tmp / name
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(db_copy, "data/cigarumo.db")
        for img in config.IMAGE_DIR.glob("*"):
            if img.is_file():
                z.write(img, f"data/images/{img.name}")
        project_md = config.SOURCE_DIR / "docs" / "PROJECT.md"
        if project_md.exists():
            z.write(project_md, "PROJECT.md")
        z.writestr("STAND.md", _stand_md(s))
        if config.SOURCE_DIR.exists():
            for f in sorted(config.SOURCE_DIR.rglob("*")):
                rel = f.relative_to(config.SOURCE_DIR)
                if f.is_file() and not (set(rel.parts) & SOURCE_SKIP) and f.suffix not in (".db", ".zip"):
                    z.write(f, f"source/{rel.as_posix()}")
    return FileResponse(archive, filename=name, media_type="application/zip",
                        background=BackgroundTask(shutil.rmtree, tmp, ignore_errors=True))


@router.get("/project-description", response_class=PlainTextResponse)
def project_description():
    """Die Projektbeschreibung (docs/PROJECT.md) als Text."""
    f = config.SOURCE_DIR / "docs" / "PROJECT.md"
    if not f.exists():
        raise HTTPException(404, "docs/PROJECT.md nicht gefunden")
    return f.read_text(encoding="utf-8")
