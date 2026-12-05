# Cigarumo – Projektbeschreibung

> Diese Datei beschreibt Cigarumo vollständig: Zweck, Funktionen, Architektur, Datenmodell, das Auslesen
> von cigarworld.de, Betrieb und Weiterentwicklung. Sie ist so geschrieben, dass ein Mensch oder eine
> beliebige KI das Projekt ohne weiteren Kontext übernehmen und weiterbauen kann.
> **Bei jeder Änderung am Projekt diese Datei mit aktualisieren** (vor allem „Änderungsverlauf“).

Stand: Dezember 2026 · Version siehe `VERSION`

---

## 1. Worum es geht

Cigarumo ist eine **private Zigarren-Sammlung im Stil von Parfumo** (Parfum-Datenbank), betrieben von
einer einzelnen Person auf einem **Raspberry Pi 4 (4 GB, nur SD-Karte)** im Heimnetz. Es gibt kein Login,
keinen Zugriff von außen und keine Veröffentlichung.

Der Kern: Der Nutzer fügt eine Zigarre per Name oder cigarworld.de-Link hinzu. Cigarumo holt Fakten,
Preise, Bild, Rezensionen und das **Community-Aromaprofil** automatisch von cigarworld.de. Der Nutzer
ergänzt eigene Sessions (Bewertung, Rauchdauer, Notizen, optional eigenes Aromaprofil), verwaltet seinen
Humidor und vergleicht Zigarren.

Ursprung: Der Nutzer führte vorher eine Excel-Tabelle (47 Zigarren, Aromawerte von cigarworld,
Kommentare). Diese wurde einmalig importiert (siehe Abschnitt 7).

Sprache der Oberfläche und der Kommentare im Code: **Deutsch**. Anrede in der UI: „Du“.

---

## 2. Funktionen (Stand jetzt)

