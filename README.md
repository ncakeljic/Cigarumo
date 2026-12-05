# Cigarumo

Private Zigarren-Sammlung im Stil von Parfumo. Läuft als Web-App auf einem Raspberry Pi im Heimnetz
und holt Fakten, Preise und Aromaprofile automatisch von cigarworld.de.

Im Browser: **http://cigarumo.local** – auf dem iPhone in Safari „Teilen › Zum Home-Bildschirm“.

## Für die Weiterentwicklung

Die vollständige Beschreibung von Funktion und Architektur steht in **`docs/PROJECT.md`**
(Hinweise für KI-Assistenten: `AGENTS.md`). In der App unter *Einstellungen › Backup* gibt es ein
Komplett-Backup als ZIP: Datenbank, Bilder, Quellcode und diese Beschreibung.

## Aufbau

```
backend/    Python (FastAPI) – API, Scraper, SQLite, nächtliche Jobs
  app/scraper/parser.py   liest cigarworld-Seiten aus (Aromen, Fakten, Preise, Rezensionen)
  tests/                  Tests mit gespeicherter Beispielseite
frontend/   SvelteKit – Oberfläche (Sammlung, Hinzufügen, Steckbrief, Vergleich)
Dockerfile, docker-compose.yml   alles in einem Container
deploy.ps1          Deploy über GitHub
deploy-direct.ps1   Deploy direkt vom PC (ohne Commit)
backup-holen.ps1    Backups vom Pi auf den PC kopieren
```

Daten liegen auf dem Pi in `~/cigarumo-data` (Datenbank `cigarumo.db`, `images/`, `backups/`)
und bleiben bei jedem Update erhalten.

## Auf den Pi bringen

Die Skripte gehen von `nikol@cigarumo.local` aus. Anderer Benutzer oder IP:
`.\deploy.ps1 -Target benutzer@192.168.x.y`

**Über Git** (empfohlen, so ist klar, welcher Stand läuft):

```powershell
git add -A
git commit -m "Was sich geändert hat"
git push
.\deploy.ps1
```

**Direkt** (schnell testen, ohne Commit):

```powershell
.\deploy-direct.ps1
```

Blockiert Windows die Skripte („Ausführung von Skripts ist deaktiviert“), einmalig ausführen:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Der erste Build auf dem Pi dauert einige Minuten, spätere Builds nutzen den Cache.

## Nützliche Befehle auf dem Pi

```bash
cd ~/cigarumo
docker compose logs -f          # Protokoll live ansehen
docker compose restart          # neu starten
docker compose ps               # Status
ls ~/cigarumo-data/backups      # Backups
```

## Lokal entwickeln (Windows)

Backend (Python 3.12):

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt pytest
pytest
$env:DISABLE_JOBS="1"; uvicorn app.main:app --reload
```

Oberfläche (Node 22), in einem zweiten Fenster:

```powershell
cd frontend
npm install
npm run dev
```

Dann http://localhost:5173 öffnen – `/api` wird an das Backend auf Port 8000 weitergeleitet.

## Automatische Jobs (auf dem Pi)

| Wann | Was |
| --- | --- |
| täglich 03:30 | Backup der Datenbank nach `~/cigarumo-data/backups` (14 werden behalten) |
| montags 04:10 | Suchindex aus der cigarworld-Sitemap aktualisieren |
| montags 04:40 | Preise und Daten aller mit cigarworld verknüpften Zigarren abrufen (Preisverlauf) |

## Sampler

„+ Sampler“ auf der Startseite (oder einfach einen Sampler-Link bei „Hinzufügen“ einfügen) liest die
Zigarren aus der Sampler-Beschreibung. Ersatz-Zigarren, die dort in Klammern genannt sind
(„Aktuelle … 6,70 €“), sind vorausgewählt; pro Position lässt sich auf das Original umschalten.
Alle übernommenen Zigarren landen in der Sammlung und im Humidor (Stückzahl wird hochgezählt).

## Excel-Import

Beim ersten Start übernimmt der Pi einmalig die Werte aus `backend/app/seed/excel_seed.json`
(Deine ursprüngliche Excel, Preise mit Datum 01.01.2024). Bereits vorhandene Zigarren werden nicht
verändert, sie bekommen nur den Excel-Preis als ersten Punkt im Preisverlauf. Danach ergänzt der Pi
im Hintergrund Bilder, Fakten und aktuelle Preise von cigarworld (ca. 10 Minuten).

## Fairness gegenüber cigarworld

Cigarumo ruft nur Produktseiten, Serienseiten, Bilder und die Sitemap ab – höchstens eine Anfrage
alle 5 Sekunden, nur für den privaten Gebrauch. Gesperrte Pfade aus der robots.txt werden nicht genutzt.
