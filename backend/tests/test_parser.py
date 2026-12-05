from datetime import date
from pathlib import Path

import pytest

from app.scraper.parser import (ids_from_url, normalize_url, parse_product,
                                parse_sitemap, smoke_minutes_from_texts,
                                url_kind)

FIXTURES = Path(__file__).parent / "fixtures"
URL = "https://www.cigarworld.de/zigarren/honduras/rocky-patel-the-edge-maduro-toro-90009612_21468"


@pytest.fixture(scope="module")
def product():
    html = (FIXTURES / "edge_maduro_toro.html").read_text(encoding="utf-8")
    return parse_product(html, URL)


def test_identity(product):
    assert product.name == "Rocky Patel The Edge Maduro Toro"
    assert product.brand == "Rocky Patel"
    assert product.series == "The Edge Maduro"
    assert product.format_name == "Toro"
    assert product.country == "Honduras"
    assert product.variant_id == "90009612_21468"
    assert product.series_cw_id == "90009612"
    assert product.brand_path == "/rocky-patel"


def test_facts(product):
    assert product.sku == "90009613"
    assert product.since == date(2011, 1, 11)
    assert product.manufacture == "TAM"
    assert product.length_cm == 15.24
    assert product.length_in == 6
    assert product.ring_gauge == 52
    assert product.diameter_cm == 2.06
    assert product.wrapper_country == "Costa Rica"
    assert product.wrapper_variety == "Corojo"
    assert product.wrapper_property == "Maduro"
    assert product.binder_country == "Nicaragua"
    assert product.filler_country == "Honduras, Nicaragua"
    assert product.boxpressed is False
    assert product.flavored is False


def test_prices(product):
    assert product.price_single == 8.80
    assert product.price_box == 170.72
    assert product.box_size == 20
    assert product.available is True
    assert product.rating_value == 6
    assert product.rating_count == 49
    assert product.image_url.endswith("9406_21468_16199.jpg")


def test_aromas(product):
    # 442254365234 in der Reihenfolge Holz, Pfeffer, Gras, Frucht, Creme, Süß,
    # Nuss, Schoko, Kaffee, Toast, Leder, Erde
    assert product.aromas == {
        "holz": 4, "pfeffer": 4, "gras": 2, "frucht": 2, "creme": 5, "suess": 4,
        "nuss": 3, "schoko": 6, "kaffee": 5, "toast": 2, "leder": 3, "erde": 4,
    }
    assert product.aroma_count == 49
    assert product.props["staerke"] == 5
    assert product.props["aromaintensitaet"] == 6


def test_reviews(product):
    assert len(product.reviews) == 2
    r = product.reviews[0]
    assert r.cw_review_id == "183662"
    assert r.author == "Don Alejandro"
    assert r.date == date(2014, 7, 27)
    assert (r.price_value, r.quality, r.strength) == (6, 6, 5)
    assert r.aromas["holz"] == 1 and r.aromas["erde"] == 3
    assert "Cremigkeit" in r.text and "Profilbild" not in r.text
    assert product.smoke_minutes_estimate == 70


def test_missing_aroma():
    html = (FIXTURES / "edge_maduro_toro.html").read_text(encoding="utf-8")
    html = html.replace('data-content="442254365234"', 'data-content=""')
    p = parse_product(html, URL)
    assert p.aromas is None and p.aroma_count is None


def test_urls():
    assert normalize_url("https://www.cigarworld.de/en/zigarren/x/y-1_2?foo=1") == \
        "https://www.cigarworld.de/zigarren/x/y-1_2"
    assert url_kind(URL) == "variant"
    assert url_kind("https://www.cigarworld.de/zigarren/honduras/rocky-patel-the-edge-maduro-90009612") == "series"
    assert ids_from_url(URL) == ("90009612", "90009612_21468")
    with pytest.raises(ValueError):
        normalize_url("https://example.com/zigarren/a-1_2")


def test_sitemap():
    xml = """<urlset>
    <url><loc>https://www.cigarworld.de/zigarren/honduras/rocky-patel-the-edge-maduro-toro-90009612_21468</loc><lastmod>2026-11-30</lastmod></url>
    <url><loc>https://www.cigarworld.de/zigarren/honduras/rocky-patel-the-edge-maduro-90009612</loc></url>
    <url><loc>https://www.cigarworld.de/pfeifen/foo-1_2</loc></url>
    </urlset>"""
    entries = parse_sitemap(xml)
    assert entries == [{
        "variant_id": "90009612_21468",
        "url": "https://www.cigarworld.de/zigarren/honduras/rocky-patel-the-edge-maduro-toro-90009612_21468",
        "name": "rocky patel the edge maduro toro", "country": "honduras", "lastmod": "2026-11-30",
    }]


def test_smoke_minutes():
    assert smoke_minutes_from_texts(["Rauchdauer: ca. 90 Min.", "Rauchdauer 1,5 h", "Rauchzeit 60min"]) == 90
    assert smoke_minutes_from_texts(["kein Hinweis"]) is None


def test_series_variants():
    from app.scraper.parser import parse_series_variants
    html = """<a href="/zigarren/honduras/rp-edge-maduro-robusto-90009612_21467">Robusto</a>
    <a href="/zigarren/honduras/rp-edge-maduro-robusto-90009612_21467">Robusto 5 Bewertungen</a>
    <a href="/zigarren/honduras/rp-edge-maduro-toro-90009612_21468"></a>
    <a href="/zigarren/honduras/rp-edge-maduro-toro-90009612_21468">Toro</a>
    <a href="/zigarren/nicaragua/other-1234_5">Fremd</a>"""
    v = parse_series_variants(html, "90009612")
    assert [x["name"] for x in v] == ["Robusto", "Toro"]


