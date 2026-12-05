"""Liest eine cigarworld-Formatseite aus. Reine Funktionen, keine Netzwerkzugriffe.

Fundorte (geprüft Dezember 2026):
- JSON-LD Product / BreadcrumbList: Name, Marke, Preise, Bild, Rating, Hierarchie
- .VariantInfo-item: Fakten als Name/Wert-Paare
- #tab-pane-tasting canvas.aromaimg: data-content (12 Aromen), data-props (8 Eigenschaften)
- .phlisteeintrag: Rezensionen mit eigenem Aromaprofil
"""
from __future__ import annotations

import json
import re
import statistics
from dataclasses import dataclass, field
from datetime import date
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from ..aromas import AROMA_KEYS, PROP_KEYS, decode_digits

CW_HOST = "www.cigarworld.de"
VARIANT_RE = re.compile(r"-(\d+)_(\d+)$")
SERIES_RE = re.compile(r"-(\d+)$")


class ParseError(Exception):
    """Pflichtfelder fehlen – vermutlich hat cigarworld das HTML geändert."""


@dataclass
class ParsedReview:
    cw_review_id: str
    author: str | None
    date: date | None
    text: str | None
    price_value: int | None
    quality: int | None
    strength: int | None
    aromas: dict[str, int] | None


@dataclass
class ParsedProduct:
    url: str
    variant_id: str
    series_cw_id: str
    name: str
    brand: str
    brand_path: str | None
    series: str
    series_path: str | None
    format_name: str
    country: str | None
    facts: dict[str, str]
    sku: str | None = None
    mpn: str | None = None
    since: date | None = None
    manufacture: str | None = None
    length_cm: float | None = None
    length_in: float | None = None
    ring_gauge: int | None = None
    diameter_cm: float | None = None
    wrapper_country: str | None = None
    wrapper_variety: str | None = None
    wrapper_property: str | None = None
    binder_country: str | None = None
    binder_variety: str | None = None
    binder_property: str | None = None
    filler_country: str | None = None
    filler_variety: str | None = None
    filler_property: str | None = None
    tabacalera: str | None = None
    boxpressed: bool | None = None
    flavored: bool | None = None
    image_url: str | None = None
    price_single: float | None = None
    price_box: float | None = None
    box_size: int | None = None
    available: bool | None = None
    rating_value: float | None = None
    rating_count: int | None = None
    aromas: dict[str, int] | None = None
    aroma_count: int | None = None
    props: dict[str, int] | None = None
    reviews: list[ParsedReview] = field(default_factory=list)
    smoke_minutes_estimate: int | None = None


# ---------------------------------------------------------------- URLs

def normalize_url(url: str) -> str:
    """Bringt eine cigarworld-URL in die kanonische deutsche Form oder wirft ValueError."""
    url = url.strip()
    if url.startswith("/"):
        url = "https://" + CW_HOST + url
    if "://" not in url:
        url = "https://" + url
    parts = urlsplit(url)
    host = parts.netloc.lower()
    if host not in (CW_HOST, "cigarworld.de"):
        raise ValueError("Keine cigarworld.de-Adresse")
    path = parts.path.rstrip("/")
    if path.startswith("/en/"):
        path = path[3:]
    return f"https://{CW_HOST}{path}"


def url_kind(url: str) -> str:
    """'variant' für ein Format, 'series' für eine Serie, sonst 'other'."""
    path = urlsplit(url).path
    if path.startswith("/zigarren/sampler/") and VARIANT_RE.search(path):
        return "sampler"
    if VARIANT_RE.search(path):
        return "variant"
    if path.startswith("/zigarren/") and SERIES_RE.search(path):
        return "series"
    return "other"


def ids_from_url(url: str) -> tuple[str, str]:
    m = VARIANT_RE.search(urlsplit(url).path)
    if not m:
        raise ValueError("Die Adresse zeigt auf keine einzelne Zigarre (Format)")
    return m.group(1), f"{m.group(1)}_{m.group(2)}"


# ---------------------------------------------------------------- Hilfen

def _num(text: str | None) -> float | None:
    if not text:
        return None
    m = re.search(r"\d+(?:[.,]\d+)?", text)
    return float(m.group(0).replace(",", ".")) if m else None


def _yes_no(text: str | None) -> bool | None:
    if not text:
        return None
    t = text.strip().lower()
    return True if t == "ja" else False if t == "nein" else None


