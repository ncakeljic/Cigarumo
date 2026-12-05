# Hinweise für KI-Assistenten

Lies zuerst **`docs/PROJECT.md`** – dort stehen Zweck, Architektur, Datenmodell, das Auslesen von
cigarworld.de, Betrieb und Konventionen von Cigarumo.

Kurzfassung der Regeln:

- UI, Meldungen und Code-Kommentare auf Deutsch, Anrede „Du“.
- Backend: Python 3.12, FastAPI, SQLModel/SQLite (`backend/app`). Tests: `cd backend && pytest`.
- Frontend: SvelteKit 2 + Svelte 5 (Runes), statisch gebaut (`frontend`). Prüfen: `npm run build`.
- Schemaänderungen: Modell anpassen; einfache Fälle erledigt `migrations.py` automatisch, sonst dort eine
  idempotente Migration ergänzen. Nutzerdaten nie überschreiben.
- cigarworld.de nur über `scraper/client.py` abrufen (Mindestabstand 5 s), keine per robots.txt gesperrten Pfade.
- Abrufe im Frontend mit `CW('…')` markieren (Ladebalken).
- Windows-Skripte (`*.ps1`) nur ASCII und CRLF.
- Nach jeder Änderung: Tests + Build, `docs/PROJECT.md` (Funktionen, API, Änderungsverlauf) und `VERSION` aktualisieren.
