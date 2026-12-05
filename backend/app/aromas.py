"""Reihenfolge der Aromen und Eigenschaften, wie cigarworld sie kodiert.

Die Ziffernfolge im Attribut data-content eines canvas.aromaimg folgt
AROMA_KEYS, data-props folgt PROP_KEYS. Skala jeweils 0-8.
"""

AROMA_KEYS = [
    "holz", "pfeffer", "gras", "frucht", "creme", "suess",
    "nuss", "schoko", "kaffee", "toast", "leder", "erde",
]
AROMA_LABELS = {
    "holz": "Holz", "pfeffer": "Pfeffer", "gras": "Gras", "frucht": "Frucht",
    "creme": "Creme", "suess": "Süß", "nuss": "Nuss", "schoko": "Schokolade",
    "kaffee": "Kaffee", "toast": "Toast", "leder": "Leder", "erde": "Erde",
}

PROP_KEYS = [
    "preis_leistung", "verarbeitung", "staerke", "rauchvolumen",
    "zugwiderstand", "abbrand", "aromavielfalt", "aromaintensitaet",
]
PROP_LABELS = {
    "preis_leistung": "Preis/Leistung", "verarbeitung": "Verarbeitung",
    "staerke": "Stärke", "rauchvolumen": "Rauchvolumen",
    "zugwiderstand": "Zugwiderstand", "abbrand": "Abbrandverhalten",
    "aromavielfalt": "Aromavielfalt", "aromaintensitaet": "Aromaintensität",
}

SCALE_MAX = 8
# cigarworld vergibt Aromawerte von 1 bis 8; eine 0 kommt in gültigen Profilen nicht vor
# (Stichprobe 12/2026: 17 Durchschnitts- und 116 Rezensionsprofile, kleinster Wert 1).
# Eine reine Nullfolge bedeutet „nicht bewertet“.
AROMA_MIN = 1


def decode_digits(code: str | None, keys: list[str]) -> dict[str, int] | None:
    """'442254365234' -> {'holz': 4, ...}; None wenn leer oder ungültig."""
    if not code or len(code) != len(keys) or not code.isdigit() or set(code) == {"0"}:
        return None
    return {k: int(c) for k, c in zip(keys, code)}


def aroma_fields(values: dict[str, int] | None) -> dict[str, int | None]:
    values = values or {}
    return {f"aroma_{k}": values.get(k) for k in AROMA_KEYS}


def prop_fields(values: dict[str, int] | None) -> dict[str, int | None]:
    values = values or {}
    return {f"prop_{k}": values.get(k) for k in PROP_KEYS}


def aroma_from_row(row) -> dict[str, int] | None:
    vals = {k: getattr(row, f"aroma_{k}") for k in AROMA_KEYS}
    return vals if any(v is not None for v in vals.values()) else None


def props_from_row(row) -> dict[str, int] | None:
    vals = {k: getattr(row, f"prop_{k}") for k in PROP_KEYS}
    return vals if any(v is not None for v in vals.values()) else None
