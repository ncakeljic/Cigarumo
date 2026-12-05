"""REST-API unter /api."""
import datetime as dt
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import update as sa_update
from sqlmodel import Session, delete as sa_delete, func, select

from . import db, services
from .aromas import (AROMA_KEYS, AROMA_LABELS, PROP_KEYS, PROP_LABELS,
                     aroma_fields, aroma_from_row, props_from_row)
from .models import (Brand, Cigar, GameRound, HumidorItem, Review, Series,
                     SmokeSession, Snapshot)
from .scraper.parser import ParseError, normalize_url, url_kind

router = APIRouter(prefix="/api")
SessionDep = Depends(db.get_session)


# ---------------------------------------------------------------- Hilfen

def _latest_snapshot(s: Session, cigar_id: int) -> Optional[Snapshot]:
    return s.exec(
        select(Snapshot).where(Snapshot.cigar_id == cigar_id)
        .order_by(Snapshot.fetched_at.desc(), Snapshot.id.desc())
    ).first()


def _snapshot_dict(snap: Optional[Snapshot]) -> Optional[dict]:
    if not snap:
        return None
    return {
        "fetched_at": snap.fetched_at, "source": snap.source,
        "price_single": snap.price_single, "price_box": snap.price_box,
        "box_size": snap.box_size, "available": snap.available,
        "aroma_count": snap.aroma_count, "rating_value": snap.rating_value,
        "rating_count": snap.rating_count, "smoke_minutes_estimate": snap.smoke_minutes_estimate,
        "aromas": aroma_from_row(snap), "props": props_from_row(snap),
    }


def _price_history(snaps: list[Snapshot]) -> list[dict]:
    """Ein Preis pro Tag (der letzte Abruf des Tages), chronologisch."""
    by_day: dict = {}
    for x in sorted(snaps, key=lambda x: (x.fetched_at, x.id)):
        if x.price_single is not None:
            by_day[x.fetched_at.date()] = {"date": x.fetched_at.date(), "price": x.price_single,
                                           "source": x.source}
    return list(by_day.values())


def _join_collection(s: Session, cigar_id: int) -> None:
    """Geraucht oder gekauft: Zigarre gehört ab jetzt zur Sammlung (nicht mehr nur Wunschliste)."""
    c = s.get(Cigar, cigar_id)
    if c and c.wish_only:
        c.wish_only = False
        s.add(c)


def _session_dict(x: SmokeSession) -> dict:
    d = x.model_dump(exclude={f"aroma_{k}" for k in AROMA_KEYS})
    d["aromas"] = aroma_from_row(x)
    return d


def _cigar_summary(s: Session, c: Cigar) -> dict:
    series = s.get(Series, c.series_id)
    brand = s.get(Brand, series.brand_id) if series else None
    snap = _latest_snapshot(s, c.id)
    stats = s.exec(
        select(func.count(SmokeSession.id), func.avg(SmokeSession.overall), func.max(SmokeSession.date))
        .where(SmokeSession.cigar_id == c.id)
    ).one()
    hum = s.exec(select(HumidorItem).where(HumidorItem.cigar_id == c.id)).first()
    first = s.exec(
        select(Snapshot.price_single).where(Snapshot.cigar_id == c.id, Snapshot.price_single.is_not(None))
        .order_by(Snapshot.fetched_at, Snapshot.id)
    ).first()
    return {
        "id": c.id, "name": c.name, "price_first": first, "brand": brand.name if brand else None,
        "series": series.name if series else None, "series_id": c.series_id, "format": c.format_name,
        "country": c.country, "ring_gauge": c.ring_gauge, "length_cm": c.length_cm,
        "image": f"/images/{c.image_file}" if c.image_file else None,
        "price": snap.price_single if snap else None,
        "available": snap.available if snap else None,
        "aromas": aroma_from_row(snap) if snap else None,
        "strength": snap.prop_staerke if snap else None,
        "sessions": stats[0], "my_rating": round(stats[1], 1) if stats[1] else None,
        "last_smoked": stats[2], "stock": hum.quantity if hum else 0,
        "wish": hum.wish if hum else False, "delisted": c.delisted,
        "linked": bool(c.cw_url), "created_at": c.created_at, "wish_only": bool(c.wish_only),
        "wrapper": c.wrapper_property, "wrapper_country": c.wrapper_country,
        "purchase_price": hum.purchase_price if hum else None,
        "aroma_source": snap.source if snap else None,
        "pending": bool(c.cw_url) and (snap is None or snap.source != "cigarworld"),
    }


# ---------------------------------------------------------------- Allgemein

@router.get("/health")
def health():
    return {"ok": True}


