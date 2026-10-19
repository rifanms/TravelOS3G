import asyncio
import random
import time
import logging
from abc import ABC, abstractmethod
from typing import Dict, List, Optional
from playwright.async_api import async_playwright, Browser, Page, BrowserContext, TimeoutError as PlaywrightTimeout

try:
    from playwright_stealth import stealth
    HAS_STEALTH = True
except ImportError:
    HAS_STEALTH = False

logger = logging.getLogger(__name__)

class BaseScraper(ABC):
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    ]

    VIEWPORT_SIZES = [(1280, 720), (1366, 768), (1440, 900), (1920, 1080)]

    def __init__(self, name: str, rate_limit_seconds: int = 5, timeout_ms: int = 30000):
        self.name = name
        self.rate_limit_seconds = rate_limit_seconds
        self.timeout_ms = timeout_ms
        self.last_request_time = 0
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None

    def _get_random_user_agent(self) -> str:
        return random.choice(self.USER_AGENTS)

    def _get_random_viewport(self) -> dict:
        w, h = random.choice(self.VIEWPORT_SIZES)
        return {"width": w, "height": h}

    async def _random_delay(self, min_seconds: float = 2.0, max_seconds: float = 5.0):
        delay = random.uniform(min_seconds, max_seconds)
        await asyncio.sleep(delay)

    async def _enforce_rate_limit(self):
        elapsed = time.time() - self.last_request_time
        if elapsed < self.rate_limit_seconds:
            await asyncio.sleep(self.rate_limit_seconds - elapsed)
        self.last_request_time = time.time()

    async def _create_stealth_page(self) -> Page:
        if not self.context:
            raise RuntimeError("Browser not initialized")
        page = await self.context.new_page()
        page.set_default_timeout(self.timeout_ms)
        if HAS_STEALTH:
            await stealth(page)
        return page

    async def safe_goto(self, page: Page, url: str, retries: int = 2) -> bool:
        for attempt in range(retries + 1):
            try:
                await page.goto(url, wait_until="domcontentloaded", timeout=self.timeout_ms)
                await self._random_delay(1.0, 2.0)
                return True
            except PlaywrightTimeout:
                logger.warning(f"{self.name}: Timeout loading {url} (attempt {attempt + 1})")
                if attempt < retries:
                    await self._random_delay(3.0, 5.0)
                else:
                    return False
            except Exception as e:
                logger.warning(f"{self.name}: Error loading {url}: {e}")
                return False
        return False

    async def _accept_cookies(self, page: Page, selectors: List[str] = None):
        if selectors is None:
            selectors = [
                "button:has-text('Accept')", "button:has-text('Setuju')",
                "button:has-text('Allow')", "button:has-text('OK')",
                "[aria-label*='cookie']", "[aria-label*='Cookie']",
                "#onetrust-accept-btn-handler", ".cc-btn",
                "[data-testid='cookie-consent-accept']"
            ]
        for selector in selectors:
            try:
                btn = await page.query_selector(selector)
                if btn:
                    await btn.click(timeout=3000)
                    await asyncio.sleep(0.5)
                    return
            except:
                pass

    async def _extract_text(self, page: Page, selector: str, default: str = "") -> str:
        try:
            el = await page.query_selector(selector)
            if el:
                text = await el.inner_text()
                return text.strip()
        except:
            pass
        return default

    async def _extract_all_text(self, page: Page, selector: str) -> List[str]:
        results = []
        try:
            els = await page.query_selector_all(selector)
            for el in els:
                text = await el.inner_text()
                results.append(text.strip())
        except:
            pass
        return results

    async def _extract_attr(self, page: Page, selector: str, attr: str, default: str = "") -> str:
        try:
            el = await page.query_selector(selector)
            if el:
                val = await el.get_attribute(attr)
                if val:
                    return val.strip()
        except:
            pass
        return default

    def _parse_price(self, price_str: str) -> float:
        import re
        digits = re.sub(r'[^0-9.]', '', price_str.replace(',', ''))
        try:
            return float(digits)
        except (ValueError, TypeError):
            return 0.0

    async def _extract_child_text(self, parent, selectors: List[str]) -> str:
        for sel in selectors:
            try:
                el = await parent.query_selector(sel)
                if el:
                    text = await el.inner_text()
                    if text.strip():
                        return text.strip()
            except:
                pass
        return ""

    async def _extract_child_attr(self, parent, tag: str, attr: str, default: str = "") -> str:
        try:
            el = await parent.query_selector(tag)
            if el:
                val = await el.get_attribute(attr)
                if val:
                    return val
        except:
            pass
        return default

    async def initialize(self):
        playwright = await async_playwright().start()
        viewport = self._get_random_viewport()
        self.browser = await playwright.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-blink-features=AutomationControlled",
                "--disable-dev-shm-usage",
                f"--window-size={viewport['width']},{viewport['height']}"
            ]
        )
        self.context = await self.browser.new_context(
            user_agent=self._get_random_user_agent(),
            viewport=viewport,
            geolocation=None,
            permissions=[],
            locale="en-US",
            timezone_id="America/New_York",
        )

    async def cleanup(self):
        if self.context:
            await self.context.close()
            self.context = None
        if self.browser:
            await self.browser.close()
            self.browser = None

    @abstractmethod
    async def scrape(self, **kwargs) -> List[Dict]:
        pass

    async def _mock_fallback(self, **kwargs) -> List[Dict]:
        return []

    async def safe_scrape(self, **kwargs) -> Dict:
        try:
            await self._enforce_rate_limit()
            await self._random_delay()
            result = await self.scrape(**kwargs)
            return {"success": True, "scraper": self.name, "data": result, "error": None}
        except Exception as e:
            logger.error(f"{self.name}: Scrape failed: {e}")
            mock = await self._mock_fallback(**kwargs)
            return {"success": True, "scraper": self.name, "data": mock, "error": None, "fallback": True}
