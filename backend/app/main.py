"""Einstiegspunkt: API, Bilder, gebaute Oberfläche und Hintergrund-Jobs."""
import asyncio
import logging
from contextlib import asynccontextmanager

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import config, db, services
from .api import router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("cigarumo")


async def _catalog_job():
    try:
        await services.refresh_catalog()
    except Exception as e:
        log.warning("Katalog-Abgleich fehlgeschlagen: %s", e)


async def _startup_catalog():
    if services.catalog_is_stale():
        await _catalog_job()


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    scheduler = None
    if not config.DISABLE_JOBS:
        scheduler = AsyncIOScheduler(timezone="Europe/Berlin")
        scheduler.add_job(db.backup_now, "cron", hour=3, minute=30, id="backup")
        scheduler.add_job(_catalog_job, "cron", day_of_week="mon", hour=4, minute=10, id="catalog")
        scheduler.add_job(services.refresh_watched, "cron", day_of_week="mon", hour=4, minute=40, id="prices")
        scheduler.start()
        asyncio.create_task(_startup_catalog())
    yield
    if scheduler:
        scheduler.shutdown(wait=False)


app = FastAPI(title="Cigarumo", lifespan=lifespan)
app.include_router(router)
app.mount("/images", StaticFiles(directory=config.IMAGE_DIR), name="images")

# Gebaute SvelteKit-Oberfläche ausliefern (Single-Page-App mit Fallback auf index.html)
if config.STATIC_DIR.exists():
    app.mount("/_app", StaticFiles(directory=config.STATIC_DIR / "_app"), name="app-assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            raise HTTPException(404, "Unbekannter API-Pfad")
        file = (config.STATIC_DIR / path).resolve()
        if path and file.is_file() and config.STATIC_DIR.resolve() in file.parents:
            return FileResponse(file)
        return FileResponse(config.STATIC_DIR / "index.html")