@router.get("/meta")
def meta():
    return {
        "aromas": [{"key": k, "label": AROMA_LABELS[k]} for k in AROMA_KEYS],
        "props": [{"key": k, "label": PROP_LABELS[k]} for k in PROP_KEYS],
        "scale_max": 8,
    }


# ---------------------------------------------------------------- Katalog

@router.get("/catalog/status")
def catalog_status():
    return services.catalog_status()


@router.post("/catalog/refresh")
async def catalog_refresh():
    try:
        return {"entries": await services.refresh_catalog()}
    except Exception as e:
        raise HTTPException(502, f"Katalog konnte nicht geladen werden: {e}")


@router.get("/catalog/search")
def catalog_search(q: str = "", kind: Optional[str] = None):
    return services.search_catalog(q, sampler_only=kind == "sampler")


# ---------------------------------------------------------------- Zigarren

class UrlIn(BaseModel):
    url: str


@router.post("/resolve")
async def resolve(body: UrlIn):
    try:
        return await services.resolve(body.url)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except FileNotFoundError:
        raise HTTPException(404, "Seite bei cigarworld nicht gefunden")


class SamplerImportIn(BaseModel):
    name: str
    url: Optional[str] = None
    price: Optional[float] = None
    items: list[services.SamplerItemIn]


@router.post("/sampler/import")
async def sampler_import(body: SamplerImportIn):
    return {"results": await services.import_sampler(body.name, body.url, body.price, body.items)}


@router.get("/sampler/match")
def sampler_match(q: str, format: Optional[str] = None):
    """Kandidaten für einen frei eingegebenen Zigarrennamen."""
    return services.match_catalog(q, format)


@router.get("/cigars")
def list_cigars(s: Session = SessionDep):
    cigars = s.exec(select(Cigar).order_by(Cigar.name)).all()
    return [_cigar_summary(s, c) for c in cigars]


@router.post("/cigars")
async def add_cigar(body: UrlIn):
    try:
        if url_kind(normalize_url(body.url)) == "sampler":
            raise ValueError("Das ist ein Sampler – bitte über „Hinzufügen“ als Sampler importieren")
        cigar_id = await services.add_or_refresh(body.url)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except FileNotFoundError:
        raise HTTPException(404, "Seite bei cigarworld nicht gefunden")
    except ParseError as e:
        raise HTTPException(502, f"Seite konnte nicht gelesen werden: {e}")
    services.mark_in_collection(cigar_id)
    return {"id": cigar_id}


@router.post("/wishlist")
async def add_to_wishlist(body: UrlIn):
    """Zigarre merken, ohne sie in die Sammlung aufzunehmen (z. B. Empfehlung von Freunden)."""
    try:
        return await services.add_to_wishlist(body.url)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except FileNotFoundError:
        raise HTTPException(404, "Seite bei cigarworld nicht gefunden")
    except ParseError as e:
        raise HTTPException(502, f"Seite konnte nicht gelesen werden: {e}")


@router.get("/cigars/{cigar_id}")
def get_cigar(cigar_id: int, s: Session = SessionDep):
    c = s.get(Cigar, cigar_id)
    if not c:
        raise HTTPException(404, "Zigarre nicht gefunden")
    snaps = s.exec(
        select(Snapshot).where(Snapshot.cigar_id == c.id).order_by(Snapshot.fetched_at)
    ).all()
    reviews = s.exec(
        select(Review).where(Review.cigar_id == c.id).order_by(Review.date.desc())
    ).all()
    sessions = s.exec(
        select(SmokeSession).where(SmokeSession.cigar_id == c.id)
        .order_by(SmokeSession.date.desc().nulls_last(), SmokeSession.id.desc())
    ).all()
    hum = s.exec(select(HumidorItem).where(HumidorItem.cigar_id == c.id)).first()
    data = _cigar_summary(s, c)
    data.update({
        "cigar": c.model_dump(exclude={"facts_json"}),
        "snapshot": _snapshot_dict(snaps[-1] if snaps else None),
        "price_history": _price_history(snaps),
        "reviews": [
            {**r.model_dump(exclude={f"aroma_{k}" for k in AROMA_KEYS}), "aromas": aroma_from_row(r)}
            for r in reviews
        ],
        "smoke_sessions": [_session_dict(x) for x in sessions],
        "humidor": hum.model_dump() if hum else None,
    })
    return data


@router.post("/cigars/{cigar_id}/link")
async def link_cigar(cigar_id: int, body: UrlIn):
    try:
        await services.link_cigar(cigar_id, body.url)
    except LookupError as e:
        raise HTTPException(404, str(e))
    except ValueError as e:
        raise HTTPException(400, str(e))
    except FileNotFoundError:
        raise HTTPException(404, "Seite bei cigarworld nicht gefunden")
    except ParseError as e:
        raise HTTPException(502, f"Seite konnte nicht gelesen werden: {e}")
    return {"ok": True}


