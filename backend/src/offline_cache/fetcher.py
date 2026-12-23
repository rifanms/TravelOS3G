"""Pengelola cache tempat wisata & kuliner (Fase 2).

Sumber data nyata: OpenStreetMap (Nominatim + Overpass), di-cache di SQLite
dengan TTL (lihat :mod:`src.places.service`).

Modul ini TIDAK lagi menyajikan katalog statis sebagai data utama. Bila
sumber eksternal gagal dan cache kosong, hasilnya KOSONG — Travel OS tidak
mengarang tempat wisata/kuliner.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from ..config import get_config
from ..places.mapping import CATEGORIES, normalize_destination
from ..places.service import PlacesResult, PlacesService

logger = logging.getLogger(__name__)

# Penanda sumber nyata (OpenStreetMap) dan cache lokal.
OSM_SOURCE = "osm_overpass"
OFFLINE_CACHE_SOURCE = "offline_cache"
# Dipertahankan agar impor lama tidak pecah; tidak lagi dipakai sebagai data utama.
LOCAL_CATALOG_SOURCE = "local_catalog"


class OfflineCacheFetcher:
    """Fetcher & pengelola cache tempat wisata/kuliner berbasis OSM."""

    def __init__(self, dal, config: Any = None, service: Optional[PlacesService] = None):
        self.dal = dal
        self.config = config or get_config()
        self._service = service

    @property
    def service(self) -> PlacesService:
        if self._service is None:
            self._service = PlacesService(self.dal, self.config)
        return self._service

    def is_cache_fresh(
        self, destination: str, categories: Optional[List[str]] = None
    ) -> bool:
        """True bila cache destinasi masih dalam TTL."""
        try:
            return self.service.is_cache_fresh(destination, categories)
        except Exception as exc:
            logger.warning("Gagal memeriksa kesegaran cache: %s", exc)
            return False

    async def fetch_and_cache_destination(
        self, destination: str, categories: Optional[List[str]] = None
    ) -> int:
        """Ambil tempat dari OSM dan simpan ke SQLite. Kembalikan jumlah baris."""
        result = await self.service.get_places(
            destination, categories=categories, force_refresh=True
        )
        return result.count

    async def ensure_destination(
        self,
        destination: str,
        categories: Optional[List[str]] = None,
        wait_seconds: float = 0.0,
    ) -> PlacesResult:
        """Pastikan data destinasi tersedia.

        - ``wait_seconds=0``: respons tidak memblokir. Cache segar dipakai
          langsung; bila tidak, cache lama disajikan sambil pengambilan OSM
          berjalan di latar belakang (``loading=True``).
        - ``wait_seconds>0``: bila cache belum segar, coba ambil data secara
          sinkron sampai batas waktu ini; lewat batas baru dialihkan ke
          refresh latar belakang.
        """
        return await self.service.get_places(
            destination,
            categories=categories,
            allow_background_refresh=True,
            wait_seconds=wait_seconds,
        )

    def snapshot(self, destination: str) -> PlacesResult:
        """Baca cache lokal tanpa jaringan (respons cepat)."""
        return self.service.snapshot(destination)

    def get_cached_venues(self, destination: str) -> List[Dict[str, Any]]:
        """Tempat nyata dari cache/database (bukan katalog statis)."""
        snap = self.snapshot(destination)
        return snap.attractions + snap.culinary

    def get_detailed_recommendations(self, destination: str) -> Dict[str, Any]:
        """Pisahkan tempat nyata menjadi daftar wisata dan kuliner."""
        snap = self.snapshot(destination)
        return {"attractions": snap.attractions, "culinary": snap.culinary}

    # --- internals -----------------------------------------------------

    def _load_places(self, destination: str) -> List[Any]:
        norm = normalize_destination(destination)
        if not norm:
            return []
        try:
            return self.dal.get_places(norm, list(CATEGORIES))
        except Exception as exc:
            logger.warning("Gagal membaca tabel places: %s", exc)
            return []