def test_sitemap_cuba():
    xml = "<url><loc>https://www.cigarworld.de/zigarren/kuba/regulares/h-upmann-magnum-54-01016_32884</loc></url>"
    e = parse_sitemap(xml)[0]
    assert e["variant_id"] == "01016_32884" and e["name"] == "h upmann magnum 54" and e["country"] == "kuba"


def test_sampler_with_replacements():
    from app.scraper.parser import parse_sampler
    html = (FIXTURES / "sampler_robusto.html").read_text(encoding="utf-8")
    url = "https://www.cigarworld.de/zigarren/sampler/cigarworld-format-sampler-robusto-90017285_61570"
    assert url_kind(url) == "sampler"
    s = parse_sampler(html, url)
    assert s["name"] == "CIGARWORLD Format-Sampler Robusto"
    assert s["price"] == 61.30 and s["size"] == 6 and s["format"] == "Robusto"
    assert len(s["items"]) == 6
    first = s["items"][0]
    assert first["listed_name"] == "A.J. Fernandez Bellas Artes Maduro Robusto"
    assert first["listed_url"].endswith("-90015088_37650")
    assert first["listed_price"] == 14.30 and first["replacement_name"] is None
    joya = s["items"][4]
    assert joya["listed_name"] == "Joya de Nicaragua Joya Cabinetta Robusto"
    assert joya["listed_price"] == 7.70
    assert joya["replacement_name"] == "Joya de Nicaragua Clasico Original Robusto"
    assert joya["replacement_price"] == 6.70
    chaveta = s["items"][5]
    assert chaveta["replacement_name"] == "Rosa Nicaragua Connecticut Robusto"
    assert chaveta["listed_price"] == 6.90


def test_sampler_names_only():
    from app.scraper.parser import parse_sampler
    html = (FIXTURES / "sampler_names_only.html").read_text(encoding="utf-8")
    s = parse_sampler(html, "https://www.cigarworld.de/zigarren/sampler/rocky-patel-sampler-selection-deluxe-toro-tubo-5er-90012485_59641")
    assert s["format"] == "toro"
    assert [(i["listed_name"], i["quantity"], i["listed_url"]) for i in s["items"]] == [
        ("Rocky Patel Vintage 1990", 1, None),
        ("Rocky Patel Vintage 1999 Connecticut", 1, None),
        ("Rocky Patel Sun Grown", 2, None),
    ]


def test_client_retries_on_429(monkeypatch):
    import asyncio
    import httpx
    from app.scraper import client
    calls = []

    def handler(request):
        calls.append(1)
        if len(calls) < 2:
            return httpx.Response(429, text="PageViewCount restriction", headers={"Retry-After": "0"})
        return httpx.Response(200, text="ok")

    transport = httpx.MockTransport(handler)
    real = httpx.AsyncClient
    monkeypatch.setattr(client.httpx, "AsyncClient", lambda **kw: real(transport=transport, **kw))
    monkeypatch.setattr(client.config, "CW_MIN_INTERVAL", 0)
    sleeps = []

    async def fake_sleep(s):
        sleeps.append(s)
    monkeypatch.setattr(client.asyncio, "sleep", fake_sleep)
    assert asyncio.run(client.fetch("https://www.cigarworld.de/x")) == "ok"
    assert len(calls) == 2 and 6.0 in sleeps


def test_zero_profile_means_not_rated():
    from app.aromas import AROMA_KEYS, decode_digits
    assert decode_digits("000000000000", AROMA_KEYS) is None
    assert decode_digits("00000000", AROMA_KEYS) is None


def test_score_guess_absolute_vs_relative():
    from app.api_extra import score_guess
    from app.aromas import AROMA_KEYS
    truth = dict(zip(AROMA_KEYS, [4, 4, 2, 2, 5, 4, 3, 6, 5, 2, 3, 4]))
    shifted = {k: v + 2 for k, v in truth.items()}  # Form stimmt, alles 2 zu hoch
    r = score_guess(shifted, truth)
    assert r["score_rel"] == 100 and r["score_abs"] == 50 and r["score"] == 75 and r["level_diff"] == 2.0
    flat = {k: 4 for k in AROMA_KEYS}  # Mittelwert ungefähr richtig, aber keine Form
    r = score_guess(flat, truth)
    assert r["score_rel"] == 0 and r["score_abs"] > 60
    inverted = {k: 9 - v for k, v in truth.items()}
    assert score_guess(inverted, truth)["score_rel"] == 0


def test_build_choices_levels():
    import random
    from app.api_extra import build_choices, similarity
    from app.aromas import AROMA_KEYS
    truth = dict(zip(AROMA_KEYS, [4, 4, 2, 2, 5, 4, 3, 6, 5, 2, 3, 4]))
    rng = random.Random(1)
    pool = []
    for i in range(40):  # realistische, unterschiedlich nahe Profile
        pool.append({"aromas": {k: max(1, min(8, v + rng.choice([-3, -2, -1, 0, 1, 2, 3]))) for k, v in truth.items()}, "name": f"p{i}"})
    for level, n in (("easy", 2), ("medium", 3), ("hard", 5)):
        ch = build_choices(truth, pool, level, random.Random(2))
        assert len(ch) == n
        keys = {tuple(c["aromas"][k] for k in AROMA_KEYS) for c in ch}
        assert len(keys) == n and tuple(truth[k] for k in AROMA_KEYS) not in keys
    easy = [similarity(truth, c["aromas"]) for c in build_choices(truth, pool, "easy", random.Random(3))]
    hard = [similarity(truth, c["aromas"]) for c in build_choices(truth, pool, "hard", random.Random(3))]
    assert max(easy) < min(hard)
    # leerer Pool: künstliche Varianten füllen auf
    assert len(build_choices(truth, [], "hard", random.Random(4))) == 5
