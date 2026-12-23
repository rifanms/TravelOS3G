"""Enrichment gambar gratis via Wikipedia & Wikimedia Commons API.

Tidak memerlukan API key maupun billing. Dipakai sebagai fallback ketika
Google Places tidak dikonfigurasi atau belum mengembalikan foto.
"""

from __future__ import annotations

import logging
import re
import unicodedata
from typing import Any, Dict, List, Optional
from urllib.parse import unquote

from ..http_client import AsyncHttpClient, HttpError
from ..providers.base import ProviderStatus

logger = logging.getLogger(__name__)

PROVIDER_NAME = "wikimedia"
_THUMBNAIL_WIDTH = 330
# Radius pencarian berbasis koordinat: cukup dekat agar foto memang bangunan
# tempat itu, bukan tempat lain di kota yang sama.
_GEOSEARCH_RADIUS_METERS = 250
_ALLOWED_MIMES = {"image/jpeg", "image/png", "image/webp"}
_STOP_WORDS = {"indonesia", "yogyakarta", "bandung", "surabaya", "kota", "jalan", "wisata", "warung", "kedai", "restoran", "rumah", "makan", "cafe", "kafe", "hotel", "gunung", "pantai", "pura", "taman", "patung", "monumen", "candi", "gereja", "masjid", "falls", "waterfall", "restaurant", "diner", "rumahmakan", "resto"}
# Kata kunci nama file yang hampir pasti BUKAN foto bangunan/tempat, melainkan
# lambang, bendera, logo, ikon, peta, atau diagram. Foto seperti ini tidak boleh
# dipasangkan ke tempat apa pun.
_NON_PHOTO_TOKENS = {
    "logo", "lambang", "emblem", "flag", "bendera", "icon", "ikon", "symbol",
    "map", "peta", "diagram", "seal", "crest", "wordmark", "badge", "plaque",
}
# Nomor cabang/urutan ("2" pada "Gudeg Yu Djum 2") harus ikut cocok.
_IDENTITY_STOP = {"the", "and", "of", "di", "de", "la"}
# Kota besar Indonesia yang sering muncul di judul foto; dipakai untuk menolak
# foto yang jelas berasal dari kota lain daripada destinasi yang dicari.
_KNOWN_CITIES = (
    "jakarta", "bandung", "surabaya", "medan", "semarang", "makassar", "palembang",
    "denpasar", "jember", "malang", "solo", "surakarta", "balikpapan", "banjarmasin",
    "pontianak", "manado", "padang", "pekanbaru", "lampung", "bogor", "depok",
    "tangerang", "bekasi", "samarinda", "jayapura", "ambon", "mataram", "kupang",
)


