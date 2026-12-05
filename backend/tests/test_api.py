"""API-Durchstich mit gespeicherter Seite statt echtem Abruf."""
import os
import tempfile
from pathlib import Path

os.environ["DATA_DIR"] = tempfile.mkdtemp()
os.environ["DISABLE_JOBS"] = "1"
os.environ["STATIC_DIR"] = "/nonexistent"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import services  # noqa: E402
from app.main import app  # noqa: E402

FIXTURE = (Path(__file__).parent / "fixtures" / "edge_maduro_toro.html").read_text(encoding="utf-8")
URL = "https://www.cigarworld.de/zigarren/honduras/rocky-patel-the-edge-maduro-toro-90009612_21468"


@pytest.fixture()
def client(monkeypatch):
    async def fake_fetch(url, binary=False):
        return b"\xff\xd8jpeg" if binary else FIXTURE
    monkeypatch.setattr(services.client, "fetch", fake_fetch)
    with TestClient(app) as c:
        yield c


def test_full_flow(client):
    r = client.post("/api/cigars", json={"url": URL.replace("www.cigarworld.de/", "www.cigarworld.de/en/")})
    assert r.status_code == 200, r.text
    cid = r.json()["id"]

    # zweiter Abruf legt keine Dublette an, aber einen neuen Snapshot
    assert client.post("/api/cigars", json={"url": URL}).json()["id"] == cid

    d = client.get(f"/api/cigars/{cid}").json()
    assert d["brand"] == "Rocky Patel" and d["series"] == "The Edge Maduro"
    assert d["snapshot"]["aromas"]["schoko"] == 6
    assert len(d["reviews"]) == 2
    assert d["image"] == "/images/90009612_21468.jpg"

    r = client.post(f"/api/cigars/{cid}/sessions", json={
        "overall": 8, "duration_min": 95, "notes": "Schoko, Kaffee", "aromas": {"kaffee": 6}})
    assert r.status_code == 200, r.text
    assert r.json()["aromas"]["kaffee"] == 6

    client.put(f"/api/cigars/{cid}/humidor", json={"quantity": 3})
    lst = client.get("/api/cigars").json()
    assert lst[0]["my_rating"] == 8 and lst[0]["stock"] == 3 and lst[0]["sessions"] == 1

    assert client.post("/api/backup").status_code == 200
    assert client.delete(f"/api/cigars/{cid}").json()["ok"]
    assert client.get("/api/cigars").json() == []


def test_catalog_search(client):
    services.store_catalog([
        {"variant_id": "1_2", "url": URL, "name": "rocky patel the edge maduro toro",
         "country": "honduras", "lastmod": None},
        {"variant_id": "3_4", "url": URL + "x", "name": "dalay dunkel domrep robusto",
         "country": "deutschland", "lastmod": None},
    ])
    res = client.get("/api/catalog/search", params={"q": "edge toro"}).json()
    assert [x["variant_id"] for x in res] == ["1_2"]
    assert client.get("/api/catalog/status").json()["entries"] == 2


def test_bad_url(client):
    assert client.post("/api/cigars", json={"url": "https://example.com/x"}).status_code == 400


def test_sampler_flow(client, monkeypatch):
    sampler_html = (Path(__file__).parent / "fixtures" / "sampler_robusto.html").read_text(encoding="utf-8")
    surl = "https://www.cigarworld.de/zigarren/sampler/cigarworld-format-sampler-robusto-90017285_61570"

    async def fake_fetch(url, binary=False):
        if binary:
            return b"img"
        if "/sampler/" in url:
            return sampler_html
        # jede Zigarrenseite liefert die Beispielseite, nur mit passender URL/ID
        return FIXTURE

    monkeypatch.setattr(services.client, "fetch", fake_fetch)
    services.store_catalog([
        {"variant_id": "90009257_99", "url": "https://www.cigarworld.de/zigarren/nicaragua/joya-de-nicaragua-clasico-original-robusto-90009257_99",
         "name": "joya de nicaragua clasico original robusto", "country": "nicaragua", "lastmod": None},
        {"variant_id": "90009257_98", "url": "https://www.cigarworld.de/zigarren/nicaragua/joya-de-nicaragua-clasico-original-toro-90009257_98",
         "name": "joya de nicaragua clasico original toro", "country": "nicaragua", "lastmod": None},
    ])
    r = client.post("/api/resolve", json={"url": surl}).json()
    assert r["kind"] == "sampler"
    joya = r["sampler"]["items"][4]
    assert joya["use"] == "replacement"
    assert joya["replacement"]["url"].endswith("robusto-90009257_99")
    assert joya["original"]["url"].endswith("90009257_36395")
    # Rosa Nicaragua ist nicht im Katalog: kein Vorschlag
    assert r["sampler"]["items"][5]["replacement"]["url"] is None

    # Sampler direkt als Zigarre anlegen wird abgelehnt
    assert client.post("/api/cigars", json={"url": surl}).status_code == 400

    items = [
        {"url": r["sampler"]["items"][0]["original"]["url"], "name": "AJF", "quantity": 1, "price": 14.3},
        {"url": joya["replacement"]["url"], "name": "Joya Clasico", "quantity": 1, "price": 6.7},
        {"url": None, "name": "Rosa Nicaragua", "quantity": 1},
    ]
    res = client.post("/api/sampler/import", json={"name": "Robusto Sampler", "url": surl, "price": 61.3, "items": items}).json()["results"]
    assert [x["status"] for x in res] == ["neu", "neu", "übersprungen"]
    # Nochmal: vorhandene Zigarre, Humidor zählt hoch
    res2 = client.post("/api/sampler/import", json={"name": "Robusto Sampler", "items": items[:1]}).json()["results"]
    assert res2[0]["status"] == "vorhanden" and res2[0]["quantity"] == 2
    d = client.get(f"/api/cigars/{res2[0]['cigar_id']}").json()
    assert d["humidor"]["purchase_price"] == 14.3 and "Robusto Sampler" in d["humidor"]["note"]


