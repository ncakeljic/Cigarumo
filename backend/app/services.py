"""Geschäftslogik: Zigarren anlegen/aktualisieren, Katalog pflegen."""
import datetime as dt
import json
import re
import logging
from datetime import datetime, timedelta

from pydantic import BaseModel
from sqlmodel import Session, delete, select

from . import config
from .aromas import aroma_fields, prop_fields
from .db import engine
from .models import (Brand, CatalogEntry, Cigar, HumidorItem, Meta, Review,
                     SamplerImport, Series, Snapshot)
from .scraper import client
from .scraper.parser import (ParsedProduct, ids_from_url, normalize_url, parse_product,
                             parse_sampler, parse_series_variants, parse_sitemap,
                             url_kind)

log = logging.getLogger("cigarumo")
SERIES_ID_RE = re.compile(r"-(\d+)$")

CIGAR_FIELDS = [
    "country", "sku", "mpn", "since", "manufacture", "length_cm", "length_in",
    "ring_gauge", "diameter_cm", "wrapper_country", "wrapper_variety",
    "wrapper_property", "binder_country", "binder_variety", "binder_property",
    "filler_country", "filler_variety", "filler_property", "tabacalera",
    "boxpressed", "flavored", "image_url",
]


def _get_or_create_brand(s: Session, p: ParsedProduct) -> Brand:
    brand = s.exec(select(Brand).where(Brand.name == p.brand)).first()
    if not brand:
        brand = Brand(name=p.brand, cw_path=p.brand_path)
        s.add(brand)
        s.flush()
    return brand


def _get_or_create_series(s: Session, p: ParsedProduct, brand: Brand) -> Series:
    series = s.exec(select(Series).where(Series.cw_series_id == p.series_cw_id)).first()
    if not series:
        series = Series(brand_id=brand.id, name=p.series, cw_series_id=p.series_cw_id,
                        cw_path=p.series_path)
    # Namen und Marke immer auf den cigarworld-Stand bringen (z. B. nach dem Excel-Import)
    series.name, series.brand_id, series.cw_path = p.series, brand.id, p.series_path
    s.add(series)
    s.flush()
    return series


def _cleanup_orphans(s: Session) -> None:
    used_series = select(Cigar.series_id)
    for x in s.exec(select(Series).where(Series.id.not_in(used_series))).all():
        s.delete(x)
    s.flush()
    used_brands = select(Series.brand_id)
    for b in s.exec(select(Brand).where(Brand.id.not_in(used_brands))).all():
        s.delete(b)


def store_product(s: Session, p: ParsedProduct) -> Cigar:
    """Legt Marke/Serie/Zigarre an oder aktualisiert sie, speichert einen Snapshot."""
    brand = _get_or_create_brand(s, p)
    series = _get_or_create_series(s, p, brand)
    cigar = s.exec(select(Cigar).where(Cigar.cw_variant_id == p.variant_id)).first()
    if not cigar:
        cigar = Cigar(series_id=series.id, name=p.name, cw_variant_id=p.variant_id)
    cigar.series_id = series.id
    cigar.name, cigar.format_name, cigar.cw_url = p.name, p.format_name, p.url
    for f in CIGAR_FIELDS:
        setattr(cigar, f, getattr(p, f))
    cigar.facts_json = json.dumps(p.facts, ensure_ascii=False)
    cigar.delisted = False
    s.add(cigar)
    s.flush()

    s.add(Snapshot(
        cigar_id=cigar.id, price_single=p.price_single, price_box=p.price_box,
        box_size=p.box_size, available=p.available, aroma_count=p.aroma_count,
        rating_value=p.rating_value, rating_count=p.rating_count,
        smoke_minutes_estimate=p.smoke_minutes_estimate,
        **aroma_fields(p.aromas), **prop_fields(p.props),
    ))
    for r in p.reviews:
        existing = s.exec(select(Review).where(Review.cw_review_id == r.cw_review_id)).first()
        if existing:
            continue
        s.add(Review(
            cigar_id=cigar.id, cw_review_id=r.cw_review_id, author=r.author, date=r.date,
            text=r.text, price_value=r.price_value, quality=r.quality, strength=r.strength,
            **aroma_fields(r.aromas),
        ))
    s.flush()
    _cleanup_orphans(s)
    return cigar


