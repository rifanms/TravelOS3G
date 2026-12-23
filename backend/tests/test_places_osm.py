"""Pengujian sumber tempat OSM (Fase 2): parsing, cache TTL, degradasi jujur."""

import asyncio
from typing import Any, Dict, List, Optional

from src.config import AppConfig, PlacesConfig
from src.database.connection import DatabaseConnection
from src.database.dal import DataAccessLayer
from src.database.encryption import EncryptionManager
from src.http_client import HttpError
from src.places.mapping import (
    CATEGORY_ATTRACTION,
    CATEGORY_CULINARY,
    build_overpass_query,
    element_to_place,
    normalize_destination,
    place_to_ui,
)
from src.places.service import PlacesService
from src.places.overpass import OverpassClient
from src.database.models import Place
from src.timeutil import expiry_iso


GEO_RESPONSE = [
    {
        "lat": "-7.7956",
        "lon": "110.3695",
        "display_name": "Yogyakarta, Daerah Istimewa Yogyakarta, Indonesia",
    }
]

ATTRACTION_ELEMENTS = {
    "elements": [
        {
            "type": "node",
            "id": 111,
            "lat": -7.79,
            "lon": 110.36,
            "tags": {
                "name": "Candi Prambanan",
                "tourism": "attraction",
                "fee": "yes",
                "opening_hours": "06:00-18:00",
                "addr:street": "Jl. Raya Solo",
            },
        },
        # Tanpa nama -> harus dilewati (Travel OS tidak menampilkan tempat tanpa nama)
        {"type": "node", "id": 333, "lat": -7.81, "lon": 110.38, "tags": {"tourism": "attraction"}},
    ]
}

CULINARY_ELEMENTS = {
    "elements": [
        {
            "type": "way",
            "id": 222,
            "center": {"lat": -7.80, "lon": 110.37},
            "tags": {"name": "Gudeg Yu Djum", "amenity": "restaurant", "cuisine": "javanese"},
        }
    ]
}


class StubOverpassHttp:
    """Klien HTTP palsu: melayani Nominatim dan Overpass dari fixture."""

    def __init__(self, geo_response: Any = None, error: Optional[Exception] = None):
        self.geo_response = GEO_RESPONSE if geo_response is None else geo_response
        self.error = error
        self.get_calls: List[Dict[str, Any]] = []
        self.post_calls: List[str] = []

    async def get_json(self, url, params=None, headers=None, **kwargs):
        self.get_calls.append(dict(params or {}))
        if self.error is not None:
            raise self.error
        return self.geo_response

    async def post_form_json(self, url, data=None, headers=None, **kwargs):
        query = (data or {}).get("data", "")
        self.post_calls.append(query)
        # Query kuliner ditandai dengan amenity restoran/kafe; query atraksi
        # kini juga memuat amenity=place_of_worship, jadi jangan hanya cek "amenity".
        if "restaurant|cafe|fast_food" in query:
            return CULINARY_ELEMENTS
        return ATTRACTION_ELEMENTS

    async def post_json(self, url, json_body=None, headers=None, **kwargs):
        return {}


def _build_dal(tmp_path) -> DataAccessLayer:
    connection = DatabaseConnection(str(tmp_path / "places_test.db"))
    connection.initialize_schema()
    return DataAccessLayer(connection, EncryptionManager(key_path=str(tmp_path / ".key")))


def _build_service(tmp_path, http) -> PlacesService:
    dal = _build_dal(tmp_path)
    config = AppConfig(places=PlacesConfig(radius_meters=15000, places_ttl_days=30))
    return PlacesService(dal, config, http=http)


class FlakyOverpassHttp:
    """Klien HTTP yang gagal pada percobaan pertama lalu berhasil."""

    def __init__(self, fail_first: int = 3):
        self.fail_first = fail_first
        self.calls = 0

    async def get_json(self, url, params=None, headers=None, **kwargs):
        return GEO_RESPONSE

    async def post_form_json(self, url, data=None, headers=None, **kwargs):
        self.calls += 1
        if self.calls <= self.fail_first:
            raise HttpError("HTTP 502 dari Overpass (server sibuk)")
        return {"elements": [{"type": "node", "id": 1, "lat": -7.8, "lon": 110.3,
                              "tags": {"name": "Candi", "tourism": "attraction"}}]}

    async def post_json(self, url, json_body=None, headers=None, **kwargs):
        return {}


# --------------------------------------------------------------------------
# Mapping (murni, tanpa jaringan)
# --------------------------------------------------------------------------


