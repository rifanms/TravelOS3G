"""Geocoder Nominatim (OpenStreetMap) dengan cache SQLite + TTL.

Kebijakan Nominatim yang WAJIB dipatuhi:
- ``User-Agent`` unik yang mengidentifikasi aplikasi (diatur di klien HTTP).
- Maksimum 1 request/detik (diatur lewat ``min_interval_seconds``).
- Hasil WAJIB di-cache agar tidak menembak server berulang kali.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple

from ..http_client import AsyncHttpClient, HttpError
from ..providers.base import ProviderStatus
from ..timeutil import expiry_iso, is_expired
from .mapping import normalize_destination

logger = logging.getLogger(__name__)

PROVIDER_NAME = "nominatim"


@dataclass
class GeoPoint:
    query_norm: str
    lat: float
    lon: float
    display_name: str
    provider: str = PROVIDER_NAME
    is_stale: bool = False


def _status(ok: bool, error: Optional[str] = None, note: str = "", latency_ms: Optional[int] = None) -> Dict[str, Any]:
    return ProviderStatus(
        name=PROVIDER_NAME,
        kind="geocoder",
        configured=True,
        ok=ok,
        latency_ms=latency_ms,
        error=error,
        note=note,
    ).to_dict()


class NominatimGeocoder:
    def __init__(self, dal: Any, config: Any, http: AsyncHttpClient):
        self.dal = dal
        self.config = config
        self.http = http

    async def geocode(
        self, destination: str, force_refresh: bool = False
    ) -> Tuple[Optional[GeoPoint], Dict[str, Any]]:
        query_norm = normalize_destination(destination)
        if not query_norm:
            return None, _status(False, note="Destinasi kosong.")

        cached = self._get_cached(query_norm)
        if cached and not force_refresh and not is_expired(cached.expires_at):
            point = GeoPoint(
                query_norm=query_norm,
                lat=cached.lat,
                lon=cached.lon,
                display_name=cached.display_name,
                provider=cached.provider or PROVIDER_NAME,
            )
            return point, _status(True, note="Koordinat dari cache.")

        params = {
            "q": destination,
            "format": "jsonv2",
            "limit": 1,
            "countrycodes": "id",
        }
        try:
            payload = await self.http.get_json(
                f"{self.config.nominatim_url}/search",
                params,
                headers={"Accept-Language": "id"},
            )
        except HttpError as exc:
            if cached:
                logger.warning("Nominatim gagal, memakai cache lama: %s", exc)
                return (
                    GeoPoint(
                        query_norm=query_norm,
                        lat=cached.lat,
                        lon=cached.lon,
                        display_name=cached.display_name,
                        provider=cached.provider or PROVIDER_NAME,
                        is_stale=True,
                    ),
                    _status(False, error=str(exc), note="Nominatim gagal; memakai cache lama."),
                )
            return None, _status(False, error=str(exc))

        if not isinstance(payload, list) or not payload:
            if cached:
                return (
                    GeoPoint(
                        query_norm=query_norm,
                        lat=cached.lat,
                        lon=cached.lon,
                        display_name=cached.display_name,
                        provider=cached.provider or PROVIDER_NAME,
                        is_stale=True,
                    ),
                    _status(False, note="Destinasi tidak ditemukan; memakai cache lama."),
                )
            return None, _status(False, note="Destinasi tidak ditemukan di Nominatim.")

        row = payload[0]
        try:
            lat = float(row["lat"])
            lon = float(row["lon"])
        except (KeyError, TypeError, ValueError):
            return None, _status(False, note="Respons Nominatim tanpa koordinat valid.")

        display_name = str(row.get("display_name") or destination)
        expires_at = expiry_iso(int(getattr(self.config, "geocode_ttl_days", 180)))

        self._save(query_norm, lat, lon, display_name, expires_at)
        return (
            GeoPoint(query_norm=query_norm, lat=lat, lon=lon, display_name=display_name),
            _status(True, note="Koordinat baru dari Nominatim."),
        )

    # --- cache helpers -------------------------------------------------

    def _get_cached(self, query_norm: str) -> Optional[Any]:
        if self.dal is None:
            return None
        try:
            return self.dal.get_geo_cache(query_norm)
        except Exception as exc:  # DB belum siap dsb.
            logger.warning("Gagal membaca geo_cache: %s", exc)
            return None

    def _save(self, query_norm: str, lat: float, lon: float, display_name: str, expires_at: str) -> None:
        if self.dal is None:
            return
        try:
            from ..database.models import GeoCacheEntry

            self.dal.upsert_geo_cache(
                GeoCacheEntry(
                    query_norm=query_norm,
                    lat=lat,
                    lon=lon,
                    display_name=display_name,
                    provider=PROVIDER_NAME,
                    expires_at=expires_at,
                )
            )
        except Exception as exc:
            logger.warning("Gagal menyimpan geo_cache: %s", exc)