def _add_two(client):
    a = client.post("/api/cigars", json={"url": URL}).json()["id"]
    html2 = FIXTURE.replace('data-content="442254365234"', 'data-content="442254365244"', 1)
    async def fake(url, binary=False):
        return b"x" if binary else html2
    services.client.fetch = fake
    b = client.post("/api/cigars", json={"url": URL.replace("21468", "21467")}).json()["id"]
    return a, b


def test_similar_game_settings_status_backup(client):
    a, b = _add_two(client)
    sim = client.get(f"/api/cigars/{a}/similar").json()
    assert any(x["id"] == b and x["similarity"] >= 95 for x in sim)
    assert all(x["id"] != a for x in sim)

    # Bewertung zieht 1 Stück ab
    client.put(f"/api/cigars/{a}/humidor", json={"quantity": 2})
    client.post(f"/api/cigars/{a}/sessions", json={"overall": 7, "take_from_humidor": True})
    assert client.get(f"/api/cigars/{a}").json()["humidor"]["quantity"] == 1
    client.post(f"/api/cigars/{a}/sessions", json={"overall": 7})
    assert client.get(f"/api/cigars/{a}").json()["humidor"]["quantity"] == 1

    # Spiel
    cands = client.get("/api/game/candidates").json()
    assert {c["id"] for c in cands} >= {a, b} and "aromas" not in cands[0]
    truth_guess = {"holz": 4, "pfeffer": 4, "gras": 2, "frucht": 2, "creme": 5, "suess": 4,
                   "nuss": 3, "schoko": 6, "kaffee": 5, "toast": 2, "leder": 3, "erde": 4}
    r = client.post(f"/api/game/{a}/guess", json={"aromas": truth_guess}).json()
    assert r["score"] == 100 and r["score_abs"] == 100 and r["score_rel"] == 100 and len(r["hits"]) == 12
    assert r["top3_hits"] == 3
    r2 = client.post(f"/api/game/{a}/guess", json={"aromas": {k: 0 for k in truth_guess}}).json()
    assert r2["score"] < 30 and r2["previous_best"] == 100
    st = client.get("/api/game/stats").json()
    assert st["rounds"] == 2 and st["best"] == 100 and st["per_aroma"]["schoko"] == -2.5  # 0 wird auf 1 angehoben
    assert st["avg_abs"] is not None and st["avg_rel"] is not None

    # Einstellungen
    assert client.get("/api/settings").json()["theme"] == "system"
    assert client.put("/api/settings", json={"theme": "dark", "foo": 1}).json()["theme"] == "dark"

    # Status und Komplett-Backup
    status = client.get("/api/status").json()
    assert status["counts"]["cigars"] >= 2 and status["counts"]["game_rounds"] == 2
    resp = client.get("/api/backup/full")
    assert resp.status_code == 200
    import io, zipfile
    z = zipfile.ZipFile(io.BytesIO(resp.content))
    names = z.namelist()
    assert "data/cigarumo.db" in names and "STAND.md" in names
    assert any(n.startswith("source/backend/app/") for n in names)
    assert not any("node_modules" in n or n.startswith("source/.git/") for n in names)