async def _download_image(cigar: Cigar) -> None:
    if not cigar.image_url or cigar.image_file:
        return
    try:
        data = await client.fetch(cigar.image_url, binary=True)
    except Exception as e:  # Bild ist nett, aber nicht wichtig
        log.warning("Bild konnte nicht geladen werden: %s", e)
        return
    name = f"{cigar.cw_variant_id}.jpg"
    (config.IMAGE_DIR / name).write_bytes(data)
    cigar.image_file = name


async def resolve(url: str) -> dict:
    """Prüft eine eingegebene Adresse. Serien liefern die Formate zur Auswahl."""
    url = normalize_url(url)
    kind = url_kind(url)
    if kind == "series":
        html = await client.fetch(url)
        series_id = SERIES_ID_RE.search(url).group(1)
        return {"kind": "series", "url": url, "variants": parse_series_variants(html, series_id)}
    if kind == "sampler":
        html = await client.fetch(url)
        parsed = parse_sampler(html, url)
        if not parsed["items"]:
            raise ValueError("In der Beschreibung dieses Samplers sind keine Zigarren aufgelistet")
        return {"kind": "sampler", "url": url, "sampler": resolve_sampler(parsed)}
    if kind == "variant":
        return {"kind": "variant", "url": url}
    raise ValueError("Bitte die Adresse einer Zigarre oder Serie von cigarworld.de einfügen")


async def add_or_refresh(url: str) -> int:
    url = normalize_url(url)
    html = await client.fetch(url)
    parsed = parse_product(html, url)
    with Session(engine) as s:
        cigar = store_product(s, parsed)
        s.commit()
        s.refresh(cigar)
        await _download_image(cigar)
        s.add(cigar)
        s.commit()
        return cigar.id


async def refresh_cigar(cigar_id: int) -> None:
    with Session(engine) as s:
        cigar = s.get(Cigar, cigar_id)
        if not cigar:
            raise LookupError("Zigarre nicht gefunden")
        if not cigar.cw_url:
            raise LookupError("Zigarre ist nicht mit cigarworld verknüpft")
        url = cigar.cw_url
    try:
        await add_or_refresh(url)
    except FileNotFoundError:
        with Session(engine) as s:
            cigar = s.get(Cigar, cigar_id)
            cigar.delisted = True
            s.add(cigar)
            s.commit()
        raise


async def refresh_all() -> int:
    """Wöchentlicher Job: alle mit cigarworld verknüpften Zigarren neu abrufen (Preisverlauf)."""
    with Session(engine) as s:
        ids = s.exec(
            select(Cigar.id).where(Cigar.cw_url.is_not(None), Cigar.delisted == False)  # noqa: E712
        ).all()
    done = 0
    for cid in ids:
        try:
            await refresh_cigar(cid)
            done += 1
        except Exception as e:
            log.warning("Abgleich für Zigarre %s fehlgeschlagen: %s", cid, e)
            remember_error(f"Abgleich Zigarre {cid}: {e}")
    log.info("Wöchentlicher Abgleich: %s Zigarren aktualisiert", done)
    with Session(engine) as s:
        _meta_set(s, "prices_last_run", datetime.now().isoformat(timespec="seconds"))
        _meta_set(s, "prices_last_result", f"{done} von {len(ids)} aktualisiert")
        s.commit()
    return done


async def enrich_missing() -> int:
    """Verknüpfte Zigarren, für die noch nie cigarworld-Daten geholt wurden (z. B. nach dem Excel-Import)."""
    with Session(engine) as s:
        fetched = select(Snapshot.cigar_id).where(Snapshot.source == "cigarworld")
        ids = s.exec(
            select(Cigar.id).where(Cigar.cw_url.is_not(None), Cigar.delisted == False,  # noqa: E712
                                   Cigar.id.not_in(fetched))
        ).all()
    done = 0
    for cid in ids:
        try:
            await refresh_cigar(cid)
            done += 1
        except Exception as e:
            log.warning("Ergänzen von Zigarre %s fehlgeschlagen: %s", cid, e)
    if ids:
        log.info("Mit cigarworld ergänzt: %s von %s", done, len(ids))
    return done


async def link_cigar(cigar_id: int, url: str) -> None:
    """Verknüpft eine Zigarre ohne cigarworld-Adresse nachträglich und holt die Daten."""
    url = normalize_url(url)
    _, variant_id = ids_from_url(url)
    with Session(engine) as s:
        cigar = s.get(Cigar, cigar_id)
        if not cigar:
            raise LookupError("Zigarre nicht gefunden")
        other = s.exec(select(Cigar).where(Cigar.cw_variant_id == variant_id)).first()
        if other and other.id != cigar_id:
            raise ValueError(f"Diese cigarworld-Seite gehört schon zu „{other.name}“")
        cigar.cw_variant_id, cigar.cw_url, cigar.delisted = variant_id, url, False
        s.add(cigar)
        s.commit()
    await add_or_refresh(url)


