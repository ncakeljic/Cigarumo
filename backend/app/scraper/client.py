"""HTTP-Zugriff auf cigarworld – höflich: ein Abruf nach dem anderen, mit Mindestabstand."""
import asyncio
import time

import httpx

from .. import config

_lock = asyncio.Lock()
_last_request = 0.0


RETRIES_429 = 3


async def fetch(url: str, *, binary: bool = False) -> str | bytes:
    """Holt eine Seite. cigarworld begrenzt Seitenaufrufe („PageViewCount restriction“, HTTP 429,
    „Bitte warten Sie 5 Sekunden“) – dann wird gewartet und bis zu dreimal erneut versucht."""
    global _last_request
    async with _lock:
        for attempt in range(RETRIES_429 + 1):
            wait = config.CW_MIN_INTERVAL - (time.monotonic() - _last_request)
            if wait > 0:
                await asyncio.sleep(wait)
            try:
                async with httpx.AsyncClient(
                    headers={"User-Agent": config.USER_AGENT, "Accept-Language": "de-DE,de;q=0.9"},
                    timeout=30,
                    follow_redirects=True,
                ) as client:
                    r = await client.get(url)
            finally:
                _last_request = time.monotonic()
            if r.status_code != 429 or attempt == RETRIES_429:
                break
            try:
                pause = float(r.headers.get("Retry-After", ""))
            except ValueError:
                pause = 0
            await asyncio.sleep(max(pause, 6.0 * (attempt + 1)))
    if r.status_code == 429:
        raise RuntimeError("cigarworld bittet um eine Pause (zu viele Aufrufe) – bitte später erneut versuchen")
    if r.status_code == 404:
        raise FileNotFoundError(url)
    r.raise_for_status()
    return r.content if binary else r.text
