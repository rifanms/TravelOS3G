"""Enrichment opsional via Google Places API (New).

Hanya dipakai untuk **foto & rating** (OSM tidak punya keduanya). Aktif
hanya bila ``GOOGLE_PLACES_API_KEY`` diisi, dan jumlah panggilan dibatasi
``MAX_GOOGLE_CALLS_PER_SEARCH`` untuk melindungi kuota/biaya.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from ..http_client import AsyncHttpClient, HttpError
from ..providers.base import ProviderStatus

logger = logging.getLogger(__name__)

PROVIDER_NAME = "google_places"
SEARCH_URL = "https://places.googleapis.com/v1/places:searchText"
FIELD_MASK = "places.id,places.displayName,places.rating,places.userRatingCount,places.photos"


class GooglePlacesClient:
    def __init__(self, config: Any, http: AsyncHttpClient):
        self.config = config
        self.http = http

    @property
    def enabled(self) -> bool:
        return bool(getattr(self.config, "google_places_api_key", ""))

    async def search_place(
        self, query: str, lat: Optional[float] = None, lon: Optional[float] = None
    ) -> Dict[str, Any]:
        """Cari satu tempat; kembalikan dict enrichment (boleh kosong)."""
        if not self.enabled:
            return {}

        body: Dict[str, Any] = {"textQuery": query, "languageCode": "id"}
        if lat is not None and lon is not None:
            body["locationBias"] = {
                "circle": {
                    "center": {"latitude": lat, "longitude": lon},
                    "radius": 2000.0,
                }
            }

        headers = {
            "X-Goog-Api-Key": self.config.google_places_api_key,
            "X-Goog-FieldMask": FIELD_MASK,
        }

        try:
            payload = await self.http.post_json(SEARCH_URL, json_body=body, headers=headers)
        except HttpError as exc:
            logger.warning("Google Places gagal: %s", exc)
            return {}

        places = payload.get("places") if isinstance(payload, dict) else None
        if not places:
            return {}

        first = places[0]
        photo_url = self._photo_url(first)
        return {
            "rating": first.get("rating"),
            "rating_count": first.get("userRatingCount"),
            "photo_url": photo_url,
            "google_place_id": first.get("id"),
        }

    def _photo_url(self, place: Dict[str, Any]) -> Optional[str]:
        photos = place.get("photos")
        if not photos or not isinstance(photos, list):
            return None
        name = photos[0].get("name")
        if not name:
            return None
        key = self.config.google_places_api_key
        return (
            f"https://places.googleapis.com/v1/{name}/media"
            f"?maxWidthPx=800&key={key}"
        )

    def status(self, ok: bool, error: Optional[str] = None, note: str = "", count: int = 0) -> Dict[str, Any]:
        return ProviderStatus(
            name=PROVIDER_NAME,
            kind="enrichment",
            configured=self.enabled,
            ok=ok,
            offer_count=count,
            error=error,
            note=note or ("Kunci API belum diisi." if not self.enabled else ""),
        ).to_dict()