# ---------------------------------------------------------------- Katalog

def remember_error(text: str) -> None:
    """Letzten Fehler für die Statusanzeige merken."""
    with Session(engine) as s:
        _meta_set(s, "last_error", f"{datetime.now():%d.%m.%Y %H:%M} – {text}"[:500])
        s.commit()


def _meta_get(s: Session, key: str) -> str | None:
    m = s.get(Meta, key)
    return m.value if m else None


def _meta_set(s: Session, key: str, value: str) -> None:
    s.merge(Meta(key=key, value=value))


def catalog_status() -> dict:
    with Session(engine) as s:
        count = len(s.exec(select(CatalogEntry.variant_id)).all())
        updated = _meta_get(s, "catalog_updated")
    return {"entries": count, "updated": updated}


def store_catalog(entries: list[dict]) -> int:
    with Session(engine) as s:
        s.exec(delete(CatalogEntry))
        for e in entries:
            s.add(CatalogEntry(**e))
        _meta_set(s, "catalog_updated", datetime.now().isoformat(timespec="seconds"))
        s.commit()
    return len(entries)


async def refresh_catalog() -> int:
    xml = await client.fetch(f"{config.CW_BASE}/sitemap_de.xml")
    entries = parse_sitemap(xml)
    if len(entries) < 100:
        raise RuntimeError(f"Sitemap lieferte nur {len(entries)} Zigarren – Abbruch")
    n = store_catalog(entries)
    log.info("Katalog aktualisiert: %s Formate", n)
    return n


def catalog_is_stale(days: int = 7) -> bool:
    status = catalog_status()
    if not status["entries"] or not status["updated"]:
        return True
    return datetime.fromisoformat(status["updated"]) < datetime.now() - timedelta(days=days)


UMLAUTS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", "é": "e", "á": "a", "ñ": "n"})


def search_catalog(q: str, limit: int = 25, sampler_only: bool = False) -> list[dict]:
    tokens = [t for t in q.lower().translate(UMLAUTS).replace("-", " ").split() if t]
    if not tokens:
        return []
    with Session(engine) as s:
        stmt = select(CatalogEntry)
        for t in tokens:
            stmt = stmt.where(CatalogEntry.name.contains(t))
        if sampler_only:
            stmt = stmt.where(CatalogEntry.url.contains("/zigarren/sampler/"))
        rows = s.exec(stmt.limit(200)).all()
        known = set(s.exec(select(Cigar.cw_variant_id)).all())
    rows.sort(key=lambda r: (not r.name.startswith(tokens[0]), len(r.name)))
    return [
        {"variant_id": r.variant_id, "url": r.url, "name": r.name.title(),
         "country": r.country.title() if r.country else None, "known": r.variant_id in known}
        for r in rows[:limit]
    ]


# ---------------------------------------------------------------- Sampler

def _tokens(text: str) -> list[str]:
    text = text.lower().translate(UMLAUTS).replace(".", "")
    return [t for t in re.split(r"[^a-z0-9]+", text) if t]


def match_catalog(name: str, format_hint: str | None = None, limit: int = 5) -> list[dict]:
    """Findet zu einem frei geschriebenen Namen die wahrscheinlichsten cigarworld-Formate."""
    q = _tokens(name)
    if not q:
        return []
    hint = _tokens(format_hint or "")
    with Session(engine) as s:
        rows = s.exec(select(CatalogEntry).where(CatalogEntry.name.contains(q[0]))).all()
    scored = []
    for r in rows:
        if "/zigarren/sampler/" in r.url:
            continue
        words = r.name.split()
        hits = sum(1 for t in q if t in words)
        if hits < max(1, round(len(q) * 0.6)):
            continue
        score = hits / len(q) + 0.15 * sum(1 for t in hint if t in words) - 0.02 * max(0, len(words) - len(q))
        scored.append((score, r))
    scored.sort(key=lambda x: -x[0])
    return [{"url": r.url, "name": r.name.title(), "score": round(sc, 2)} for sc, r in scored[:limit]]