| Bereich | Funktion |
| --- | --- |
| Sammlung (`/`) | Formate derselben Serie (gleiche `series_id`) werden zu einer Karte zusammengefasst (Durchschnitts-Aromarose, Preisspanne, Summe Bestand); ein Klick klappt die Formate auf, ein Format öffnet den Steckbrief. Bei aktiver Suche oder „Gruppieren nach Format“ erscheinen die Formate einzeln. Karten mit Vorschau (Dynamisch = Bild, beim Drüberfahren Aromarose / nur Aroma / nur Bild), Suche, Sortierung (Name, Preis, Note, Stärke, zuletzt geraucht, Bestand) mit umkehrbarer Richtung, Filter-Chips (Status, Stärke, Land, Deckblatt, Format), Gruppierung (Marke, Land, Deckblatt, Format), Humidor-Wert, Auswahl für Vergleich |
| Seitenleiste | Ab 1100 px Breite öffnet ein Klick den Steckbrief rechts (`/?c=<id>`), schließbar; auf kleinen Bildschirmen eigene Seite `/cigar/<id>` |
| Steckbrief | Bild, Preise, Aromarose (Community + eigene Wahrnehmung als Linie), 8 Eigenschaftsbalken, Humidor (Stück, Kaufpreis, Wunschliste, Notiz), Preisverlauf (Stufenlinie ab 01.01.2024), ähnliche Zigarren, „Vergleichen mit …“, Sessions, Fakten, Rezensionen, nachträgliches Verknüpfen mit cigarworld |
| Sessions | Datum optional, Rauchdauer, Note 1–10, Stärke/Abbrand/Zug 0–8, Getränk, Anlass, Notizen, eigenes Aromaprofil; beim Anlegen optional 1 Stück aus dem Humidor abziehen |
| Hinzufügen (`/add`) | Suche im lokalen Katalog (aus der cigarworld-Sitemap) oder Link einfügen; Serien-Link → Formatauswahl; Sampler-Link → Sampler-Import; Liste „Zuletzt hinzugefügt“ (10 neueste) |
| Humidor-Statistik | Runder Knopf unten links (überall): Stück, Sorten, Wert heute, Ø Preis, bezahlt, Wunschliste, wertvollste Bestände, Anteile nach Herkunftsland, Deckblatt-Art/-Sorte/-Land, Umblatt-Land, Einlage-Länder, Stärke, Format, Herstellungsart, Preisklasse, Marke. Fehlende Daten werden ausgewiesen: Stück ohne Preis (nicht im Wert), Preise nur aus der Excel, nicht verknüpfte Zigarren (Angaben „unbekannt“) |
| Sampler-Import | Liest die Zigarrenliste aus der Sampler-Beschreibung, erkennt Ersatz-Zigarren („(Aktuelle … 6,70 €)“), Katalog-Matching für Einträge ohne Link, Übernahme in Sammlung + Humidor |
| Wunschliste (`/wunschliste`) | Zigarren merken – auch ohne sie in die Sammlung aufzunehmen (`cigar.wish_only`): aus der Suche dort, per ☆ bei den Suchtreffern unter „Hinzufügen“ oder nach einer Spielrunde. Zeigt Preis, Preisänderung seit dem Merken, Verfügbarkeit; „Gekauft“ legt Stück in den Humidor (gehört dann zur Sammlung), „Entfernen“. Nur gemerkte Zigarren erscheinen nicht in der Sammlung |
| Teilen | Im Steckbrief „Teilen“: erzeugt im Browser ein PNG (1080 × 1350) mit Bild, Name, Eckdaten, Note, Aromarose (optional mit eigener Wahrnehmung), dominanten Aromen und letzter Notiz. „Teilen …“ über das Teilen-Menü des Geräts (nur über HTTPS verfügbar), sonst „Bild speichern“ |
| Vergleich (`/compare?ids=1,2`) | Bis zu 4 Zigarren, überlagerte Aromarosen, Eigenschaften, Tabelle |
| Aroma-Spiel (`/spiel`) | Zigarre aus der Sammlung (zufällig/Liste) **oder beliebige Zigarre von cigarworld** über die Katalogsuche (z. B. bei Freunden geraucht – landet nicht in Sammlung/Humidor, kann nach der Runde optional aufgenommen werden). Vier Stufen: **Leicht/Mittel/Schwer** = aus 3/4/6 Aromadiagrammen das richtige wählen (Ablenker nach Ähnlichkeit: echte Profile anderer Zigarren der Sammlung und einzelner Rezensionen; Ähnlichkeitsband leicht < 80 %, mittel 78–88 %, schwer 86–98,5 %; reichen echte Profile nicht, werden Varianten der richtigen Zigarre erfunden – je schwerer, desto kleiner die Abweichung); nach der Antwort Auflösung mit Herkunft und Ähnlichkeit jedes Diagramms, Trefferquote je Stufe. **Profi** = Aromen selbst schätzen (12 Schieber 1–8, Start bei 1, Live-Rose), Auflösen mit zwei Wertungen: **Werte (absolut)** = 100 × (1 − mittlere Abweichung / 4) und **Profil (relativ)** = Pearson-Korrelation × 100 (passt die Form, auch wenn alles höher/tiefer geschätzt wurde); Gesamt = Mittel aus beiden; dazu Top-3-Treffer und „insgesamt zu hoch/zu niedrig“, Statistik und „Deine Tendenz“ (über-/unterschätzte Aromen) |
| Einstellungen (`/einstellungen`) | Design (System/Hell/Dunkel), Standard-Vorschau, Humidor-Abzug vorauswählen, Komplett-Backup (ZIP), DB-Backup, Jobs manuell starten, Status, Projektbeschreibung anzeigen |
| Hintergrund | Ladebalken bei allen cigarworld-Abrufen; nächtliches DB-Backup; wöchentlicher Preis- und Katalogabgleich |
| Mobil | Navigation unten, iPhone „Zum Home-Bildschirm“ (PWA-Manifest) |

Bewusst **nicht** umgesetzt: Getränke-Empfehlungen (Recherche ergab: nur ~1–2 % der cigarworld-Rezensionen
nennen echte Pairings, keine andere Quelle liefert strukturierte Daten pro Zigarre; vom Nutzer verworfen).

---

## 3. Architektur

