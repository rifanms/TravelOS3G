import re
import logging
from typing import Dict, List
from .base_scraper import BaseScraper

logger = logging.getLogger(__name__)


class KayakFlightScraper(BaseScraper):
    def __init__(self):
        super().__init__("kayak", rate_limit_seconds=8, timeout_ms=35000)

    async def scrape(self, origin: str, destination: str, date: str, **kwargs) -> List[Dict]:
        page = await self._create_stealth_page()
        try:
            url = f"https://www.kayak.com/flights/{origin}-{destination}/{date}?sort=price_a"
            loaded = await self.safe_goto(page, url)
            if not loaded:
                return await self._mock_fallback(origin=origin, destination=destination, date=date)

            await self._accept_cookies(page)
            await self._random_delay(3.0, 6.0)

            results = []
            selectors = [
                ".resultItem", "[class*='result']", "[class*='flight']",
                "[data-resultid]", ".flights-result-item"
            ]

            items = []
            for sel in selectors:
                items = await page.query_selector_all(sel)
                if items:
                    logger.info(f"{self.name}: Found {len(items)} items with selector '{sel}'")
                    break

            for item in items[:10]:
                try:
                    price_text = await self._extract_child_text(item, [
                        ".price", "[class*='price']", ".fare", "[class*='fare']",
                        ".amount", "[class*='amount']"
                    ])
                    airline = await self._extract_child_text(item, [
                        ".airline", "[class*='airline']", ".carrier",
                        "[class*='carrier']", "[class*='provider']"
                    ])
                    time_text = await self._extract_child_text(item, [
                        ".time", "[class*='time']", ".duration",
                        "[class*='duration']", ".departure"
                    ])
                    booking_link = await self._extract_child_attr(item, "a", "href", "")

                    price = self._parse_price(price_text)
                    if price > 0:
                        results.append({
                            "price": price,
                            "price_text": price_text,
                            "time": time_text or "N/A",
                            "airline": airline or "N/A",
                            "booking_url": booking_link or f"https://www.kayak.com/flights/{origin}-{destination}/{date}",
                            "source": "kayak",
                            "origin": origin,
                            "destination": destination,
                            "date": date
                        })
                except Exception as e:
                    logger.warning(f"{self.name}: Error parsing item: {e}")

            if results:
                return results
            return await self._mock_fallback(origin=origin, destination=destination, date=date)

        finally:
            await page.close()

    async def _mock_fallback(self, **kwargs) -> List[Dict]:
        # Tidak ada data pengganti. Kembalikan kosong agar harga/nama palsu
        # (USD, "Grand Hotel", "Delta", dst.) tidak pernah tampil sebagai hasil.
        return []

class SkyscannerFlightScraper(BaseScraper):
    def __init__(self):
        super().__init__("skyscanner", rate_limit_seconds=8, timeout_ms=35000)

    async def scrape(self, origin: str, destination: str, date: str, **kwargs) -> List[Dict]:
        page = await self._create_stealth_page()
        try:
            url = f"https://www.skyscanner.com/transport/flights/{origin}/{destination}/{date}/"
            loaded = await self.safe_goto(page, url)
            if not loaded:
                return await self._mock_fallback(origin=origin, destination=destination, date=date)

            await self._accept_cookies(page)
            await self._random_delay(3.0, 6.0)

            results = []
            selectors = [
                ".FlxQuote", "[class*='quote']", "[class*='result']",
                "[data-testid*='result']", "[class*='flight-card']"
            ]

            items = []
            for sel in selectors:
                items = await page.query_selector_all(sel)
                if items:
                    logger.info(f"{self.name}: Found {len(items)} items with selector '{sel}'")
                    break

            for item in items[:10]:
                try:
                    price_text = await self._extract_child_text(item, [
                        ".price", "[class*='price']", "[class*='Price']",
                        ".total", "[class*='total']"
                    ])
                    airline = await self._extract_child_text(item, [
                        ".airline", "[class*='airline']", "[class*='Airline']",
                        "[class*='carrier']", "[class*='Carrier']"
                    ])
                    time_text = await self._extract_child_text(item, [
                        ".time", "[class*='time']", "[class*='Time']",
                        ".duration", "[class*='duration']"
                    ])
                    booking_link = await self._extract_child_attr(item, "a", "href", "")

                    price = self._parse_price(price_text)
                    if price > 0:
                        results.append({
                            "price": price,
                            "price_text": price_text,
                            "time": time_text or "N/A",
                            "airline": airline or "N/A",
                            "booking_url": booking_link or url,
                            "source": "skyscanner",
                            "origin": origin,
                            "destination": destination,
                            "date": date
                        })
                except Exception as e:
                    logger.warning(f"{self.name}: Error parsing item: {e}")

            if results:
                return results
            return await self._mock_fallback(origin=origin, destination=destination, date=date)

        finally:
            await page.close()

    async def _mock_fallback(self, **kwargs) -> List[Dict]:
        # Tidak ada data pengganti. Kembalikan kosong agar harga/nama palsu
        # (USD, "Grand Hotel", "Delta", dst.) tidak pernah tampil sebagai hasil.
        return []