class TestMapping:
    def test_normalize_destination(self):
        assert normalize_destination("  Yogyakarta ") == "yogyakarta"
        assert normalize_destination("Labuan   Bajo") == "labuan bajo"

    def test_build_overpass_query_uses_around_and_category_filter(self):
        query = build_overpass_query(-7.79, 110.36, 15000, CATEGORY_CULINARY)
        assert "around:15000" in query
        assert "amenity" in query

    def test_element_without_name_is_skipped(self):
        assert element_to_place({"type": "node", "id": 1, "lat": 1, "lon": 2, "tags": {}}, "x", CATEGORY_ATTRACTION) is None

    def test_element_without_coordinates_is_skipped(self):
        assert element_to_place({"type": "node", "id": 1, "tags": {"name": "X"}}, "x", CATEGORY_ATTRACTION) is None

    def test_element_to_place_builds_expected_fields(self):
        data = element_to_place(ATTRACTION_ELEMENTS["elements"][0], "yogyakarta", CATEGORY_ATTRACTION)
        assert data["place_key"] == "osm:node/111"
        assert data["name"] == "Candi Prambanan"
        assert data["entrance_fee"] == "Berbayar"
        assert data["opening_hours"] == "06:00-18:00"
        assert data["source"] == "osm_overpass"
        assert data["rating"] is None  # OSM tidak punya rating

    def test_place_to_ui_keeps_frontend_contract(self):
        place = Place(
            place_key="osm:way/222",
            destination_norm="yogyakarta",
            category=CATEGORY_CULINARY,
            name="Gudeg Yu Djum",
            description="Masakan: javanese",
            lat=-7.8,
            lon=110.37,
        )
        ui = place_to_ui(place)
        assert ui["name"] == "Gudeg Yu Djum"
        assert ui["specialty"] == "Masakan: javanese"
        assert ui["price_range"] is None
        assert ui["is_simulated"] is False
        assert ui["source_verified"] is True
        assert ui["data_source"] == "osm_overpass"


# --------------------------------------------------------------------------
# Service: cache, TTL, degradasi
# --------------------------------------------------------------------------


class TestPlacesService:
    def test_fetch_parses_and_persists_real_places(self, tmp_path):
        http = StubOverpassHttp()
        service = _build_service(tmp_path, http)

        result = asyncio.run(service.get_places("Yogyakarta", force_refresh=True))

        assert result.data_source == "osm_overpass"
        assert result.source_verified is True
        assert result.is_simulated is False
        assert result.is_stale is False
        assert [a["name"] for a in result.attractions] == ["Candi Prambanan"]
        assert [c["name"] for c in result.culinary] == ["Gudeg Yu Djum"]
        assert service.dal.count_places("yogyakarta") == 2

    def test_second_call_uses_cache_without_network(self, tmp_path):
        http = StubOverpassHttp()
        service = _build_service(tmp_path, http)

        asyncio.run(service.get_places("Yogyakarta", force_refresh=True))
        geo_calls = len(http.get_calls)
        overpass_calls = len(http.post_calls)

        cached = asyncio.run(service.get_places("Yogyakarta", force_refresh=False))

        assert cached.source_verified is True
        assert len(cached.attractions) == 1
        assert len(http.get_calls) == geo_calls
        assert len(http.post_calls) == overpass_calls

    def test_network_failure_without_cache_returns_empty_not_fabricated(self, tmp_path):
        http = StubOverpassHttp(error=HttpError("network down"))
        service = _build_service(tmp_path, http)

        result = asyncio.run(service.get_places("Yogyakarta", force_refresh=True))

        assert result.attractions == []
        assert result.culinary == []
        assert result.source_verified is False
        assert result.is_simulated is False
        assert result.note  # pesan jujur tersedia
        assert service.dal.count_places("yogyakarta") == 0

    def test_cache_is_not_fresh_when_empty(self, tmp_path):
        service = _build_service(tmp_path, StubOverpassHttp())
        assert service.is_cache_fresh("Yogyakarta") is False

    def test_cache_is_fresh_after_fetch(self, tmp_path):
        service = _build_service(tmp_path, StubOverpassHttp())
        asyncio.run(service.get_places("Yogyakarta", force_refresh=True))
        assert service.is_cache_fresh("Yogyakarta") is True

    def test_cache_requires_every_requested_category(self, tmp_path):
        """Kegagalan parsial (satu kategori kosong) TIDAK boleh dianggap segar."""
        service = _build_service(tmp_path, StubOverpassHttp())
        norm = normalize_destination("Yogyakarta")
        row = element_to_place(
            CULINARY_ELEMENTS["elements"][0],
            norm,
            CATEGORY_CULINARY,
            expires_at=expiry_iso(30),
        )
        service._save([row])

        assert service.is_cache_fresh("Yogyakarta", [CATEGORY_CULINARY]) is True
        assert service.is_cache_fresh("Yogyakarta", [CATEGORY_ATTRACTION]) is False
        # Permintaan default mencakup attraction + culinary -> belum lengkap.
        assert service.is_cache_fresh("Yogyakarta") is False

    def test_overpass_retries_next_round_after_server_error(self, tmp_path):
        http = FlakyOverpassHttp(fail_first=3)
        config = AppConfig(
            places=PlacesConfig(overpass_attempts=2, overpass_retry_backoff_seconds=0.0)
        )
        client = OverpassClient(config.places, http)

        elements, status = asyncio.run(client.query(-7.8, 110.3, 15000, "attraction"))

        assert status["ok"] is True
        assert len(elements) == 1
        # 3 endpoint gagal di putaran pertama, lalu berhasil di putaran kedua.
        assert http.calls == 4

    def test_overpass_gives_up_after_all_rounds(self, tmp_path):
        http = FlakyOverpassHttp(fail_first=99)
        config = AppConfig(
            places=PlacesConfig(overpass_attempts=2, overpass_retry_backoff_seconds=0.0)
        )
        client = OverpassClient(config.places, http)

        elements, status = asyncio.run(client.query(-7.8, 110.3, 15000, "attraction"))

        assert elements == []
        assert status["ok"] is False
        assert status["error"]  # alasan jujur tersedia

    def test_background_refresh_returns_fast_without_calling_overpass(self, tmp_path):
        http = StubOverpassHttp()
        service = _build_service(tmp_path, http)

        async def scenario():
            result = await service.get_places(
                "Yogyakarta", allow_background_refresh=True
            )
            await service.aclose()
            return result

        result = asyncio.run(scenario())

        # Belum ada cache: respons harus langsung (loading) tanpa menunggu Overpass.
        assert result.loading is True
        assert result.attractions == []
        assert result.culinary == []
        assert result.source_verified is False
        assert result.is_simulated is False
        assert http.post_calls == []
        assert result.note  # catatan jujur tersedia

    def test_background_refresh_serves_stale_cache_with_loading_flag(self, tmp_path):
        http = StubOverpassHttp()
        service = _build_service(tmp_path, http)
        asyncio.run(service.get_places("Yogyakarta", force_refresh=True))

        # Paksa cache kedaluwarsa.
        for place in service.dal.get_places("yogyakarta", ["attraction", "culinary"]):
            place.expires_at = "2000-01-01T00:00:00+00:00"
            service.dal.upsert_places([place])

        async def scenario():
            result = await service.get_places(
                "Yogyakarta", allow_background_refresh=True
            )
            await service.aclose()
            return result

        result = asyncio.run(scenario())

        # Data lama tetap disajikan (nyata, hanya tidak segar) + penanda loading.
        assert result.loading is True
        assert result.is_stale is True
        assert len(result.attractions) == 1
        assert result.source_verified is True
        assert result.is_simulated is False

    def test_snapshot_reads_cache_without_network(self, tmp_path):
        http = StubOverpassHttp()
        service = _build_service(tmp_path, http)
        asyncio.run(service.get_places("Yogyakarta", force_refresh=True))
        geo_calls = len(http.get_calls)
        overpass_calls = len(http.post_calls)

        snap = service.snapshot("Yogyakarta")

        assert len(snap.attractions) == 1
        assert snap.is_stale is False
        assert len(http.get_calls) == geo_calls
        assert len(http.post_calls) == overpass_calls

    def test_snapshot_empty_when_no_cache(self, tmp_path):
        service = _build_service(tmp_path, StubOverpassHttp())
        snap = service.snapshot("Bandung")

        assert snap.attractions == []
        assert snap.culinary == []
        assert snap.source_verified is False
        assert snap.is_simulated is False
        assert snap.note  # catatan jujur tersedia