def test_remote_game_and_humidor_stats(client, monkeypatch):
    # Zigarre von cigarworld spielen, ohne sie anzulegen
    other = "https://www.cigarworld.de/zigarren/nicaragua/freund-zigarre-toro-91111111_22222"
    before = len(client.get("/api/cigars").json())
    r = client.post("/api/game/remote", json={"url": other}).json()
    assert r["kind"] == "remote" and r["key"] == "91111111_22222"
    assert len(client.get("/api/cigars").json()) == before  # nicht in der Sammlung
    g = client.post("/api/game/remote/91111111_22222/guess", json={"aromas": {"schoko": 6}}).json()
    assert 0 <= g["score"] < 100 and g["truth"]["schoko"] == 6
    st = client.get("/api/game/stats").json()
    assert st["recent"][0]["remote"] is True and st["recent"][0]["name"] == "Rocky Patel The Edge Maduro Toro"
    assert client.post("/api/game/remote", json={"url": other.replace("_22222", "")}).status_code == 400
    assert client.post("/api/game/remote/999_1/guess", json={"aromas": {}}).status_code == 410

    # Humidor-Statistik mit fehlenden Daten: eine verknüpfte Zigarre, eine ohne Preis/Daten
    a = client.post("/api/cigars", json={"url": URL}).json()["id"]
    client.put(f"/api/cigars/{a}/humidor", json={"quantity": 3, "purchase_price": 8.0})
    from sqlmodel import Session
    from app.db import engine
    from app.models import Brand, Cigar, HumidorItem, Series
    with Session(engine) as s:
        b = Brand(name="Unbekannte Marke"); s.add(b); s.flush()
        se = Series(brand_id=b.id, name="X"); s.add(se); s.flush()
        cg = Cigar(series_id=se.id, name="Ohne Alles"); s.add(cg); s.flush()
        s.add(HumidorItem(cigar_id=cg.id, quantity=2)); s.commit()
        lonely = cg.id
    st = client.get("/api/stats/humidor").json()
    assert st["pieces"] >= 5
    assert any(x["id"] == lonely for x in st["issues"]["no_price"])
    assert any(x["id"] == lonely for x in st["issues"]["not_linked"])
    dists = {d["key"]: d["items"] for d in st["distributions"]}
    assert dists["country"][-1]["label"] == "unbekannt"
    filler = {x["label"]: x["pieces"] for x in dists["filler_country"]}
    assert filler["Honduras"] >= 1.5 and filler["Nicaragua"] >= 1.5  # gleichmäßig aufgeteilt
    assert round(sum(x["share"] for x in dists["country"])) == 100
    assert st["value_pieces"] < st["pieces"]


def test_wishlist(client):
    friend = "https://www.cigarworld.de/zigarren/nicaragua/freund-tipp-toro-93333333_44444"
    r = client.post("/api/wishlist", json={"url": friend}).json()
    assert r["new"] is True
    c = next(x for x in client.get("/api/cigars").json() if x["id"] == r["id"])
    assert c["wish_only"] is True and c["wish"] is True and c["stock"] == 0
    # nochmal merken: keine Dublette
    assert client.post("/api/wishlist", json={"url": friend}).json() == {**r, "new": False}
    # gekauft -> gehört zur Sammlung
    client.put(f"/api/cigars/{r['id']}/humidor", json={"quantity": 2, "wish": False})
    c = next(x for x in client.get("/api/cigars").json() if x["id"] == r["id"])
    assert c["wish_only"] is False and c["stock"] == 2 and c["wish"] is False
    assert client.post("/api/wishlist", json={"url": friend.replace("_44444", "")}).status_code == 400


def test_choice_mode(client):
    a = client.post("/api/cigars", json={"url": URL}).json()["id"]
    for level, n in (("easy", 3), ("medium", 4), ("hard", 6)):
        r = client.get(f"/api/game/{a}/choices", params={"level": level}).json()
        assert len(r["options"]) == n and "correct" not in r["options"][0]
    r = client.get(f"/api/game/{a}/choices", params={"level": "hard"}).json()
    # richtige Antwort durch Probieren: erste Antwort auswerten
    res = client.post(f"/api/game/choice/{r['round']}", json={"token": r["options"][0]["token"]}).json()
    assert res["answer"] in {o["token"] for o in r["options"]}
    assert sum(1 for o in res["options"] if o["correct"]) == 1
    assert client.post(f"/api/game/choice/{r['round']}", json={"token": "x"}).status_code == 410
    st = client.get("/api/game/stats").json()
    assert st["levels"]["hard"]["rounds"] >= 1
    assert client.get(f"/api/game/{a}/choices", params={"level": "x"}).status_code == 400