```
Browser (PC, Mac, iPhone)  ──HTTP──▶  Raspberry Pi: Docker-Container "cigarumo" (Port 80 → 8000)
                                        ├─ FastAPI (Python 3.12)       /api/*   REST
                                        ├─ statische SvelteKit-App     /        Single-Page-App
                                        ├─ APScheduler                 Backups, Abgleiche
                                        └─ httpx ──▶ www.cigarworld.de (Produktseiten, Sitemap, Bilder)
                                      Volume ~/cigarumo-data → /data
                                        ├─ cigarumo.db (SQLite, WAL)
                                        ├─ images/<variant_id>.jpg
                                        └─ backups/cigarumo-YYYY-MM-DD_HHMM.db
```

- **Ein Container** enthält alles. Mehrstufiges `Dockerfile`: Node 22 baut das Frontend, Python 3.12-slim
  führt das Backend aus und liefert `static/` aus. Der Quellcode wird zusätzlich nach `/app/source` kopiert
  (für das Komplett-Backup).
- **Kein SSR**: SvelteKit mit `adapter-static`, `fallback: 'index.html'`, `ssr = false`. Das Backend
  liefert für jeden Nicht-API-Pfad `index.html` aus (`main.py`, Route `/{path:path}`).
- **Lokal-first**: Alle Daten in einer SQLite-Datei. Keine externen Dienste außer cigarworld.de.

### Ordnerstruktur

```
backend/
  app/
    main.py          App, Lifespan (Import, Ergänzen, Katalog), Scheduler, SPA-Auslieferung
    config.py        Pfade und Einstellungen per Umgebungsvariable
    db.py            Engine (SQLite, WAL, Foreign Keys), init_db (+ Migrationen), backup_now
    migrations.py    Automatische Schema-Anpassungen (Spalten ergänzen, NOT NULL lockern)
    models.py        SQLModel-Tabellen (siehe Abschnitt 4)
    aromas.py        Reihenfolge/Labels der 12 Aromen und 8 Eigenschaften, Kodierung
    services.py      Logik: Zigarre anlegen/aktualisieren, Katalog, Sampler, Jobs
    importer.py      Einmaliger Excel-Import aus seed/excel_seed.json
    api.py           REST: Katalog, Zigarren, Sessions, Humidor, Sampler, Backups
    api_extra.py     REST: ähnliche Zigarren, Spiel, Einstellungen, Status, Jobs, Komplett-Backup
    scraper/
      client.py      HTTP mit Mindestabstand (Lock + 5 s), User-Agent
      parser.py      Reine Parser: Formatseite, Serienseite, Sampler, Sitemap
    seed/excel_seed.json   Ursprüngliche Excel-Daten mit cigarworld-Zuordnung
  tests/             pytest (Parser, API-Durchstich, Import/Migration), fixtures/ mit echten HTML-Ausschnitten
  requirements.txt
frontend/
  src/
    app.html, app.css       Grundgerüst, Farbvariablen (hell/dunkel)
    lib/
      api.js                fetch-Wrapper, Ladebalken-Store (loading), Aroma-/Eigenschaftslisten, Farben
      settings.js           Einstellungen (Server + localStorage-Kopie), setzt data-theme
      AromaRose.svelte      SVG-Polardiagramm (12 Segmente, Skala 0–8), Füllung oder Umriss
      PropBars.svelte       Eigenschaftsbalken (mehrere Reihen für Vergleich)
      PriceChart.svelte     Preisverlauf als Stufenlinie
      CigarCard.svelte      Karte in der Sammlung (Vorschau-Modi)
      SeriesCard.svelte     zusammengefasste Karte für mehrere Formate einer Serie (aufklappbar)
      CigarDetail.svelte    Steckbrief (Seite und Seitenleiste)
      SessionForm.svelte    Session anlegen/bearbeiten
      SamplerImport.svelte  Sampler-Vorschau und Übernahme
      HumidorStats.svelte   Statistik-Schublade (Knopf unten links im Layout)
      ShareDialog.svelte, shareCard.js   Teilen-Bild erzeugen (SVG → Canvas → PNG) und teilen/speichern
    routes/
      +layout.svelte        Kopf, Ladebalken, Navigation (oben / unten auf dem Handy)
      +page.svelte          Sammlung
      add/                  Hinzufügen (Zigarre/Serie/Sampler)
      cigar/[id]/           Steckbrief als Seite
      compare/              Vergleich
      spiel/                Aroma-Spiel
      wunschliste/          Wunschliste
      einstellungen/        Einstellungen, Backup, Status
  package.json            SvelteKit 2, Svelte 5 (Runes), Vite 6, adapter-static 3 (bewusst gepinnt)
docs/PROJECT.md           diese Datei
AGENTS.md                 Kurzanleitung für KI-Assistenten
VERSION                   Versionsnummer
Dockerfile, docker-compose.yml, .dockerignore, .gitattributes, .gitignore
deploy.ps1, deploy-direct.ps1, backup-holen.ps1   Windows-Skripte des Nutzers
README.md                 Kurzanleitung für den Nutzer
```