def _date_de(text: str | None) -> date | None:
    if not text:
        return None
    m = re.search(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", text)
    if not m:
        return None
    try:
        return date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    except ValueError:
        return None


def _clean(text: str | None) -> str | None:
    if text is None:
        return None
    text = re.sub(r"\s+", " ", text).strip()
    return text or None


def _stars(el) -> int | None:
    if el is None:
        return None
    icons = el.select(".glyphicon-image")
    if not icons:
        return None
    return sum(1 for i in icons if "inactive" not in (i.get("class") or []))


def _json_ld(soup: BeautifulSoup) -> list[dict]:
    items: list[dict] = []
    for tag in soup.select('script[type="application/ld+json"]'):
        try:
            data = json.loads(tag.string or "")
        except (json.JSONDecodeError, TypeError):
            continue
        items.extend(data if isinstance(data, list) else [data])
    return items


SMOKE_RE = re.compile(
    r"rauch(?:dauer|zeit)\D{0,25}?(\d{1,3}(?:[.,]\d)?)\s*(min|minuten|h|std|stunden)",
    re.IGNORECASE,
)


def smoke_minutes_from_texts(texts: list[str]) -> int | None:
    """Median der in Rezensionen genannten Rauchdauern (15-300 Minuten)."""
    found = []
    for t in texts:
        for value, unit in SMOKE_RE.findall(t or ""):
            v = float(value.replace(",", "."))
            minutes = v * 60 if unit.lower() in ("h", "std", "stunden") else v
            if 15 <= minutes <= 300:
                found.append(minutes)
    return round(statistics.median(found)) if found else None


# ---------------------------------------------------------------- Formatseite

FACT_MAP = {
    "Deckblatt Land": "wrapper_country", "Deckblatt Sorte": "wrapper_variety",
    "Deckblatt Eigenschaft": "wrapper_property", "Umblatt Land": "binder_country",
    "Umblatt Sorte": "binder_variety", "Umblatt Eigenschaft": "binder_property",
    "Einlage Land": "filler_country", "Einlage Sorte": "filler_variety",
    "Einlage Eigenschaft": "filler_property", "Tabacalera": "tabacalera",
    "Artikelnummer (SKU)": "sku", "Herstellernummer (MPN)": "mpn",
}


def parse_product(html: str, url: str) -> ParsedProduct:
    url = normalize_url(url)
    series_cw_id, variant_id = ids_from_url(url)
    soup = BeautifulSoup(html, "html.parser")

    ld = _json_ld(soup)
    product = next((i for i in ld if i.get("@type") == "Product"), {})
    crumbs = next((i for i in ld if i.get("@type") == "BreadcrumbList"), {})
    crumb_items = [
        (c.get("item", {}).get("@id"), c.get("item", {}).get("name"))
        for c in sorted(crumbs.get("itemListElement", []), key=lambda c: c.get("position", 0))
    ]

    name = product.get("name") or _clean(soup.h1.get_text() if soup.h1 else None)
    if not name:
        raise ParseError("Kein Produktname gefunden")

    # Hierarchie aus den Breadcrumbs: Shop > Zigarren > Land > Marke > Serie > Format
    country = brand_path = series_name = series_path = format_name = None
    for path, label in crumb_items:
        if not path:
            continue
        if re.fullmatch(r"/zigarren/[^/]+", path):
            country = label
        elif VARIANT_RE.search(path):
            format_name = label
        elif path.startswith("/zigarren/") and SERIES_RE.search(path):
            series_name, series_path = label, path
        elif path.count("/") == 1 and path not in ("/zigarren",):
            brand_path = path
    brand = (product.get("brand") or {}).get("name")

    facts: dict[str, str] = {}
    for item in soup.select(".VariantInfo-item"):
        k = item.select_one(".VariantInfo-itemName")
        v = item.select_one(".VariantInfo-itemValue")
        if k and v:
            facts[_clean(k.get_text())] = _clean(v.get_text(" "))
    brand = brand or facts.get("Marke")
    if not brand:
        raise ParseError("Keine Marke gefunden")
    if not series_name:
        # Fallback: Serie = Name ohne Marke und Format
        series_name = name.replace(brand, "").replace(format_name or "", "").strip() or name
    if not format_name:
        format_name = facts.get("Format") or name

    p = ParsedProduct(
        url=url, variant_id=variant_id, series_cw_id=series_cw_id, name=name,
        brand=brand, brand_path=brand_path, series=series_name, series_path=series_path,
        format_name=format_name, country=country, facts=facts,
    )

    for label, attr in FACT_MAP.items():
        if facts.get(label):
            setattr(p, attr, facts[label])
    p.since = _date_de(facts.get("Im Sortiment seit"))
    if facts.get("Herstellungsart"):
        p.manufacture = facts["Herstellungsart"].split()[-1]
    if facts.get("Länge"):
        m_in = re.search(r"([\d.,]+)\s*inch", facts["Länge"])
        m_cm = re.search(r"([\d.,]+)\s*cm", facts["Länge"])
        p.length_in = _num(m_in.group(1)) if m_in else None
        p.length_cm = _num(m_cm.group(1)) if m_cm else None
    ring = facts.get("Ringmaß / Durchmesser") or facts.get("Ringmaß")
    if ring:
        first, _, second = ring.partition("/")
        p.ring_gauge = int(_num(first)) if _num(first) else None
        p.diameter_cm = _num(second)
    p.boxpressed = _yes_no(facts.get("Boxpressed"))
    p.flavored = _yes_no(facts.get("Aromatisiert"))

    # Preise und Rating
    img = product.get("image")
    p.image_url = (img[0] if isinstance(img, list) else img) or None
    if p.image_url and p.image_url.startswith("/"):
        p.image_url = f"https://{CW_HOST}{p.image_url}"
    offers = product.get("offers") or []
    offers = offers if isinstance(offers, list) else [offers]
    for o in offers:
        qty = int(_num(str((o.get("priceSpecification") or {}).get("eligibleQuantity", "1"))) or 1)
        price = _num(str(o.get("price")))
        if qty == 1:
            p.price_single = price
            p.available = "InStock" in str(o.get("availability", ""))
        elif p.price_box is None:
            p.price_box, p.box_size = price, qty
    if p.price_single is None:
        meta = soup.select_one('meta[property="product:price:amount"]')
        p.price_single = _num(meta.get("content")) if meta else None
    rating = product.get("aggregateRating") or {}
    p.rating_value = _num(str(rating.get("ratingValue"))) if rating else None
    p.rating_count = int(_num(str(rating.get("ratingCount"))) or 0) if rating else None

    # Aromaprofil (Durchschnitt)
    tasting = soup.select_one("#tab-pane-tasting")
    if tasting:
        canvas = tasting.select_one("canvas.aromaimg")
        if canvas:
            p.aromas = decode_digits(canvas.get("data-content"), AROMA_KEYS)
            p.props = decode_digits(canvas.get("data-props"), PROP_KEYS)
        m = re.search(r"Aromabewertung\s*\((\d+)\)", tasting.get_text(" "))
        p.aroma_count = int(m.group(1)) if m and p.aromas else None

    # Rezensionen der ersten Seite
    for entry in soup.select(".phlisteeintrag"):
        rid = (entry.get("id") or "").replace("phcontainer", "")
        if not rid:
            continue
        opinion = entry.select_one(".phmeinung")
        text = None
        if opinion:
            for a in opinion.select("a"):
                a.extract()
            text = _clean(opinion.get_text(" "))
        author_el = entry.select_one(".phhumidor")
        canvas = entry.select_one("canvas.aromaimg")
        p.reviews.append(ParsedReview(
            cw_review_id=rid,
            author=_clean(author_el.get_text()) if author_el else None,
            date=_date_de(entry.select_one(".phdatum").get_text() if entry.select_one(".phdatum") else None),
            text=text,
            price_value=_stars(entry.select_one(".phwertung")),
            quality=_stars(entry.select_one(".phkrit1")),
            strength=_stars(entry.select_one(".phkrit2")),
            aromas=decode_digits(canvas.get("data-content"), AROMA_KEYS) if canvas else None,
        ))
    p.smoke_minutes_estimate = smoke_minutes_from_texts([r.text or "" for r in p.reviews])
    return p


# ---------------------------------------------------------------- Serienseite

def parse_series_variants(html: str, series_id: str | None = None) -> list[dict]:
    """Alle Format-Links einer Serienseite: [{'url', 'name'}] (nur dieser Serie)."""
    soup = BeautifulSoup(html, "html.parser")
    seen: dict[str, dict] = {}
    for a in soup.select("a[href]"):
        href = a["href"].split("?")[0]
        m = VARIANT_RE.search(href)
        if not href.startswith("/zigarren/") or not m:
            continue
        if series_id and m.group(1) != series_id:
            continue
        url = normalize_url(href)
        label = _clean(a.get_text(" "))
        if url not in seen or (label and not seen[url]["name"]):
            seen[url] = {"url": url, "name": label}
    return list(seen.values())


# ---------------------------------------------------------------- Sitemap

SITEMAP_RE = re.compile(r"<loc>([^<]+)</loc>(?:\s*<lastmod>([^<]+)</lastmod>)?")


def parse_sitemap(xml: str) -> list[dict]:
    """Zigarren-Formate aus sitemap_de.xml: [{'variant_id','url','name','country','lastmod'}]."""
    out = []
    for loc, lastmod in SITEMAP_RE.findall(xml):
        path = urlsplit(loc).path
        if not path.startswith("/zigarren/"):
            continue
        segments = path.strip("/").split("/")
        m = VARIANT_RE.search(segments[-1])
        # /zigarren/<land>/<name>-<id>  oder  /zigarren/kuba/<kategorie>/<name>-<id>
        if not m or len(segments) not in (3, 4):
            continue
        slug = segments[-1][: m.start()]
        out.append({
            "variant_id": f"{m.group(1)}_{m.group(2)}",
            "url": f"https://{CW_HOST}{path}",
            "name": slug.replace("-", " "),
            "country": segments[1].replace("-", " "),
            "lastmod": lastmod or None,
        })
    return out


# ---------------------------------------------------------------- Sampler

PRICE_RE = re.compile(r"(\d{1,4},\d{2})\s*(?:€|EUR)")
QTY_RE = re.compile(r"^\s*(\d{1,2})\s*(?:x|×|stk\.?|stück)\s+", re.IGNORECASE)
REPLACEMENT_HINT = re.compile(r"aktuell|ersetzt|ersatz|statt|derzeit|momentan", re.IGNORECASE)
REPLACEMENT_PREFIX = re.compile(
    r"^\s*(?:aktuell(?:e|er|es)?|derzeit|momentan|ersetzt durch|ersatz\s*:?|stattdessen|statt dessen)\s*(?::)?\s*",
    re.IGNORECASE)
FORMAT_WORDS = ["robusto", "toro", "corona", "churchill", "belicoso", "torpedo", "lancero",
                "gordo", "petit corona", "perla", "lonsdale", "panetela", "short robusto"]


def _price(text: str) -> float | None:
    m = PRICE_RE.search(text or "")
    return float(m.group(1).replace(",", ".")) if m else None


def _strip_price(text: str) -> str:
    return _clean(PRICE_RE.sub("", text or "").strip(" ,;-–")) or ""


def parse_sampler(html: str, url: str) -> dict:
    """Inhalt eines Samplers aus der Beschreibung.

    Jede Listenzeile liefert die genannte Zigarre (meist mit Link und Preis) und – falls angegeben –
    die aktuelle Ersatz-Zigarre aus einem Klammerzusatz wie „(Aktuelle Joya de Nicaragua Clasico 6,70€)“.
    """
    url = normalize_url(url)
    soup = BeautifulSoup(html, "html.parser")
    ld = _json_ld(soup)
    product = next((i for i in ld if i.get("@type") == "Product"), {})
    name = product.get("name") or _clean(soup.h1.get_text() if soup.h1 else None) or "Sampler"
    img = product.get("image")
    image_url = (img[0] if isinstance(img, list) else img) or None
    offers = product.get("offers") or []
    offers = offers if isinstance(offers, list) else [offers]
    price = _num(str(offers[0].get("price"))) if offers else None
    size = None
    if offers:
        q = (offers[0].get("priceSpecification") or {}).get("eligibleQuantity")
        size = int(_num(str(q)) or 1) if q else None

    facts = {}
    for item in soup.select(".VariantInfo-item"):
        k, v = item.select_one(".VariantInfo-itemName"), item.select_one(".VariantInfo-itemValue")
        if k and v:
            facts[_clean(k.get_text())] = _clean(v.get_text(" "))
    fmt = facts.get("Format")
    if not fmt:
        low = name.lower()
        fmt = next((w for w in sorted(FORMAT_WORDS, key=len, reverse=True) if w in low), None)

    desc = soup.select_one("#tab-pane-description") or soup
    intro = _clean(" ".join(p.get_text(" ") for p in desc.select("p")))
    items = []
    for li in desc.select("li"):
        link = li.select_one("a[href]")
        full = _clean(li.get_text(" ")) or ""
        if not full:
            continue
        listed_url = None
        if link and VARIANT_RE.search(link["href"].split("?")[0]):
            try:
                listed_url = normalize_url(link["href"].split("?")[0])
            except ValueError:
                listed_url = None
        # Klammerzusätze: Ersatz-Zigarre erkennen
        replacement_name = replacement_price = None
        outside = full
        for inner in re.findall(r"\(([^)]*)\)", full):
            if REPLACEMENT_HINT.search(inner):
                replacement_price = _price(inner)
                replacement_name = _strip_price(REPLACEMENT_PREFIX.sub("", inner)) or None
                outside = outside.replace(f"({inner})", " ")
        qty = 1
        m = QTY_RE.match(outside)
        if m:
            qty = int(m.group(1))
            outside = outside[m.end():]
        listed_name = _clean(link.get_text(" ")) if link else _strip_price(outside)
        items.append({
            "listed_name": listed_name,
            "listed_url": listed_url,
            "listed_price": _price(outside),
            "replacement_name": replacement_name,
            "replacement_price": replacement_price,
            "quantity": qty,
        })
    return {"name": name, "url": url, "image_url": image_url, "price": price, "size": size,
            "format": fmt, "intro": intro, "items": items}