@router.post("/cigars/{cigar_id}/refresh")
async def refresh_cigar(cigar_id: int):
    try:
        await services.refresh_cigar(cigar_id)
    except LookupError as e:
        raise HTTPException(404, str(e))
    except FileNotFoundError:
        raise HTTPException(410, "Zigarre ist bei cigarworld nicht mehr gelistet")
    return {"ok": True}


@router.delete("/cigars/{cigar_id}")
def delete_cigar(cigar_id: int, s: Session = SessionDep):
    c = s.get(Cigar, cigar_id)
    if not c:
        raise HTTPException(404, "Zigarre nicht gefunden")
    for model in (Snapshot, Review, SmokeSession, HumidorItem):
        s.exec(sa_delete(model).where(model.cigar_id == cigar_id))
    # Spielrunden bleiben erhalten (mit Name), nur die Verknüpfung entfällt
    s.exec(sa_update(GameRound).where(GameRound.cigar_id == cigar_id).values(cigar_id=None))
    s.exec(sa_delete(Cigar).where(Cigar.id == cigar_id))
    s.commit()
    return {"ok": True}


# ---------------------------------------------------------------- Sessions

class SessionIn(BaseModel):
    date: Optional[dt.date] = None
    duration_min: Optional[int] = None
    overall: Optional[int] = None
    strength: Optional[int] = None
    burn: Optional[int] = None
    draw: Optional[int] = None
    drink: Optional[str] = None
    occasion: Optional[str] = None
    notes: Optional[str] = None
    aromas: Optional[dict[str, int]] = None
    take_from_humidor: bool = False  # beim Anlegen 1 Stück aus dem Humidor nehmen


def _apply_session(x: SmokeSession, body: SessionIn) -> None:
    for k, v in body.model_dump(exclude={"aromas", "take_from_humidor"}).items():
        setattr(x, k, v)
    for k, v in aroma_fields(body.aromas).items():
        setattr(x, k, v)


@router.post("/cigars/{cigar_id}/sessions")
def add_session(cigar_id: int, body: SessionIn, s: Session = SessionDep):
    if not s.get(Cigar, cigar_id):
        raise HTTPException(404, "Zigarre nicht gefunden")
    x = SmokeSession(cigar_id=cigar_id)
    _apply_session(x, body)
    s.add(x)
    _join_collection(s, cigar_id)
    if body.take_from_humidor:
        hum = s.exec(select(HumidorItem).where(HumidorItem.cigar_id == cigar_id)).first()
        if hum and hum.quantity > 0:
            hum.quantity -= 1
            s.add(hum)
    s.commit()
    s.refresh(x)
    return _session_dict(x)


@router.put("/sessions/{session_id}")
def update_session(session_id: int, body: SessionIn, s: Session = SessionDep):
    x = s.get(SmokeSession, session_id)
    if not x:
        raise HTTPException(404, "Session nicht gefunden")
    _apply_session(x, body)
    s.add(x)
    s.commit()
    s.refresh(x)
    return _session_dict(x)


@router.delete("/sessions/{session_id}")
def delete_session(session_id: int, s: Session = SessionDep):
    x = s.get(SmokeSession, session_id)
    if not x:
        raise HTTPException(404, "Session nicht gefunden")
    s.delete(x)
    s.commit()
    return {"ok": True}


# ---------------------------------------------------------------- Humidor

class HumidorIn(BaseModel):
    quantity: int = 0
    wish: bool = False
    purchase_price: Optional[float] = None
    purchase_date: Optional[dt.date] = None
    shop: Optional[str] = None
    note: Optional[str] = None


@router.put("/cigars/{cigar_id}/humidor")
def set_humidor(cigar_id: int, body: HumidorIn, s: Session = SessionDep):
    if not s.get(Cigar, cigar_id):
        raise HTTPException(404, "Zigarre nicht gefunden")
    hum = s.exec(select(HumidorItem).where(HumidorItem.cigar_id == cigar_id)).first()
    hum = hum or HumidorItem(cigar_id=cigar_id)
    for k, v in body.model_dump(exclude_unset=True).items():  # nur mitgeschickte Felder ändern
        setattr(hum, k, v)
    s.add(hum)
    if hum.quantity > 0:
        _join_collection(s, cigar_id)
    s.commit()
    s.refresh(hum)
    return hum.model_dump()


# ---------------------------------------------------------------- Backup

@router.post("/backup")
def make_backup():
    return {"file": db.backup_now()}


@router.get("/backup/latest")
def download_backup():
    name = db.backup_now()
    from .config import BACKUP_DIR
    return FileResponse(BACKUP_DIR / name, filename=name, media_type="application/octet-stream")