---

## 4. Datenmodell (SQLite über SQLModel)

Grundsatz: **Was cigarworld sagt** (Snapshot, Review) wird mit Datum gespeichert und nie mit **dem, was
der Nutzer sagt** (SmokeSession, HumidorItem, GameRound) vermischt.

| Tabelle | Zweck | Wichtige Felder |
| --- | --- | --- |
| `brand` | Marke | name (eindeutig), cw_path |
| `series` | Serie | brand_id, name, cw_series_id (eindeutig, z. B. `90009612`) |
| `cigar` | Konkretes Format | wish_only (nur gemerkt, nicht Teil der Sammlung), series_id, name, format_name, cw_variant_id (eindeutig, z. B. `90009612_21468`), cw_url, Maße (length_cm/in, ring_gauge, diameter_cm), Tabak (wrapper/binder/filler × country/variety/property), manufacture (TAM/TAF/HAM/MM), tabacalera, boxpressed, flavored, image_url, image_file, facts_json (alle Rohfakten), delisted |
| `snapshot` | Ein Abruf | cigar_id, fetched_at, source (`cigarworld` oder `excel`), price_single, price_box, box_size, available, 12× `aroma_*`, aroma_count, 8× `prop_*`, rating_value/count, smoke_minutes_estimate |
| `review` | Rezension (erste Seite) | cw_review_id (eindeutig), author, date, text, price_value/quality/strength (1–8), 12× `aroma_*` |
| `smokesession` | Einmal geraucht | cigar_id, date (optional), duration_min, overall (1–10), strength/burn/draw (0–8), drink, occasion, notes, 12× `aroma_*` (optional) |
| `humidoritem` | Bestand (1 pro Zigarre) | cigar_id (eindeutig), quantity, wish, purchase_price, purchase_date, shop, note |
| `catalogentry` | Suchindex aus Sitemap | variant_id, url, name (aus Slug), country, lastmod |
| `samplerimport` | Protokoll | name, url, price, imported_at, items_json |
| `gameround` | Aroma-Spiel | cigar_id (leer bei Zigarren außerhalb der Sammlung oder wenn gelöscht), cw_variant_id, name, truth_json (Vergleichswerte der Runde), played_at, score (0–100, Gesamt; im Auswahlmodus 100 = richtig, 0 = falsch), score_abs, score_rel, mode (leer/`draw` = Profi, `easy`/`medium`/`hard`), 12× `aroma_*` (Schätzung) |
| `meta` | Schlüssel/Wert | `catalog_updated`, `excel_import_v1`, `prices_last_run`, `prices_last_result`, `last_error`, `setting.<name>` (JSON) |

Aromen werden als einzelne Spalten gespeichert (`aroma_holz` … `aroma_erde`), Skala **1–8**.
Der „aktuelle“ Stand einer Zigarre ist ihr neuester Snapshot. Der Preisverlauf sind alle Snapshots
(ein Punkt pro Tag).

**Migrationen**: `migrations.py` läuft bei jedem Start nach `create_all`: ergänzt fehlende, nullable
Spalten per `ALTER TABLE` und baut Tabellen neu auf, wenn eine Spalte im Modell optional wurde, in der DB
aber NOT NULL ist. Für komplexere Änderungen (Umbenennen, Datentyp) dort eine gezielte, idempotente
Migration ergänzen. Neue Tabellen entstehen automatisch.

---

## 5. cigarworld.de auslesen

