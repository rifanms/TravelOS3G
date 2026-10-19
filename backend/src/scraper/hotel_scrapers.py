import logging
from typing import Dict, List
from .base_scraper import BaseScraper

logger = logging.getLogger(__name__)


class BookingHotelScraper(BaseScraper):
    def __init__(self):
        super().__init__("booking", rate_limit_seconds=8, timeout_ms=35000)

    async def scrape(self, location: str, checkin: str, checkout: str, **kwargs) -> List[Dict]:
        page = await self._create_stealth_page()
        try:
            url = (f"https://www.booking.com/searchresults.html"
                   f"?ss={location}&checkin={checkin}&checkout={checkout}"
                   f"&order=price&lang=en-us")
            loaded = await self.safe_goto(page, url)
            if not loaded:
                return await self._mock_fallback(location=location, checkin=checkin, checkout=checkout)

            await self._accept_cookies(page)
            await self._random_delay(3.0, 6.0)

            results = []
            selectors = [
                "[data-testid='property-card']", "[class*='sr_item']",
                "[class*='property-card']", "[data-hotelid]",
                ".sr_property_block", "[class*='hotel-card']"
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
                        "[data-testid='price-and-discounted-price']", "[class*='price']",
                        ".prco-val", "[class*='Price']", "[class*='totalPrice']"
                    ])
                    name = await self._extract_child_text(item, [
                        "[data-testid='title']", "[class*='title']", "[class*='hotelName']",
                        ".sr-hotel__name", "[class*='name']"
                    ])
                    rating = await self._extract_child_text(item, [
                        "[data-testid='review-score']", "[class*='rating']",
                        "[class*='score']", ".bui-review-score__badge"
                    ])
                    booking_link = await self._extract_child_attr(item, "a", "href", "")

                    price = self._parse_price(price_text)
                    if price > 0 and name:
                        results.append({
                            "price": price,
                            "price_text": price_text,
                            "name": name,
                            "rating": rating or "N/A",
                            "booking_url": f"https://www.booking.com{booking_link}" if booking_link else url,
                            "source": "booking",
                            "location": location,
                            "checkin": checkin,
                            "checkout": checkout
                        })
                except Exception as e:
                    logger.warning(f"{self.name}: Error parsing item: {e}")

            if results:
                return results
            return await self._mock_fallback(location=location, checkin=checkin, checkout=checkout)

        finally:
            await page.close()

    async def _mock_fallback(self, **kwargs) -> List[Dict]:
        # Tidak ada data pengganti. Kembalikan kosong agar harga/nama palsu
        # (USD, "Grand Hotel", "Delta", dst.) tidak pernah tampil sebagai hasil.
        return []

class HotelsComScraper(BaseScraper):
    def __init__(self):
        super().__init__("hotels_com", rate_limit_seconds=8, timeout_ms=35000)

    async def scrape(self, location: str, checkin: str, checkout: str, **kwargs) -> List[Dict]:
        page = await self._create_stealth_page()
        try:
            url = (f"https://www.hotels.com/search/"
                   f"?destination={location}&checkIn={checkin}&checkOut={checkout}"
                   f"&sort=PRICE_LOW_TO_HIGH")
            loaded = await self.safe_goto(page, url)
            if not loaded:
                return await self._mock_fallback(location=location, checkin=checkin, checkout=checkout)

            await self._accept_cookies(page)
            await self._random_delay(3.0, 6.0)

            results = []
            selectors = [
                "[data-stid='property-card']", "[class*='property']",
                "[class*='hotel']", "[class*='card']", "[class*='result']"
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
                        "[class*='price']", "[data-testid='price']",
                        "[class*='Price']", "[class*='amount']"
                    ])
                    name = await self._extract_child_text(item, [
                        "[class*='name']", "[class*='title']", "[class*='Name']",
                        "[data-stid='content-hotel-title']"
                    ])
                    rating = await self._extract_child_text(item, [
                        "[class*='rating']", "[class*='Rating']",
                        "[data-testid='rating']", "[class*='star']"
                    ])
                    booking_link = await self._extract_child_attr(item, "a", "href", "")

                    price = self._parse_price(price_text)
                    if price > 0 and name:
                        results.append({
                            "price": price,
                            "price_text": price_text,
                            "name": name,
                            "rating": rating or "N/A",
                            "booking_url": booking_link or url,
                            "source": "hotels_com",
                            "location": location,
                            "checkin": checkin,
                            "checkout": checkout
                        })
                except Exception as e:
                    logger.warning(f"{self.name}: Error parsing item: {e}")

            if results:
                return results
            return await self._mock_fallback(location=location, checkin=checkin, checkout=checkout)

        finally:
            await page.close()

    async def _mock_fallback(self, **kwargs) -> List[Dict]:
        # Tidak ada data pengganti. Kembalikan kosong agar harga/nama palsu
        # (USD, "Grand Hotel", "Delta", dst.) tidak pernah tampil sebagai hasil.
        return []

class AgodaHotelScraper(BaseScraper):
    def __init__(self):
        super().__init__("agoda", rate_limit_seconds=8, timeout_ms=35000)

    async def scrape(self, location: str, checkin: str, checkout: str, **kwargs) -> List[Dict]:
        page = await self._create_stealth_page()
        try:
            url = (f"https://www.agoda.com/search"
                   f"?city={location}&checkIn={checkin}&checkOut={checkout}"
                   f"&priceFilter=0&sort=price")
            loaded = await self.safe_goto(page, url)
            if not loaded:
                return await self._mock_fallback(location=location, checkin=checkin, checkout=checkout)

            await self._accept_cookies(page)
            await self._random_delay(3.0, 6.0)

            results = []
            selectors = [
                "[class*='HotelCard']", "[class*='hotel']", "[class*='property']",
                "[data-selenium='hotel-list'] [class*='item']", "[class*='card']"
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
                        "[class*='price']", "[class*='Price']", "[class*='amount']",
                        "[data-selenium='final-price']"
                    ])
                    name = await self._extract_child_text(item, [
                        "[class*='name']", "[class*='title']", "[class*='Name']",
                        "[data-selenium='hotel-name']"
                    ])
                    rating = await self._extract_child_text(item, [
                        "[class*='rating']", "[class*='Rating']",
                        "[data-selenium='rating']"
                    ])
                    booking_link = await self._extract_child_attr(item, "a", "href", "")

                    price = self._parse_price(price_text)
                    if price > 0 and name:
                        results.append({
                            "price": price,
                            "price_text": price_text,
                            "name": name,
                            "rating": rating or "N/A",
                            "booking_url": f"https://www.agoda.com{booking_link}" if booking_link else url,
                            "source": "agoda",
                            "location": location,
                            "checkin": checkin,
                            "checkout": checkout
                        })
                except Exception as e:
                    logger.warning(f"{self.name}: Error parsing item: {e}")

            if results:
                return results
            return await self._mock_fallback(location=location, checkin=checkin, checkout=checkout)

        finally:
            await page.close()

    async def _mock_fallback(self, **kwargs) -> List[Dict]:
        # Tidak ada data pengganti. Kembalikan kosong agar harga/nama palsu
        # (USD, "Grand Hotel", "Delta", dst.) tidak pernah tampil sebagai hasil.
        return []


