"""Kontrak orchestrator scraper (Fase 1) + jalur scraping lama.

Fokus pengujian ini adalah KEJUJURAN data:

- Bila provider tidak dikonfigurasi, hasilnya KOSONG dengan label
  ``no_live_provider`` — bukan tiket tiruan.
- Jalur scraping Playwright (opsional, ``ENABLE_SCRAPING=false`` secara default)
  tidak lagi menghasilkan tiket tiruan saat gagal.

Catatan: berkas ini sengaja memakai ``asyncio.run`` agar tidak bergantung pada
plugin pytest-asyncio, dan tidak pernah meluncurkan browser.
"""

import asyncio

from src.config import AppConfig, ProviderConfig
from src.scraper.orchestrator import ScraperOrchestrator
from src.scraper.flight_scrapers import (
    GoogleFlightScraper,
    KayakFlightScraper,
    SkyscannerFlightScraper,
)
from src.scraper.hotel_scrapers import (
    AgodaHotelScraper,
    BookingHotelScraper,
    HotelsComScraper,
)


def _no_credentials_orchestrator() -> ScraperOrchestrator:
    """Orkestrator TANPA kredensial.

    Hasil tes tidak boleh bergantung pada isi ``backend/.env`` pengembang
    (mis. token Travelpayouts yang sudah diisi) — jadi kredensial dinetralkan
    secara eksplisit.
    """
    return ScraperOrchestrator(config=AppConfig(providers=ProviderConfig()))


class TestOrchestratorHonestContract:
    """Tanpa provider live, orchestrator tidak boleh mengarang tiket/hotel."""

    def test_scrape_flights_without_provider_returns_empty(self):
        orchestrator = _no_credentials_orchestrator()

        result = asyncio.run(
            orchestrator.scrape_flights(
                origin="Jakarta", destination="Yogyakarta", date="2026-11-01"
            )
        )

        assert result["flights"] == []
        assert result["data_source"] == "no_live_provider"
        assert result["source_verified"] is False
        assert result["is_simulated"] is False

    def test_scrape_hotels_without_provider_returns_empty(self):
        orchestrator = ScraperOrchestrator()

        result = asyncio.run(
            orchestrator.scrape_hotels(
                location="Yogyakarta", checkin="2026-11-01", checkout="2026-11-03"
            )
        )

        assert result["hotels"] == []
        assert result["data_source"] == "no_live_provider"
        assert result["source_verified"] is False
        assert result["is_simulated"] is False

    def test_scrape_hotels_memberi_tautan_resmi_tanpa_harga(self):
        """Tidak ada harga hotel (Hotellook ditutup), hanya tautan resmi."""
        orchestrator = ScraperOrchestrator()

        result = asyncio.run(
            orchestrator.scrape_hotels(
                location="Yogyakarta", checkin="2026-11-01", checkout="2026-11-03"
            )
        )

        assert result["hotels"] == [], "tidak boleh ada hotel berharga (tidak ada API)"
        links = result["hotel_booking_links"]
        assert links, "tautan pencarian hotel resmi harus ada"
        for link in links:
            assert link["price"] is None
            assert link["price_formatted"] is None
            assert link["confidence"] == "link_only"
            assert link["booking_url"].startswith("http")
        assert "Hotellook" in (result["data_source_note"] or "")

    def test_scrape_transportation_reports_provider_status(self):
        orchestrator = _no_credentials_orchestrator()

        result = asyncio.run(
            orchestrator.scrape_transportation(
                origin="Jakarta", destination="Yogyakarta", date="2026-11-01"
            )
        )

        assert result["trains"] == []
        assert result["flights"] == []
        assert result["total_count"] == 0
        assert result["data_source"] == "no_live_provider"
        # Setiap provider harus dilaporkan statusnya (aktif/belum dikonfigurasi).
        assert isinstance(result["providers_status"], list)
        assert result["providers_status"], "status provider harus dilaporkan"
        for status in result["providers_status"]:
            assert "name" in status
            assert "configured" in status


class TestLegacyScrapersDoNotFabricate:
    """Scraper Playwright lama: fallback-nya WAJIB kosong, bukan data karangan."""

    def test_flight_scrapers_have_empty_fallback(self):
        for scraper_cls in (
            KayakFlightScraper,
            SkyscannerFlightScraper,
            GoogleFlightScraper,
        ):
            scraper = scraper_cls()
            data = asyncio.run(scraper._mock_fallback())
            assert data == [], f"{scraper_cls.__name__} masih mengarang data"

    def test_hotel_scrapers_have_empty_fallback(self):
        for scraper_cls in (
            BookingHotelScraper,
            HotelsComScraper,
            AgodaHotelScraper,
        ):
            scraper = scraper_cls()
            data = asyncio.run(scraper._mock_fallback())
            assert data == [], f"{scraper_cls.__name__} masih mengarang data"
