"""Klien Overpass API (OpenStreetMap) untuk daftar tempat wisata & kuliner.

Overpass bersifat *fair-use*: hasil WAJIB di-cache (lihat
:mod:`src.places.service`) agar tidak menembak server berulang kali untuk
destinasi yang sama.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, List, Optional, Tuple

from ..http_client import AsyncHttpClient, HttpError
from ..providers.base import ProviderStatus
from .mapping import build_overpass_query

logger = logging.getLogger(__name__)

PROVIDER_NAME = "overpass"


class OverpassClient:
    def __init__(self, config: Any, http: AsyncHttpClient):
        self.config = config
        self.http = http

    @property
    def endpoints(self) -> List[str]:
        """Endpoint Overpass yang dicoba berurutan (utama + mirror)."""
        candidates = [getattr(self.config, "overpass_url", "")]
        candidates.extend(getattr(self.config, "overpass_mirrors", ()) or ())
        ordered: List[str] = []
        for url in candidates:
            if url and url not in ordered:
                ordered.append(url)
        return ordered

    async def query(
        self,
        lat: float,
        lon: float,
        radius_meters: int,
        category: str,
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        query = build_overpass_query(lat, lon, radius_meters, category)
        timeout = float(getattr(self.config, "overpass_timeout_seconds", 45.0))
        attempts = max(1, int(getattr(self.config, "overpass_attempts", 2)))
        backoff = float(getattr(self.config, "overpass_retry_backoff_seconds", 2.0))
        errors: List[str] = []

        for attempt in range(1, attempts + 1):
            for endpoint in self.endpoints:
                try:
                    payload = await self.http.post_form_json(
                        endpoint, data={"data": query}, timeout_seconds=timeout
                    )
                except HttpError as exc:
                    errors.append(f"{endpoint}: {exc}")
                    logger.warning(
                        "Overpass gagal di %s (%s, percobaan %s): %s",
                        endpoint,
                        category,
                        attempt,
                        exc,
                    )
                    continue

                elements = payload.get("elements") if isinstance(payload, dict) else None
                if not isinstance(elements, list):
                    errors.append(f"{endpoint}: respons tanpa elemen")
                    continue

                return elements, self._status(
                    True, count=len(elements), note=f"Sumber: {endpoint}"
                )

            if attempt < attempts:
                await asyncio.sleep(backoff * attempt)

        return [], self._status(
            False, error="; ".join(errors) or "semua endpoint Overpass gagal"
        )

    @staticmethod
    def _status(
        ok: bool, error: Optional[str] = None, note: str = "", count: int = 0
    ) -> Dict[str, Any]:
        return ProviderStatus(
            name=PROVIDER_NAME,
            kind="places",
            configured=True,
            ok=ok,
            offer_count=count,
            error=error,
            note=note,
        ).to_dict()
