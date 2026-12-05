"""Datenbankmodell.

Was cigarworld sagt (Snapshot, Review) wird mit Datum gespeichert und nie
mit Deinen eigenen Daten (SmokeSession, HumidorItem) vermischt.
"""
import datetime as dt
from typing import Optional

from sqlmodel import Field, SQLModel


def now() -> dt.datetime:
    return dt.datetime.now().replace(microsecond=0)


class AromaMixin(SQLModel):
    aroma_holz: Optional[int] = None
    aroma_pfeffer: Optional[int] = None
    aroma_gras: Optional[int] = None
    aroma_frucht: Optional[int] = None
    aroma_creme: Optional[int] = None
    aroma_suess: Optional[int] = None
    aroma_nuss: Optional[int] = None
    aroma_schoko: Optional[int] = None
    aroma_kaffee: Optional[int] = None
    aroma_toast: Optional[int] = None
    aroma_leder: Optional[int] = None
    aroma_erde: Optional[int] = None


class PropMixin(SQLModel):
    prop_preis_leistung: Optional[int] = None
    prop_verarbeitung: Optional[int] = None
    prop_staerke: Optional[int] = None
    prop_rauchvolumen: Optional[int] = None
    prop_zugwiderstand: Optional[int] = None
    prop_abbrand: Optional[int] = None
    prop_aromavielfalt: Optional[int] = None
    prop_aromaintensitaet: Optional[int] = None


class Brand(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True, unique=True)
    cw_path: Optional[str] = None


class Series(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    brand_id: int = Field(foreign_key="brand.id", index=True)
    name: str
    cw_series_id: Optional[str] = Field(default=None, index=True, unique=True)
    cw_path: Optional[str] = None


class Cigar(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    series_id: int = Field(foreign_key="series.id", index=True)
    name: str
    format_name: Optional[str] = None
    cw_variant_id: Optional[str] = Field(default=None, index=True, unique=True)
    cw_url: Optional[str] = None
    country: Optional[str] = None
    sku: Optional[str] = None
    mpn: Optional[str] = None
    since: Optional[dt.date] = None
    manufacture: Optional[str] = None
    length_cm: Optional[float] = None
    length_in: Optional[float] = None
    ring_gauge: Optional[int] = None
    diameter_cm: Optional[float] = None
    wrapper_country: Optional[str] = None
    wrapper_variety: Optional[str] = None
    wrapper_property: Optional[str] = None
    binder_country: Optional[str] = None
    binder_variety: Optional[str] = None
    binder_property: Optional[str] = None
    filler_country: Optional[str] = None
    filler_variety: Optional[str] = None
    filler_property: Optional[str] = None
    tabacalera: Optional[str] = None
    boxpressed: Optional[bool] = None
    flavored: Optional[bool] = None
    image_url: Optional[str] = None
    image_file: Optional[str] = None
    facts_json: Optional[str] = None  # alle Fakten roh, falls neue Felder auftauchen
    delisted: bool = False
    # True = nur auf der Wunschliste gemerkt, (noch) nicht Teil der Sammlung
    wish_only: Optional[bool] = None
    created_at: dt.datetime = Field(default_factory=now)


class Snapshot(AromaMixin, PropMixin, table=True):
    """Ein Abruf der cigarworld-Daten. Der neueste gilt als aktuell."""
    id: Optional[int] = Field(default=None, primary_key=True)
    cigar_id: int = Field(foreign_key="cigar.id", index=True)
    fetched_at: dt.datetime = Field(default_factory=now)
    source: str = "cigarworld"  # oder "excel"
    price_single: Optional[float] = None
    price_box: Optional[float] = None
    box_size: Optional[int] = None
    available: Optional[bool] = None
    aroma_count: Optional[int] = None
    rating_value: Optional[float] = None
    rating_count: Optional[int] = None
    smoke_minutes_estimate: Optional[int] = None


class Review(AromaMixin, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    cigar_id: int = Field(foreign_key="cigar.id", index=True)
    cw_review_id: str = Field(index=True, unique=True)
    author: Optional[str] = None
    date: Optional[dt.date] = None
    text: Optional[str] = None
    price_value: Optional[int] = None
    quality: Optional[int] = None
    strength: Optional[int] = None


class SmokeSession(AromaMixin, table=True):
    """Einmal geraucht = eine Session. Datum und eigene Aromawerte (0-8) sind optional."""
    id: Optional[int] = Field(default=None, primary_key=True)
    cigar_id: int = Field(foreign_key="cigar.id", index=True)
    date: Optional[dt.date] = None
    duration_min: Optional[int] = None
    overall: Optional[int] = None  # 1-10
    strength: Optional[int] = None  # 0-8
    burn: Optional[int] = None  # 0-8
    draw: Optional[int] = None  # 0-8
    drink: Optional[str] = None
    occasion: Optional[str] = None
    notes: Optional[str] = None
    created_at: dt.datetime = Field(default_factory=now)


class HumidorItem(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    cigar_id: int = Field(foreign_key="cigar.id", index=True, unique=True)
    quantity: int = 0
    wish: bool = False
    purchase_price: Optional[float] = None
    purchase_date: Optional[dt.date] = None
    shop: Optional[str] = None
    note: Optional[str] = None


class CatalogEntry(SQLModel, table=True):
    """Lokaler Suchindex aus der cigarworld-Sitemap."""
    variant_id: str = Field(primary_key=True)
    url: str
    name: str = Field(index=True)  # aus dem URL-Slug, kleingeschrieben
    country: Optional[str] = None
    lastmod: Optional[str] = None


class Meta(SQLModel, table=True):
    key: str = Field(primary_key=True)
    value: str


class SamplerImport(SQLModel, table=True):
    """Protokoll importierter Sampler (was drin war, was übernommen wurde)."""
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    url: Optional[str] = None
    price: Optional[float] = None
    imported_at: dt.datetime = Field(default_factory=now)
    items_json: Optional[str] = None


class GameRound(AromaMixin, table=True):
    """Eine Runde im Aroma-Spiel: Deine geschätzten Aromen (aroma_*) gegen die Vergleichswerte.

    Gespielt werden kann eine Zigarre der Sammlung (cigar_id) oder eine beliebige von cigarworld,
    die nicht in der Sammlung ist (cigar_id leer, cw_variant_id + name gesetzt).
    """
    id: Optional[int] = Field(default=None, primary_key=True)
    cigar_id: Optional[int] = Field(default=None, foreign_key="cigar.id", index=True)
    cw_variant_id: Optional[str] = Field(default=None, index=True)
    name: Optional[str] = None
    truth_json: Optional[str] = None  # Vergleichswerte zum Zeitpunkt der Runde
    played_at: dt.datetime = Field(default_factory=now)
    score: int = 0  # 0-100, Gesamtwertung = Mittel aus score_abs und score_rel
    score_abs: Optional[int] = None  # 0-100: wie nah die einzelnen Werte liegen
    score_rel: Optional[int] = None  # 0-100: wie gut die Form des Profils passt (Korrelation)
    # None/"draw" = selbst zeichnen (Profi); "easy"/"medium"/"hard" = richtiges Diagramm auswählen
    mode: Optional[str] = None
