"""Unit test untuk kunci keras kuota gratis bulanan Google Places API."""

import asyncio
from pathlib import Path
from types import SimpleNamespace

from src.config import PlacesConfig
from src.database.connection import DatabaseConnection
from src.database.dal import DataAccessLayer
from src.database.encryption import EncryptionManager
from src.places.google_places import GooglePlacesClient


class StubGoogleHttp:
    def __init__(self):
        self.calls = 0

    async def post_json(self, url, json_body=None, headers=None, timeout_seconds=None):
        self.calls += 1
        query = (json_body or {}).get("textQuery", "")
        return {
            "places": [
                {
                    "id": "ChIJ123",
                    "displayName": {"text": query},
                    "rating": 4.7,
                    "userRatingCount": 100,
                    "photos": [{"name": "places/ChIJ123/photos/abc"}],
                }
            ]
        }


def _make_dal(tmp_path: Path) -> DataAccessLayer:
    conn = DatabaseConnection(str(tmp_path / "quota.db"))
    conn.initialize_schema()
    return DataAccessLayer(conn, EncryptionManager(key_path=str(tmp_path / ".key")))


class TestGoogleMonthlyQuotaGuard:
    def test_dal_try_consume_api_quota_blocks_when_limit_reached(self, tmp_path: Path):
        dal = _make_dal(tmp_path)
        assert dal.try_consume_api_quota("google_photo:2026-11", 2) == (True, 1)
        assert dal.try_consume_api_quota("google_photo:2026-11", 2) == (True, 2)
        # Batas tercapai -> diblokir, counter tidak bertambah
        assert dal.try_consume_api_quota("google_photo:2026-11", 2) == (False, 2)
        assert dal.get_api_usage("google_photo:2026-11") == 2

    def test_google_places_client_locks_after_monthly_limit(self, tmp_path: Path):
        dal = _make_dal(tmp_path)
        http = StubGoogleHttp()
        cfg = PlacesConfig(
            google_places_api_key="fake-key",
            google_monthly_text_search_limit=2,
        )
        client = GooglePlacesClient(cfg, http, dal=dal)

        # 2 panggilan pertama diizinkan
        r1 = asyncio.run(client.search_place("Candi Prambanan"))
        r2 = asyncio.run(client.search_place("Candi Borobudur"))
        assert r1["rating"] == 4.7
        assert r2["rating"] == 4.7
        assert http.calls == 2
        assert client.quota_locked is False

        # Panggilan ke-3 diblokir keras tanpa menghubungi Google
        r3 = asyncio.run(client.search_place("Taman Sari"))
        assert r3 == {}
        assert http.calls == 2
        assert client.quota_locked is True

        status = client.status(True)
        assert status["ok"] is False
        assert status["error"] == "quota_exceeded"


class StubNamedHttp:
    def __init__(self, places):
        self.places = places
        self.calls = 0

    async def post_json(self, url, json_body=None, headers=None, timeout_seconds=None):
        self.calls += 1
        return {"places": self.places}


class TestGooglePhotoBelongsToTheSamePlace:
    def test_result_from_a_different_place_is_not_used(self):
        cfg = PlacesConfig(google_places_api_key="fake-key")
        http = StubNamedHttp([
            {"id": "other", "displayName": {"text": "Museum Sumatera Utara"},
             "rating": 4.6, "photos": [{"name": "places/other/photos/1"}]},
            {"id": "right", "displayName": {"text": "Museum Perjuangan Pers Sumatera Utara"},
             "rating": 4.3, "photos": [{"name": "places/right/photos/1"}]},
        ])
        result = asyncio.run(GooglePlacesClient(cfg, http).search_place(
            "Museum Perjuangan Pers Sumatera Utara medan",
            name="Museum Perjuangan Pers Sumatera Utara",
        ))
        assert result["google_place_id"] == "right"
        assert result["rating"] == 4.3

    def test_no_matching_result_returns_nothing_instead_of_a_random_photo(self):
        cfg = PlacesConfig(google_places_api_key="fake-key")
        http = StubNamedHttp([
            {"id": "other", "displayName": {"text": "Cahaya Baru Institute"},
             "photos": [{"name": "places/other/photos/1"}]},
        ])
        assert asyncio.run(GooglePlacesClient(cfg, http).search_place("Warung Cahaya Baru")) == {}
