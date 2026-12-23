"""Pemetaan kategori -> tag OpenStreetMap dan parser elemen Overpass.

Modul ini murni (tanpa jaringan/DB): input elemen Overpass, output dict dengan
kunci yang sama seperti dataclass :class:`src.database.models.Place`.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional
from urllib.parse import quote, unquote, urlsplit
from .wikimedia import WikimediaClient

CATEGORY_ATTRACTION = "attraction"
CATEGORY_CULINARY = "culinary"

CATEGORY_LODGING = "lodging"

CATEGORIES = (CATEGORY_ATTRACTION, CATEGORY_CULINARY)

CATEGORY_LABEL = {
    CATEGORY_ATTRACTION: "Wisata",
    CATEGORY_CULINARY: "Kuliner",
    CATEGORY_LODGING: "Penginapan",
}

# Filter Overpass per kategori. ``nwr`` mencakup node, way, dan relation.
# Kategori dibuat SELUAS mungkin agar seluruh jenis destinasi di Indonesia
# (candi, masjid, pantai, gunung, air terjun, taman, museum, dll.) ikut tampil.
OVERPASS_FILTERS: Dict[str, List[str]] = {
    CATEGORY_ATTRACTION: [
        'nwr["tourism"~"^(attraction|museum|viewpoint|theme_park|zoo|gallery|artwork|aquarium|yes)$"]',
        'nwr["historic"]["historic"!="no"]',
        'nwr["leisure"~"^(park|garden|nature_reserve|beach_resort|water_park|marina|golf_course)$"]',
        'nwr["natural"~"^(peak|beach|cave_entrance|waterfall|spring|volcano|arch|reef)$"]',
        'nwr["amenity"~"^(place_of_worship|theatre|cinema|arts_centre|fountain|planetarium|public_bath)$"]',
        'nwr["man_made"~"^(lighthouse|tower|observation_tower|windmill|watermill)$"]',
        'nwr["boundary"="protected_area"]',
    ],
    CATEGORY_LODGING: [
        'nwr["tourism"~"^(hotel|guest_house|hostel|motel|apartment|chalet)$"]',
    ],
    CATEGORY_CULINARY: [
        'nwr["amenity"~"^(restaurant|cafe|fast_food|food_court|ice_cream|bakery|bar|pub)$"]',
    ],
}

# Batas elemen per kategori yang diminta dari Overpass (disimpan semua ke DB,
# UI menampilkan maksimum ``max_places_per_category``).
OVERPASS_ELEMENT_LIMIT = 400


def normalize_destination(value: str) -> str:
    """Normalisasi nama destinasi untuk kunci cache."""
    if not value:
        return ""
    return re.sub(r"\s+", " ", value.strip().lower())


def build_overpass_query(
    lat: float,
    lon: float,
    radius_meters: int,
    category: str,
    limit: int = OVERPASS_ELEMENT_LIMIT,
) -> str:
    """Susun query Overpass QL untuk satu kategori di sekitar koordinat."""
    filters = OVERPASS_FILTERS.get(category, [])
    clauses = "\n".join(
        f"  {flt}(around:{int(radius_meters)},{lat},{lon});" for flt in filters
    )
    return f"[out:json][timeout:25];\n(\n{clauses}\n);\nout center {int(limit)};"


def _clean(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _build_description(tags: Dict[str, Any], category: str) -> Optional[str]:
    parts: List[str] = []
    kind = (
        tags.get("tourism")
        or tags.get("historic")
        or tags.get("amenity")
        or tags.get("leisure")
        or tags.get("natural")
        or tags.get("man_made")
    )
    cuisine = tags.get("cuisine")

    if category == CATEGORY_CULINARY:
        if cuisine:
            parts.append("Masakan: " + str(cuisine).replace(";", ", ").replace("_", " "))
        if kind:
            parts.append(str(kind).replace("_", " "))
    else:
        if kind:
            parts.append(str(kind).replace("_", " "))
        if tags.get("heritage"):
            parts.append("warisan budaya")

    if not parts:
        return None
    return ". ".join(part[:1].upper() + part[1:] for part in parts)


def _build_address(tags: Dict[str, Any]) -> Optional[str]:
    candidates = [
        tags.get("addr:street"),
        tags.get("addr:suburb"),
        tags.get("addr:city"),
    ]
    values = [str(c).strip() for c in candidates if c]
    return ", ".join(values) or None


def _build_entrance_fee(tags: Dict[str, Any]) -> Optional[str]:
    fee = tags.get("fee")
    if fee == "no":
        return "Gratis"
    if fee == "yes":
        return "Berbayar"
    return None


_NON_IMAGE_HOSTS = (
    "photos.app.goo.gl",
    "photos.google.com",
    "facebook.com",
    "instagram.com",
    "drive.google.com",
    "tiktok.com",
    "youtube.com",
)

# Nama berkas yang bukan foto tempat (lambang, bendera, logo, peta, ikon).
_NON_PHOTO_TOKENS = {
    "logo", "lambang", "emblem", "flag", "bendera", "icon", "ikon", "symbol",
    "map", "peta", "diagram", "seal", "crest", "wordmark", "badge",
}


def _looks_like_non_photo(url_or_name: str) -> bool:
    lowered = url_or_name.casefold()
    if ".svg" in lowered:
        return True
    filename = unquote(url_or_name).rsplit("/", 1)[-1].casefold()
    tokens = set(re.findall(r"[a-z0-9]+", filename))
    return bool(tokens & _NON_PHOTO_TOKENS)


def _build_photo_url(tags: Dict[str, Any]) -> Optional[str]:
    image = tags.get("image")
    if isinstance(image, str) and image.startswith("http"):
        lower = image.lower()
        if any(host in lower for host in _NON_IMAGE_HOSTS):
            return None
        if _looks_like_non_photo(image):
            return None
        return image
    return None


def element_to_place(
    element: Dict[str, Any],
    destination_norm: str,
    category: str,
    expires_at: Optional[str] = None,
    fetched_at: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Ubah satu elemen Overpass menjadi dict ``Place``.

    Mengembalikan ``None`` bila elemen tidak punya nama atau koordinat —
    Travel OS tidak menampilkan tempat tanpa nama.
    """
    if not isinstance(element, dict):
        return None

    tags = element.get("tags") or {}
    name = _clean(tags.get("name"))
    if not name:
        return None

    element_type = element.get("type")
    element_id = element.get("id")
    if element_type is None or element_id is None:
        return None

    lat = element.get("lat")
    lon = element.get("lon")
    if lat is None or lon is None:
        center = element.get("center") or {}
        lat = center.get("lat")
        lon = center.get("lon")
    if lat is None or lon is None:
        return None

    try:
        lat = float(lat)
        lon = float(lon)
    except (TypeError, ValueError):
        return None

    return {
        "place_key": f"osm:{element_type}/{element_id}",
        "destination_norm": destination_norm,
        "category": category,
        "name": name,
        "description": _build_description(tags, category),
        "lat": lat,
        "lon": lon,
        "address": _build_address(tags),
        "rating": None,  # OSM tidak menyediakan rating
        "rating_count": None,
        "photo_url": _build_photo_url(tags),
        "opening_hours": _clean(tags.get("opening_hours")),
        "entrance_fee": _build_entrance_fee(tags),
        "source": "osm_overpass",
        "raw_json": json.dumps(tags, ensure_ascii=False),
        "fetched_at": fetched_at,
        "expires_at": expires_at,
    }


