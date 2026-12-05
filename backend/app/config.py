"""Zentrale Einstellungen, per Umgebungsvariable überschreibbar."""
import os
from pathlib import Path

DATA_DIR = Path(os.environ.get("DATA_DIR", Path(__file__).resolve().parents[2] / "data"))
DB_PATH = DATA_DIR / "cigarumo.db"
IMAGE_DIR = DATA_DIR / "images"
BACKUP_DIR = DATA_DIR / "backups"
BACKUP_KEEP = int(os.environ.get("BACKUP_KEEP", "14"))

# Ordner mit der gebauten Oberfläche (im Docker-Image vorhanden, lokal optional)
STATIC_DIR = Path(os.environ.get("STATIC_DIR", Path(__file__).resolve().parents[1] / "static"))

# Quellcode des Projekts (für das Komplett-Backup); im Docker-Image unter /app/source
SOURCE_DIR = Path(os.environ.get("SOURCE_DIR", Path(__file__).resolve().parents[2]))

CW_BASE = "https://www.cigarworld.de"
USER_AGENT = os.environ.get("USER_AGENT", "Cigarumo/0.1 (private Zigarrensammlung)")
# Mindestabstand zwischen zwei Anfragen an cigarworld (Sekunden)
CW_MIN_INTERVAL = float(os.environ.get("CW_MIN_INTERVAL", "5"))
# Automatische Jobs ausschalten (z. B. bei Tests)
DISABLE_JOBS = os.environ.get("DISABLE_JOBS") == "1"

for d in (DATA_DIR, IMAGE_DIR, BACKUP_DIR):
    d.mkdir(parents=True, exist_ok=True)
