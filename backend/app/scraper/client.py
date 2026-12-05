"""HTTP-Zugriff auf cigarworld – höflich: ein Abruf nach dem anderen, mit Mindestabstand."""
import asyncio
import time

import httpx

from .. import config

_lock = asyncio.Lock()
_last_request = 0.0


async def fetch(url: str, *, binary: bool = False) -> str | bytes:
    global _last_request
    async with _lock:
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
    if r.status_code == 404:
        raise FileNotFoundError(url)
    r.raise_for_status()
    return r.content if binary else r.text
