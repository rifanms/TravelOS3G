from dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass
class Search:
    """Search query record."""
    id: Optional[int]
    query: str
    origin: str
    destination: str
    date_from: str
    date_to: str
    created_at: Optional[datetime] = None

@dataclass
class Price:
    """Price record from OTA scraping."""
    id: Optional[int]
    search_id: int
    source_ota: str
    item_type: str  # 'flight' or 'hotel'
    price: float
    details_json: str  # JSON string with additional details
    scraped_at: Optional[datetime] = None

@dataclass
class PriceHistory:
    """Historical price tracking for trend analysis."""
    id: Optional[int]
    item_identifier: str  # Unique identifier for flight/hotel
    price: float
    timestamp: Optional[datetime] = None

@dataclass
class Itinerary:
    """AI-generated itinerary."""
    id: Optional[int]
    destination: str
    start_date: str
    end_date: str
    content_encrypted: bytes  # Encrypted JSON content
    created_at: Optional[datetime] = None

@dataclass
class Document:
    """Passport/visa document (encrypted)."""
    id: Optional[int]
    doc_type: str  # 'passport' or 'visa'
    data_encrypted: bytes  # Encrypted JSON with document details
    expiry_date: str
    created_at: Optional[datetime] = None

@dataclass
class Venue:
    """Offline cached tourist spot or culinary venue."""
    id: Optional[int]
    destination: str
    name: str
    description: str
    coordinates: str  # "lat,lng"
    entrance_fee: str
    operating_hours: str
    cached_at: Optional[datetime] = None

@dataclass
class GeoCacheEntry:
    """Cached geocoding result (Nominatim) with TTL."""
    query_norm: str
    lat: float
    lon: float
    display_name: str
    provider: str = "nominatim"
    fetched_at: Optional[str] = None
    expires_at: Optional[str] = None

@dataclass
class Place:
    """Real place (tourist spot / culinary) fetched from OSM/Google, with TTL."""
    place_key: str            # "osm:node/123" or "google:ChIJ..."
    destination_norm: str
    category: str             # "attraction" | "culinary"
    name: str
    description: Optional[str] = None
    lat: Optional[float] = None
    lon: Optional[float] = None
    address: Optional[str] = None
    rating: Optional[float] = None
    rating_count: Optional[int] = None
    photo_url: Optional[str] = None
    opening_hours: Optional[str] = None
    entrance_fee: Optional[str] = None
    source: str = "osm_overpass"
    raw_json: Optional[str] = None
    fetched_at: Optional[str] = None
    expires_at: Optional[str] = None