class GoogleFlightScraper(BaseScraper):
    def __init__(self):
        super().__init__("google_flights", rate_limit_seconds=10, timeout_ms=40000)

    async def scrape(self, origin: str, destination: str, date: str, **kwargs) -> List[Dict]:
        page = await self._create_stealth_page()
        try:
            url = (f"https://www.google.com/travel/flights?"
                   f"q=Flights+to+{destination}+from+{origin}+on+{date}"
                   f"&curr=USD")
            loaded = await self.safe_goto(page, url)
            if not loaded:
                return await self._mock_fallback(origin=origin, destination=destination, date=date)

            await self._accept_cookies(page)
            await self._random_delay(4.0, 7.0)

            results = []
            selectors = [
                "[role='listitem']", "[class*='flight']", "[class*='result']",
                "[data-flight-id]", ".gws-flights-results__result-item"
            ]

            items = []
            for sel in selectors:
                items = await page.query_selector_all(sel)
                if items and len(items) > 1:
                    logger.info(f"{self.name}: Found {len(items)} items with selector '{sel}'")
                    break

            for item in items[:10]:
                try:
                    price_text = await self._extract_child_text(item, [
                        "[aria-label*='$']", "[class*='price']", "[class*='Price']",
                        "span[class*='amount']", "[class*='total']"
                    ])
                    airline = await self._extract_child_text(item, [
                        "[class*='airline']", "[class*='Airline']", "[class*='carrier']",
                        "[class*='Carrier']", "[aria-label*='airline']"
                    ])
                    time_text = await self._extract_child_text(item, [
                        "[class*='time']", "[class*='Time']", "[class*='duration']",
                        "[class*=' Duration']", "[aria-label*='hours']"
                    ])
                    booking_link = await self._extract_child_attr(item, "a", "href", "")

                    price = self._parse_price(price_text)
                    if price > 0:
                        results.append({
                            "price": price,
                            "price_text": price_text,
                            "time": time_text or "N/A",
                            "airline": airline or "N/A",
                            "booking_url": f"https://www.google.com{booking_link}" if booking_link else url,
                            "source": "google_flights",
                            "origin": origin,
                            "destination": destination,
                            "date": date
                        })
                except Exception as e:
                    logger.warning(f"{self.name}: Error parsing item: {e}")

            if results:
                return results
            return await self._mock_fallback(origin=origin, destination=destination, date=date)

        finally:
            await page.close()

    async def _mock_fallback(self, **kwargs) -> List[Dict]:
        # Tidak ada data pengganti. Kembalikan kosong agar harga/nama palsu
        # (USD, "Grand Hotel", "Delta", dst.) tidak pernah tampil sebagai hasil.
        return []


