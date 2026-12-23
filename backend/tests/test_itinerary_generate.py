"""Pengujian POST /api/itinerary/generate (Fase 3).

Kontrak yang diuji:
- Fakta tempat (nama, HTM, foto, koordinat) HANYA dari data OSM.
- Ollama hanya narator; bila mati/gagal/berhalusinasi → template deterministik.
- Tidak ada data tempat → respons kosong + catatan jujur (bukan karangan).
- Hotel hanya muncul bila provider live benar-benar menyediakan penawaran.
"""

import importlib
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def main_module(tmp_path_factory):
    runtime_dir = tmp_path_factory.mktemp("backend_runtime_itinerary")
    if str(BACKEND_ROOT) not in sys.path:
        sys.path.insert(0, str(BACKEND_ROOT))

    previous_cwd = os.getcwd()
    os.chdir(runtime_dir)
    try:
        return importlib.import_module("src.main")
    finally:
        os.chdir(previous_cwd)


@pytest.fixture
def client(main_module):
    return TestClient(main_module.app)


PLACE_ATTRACTION = {
    "name": "Candi Borobudur",
    "category": "Wisata",
    "location": "Magelang",
    "image_url": None,
    "rating": None,
    "entrance_fee": "Berbayar",
    "opening_hours": "06:00-17:00",
    "coordinates": "-7.6,110.2",
    "description": "Temple",
    "is_simulated": False,
    "source_verified": True,
}
PLACE_CULINARY = {
    "name": "Gudeg Yu Djum",
    "category": "Kuliner",
    "location": "Yogyakarta",
    "image_url": None,
    "rating": None,
    "entrance_fee": "Belum diketahui",
    "opening_hours": None,
    "coordinates": "-7.8,110.3",
    "description": "Masakan: gudeg",
    "is_simulated": False,
    "source_verified": True,
}


class _StubPlacesResult:
    def __init__(self, attractions=None, culinary=None, loading=False, note="stub"):
        self.attractions = attractions or []
        self.culinary = culinary or []
        self.loading = loading
        self.is_stale = False
        self.note = note
        self.providers_status = []
        self.source_verified = bool(self.attractions or self.culinary)


class _StubCacheFetcher:
    def __init__(self, result):
        self._result = result

    async def ensure_destination(self, destination, categories=None, wait_seconds=0.0):
        return self._result


def _patch(main_module, monkeypatch, places_result, ai_result, hotels=None):
    monkeypatch.setattr(main_module, "cache_fetcher", _StubCacheFetcher(places_result))

    async def _generate(*args, **kwargs):
        return ai_result

    monkeypatch.setattr(
        main_module.itinerary_service, "generate_itinerary", _generate
    )

    async def _hotels(**kwargs):
        return {
            "hotels": hotels or [],
            "source_verified": bool(hotels),
            "providers_status": [],
        }

    monkeypatch.setattr(main_module.scraper, "scrape_hotels", _hotels)


def _post(client):
    return client.post(
        "/api/itinerary/generate",
        json={
            "destination": "Yogyakarta",
            "dateFrom": "2026-11-01",
            "dateTo": "2026-11-03",
        },
    )


AI_OK = {
    "valid": True,
    "model": "fake-7b",
    "reason": "ok",
    "days": [
        {
            "title": "Hari 1",
            "activities": [
                {
                    "time": "09:00 - 11:00",
                    "period": "Pagi",
                    "place_name": "Candi Borobudur",
                    "description": "Kunjungi candi.",
                }
            ],
        }
    ],
}
AI_DOWN = {"valid": False, "reason": "ollama_unavailable", "days": [], "model": "x"}


class TestItineraryFromOsm:
    def test_ai_valid_memakai_sumber_ollama(self, client, main_module, monkeypatch):
        _patch(
            main_module,
            monkeypatch,
            _StubPlacesResult([PLACE_ATTRACTION], [PLACE_CULINARY]),
            AI_OK,
        )
        body = _post(client).json()

        assert body["success"] is True
        assert body["itinerary_source"] == "ollama"
        assert body["ai_model"] == "fake-7b"
        assert body["is_simulated"] is False
        assert body["source_verified"] is True
        assert body["places_source_verified"] is True

        activity = body["days"][0]["activities"][0]
        # Fakta ditempel dari OSM, bukan dari prosa model.
        assert activity["title"] == "Candi Borobudur"
        assert activity["data_source"] == "osm_overpass"
        assert activity["source_verified"] is True
        assert activity["is_simulated"] is False

    def test_ollama_mati_jatuh_ke_template(self, client, main_module, monkeypatch):
        _patch(
            main_module,
            monkeypatch,
            _StubPlacesResult([PLACE_ATTRACTION], [PLACE_CULINARY]),
            AI_DOWN,
        )
        body = _post(client).json()

        assert body["itinerary_source"] == "template"
        assert body["ai_reason"] == "ollama_unavailable"
        assert body["is_simulated"] is False
        names = [a["title"] for d in body["days"] for a in d["activities"]]
        assert "Candi Borobudur" in names
        assert "Gudeg Yu Djum" in names

    def test_template_tanpa_harga_karangan(self, client, main_module, monkeypatch):
        _patch(
            main_module,
            monkeypatch,
            _StubPlacesResult([PLACE_ATTRACTION], []),
            AI_DOWN,
        )
        body = _post(client).json()

        for day in body["days"]:
            for act in day["activities"]:
                assert "price" not in act
                assert act["image_url"] is None
                assert act["entrance_fee"] == "Berbayar"

    def test_tanpa_tempat_hasil_kosong_jujur(self, client, main_module, monkeypatch):
        _patch(main_module, monkeypatch, _StubPlacesResult(), AI_DOWN)
        body = _post(client).json()

        assert body["days"] == []
        assert body["itinerary"] == ""
        assert body["itinerary_source"] == "none"
        assert body["source_verified"] is False
        assert body["is_simulated"] is False
        assert "OpenStreetMap" in body["note"]

    def test_hotel_muncul_hanya_dari_provider_live(
        self, client, main_module, monkeypatch
    ):
        _patch(
            main_module,
            monkeypatch,
            _StubPlacesResult([PLACE_ATTRACTION], []),
            AI_DOWN,
            hotels=[{"name": "Hotel Nyata", "price": 500000, "source_verified": True}],
        )
        body = _post(client).json()

        assert body["hotels"][0]["name"] == "Hotel Nyata"
        assert body["hotels_source_verified"] is True

    def test_tanpa_provider_hotel_kosong(self, client, main_module, monkeypatch):
        _patch(main_module, monkeypatch, _StubPlacesResult([PLACE_ATTRACTION], []), AI_DOWN)
        body = _post(client).json()

        assert body["hotels"] == []
        assert body["hotels_source_verified"] is False


class TestItineraryHelpers:
    def test_jumlah_hari_di_clamp(self, main_module):
        counter = main_module._itinerary_days_count
        assert counter("2026-11-01", "2026-11-03") == 3
        assert counter("bukan-tanggal", "x") == 2
        assert counter("2026-01-01", "2026-12-31", max_days=5) == 5

    def test_markdown_memakai_nama_nyata(self, main_module):
        from datetime import date

        days, scheduling = main_module._build_template_days(
            [PLACE_ATTRACTION], [PLACE_CULINARY], 1, date(2026, 11, 1)
        )
        text = main_module._days_to_markdown(
            "Yogyakarta", "2026-11-01", "2026-11-03", days, "template", scheduling
        )
        assert "Candi Borobudur" in text
        assert "Gudeg Yu Djum" in text
        assert "template non-AI" in text
        assert "Rp" not in text