Alle Abrufe laufen über `scraper/client.py`: höchstens **eine Anfrage alle 5 Sekunden** (globaler Lock). cigarworld begrenzt Seitenaufrufe selbst: zu schnelle Aufrufe liefern HTTP 429 „PageViewCount restriction – Bitte warten Sie 5 Sekunden“; der Client wartet dann 6/12/18 s und versucht es bis zu dreimal erneut,
User-Agent `Cigarumo/0.1 (private Zigarrensammlung)`. Nur Produkt-, Serien- und Sampler-Seiten, Bilder und
`sitemap_de.xml`. Die `robots.txt` sperrt u. a. `/shop/suche`, `/ajax/`, `phvon=`, `phsort=` – diese werden
**nicht** genutzt. Die AGB enthalten (Stand 12/2026) keine Klausel zu automatisiertem Abruf.

### URLs
- Format: `/zigarren/<land>/<slug>-<serienId>_<variantenId>` (Kuba: `/zigarren/kuba/<kategorie>/…`)
- Serie: `/zigarren/<land>/<slug>-<serienId>`
- Sampler: `/zigarren/sampler/<slug>-<id>_<id>`
- `/en/`-Präfix wird entfernt, Query-Parameter verworfen (`normalize_url`).

### Formatseite (`parse_product`)
| Daten | Fundort |
| --- | --- |
| Name, Marke, Bild, Preise (Einzel = eligibleQuantity 1, Kiste = größere Menge), Verfügbarkeit, Rating 1–8 | JSON-LD `Product` |
| Land, Marke, Serie, Format | JSON-LD `BreadcrumbList` |
| Fakten (SKU, MPN, Im Sortiment seit, Herstellungsart, Länge, Ringmaß/Durchmesser, Deckblatt/Umblatt/Einlage Land/Sorte/Eigenschaft, Tabacalera, Boxpressed, Aromatisiert, teils Format) | `.VariantInfo-item` → `.VariantInfo-itemName` / `.VariantInfo-itemValue` |
| **Aromaprofil (Durchschnitt)** | `#tab-pane-tasting canvas.aromaimg`, Attribut `data-content` = 12 Ziffern |
| **Eigenschaften** | dasselbe Canvas, `data-props` = 8 Ziffern |
| Anzahl Aromabewertungen | Text „Durchschnittliche Aromabewertung (49)“ |
| Rezensionen | `.phlisteeintrag` (id `phcontainer<id>`), `.phhumidor`, `.phdatum`, `.phmeinung`, Sterne in `.phwertung` (Preis/Leistung), `.phkrit1` (Qualität), `.phkrit2` (Stärke): Anzahl Icons ohne Klasse `inactive`; eigenes `canvas.aromaimg` pro Rezension |

**Reihenfolge der Aroma-Ziffern** (aus dem Seitenskript `NameArrObj.AromaNamenArr`):
Holz, Pfeffer, Gras, Frucht, Creme, Süß, Nuss, Schokolade, Kaffee, Toast, Leder, Erde.
**Eigenschaften** (`PropsNameArr`): Preis/Leistung, Verarbeitung, Stärke, Rauchvolumen, Zugwiderstand,
Abbrandverhalten, Aromavielfalt, Aromaintensität. Das Zeichenskript teilt durch 8. **Werte reichen von 1 bis 8, eine 0 kommt nicht vor** (Stichprobe 12/2026: 17 Durchschnitts- und 116 Rezensionsprofile; einzig eine ungültige Nullfolge `00000000` = „nicht bewertet“). Deshalb starten alle Regler und Standardwerte bei 1 (`AROMA_MIN`, `SCALE_MIN`); reine Nullfolgen werden als „kein Profil“ behandelt.
Beispiel `442254365234` = Holz 4, Pfeffer 4, Gras 2, … Erde 4. Fehlt das Canvas oder ist `data-content`
leer, gibt es (noch) kein Profil.

Rauchdauer gibt es nicht als Feld; `smoke_minutes_from_texts` schätzt sie als Median der in Rezensionen
genannten Werte („Rauchdauer 70 min“, „1,5 h“).