class WikimediaClient:
    """Ambil URL foto tempat wisata/kuliner dari Wikipedia & Wikimedia Commons."""

    def __init__(self, http: AsyncHttpClient, enabled: bool = True):
        self.http = http
        self.enabled = enabled

    async def search_image(
        self,
        name: str,
        destination: str = "",
        wikipedia_tag: Optional[str] = None,
        commons_tag: Optional[str] = None,
        wikidata_tag: Optional[str] = None,
        lat: Optional[float] = None,
        lon: Optional[float] = None,
    ) -> Optional[str]:
        """Cari URL thumbnail berukuran 330px untuk satu tempat; kembalikan ``None`` bila gagal."""
        if not self.enabled or not name:
            return None

        # 1. Tag OSM `wikimedia_commons` (mis. "File:Prambanan.jpg").
        if commons_tag and commons_tag.lower().startswith("file:"):
            if not self.is_non_photo_file(commons_tag):
                url = await self._fetch_commons_file(commons_tag)
                if url:
                    return url

        # Entitas Wikidata yang ditautkan OSM menunjuk ke tempat yang sama.
        if isinstance(wikidata_tag, str) and re.fullmatch(r"Q[1-9]\d*", wikidata_tag):
            url = await self._fetch_wikidata_image(wikidata_tag, place_name=name)
            if url:
                return url

        # 2. Tag OSM `wikipedia` (mis. "id:Candi Prambanan" atau "en:Prambanan").
        if wikipedia_tag and ":" in wikipedia_tag:
            lang, title = wikipedia_tag.split(":", 1)
            lang = lang.strip().lower()
            title = title.strip()
            if lang.isalpha() and title:
                # Artikel Wikipedia bisa jadi bukan tentang tempat ini (mis.
                # "Gunung Kerinci" untuk "Gunung Adeng"). Hanya terima bila
                # judulnya cocok; kalau tidak, jangan pakai fotonya.
                if not self.title_matches(name, title):
                    logger.debug(
                        "Tag wikipedia %r tidak cocok dengan tempat %r; dilewati.",
                        wikipedia_tag, name,
                    )
                else:
                    url = await self._fetch_wikipedia_title(lang, title, place_name=name)
                    if url:
                        return url

        # 3. Pencarian berbasis koordinat: cari artikel/berkas Wikimedia yang
        #    berada tepat di sekitar tempat ini (radius kecil), lalu tetap
        #    divalidasi namanya. Ini jauh lebih akurat daripada pencarian teks
        #    bebas karena lokasinya harus cocok juga.
        if lat is not None and lon is not None:
            for lang in ("id", "en"):
                url = await self._geosearch_wikipedia(
                    lang, lat, lon, place_name=name, destination=destination
                )
                if url:
                    return url
            url = await self._geosearch_commons(
                lat, lon, place_name=name, destination=destination
            )
            if url:
                return url

        # 4. Pencarian bebas berdasarkan nama tempat + destinasi.
        #    Hanya untuk nama yang cukup spesifik: "Garden Cafe" bisa cocok
        #    dengan foto taman botani di kota lain, jadi lebih jujur kosong.
        if not self.is_specific_name(name):
            return None
        query = f"{name} {destination}".strip()
        for lang in ("id", "en"):
            url = await self._search_wikipedia(lang, query, place_name=name, destination=destination)
            if url:
                return url

        return await self._search_commons(query, place_name=name, destination=destination)

    async def _fetch_wikidata_image(self, entity: str, place_name: str = "") -> Optional[str]:
        payload = await self._safe_get_json(
            "https://www.wikidata.org/w/api.php",
            {"action": "wbgetclaims", "entity": entity, "property": "P18", "format": "json"},
        )
        claims = payload.get("claims") if isinstance(payload, dict) else None
        images = claims.get("P18") if isinstance(claims, dict) else None
        if not isinstance(images, list):
            return None

        candidates = [claim for claim in images if isinstance(claim, dict) and claim.get("rank") != "deprecated"]
        candidates.sort(key=lambda claim: claim.get("rank") != "preferred")
        for claim in candidates:
            snak = claim.get("mainsnak")
            value_info = snak.get("datavalue") if isinstance(snak, dict) else None
            filename = value_info.get("value") if isinstance(value_info, dict) else None
            if not isinstance(filename, str) or not filename.strip():
                continue
            file_title = f"File:{filename.strip()}"
            # P18 adalah foto utama entitas Wikidata yang ditautkan OSM, tetapi
            # tetap divalidasi: lambang/logo/berkas non-foto ditolak, dan nama
            # file yang menyebut subjek lain yang jelas berbeda juga ditolak.
            if self.is_non_photo_file(file_title):
                continue
            if place_name and not self.title_matches(place_name, file_title):
                continue
            url = await self._fetch_commons_file(file_title)
            if url:
                return url
        return None

    async def _fetch_wikipedia_title(
        self, lang: str, title: str, place_name: str = ""
    ) -> Optional[str]:
        url = f"https://{lang}.wikipedia.org/w/api.php"
        params = {
            "action": "query",
            "titles": title,
            "prop": "pageimages",
            "pithumbsize": _THUMBNAIL_WIDTH,
            "redirects": 1,
            "format": "json",
        }
        payload = await self._safe_get_json(url, params)
        return self._extract_pageimage(payload, place_name=place_name)

    async def _search_wikipedia(
        self, lang: str, query: str, place_name: str = "", destination: str = ""
    ) -> Optional[str]:
        url = f"https://{lang}.wikipedia.org/w/api.php"
        params = {
            "action": "query",
            "generator": "search",
            "gsrsearch": query,
            "gsrlimit": 3,
            "prop": "pageimages",
            "pithumbsize": _THUMBNAIL_WIDTH,
            "format": "json",
        }
        payload = await self._safe_get_json(url, params)
        return self._extract_pageimage(payload, place_name=place_name, destination=destination)

    async def _fetch_commons_file(self, file_title: str) -> Optional[str]:
        url = "https://commons.wikimedia.org/w/api.php"
        params = {
            "action": "query",
            "titles": file_title,
            "prop": "imageinfo",
            "iiprop": "url|mime",
            "iiurlwidth": _THUMBNAIL_WIDTH,
            "format": "json",
        }
        payload = await self._safe_get_json(url, params)
        return self._extract_commons_image(payload)

    async def _search_commons(
        self, query: str, place_name: str = "", destination: str = ""
    ) -> Optional[str]:
        url = "https://commons.wikimedia.org/w/api.php"
        params = {
            "action": "query",
            "generator": "search",
            "gsrnamespace": 6,
            "gsrsearch": query,
            "gsrlimit": 5,
            "prop": "imageinfo",
            "iiprop": "url|mime",
            "iiurlwidth": _THUMBNAIL_WIDTH,
            "format": "json",
        }
        payload = await self._safe_get_json(url, params)
        return self._extract_commons_image(payload, place_name=place_name, destination=destination)

    async def _geosearch_wikipedia(
        self, lang: str, lat: float, lon: float, place_name: str = "", destination: str = ""
    ) -> Optional[str]:
        """Cari artikel Wikipedia di sekitar koordinat; ambil foto utamanya."""
        url = f"https://{lang}.wikipedia.org/w/api.php"
        params = {
            "action": "query",
            "generator": "geosearch",
            "ggscoord": f"{lat}|{lon}",
            "ggsradius": _GEOSEARCH_RADIUS_METERS,
            "ggslimit": 10,
            "prop": "pageimages",
            "pithumbsize": _THUMBNAIL_WIDTH,
            "format": "json",
        }
        payload = await self._safe_get_json(url, params)
        return self._extract_pageimage(payload, place_name=place_name, destination=destination)

    async def _geosearch_commons(
        self, lat: float, lon: float, place_name: str = "", destination: str = ""
    ) -> Optional[str]:
        """Cari foto Commons di sekitar koordinat tempat (radius kecil)."""
        url = "https://commons.wikimedia.org/w/api.php"
        params = {
            "action": "query",
            "generator": "geosearch",
            "ggscoord": f"{lat}|{lon}",
            "ggsradius": _GEOSEARCH_RADIUS_METERS,
            "ggslimit": 20,
            "ggsnamespace": 6,
            "prop": "imageinfo",
            "iiprop": "url|mime",
            "iiurlwidth": _THUMBNAIL_WIDTH,
            "format": "json",
        }
        payload = await self._safe_get_json(url, params)
        return self._extract_commons_image(payload, place_name=place_name, destination=destination)

    async def _safe_get_json(self, url: str, params: Dict[str, Any]) -> Any:
        try:
            return await self.http.get_json(url, params=params)
        except HttpError as exc:
            logger.debug("Wikimedia request gagal (%s): %s", url, exc)
            return None
        except Exception as exc:  # pragma: no cover - defensive
            logger.debug("Wikimedia error tak terduga (%s): %s", url, exc)
            return None

    @staticmethod
    def is_specific_name(name: str) -> bool:
        """Nama cukup khas untuk dicari gambarnya secara bebas?

        "Garden Cafe" atau "Warung Makan" terlalu umum; hasil pencariannya
        mudah tertukar dengan tempat lain di kota lain.
        """
        identity = {w for w in re.findall(r"[^\W_]+", (name or "").casefold()) if not w.isdigit()} - _STOP_WORDS
        return len(identity) >= 2

    @staticmethod
    def mentions_other_city(title: str, destination: str) -> bool:
        """Apakah judul foto menyebut kota lain padahal destinasi diketahui?

        Hanya berlaku untuk nama kota yang cukup panjang agar tidak salah
        tangkap kata biasa.
        """
        city = (destination or "").strip().casefold()
        if len(city) < 4:
            return False
        title_text = (title or "").casefold()
        if city in title_text:
            return False
        return any(
            len(word) >= 4 and word not in _STOP_WORDS and word in title_text
            for word in _KNOWN_CITIES
        )

    @staticmethod
    def title_matches(place_name: str, result_title: str) -> bool:
        if not place_name:
            return True
        if not result_title:
            return False
        def words(value: str) -> set[str]:
            text = unicodedata.normalize("NFKD", value.casefold())
            plain = "".join(char for char in text if not unicodedata.combining(char))
            return set(re.findall(r"[^\W_]+", plain))

        identity = words(place_name) - _STOP_WORDS
        if not identity or not identity.issubset(words(result_title)):
            return False
        # Nomor pembeda ("Gudeg Yu Djum 2" vs "... 1") harus ikut cocok; kalau
        # tidak, foto cabang lain bisa menempel ke tempat yang salah.
        numbers = {w for w in words(place_name) if w.isdigit()}
        result_numbers = {w for w in words(result_title) if w.isdigit()}
        return numbers.issubset(result_numbers)

    @staticmethod
    def _filename_tokens(name_or_url: str) -> set[str]:
        text = unicodedata.normalize("NFKD", unquote(name_or_url).casefold())
        plain = "".join(c for c in text if not unicodedata.combining(c))
        return set(re.findall(r"[^\W_]+", plain))

    @classmethod
    def is_non_photo_file(cls, name: str) -> bool:
        """True untuk berkas yang jelas bukan foto tempat (logo, lambang, peta, ikon)."""
        if ".svg" in name.casefold():
            return True
        return bool(cls._filename_tokens(name) & _NON_PHOTO_TOKENS)

    @classmethod
    def _is_non_photo_url(cls, url: str) -> bool:
        if cls.is_non_photo_file(url):
            return True
        # SVG hampir selalu lambang/ikon/peta, bukan foto bangunan.
        return ".svg" in url.casefold()

    @classmethod
    def _extract_pageimage(cls, payload: Any, place_name: str = "", destination: str = "") -> Optional[str]:
        if not isinstance(payload, dict):
            return None
        pages = (payload.get("query") or {}).get("pages")
        if not isinstance(pages, dict):
            return None
        # Urutkan berdasarkan index pencarian (jika ada) agar hasil paling relevan didahulukan.
        ordered: List[Dict[str, Any]] = sorted(
            (p for p in pages.values() if isinstance(p, dict)),
            key=lambda p: p.get("index", 999),
        )
        for page in ordered:
            title = str(page.get("title") or "")
            if place_name and not cls.title_matches(place_name, title):
                continue
            if cls.mentions_other_city(title, destination):
                continue
            thumb = page.get("thumbnail") or {}
            src = thumb.get("source")
            if isinstance(src, str) and src.startswith("http") and not cls._is_non_photo_url(src):
                return src
        return None

    @classmethod
    def _extract_commons_image(cls, payload: Any, place_name: str = "", destination: str = "") -> Optional[str]:
        if not isinstance(payload, dict):
            return None
        pages = (payload.get("query") or {}).get("pages")
        if not isinstance(pages, dict):
            return None
        ordered: List[Dict[str, Any]] = sorted(
            (p for p in pages.values() if isinstance(p, dict)),
            key=lambda p: p.get("index", 999),
        )
        for page in ordered:
            title = str(page.get("title") or "")
            if place_name and not cls.title_matches(place_name, title):
                continue
            if cls.mentions_other_city(title, destination):
                continue
            if cls.is_non_photo_file(title):
                continue
            infos = page.get("imageinfo")
            if not isinstance(infos, list) or not infos:
                continue
            info = infos[0]
            if not isinstance(info, dict):
                continue
            mime = str(info.get("mime") or "").lower()
            if mime and mime not in _ALLOWED_MIMES:
                continue
            src = info.get("thumburl") or info.get("url")
            if isinstance(src, str) and src.startswith("http") and not cls._is_non_photo_url(src):
                return src
        return None

    def status(
        self, ok: bool, error: Optional[str] = None, note: str = "", count: int = 0
    ) -> Dict[str, Any]:
        return ProviderStatus(
            name=PROVIDER_NAME,
            kind="enrichment",
            configured=self.enabled,
            ok=ok,
            offer_count=count,
            error=error,
            note=note,
        ).to_dict()