def _resolve_side(name: str | None, url: str | None, fmt: str | None) -> dict | None:
    if not name and not url:
        return None
    candidates = match_catalog(name, fmt) if name and not url else []
    chosen = url or (candidates[0]["url"] if candidates and candidates[0]["score"] >= 0.8 else None)
    return {"name": name, "url": chosen, "candidates": candidates, "linked": bool(url)}


def resolve_sampler(parsed: dict) -> dict:
    with Session(engine) as s:
        known = {c.cw_variant_id: c.id for c in s.exec(select(Cigar)).all() if c.cw_variant_id}
    items = []
    for it in parsed["items"]:
        original = _resolve_side(it["listed_name"], it["listed_url"], parsed["format"])
        replacement = _resolve_side(it["replacement_name"], None, parsed["format"])
        for side in (original, replacement):
            if side and side["url"]:
                side["known_cigar_id"] = known.get(ids_from_url(side["url"])[1])
        items.append({
            **it,
            "original": original,
            "replacement": replacement,
            "use": "replacement" if replacement else "original",
        })
    return {**parsed, "items": items}


class SamplerItemIn(BaseModel):
    url: str | None = None
    name: str | None = None
    quantity: int = 1
    price: float | None = None


async def import_sampler(name: str, url: str | None, price: float | None, items: list[SamplerItemIn]) -> list[dict]:
    """Übernimmt die gewählten Zigarren in Sammlung und Humidor."""
    results = []
    label = f"Aus Sampler „{name}“ ({dt.date.today():%d.%m.%Y})"
    for it in items:
        if not it.url:
            results.append({"name": it.name, "status": "übersprungen"})
            continue
        try:
            u = normalize_url(it.url)
            _, variant_id = ids_from_url(u)
            with Session(engine) as s:
                existing = s.exec(select(Cigar).where(Cigar.cw_variant_id == variant_id)).first()
            cigar_id = existing.id if existing else await add_or_refresh(u)
            mark_in_collection(cigar_id)
            with Session(engine) as s:
                hum = s.exec(select(HumidorItem).where(HumidorItem.cigar_id == cigar_id)).first() \
                    or HumidorItem(cigar_id=cigar_id)
                hum.quantity = (hum.quantity or 0) + max(1, it.quantity)
                hum.purchase_date = hum.purchase_date or dt.date.today()
                if hum.purchase_price is None and it.price is not None:
                    hum.purchase_price = it.price
                hum.note = f"{hum.note}\n{label}" if hum.note else label
                s.add(hum)
                s.commit()
                cigar = s.get(Cigar, cigar_id)
                results.append({"name": cigar.name, "cigar_id": cigar_id,
                                "status": "vorhanden" if existing else "neu", "quantity": hum.quantity})
        except Exception as e:  # einzelne Fehler sollen den Rest nicht stoppen
            log.warning("Sampler-Zigarre %s fehlgeschlagen: %s", it.url, e)
            results.append({"name": it.name or it.url, "status": "fehler", "error": str(e)})
    with Session(engine) as s:
        s.add(SamplerImport(name=name, url=url, price=price,
                            items_json=json.dumps(results, ensure_ascii=False)))
        s.commit()
    return results


# ---------------------------------------------------------------- Wunschliste

def mark_in_collection(cigar_id: int) -> None:
    with Session(engine) as s:
        c = s.get(Cigar, cigar_id)
        if c and c.wish_only:
            c.wish_only = False
            s.add(c)
            s.commit()


async def add_to_wishlist(url: str) -> dict:
    """Merkt eine Zigarre. Neue Zigarren werden geladen, aber nur als Wunschliste-Eintrag geführt."""
    url = normalize_url(url)
    if url_kind(url) != "variant":
        raise ValueError("Bitte ein einzelnes Format wählen (keine Serie, kein Sampler)")
    _, variant_id = ids_from_url(url)
    with Session(engine) as s:
        existing = s.exec(select(Cigar).where(Cigar.cw_variant_id == variant_id)).first()
        existing_id = existing.id if existing else None
    cigar_id = existing_id or await add_or_refresh(url)
    with Session(engine) as s:
        c = s.get(Cigar, cigar_id)
        if not existing_id:
            c.wish_only = True
            s.add(c)
        hum = s.exec(select(HumidorItem).where(HumidorItem.cigar_id == cigar_id)).first() \
            or HumidorItem(cigar_id=cigar_id, quantity=0)
        hum.wish = True
        s.add(hum)
        s.commit()
        return {"id": cigar_id, "name": c.name, "new": not existing_id}