### Sitemap (`parse_sitemap`)
`/sitemap_de.xml` (≈ 10 MB) listet ≈ 5.700 Formate mit `lastmod`, aber **keine ausverkauften Formate**.
Daraus entsteht `catalogentry` (Name aus dem Slug). Ausverkaufte Formate sind per Link trotzdem abrufbar.

### Sampler (`parse_sampler`)
Inhalt steht in `#tab-pane-description` als `<li>`: Link zur Zigarre + Preis. Ersatz-Zigarren stehen als
Klammerzusatz ohne Link: `(Aktuelle Joya de Nicaragua Clasico Original Robusto 6,70€)`. Erkannt über
Schlüsselwörter (aktuell, ersetzt, Ersatz, statt, derzeit, momentan). Mengen wie „2x“ am Zeilenanfang.
Manche Sampler nennen nur Namen ohne Links → `match_catalog` (Token-Überlappung + Format-Hinweis).
Austausch-Hinweise außerhalb der Listenzeilen werden **nicht** erkannt (Nutzer wählt dann von Hand).

### Fehlerverhalten
404 → Zigarre `delisted`, letzter Snapshot bleibt. Fehlende Pflichtfelder → `ParseError` statt falscher Daten.
Fehler aus Jobs landen in `meta.last_error` (Anzeige in den Einstellungen).

**Testdateien** in `backend/tests/fixtures/` sind gekürzte echte Seiten. Ändert cigarworld das HTML: echte
Seite speichern, Fixture erneuern, Parser anpassen, Tests laufen lassen.

---

## 6. API (Auszug, alle unter `/api`)

| Methode + Pfad | Zweck |
| --- | --- |
| `GET /cigars` | Liste (Zusammenfassung inkl. series_id, Aromen, Preis, Stärke, Note, Bestand, Kaufpreis, Deckblatt, created_at, pending) |
| `POST /cigars {url}` | Format anlegen/aktualisieren (Sampler-URLs abgelehnt) |
| `GET /cigars/{id}` | Steckbrief inkl. snapshot, price_history, reviews, smoke_sessions, humidor |
| `POST /cigars/{id}/refresh` · `/link {url}` · `DELETE /cigars/{id}` | Aktualisieren · nachträglich verknüpfen · löschen |
| `GET /cigars/{id}/similar` | Ähnlichste Zigarren der Sammlung (Aromen 75 %, Stärke 25 %) |
| `POST /cigars/{id}/sessions` (`take_from_humidor`), `PUT/DELETE /sessions/{id}` | Sessions |
| `PUT /cigars/{id}/humidor` | Bestand, Wunschliste, Kaufpreis, Notiz – nur mitgeschickte Felder werden geändert |
| `POST /resolve {url}` | Typ erkennen: `variant`, `series` (Formate), `sampler` (aufgelöste Positionen) |
| `POST /sampler/import` | Sampler-Positionen übernehmen |
| `GET /catalog/search?q=&kind=sampler`, `GET /catalog/status`, `POST /catalog/refresh` | Suchindex |
| `GET /game/candidates`, `POST /game/{id}/guess`, `GET /game/stats` | Aroma-Spiel (Score = 100 × (1 − mittlere Abweichung / 4)) |
| `GET /game/{id}/choices?level=easy|medium|hard`, `GET /game/remote/{variant_id}/choices?level=…`, `POST /game/choice/{round} {token}` | Auswahlmodus: Optionen ohne Lösung (Runde im Arbeitsspeicher), Antwort liefert Lösung, Namen und Ähnlichkeiten |
| `POST /game/remote {url}`, `POST /game/remote/{variant_id}/guess` | Spiel mit beliebiger cigarworld-Zigarre ohne Speichern in der Sammlung (Vergleichswerte im Arbeitsspeicher; nach Neustart neu laden → 410) |
| `POST /wishlist {url}` | Zigarre merken (neu: wird geladen und als `wish_only` geführt). Eintrag gehört zur Sammlung, sobald Stück im Humidor sind, eine Session eingetragen oder sie über `POST /cigars` hinzugefügt wird |
| `GET /stats/humidor` | Humidor-Statistik inkl. `issues` (no_price, old_price, not_linked) und `distributions` (Anteile nach Stück, „unbekannt“ separat, Ländermischungen gleichmäßig aufgeteilt) |
| `GET/PUT /settings` | theme, preview, take_from_humidor |
| `GET /status`, `GET /jobs`, `POST /jobs/{prices,catalog,enrich,backup}` | Status und manuelle Jobs |
| `POST /backup`, `GET /backup/latest`, `GET /backup/full` | DB-Backup anlegen/laden, Komplett-ZIP |
| `GET /project-description` | diese Datei als Text |

