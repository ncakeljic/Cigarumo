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