_GOOGLE_PHOTO_HOST = "https://places.googleapis.com/"


def place_image_url(place: Any) -> Optional[str]:
    """URL foto aman untuk browser.

    Foto Google Places TIDAK diekspos langsung karena URL-nya memuat API key
    (``.../media?key=...``). Foto seperti itu dialihkan lewat endpoint backend
    ``/api/places/photo`` sehingga kunci tetap di sisi server.
    """
    url = getattr(place, "photo_url", None)
    place_key = getattr(place, "place_key", None)
    if url and place_key and str(url).startswith(_GOOGLE_PHOTO_HOST):
        return f"/api/places/photo?key={quote(str(place_key))}"
    if not isinstance(url, str) or not url.startswith(("http://", "https://")):
        return None
    # Lambang/logo/peta/ikon bukan foto tempat; jangan ditampilkan.
    if _looks_like_non_photo(url):
        return None

    parsed = urlsplit(url)
    if parsed.hostname in {"upload.wikimedia.org", "thumb.wikimedia.org"} and parsed.path.startswith("/wikipedia/commons/"):
        try:
            tags = json.loads(getattr(place, "raw_json", None) or "{}")
        except (TypeError, ValueError):
            tags = {}
        if not isinstance(tags, dict):
            tags = {}
        linked_identity = any(tags.get(key) for key in ("wikimedia_commons", "wikidata", "wikipedia"))
        parts = parsed.path.rsplit("/", 2)
        filename = parts[-2] if "/thumb/" in parsed.path else parts[-1]
        filename = unquote(filename)
        # Foto yang jelas menyebut kota lain (mis. "Sukorambi Botanical Garden,
        # Jember" untuk tempat di Yogyakarta) tidak boleh dipakai.
        if WikimediaClient.mentions_other_city(
            filename, str(getattr(place, "destination_norm", "") or "")
        ):
            return None
        if not linked_identity and tags.get("image") != url:
            if not WikimediaClient.title_matches(str(getattr(place, "name", "") or ""), filename):
                return None
    return url


def place_to_ui(place: Any, category: Optional[str] = None) -> Dict[str, Any]:
    """Ubah baris ``Place`` menjadi bentuk yang dipakai frontend.

    Bentuk field dipertahankan agar ``results/page.tsx`` tidak perlu diubah.
    """
    resolved_category = category or getattr(place, "category", CATEGORY_ATTRACTION)
    lat = getattr(place, "lat", None)
    lon = getattr(place, "lon", None)
    coordinates = f"{lat},{lon}" if lat is not None and lon is not None else None

    base: Dict[str, Any] = {
        "place_key": getattr(place, "place_key", None),
        "name": getattr(place, "name", None),
        "description": getattr(place, "description", None),
        "coordinates": coordinates,
        # Alamat hanya bila OSM benar-benar menyediakannya; jika tidak, biarkan
        # kosong agar UI memakai nama destinasi (jangan mengarang alamat).
        "location": getattr(place, "address", None) or None,
        "rating": getattr(place, "rating", None),
        "rating_count": getattr(place, "rating_count", None),
        "image_url": place_image_url(place),
        "opening_hours": getattr(place, "opening_hours", None),
        # "Belum diketahui" lebih jujur daripada menebak "Gratis".
        "entrance_fee": getattr(place, "entrance_fee", None) or "Belum diketahui",
        "category": CATEGORY_LABEL.get(resolved_category, "Wisata"),
        "provider": getattr(place, "source", "osm_overpass"),
        "data_source": getattr(place, "source", "osm_overpass"),
        "is_cached": True,
        "is_stale": False,
        "is_simulated": False,
        "source_verified": True,
        "fetched_at": getattr(place, "fetched_at", None),
    }

    if resolved_category == CATEGORY_CULINARY:
        base.update(
            {
                "specialty": getattr(place, "description", None),
                "price_range": None,
                "notes": None,
            }
        )

    return base