---

## 7. Abläufe im Hintergrund

Beim Start (`main.py` → `_startup_tasks`, nicht bei `DISABLE_JOBS=1`):
1. **Excel-Import** einmalig (`meta.excel_import_v1`): legt Zigarren aus `seed/excel_seed.json` an
   (Preis + Aromen als Snapshot `source=excel` mit Datum **01.01.2024**, Kommentar → Session ohne Datum,
   „nicht geraucht“ → Humidor-Notiz, Menge → Humidor). Vorhandene Zigarren werden **nicht** verändert,
   sie bekommen nur den Excel-Preispunkt. 45 von 47 Zeilen sind mit cigarworld verknüpft; Mustique Amber
   Robusto und Rocky Patel Decade Robusto gibt es dort nicht mehr.
2. **Ergänzen**: alle verknüpften Zigarren ohne cigarworld-Snapshot abrufen.
3. **Suchindex** laden, falls leer oder älter als 7 Tage.

Zeitplan (APScheduler, Europe/Berlin): täglich 03:30 Backup (14 behalten) · montags 04:10 Suchindex ·
montags 04:40 Preise/Daten aller verknüpften, nicht ausgelisteten Zigarren (→ Preisverlauf).

---

## 8. Betrieb

- Pi: Raspberry Pi OS Lite 64-bit, Hostname `cigarumo` → `http://cigarumo.local`, Docker + Compose.
  Code in `~/cigarumo` (Git-Klon), Daten in `~/cigarumo-data`. Docker-Logs begrenzt, journald flüchtig
  (SD-Karte schonen). Deploy Key (nur lesen) für GitHub `ncakeljic/Cigarumo`.
- PC (Windows): Projektordner `Desktop\Cigarumo`.
  - `deploy.ps1`: Pi holt `origin/main` (`git reset --hard`), baut, startet.
  - `deploy-direct.ps1`: packt den lokalen Stand, ersetzt `~/cigarumo` (außer `.git`), baut, startet.
  - `backup-holen.ps1`: kopiert die Backups nach `Dokumente\Cigarumo-Backups`.
- Nützlich auf dem Pi: `docker compose logs -f`, `docker compose restart`, `docker compose ps`.

**Wiederherstellen aus Komplett-Backup:** `source/` als Projekt verwenden, `data/` nach `~/cigarumo-data/`
kopieren (Container vorher stoppen), `docker compose up -d --build`.

---

## 9. Lokal entwickeln und testen

```bash
cd backend && python -m venv .venv && . .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt pytest
pytest                                  # Parser, API, Import, Migration, Sampler, Spiel, Backup
DISABLE_JOBS=1 uvicorn app.main:app --reload       # Backend auf :8000

cd frontend && npm install && npm run dev          # Oberfläche auf :5173, /api → :8000
npm run build                                      # muss ohne Warnungen durchlaufen
```

Umgebungsvariablen: `DATA_DIR`, `STATIC_DIR`, `SOURCE_DIR`, `CW_MIN_INTERVAL`, `DISABLE_JOBS`, `USER_AGENT`,
`BACKUP_KEEP`.

---

## 10. Konventionen und Entscheidungen

