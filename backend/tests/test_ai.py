"""Pengujian RAG ketat & degradasi anggun narator itinerary (Fase 3).

Fokus: model TIDAK boleh menyebut tempat/harga di luar data OSM, dan service
TIDAK pernah melempar error saat Ollama tidak tersedia.
"""

import asyncio

import pytest

from src.ai.itinerary_service import ItineraryService
from src.ai.ollama_client import OllamaClient
from src.ai.rag_controller import (
    RAGController,
    build_allowed_places,
    build_rag_prompt,
    extract_json,
    normalize_name,
    strip_invented_prices,
    validate_itinerary,
)

PLACES = [
    {
        "name": "Candi Borobudur",
        "category": "Wisata",
        "address": "Magelang",
        "opening_hours": "06:00-17:00",
        "entrance_fee": "Berbayar",
        "description": "Temple",
    },
    {
        "name": "Gudeg Yu Djum",
        "category": "Kuliner",
        "address": "Yogyakarta",
        "opening_hours": None,
        "entrance_fee": "Belum diketahui",
        "description": "Masakan: gudeg",
    },
]


class TestOllamaClient:
    def test_initialization_dari_config(self):
        client = OllamaClient()
        assert client.model_name
        assert client.timeout > 0
        assert client.base_url.startswith("http")


class TestRagPrompt:
    def test_prompt_memuat_whitelist_dan_delimiter(self):
        prompt = build_rag_prompt(
            "Rencanakan 2 hari", PLACES, preferences="kuliner", days=2
        )
        assert "TEMPAT_DIIZINKAN" in prompt
        assert "Candi Borobudur" in prompt
        assert "<<<DATA_OSM>>>" in prompt
        assert "<<<PREFERENSI_PENGGUNA>>>" in prompt
        assert "JUMLAH HARI: 2" in prompt
        assert "DILARANG mengarang harga" in prompt

    def test_prompt_tanpa_places_menolak(self):
        with pytest.raises(ValueError):
            build_rag_prompt("q", [])

    def test_allowed_places_dedupe_dan_limit(self):
        allowed = build_allowed_places(PLACES + PLACES, limit=10)
        assert len(allowed) == 2
        assert set(allowed[0]) == {
            "name",
            "category",
            "address",
            "opening_hours",
            "entrance_fee",
            "description",
        }

    def test_rag_controller_prepare_dan_validate(self):
        controller = RAGController()
        prompt = controller.prepare_prompt("q", PLACES)
        assert "TEMPAT_DIIZINKAN" in prompt
        assert controller.validate_output(
            {
                "days": [
                    {
                        "title": "H1",
                        "activities": [
                            {"place_name": "Candi Borobudur", "description": "x"}
                        ],
                    }
                ]
            },
            PLACES,
        )


class TestValidation:
    def test_menolak_nama_karangan(self):
        payload = {
            "days": [
                {
                    "title": "H1",
                    "activities": [
                        {
                            "time": "09:00",
                            "period": "Pagi",
                            "place_name": "Restoran Karangan XYZ",
                            "description": "x",
                        }
                    ],
                }
            ]
        }
        valid, msg, unknown = validate_itinerary(payload, PLACES)
        assert valid is False
        assert unknown and "Restoran Karangan XYZ" in unknown[0]

    def test_menerima_nama_whitelist(self):
        payload = {
            "days": [
                {
                    "title": "H1",
                    "activities": [
                        {
                            "time": "09:00",
                            "period": "Pagi",
                            "place_name": "Candi Borobudur",
                            "description": "x",
                        }
                    ],
                }
            ]
        }
        valid, msg, unknown = validate_itinerary(payload, PLACES)
        assert valid is True
        assert unknown == []

    def test_menolak_struktur_kosong(self):
        assert validate_itinerary({}, PLACES)[0] is False
        assert validate_itinerary(None, PLACES)[0] is False
        assert validate_itinerary({"days": []}, PLACES)[0] is False

    def test_extract_json_dari_fence(self):
        assert extract_json('```json\n{"days": []}\n```') == {"days": []}
        assert extract_json('teks {"days": [1]} akhir') == {"days": [1]}
        assert extract_json("bukan json") is None

    def test_strip_invented_prices(self):
        cleaned = strip_invented_prices("Tiket Rp 50.000 dan 1.500.000 rupiah")
        assert "Rp" not in cleaned
        assert "50.000" not in cleaned
        assert "1.500.000" not in cleaned
        assert "Tiket" in cleaned

    def test_normalize_name(self):
        assert normalize_name("Candi Borobudur!") == "candi borobudur"
        assert normalize_name("") == ""


class _FakeOllamaUnavailable:
    model_name = "fake"

    async def check_availability(self):
        return False

    async def generate_async(self, *args, **kwargs):
        raise RuntimeError("ollama mati")


class _FakeOllamaHallucinating:
    model_name = "fake"

    async def check_availability(self):
        return True

    async def generate_async(self, *args, **kwargs):
        return (
            '{"days":[{"title":"H1","activities":[{"time":"09:00",'
            '"period":"Pagi","place_name":"Tempat Karangan","description":"x"}]}]}'
        )


class _FakeOllamaGood:
    model_name = "fake"

    async def check_availability(self):
        return True

    async def generate_async(self, *args, **kwargs):
        return (
            '{"days":[{"title":"Hari 1","activities":[{"time":"09:00 - 11:00",'
            '"period":"Pagi","place_name":"Candi Borobudur",'
            '"description":"Kunjungi candi. Tiket Rp 50.000"}]}]}'
        )


class TestItineraryServiceDegradation:
    def test_ollama_mati_tidak_melempar(self):
        service = ItineraryService(ollama_client=_FakeOllamaUnavailable())
        result = asyncio.run(service.generate_itinerary("q", PLACES))
        assert result["valid"] is False
        assert result["reason"] == "ollama_unavailable"

    def test_halusinasi_ditolak(self):
        service = ItineraryService(ollama_client=_FakeOllamaHallucinating())
        result = asyncio.run(service.generate_itinerary("q", PLACES, max_retries=0))
        assert result["valid"] is False
        assert result["narrative_source"] == "none"

    def test_valid_dan_harga_di_scrub(self):
        service = ItineraryService(ollama_client=_FakeOllamaGood())
        result = asyncio.run(service.generate_itinerary("q", PLACES, max_retries=0))
        assert result["valid"] is True
        assert result["narrative_source"] == "ollama"
        description = result["days"][0]["activities"][0]["description"]
        assert "Rp" not in description

    def test_tanpa_places_mengembalikan_no_places(self):
        service = ItineraryService(ollama_client=_FakeOllamaGood())
        result = asyncio.run(service.generate_itinerary("q", []))
        assert result["valid"] is False
        assert result["reason"] == "no_places"
