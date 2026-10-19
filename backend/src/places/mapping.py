"""Pemetaan kategori -> tag OpenStreetMap dan parser elemen Overpass.

Modul ini murni (tanpa jaringan/DB): input elemen Overpass, output dict dengan
kunci yang sama seperti dataclass :class:`src.database.models.Place`.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional
from urllib.parse import quote

CATEGORY_ATTRACTION = "attraction"
CATEGORY_CULINARY = "culinary"

CATEGORIES = (CATEGORY_ATTRACTION, CATEGORY_CULINARY)

CATEGORY_LABEL = {
    CATEGORY_ATTRACTION: "Wisata",
    CATEGORY_CULINARY: "Kuliner",
}

# Filter Overpass per kategori. ``nwr`` mencakup node, way, dan relation.
OVERPASS_FILTERS: Dict[str, List[str]] = {
    CATEGORY_ATTRACTION: [
        'nwr["tourism"~"^(attraction|museum|viewpoint|theme_park|zoo|gallery|artwork|aquarium)$"]',
        'nwr["historic"~"^(monument|memorial|castle|fort|ruins|archaeological_site|temple)$"]',
    ],
    CATEGORY_CULINARY: [
        'nwr["amenity"~"^(restaurant|cafe|fast_food|food_court)$"]',
    ],
}


def normalize_destination(value: str) -> str:
    """Normalisasi nama destinasi untuk kunci cache."""
    if not value:
        return ""
    return re.sub(r"\s+", " ", value.strip().lower())


def build_overpass_query(
    lat: float, lon: float, radius_meters: int, category: str
) -> str:
    """Susun query Overpass QL untuk satu kategori di sekitar koordinat."""
    filters = OVERPASS_FILTERS.get(category, [])
    clauses = "\n".join(
        f"  {flt}(around:{int(radius_meters)},{lat},{lon});" for flt in filters
    )
    return f"[out:json][timeout:25];\n(\n{clauses}\n);\nout center 200;"


def _clean(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _build_description(tags: Dict[str, Any], category: str) -> Optional[str]:
    parts: List[str] = []
    kind = tags.get("tourism") or tags.get("historic") or tags.get("amenity")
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


def _build_photo_url(tags: Dict[str, Any]) -> Optional[str]:
    image = tags.get("image")
    if isinstance(image, str) and image.startswith("http"):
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


def _safe_image_url(place: Any) -> Optional[str]:
    """URL foto aman untuk browser.

    Foto Google Places TIDAK diekspos langsung karena URL-nya memuat API key
    (``.../media?key=...``). Foto seperti itu dialihkan lewat endpoint backend
    ``/api/places/photo`` sehingga kunci tetap di sisi server.
    """
    url = getattr(place, "photo_url", None)
    place_key = getattr(place, "place_key", None)
    if url and place_key and str(url).startswith(_GOOGLE_PHOTO_HOST):
        return f"/api/places/photo?key={quote(str(place_key))}"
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
        "image_url": _safe_image_url(place),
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