- **Deutsch** in UI, Fehlermeldungen und Kommentaren; Anrede „Du“.
- Svelte 5 mit Runes (`$state`, `$derived`, `$props`, `$effect`); Stores nur für globale Dinge (`loading`, `settings`).
- Versionen gepinnt auf SvelteKit 2 / Vite 6 / adapter-static 3 (neuere Hauptversionen nicht geprüft).
- Farben nur über CSS-Variablen aus `app.css` (hell/dunkel); Produktbilder auf `--img-bg`.
- Jeder Abruf bei cigarworld im Frontend mit `api.post(..., CW('Text'))` → Ladebalken.
- Höflichkeit gegenüber cigarworld ist Pflicht: Mindestabstand, keine gesperrten Pfade, nur privat.
- Nutzerdaten nie überschreiben; cigarworld-Daten als Snapshots mit Datum.
- Windows-Skripte nur ASCII (PowerShell 5.1 liest UTF-8 ohne BOM falsch), CRLF; alles andere LF (`.gitattributes`).
- Neue Funktionen: Backend-Test in `backend/tests/` ergänzen, `npm run build` prüfen, diese Datei pflegen.

---

## 11. Bekannte Grenzen

- Ähnliche Zigarren nur innerhalb der eigenen Sammlung (der Katalog enthält keine Aromadaten; dafür
  müsste man tausende Seiten abrufen – bewusst nicht).
- Rezensionen: nur die erste Seite (Blättern ist per robots.txt gesperrt).
- Ersatz-Zigarren in Samplern nur bei Klammerzusatz in der Listenzeile.
- Keine Mehrbenutzer-Funktionen, kein Login, keine Synchronisation außerhalb des Heimnetzes.
- SD-Karte als einziger Speicher: Komplett-Backup regelmäßig herunterladen.

## 12. Ideen für später

Rauch-Timer mit Notizen je Drittel · Schnell-Aromen per Tipp · Spracheingabe · HTTPS im Heimnetz (z. B. Tailscale) für Teilen-Menü, Offline-Modus und Push · Aroma je Drittel · Fotos zu Sessions · Geschmacksprofil des Nutzers +
Kaufvorschläge · „Was rauche ich heute?“ · Lagerdauer-Hinweise · Humidor-Klima (Sensor am Pi) ·
Preisalarm (z. B. ntfy) · Kisten-Rechner · Ausgaben-Statistik · Excel-Export · Restore per Upload.

---

## 13. Änderungsverlauf

| Version | Inhalt |
| --- | --- |
| 0.1 | Grundgerüst: FastAPI + SQLite + Scraper, SvelteKit-Oberfläche (Sammlung, Hinzufügen, Steckbrief, Vergleich), Docker, Deploy-Skripte |
| 0.2 | Excel-Import (47 Zigarren, Preise 01.01.2024), Session-Datum optional (+ Migration), Vorschau-Umschalter, Preisverlauf, wöchentlicher Abruf aller Zigarren |
| 0.3 | Vorschau-Dropdown inkl. Dynamisch-Modus, Sortierrichtung, Steckbrief als Seitenleiste, Sampler-Import mit Ersatz-Erkennung |
| 0.8 | Sammlung: Formate einer Serie zu einer aufklappbaren Karte zusammengefasst (nicht bei Suche) |
| 0.7 | Aroma-Spiel mit Schwierigkeitsstufen (aus 3/4/6 Diagrammen wählen) neben dem Profi-Modus; Statistik je Stufe; Formular-Initialwerte per `untrack` (keine Compiler-Warnungen) |
| 0.6 | Wunschliste (auch ohne Sammlung), Teilen-Bild, Spiel mit Absolut- und Profil-Wertung, Aromaskala 1–8 (Regler/Standard ab 1), Umgang mit cigarworld-Sperre (HTTP 429), Humidor-Änderungen nur für mitgeschickte Felder; Navigation: Wunschliste statt Vergleich in der Handy-Leiste |
| 0.5 | Aroma-Spiel mit beliebigen cigarworld-Zigarren (ohne Sammlung), „Zuletzt hinzugefügt“, Humidor-Statistik (Knopf unten links) mit Behandlung fehlender Preise/Daten; Spielrunden bleiben beim Löschen einer Zigarre erhalten |
| 0.4 | Ladebalken, ähnliche Zigarren, Humidor-Abzug beim Eintragen, Humidorwert, Dunkles Design, Filter-Chips, Gruppierung, Handy-Navigation, Vergleich aus dem Steckbrief, Aroma-Spiel, Einstellungsseite mit Status/Jobs, Komplett-Backup mit Quellcode und dieser Beschreibung |