# --------------------------------------------------------------------------
# DAL round-trip
# --------------------------------------------------------------------------


class TestPlacesDal:
    def test_upsert_and_read(self, tmp_path):
        dal = _build_dal(tmp_path)
        dal.upsert_places(
            [
                Place(
                    place_key="osm:node/1",
                    destination_norm="bandung",
                    category=CATEGORY_ATTRACTION,
                    name="Gedung Merdeka",
                    lat=-6.9,
                    lon=107.6,
                    expires_at="2099-01-01T00:00:00+00:00",
                )
            ]
        )

        rows = dal.get_places("bandung")
        assert len(rows) == 1
        assert rows[0].name == "Gedung Merdeka"

        # Upsert kedua tidak menduplikasi, dan rating lama dipertahankan bila baru kosong.
        dal.upsert_places(
            [
                Place(
                    place_key="osm:node/1",
                    destination_norm="bandung",
                    category=CATEGORY_ATTRACTION,
                    name="Gedung Merdeka",
                    rating=4.7,
                    expires_at="2099-01-01T00:00:00+00:00",
                )
            ]
        )
        dal.upsert_places(
            [
                Place(
                    place_key="osm:node/1",
                    destination_norm="bandung",
                    category=CATEGORY_ATTRACTION,
                    name="Gedung Merdeka",
                    expires_at="2099-01-01T00:00:00+00:00",
                )
            ]
        )

        rows = dal.get_places("bandung")
        assert len(rows) == 1
        assert rows[0].rating == 4.7

    def test_geo_cache_round_trip(self, tmp_path):
        from src.database.models import GeoCacheEntry

        dal = _build_dal(tmp_path)
        dal.upsert_geo_cache(
            GeoCacheEntry(
                query_norm="yogyakarta",
                lat=-7.79,
                lon=110.36,
                display_name="Yogyakarta",
                expires_at="2099-01-01T00:00:00+00:00",
            )
        )
        entry = dal.get_geo_cache("yogyakarta")
        assert entry is not None
        assert entry.lat == -7.79
