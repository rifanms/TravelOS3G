import json
from typing import List, Optional
from datetime import datetime

from .connection import DatabaseConnection
from .encryption import EncryptionManager
from .models import (
    Search,
    Price,
    PriceHistory,
    Itinerary,
    Document,
    Venue,
    GeoCacheEntry,
    Place,
)

class DataAccessLayer:
    """Provides CRUD operations for all database tables."""

    def __init__(self, db_connection: DatabaseConnection, encryption_manager: EncryptionManager):
        """Initialize DAL.

        Args:
            db_connection: Database connection manager
            encryption_manager: Encryption manager for sensitive data
        """
        self.db = db_connection
        self.enc = encryption_manager

    # ===== SEARCHES =====

    def create_search(self, search: Search) -> int:
        """Create new search record."""
        with self.db.transaction() as conn:
            cursor = conn.execute(
                """INSERT INTO searches (query, origin, destination, date_from, date_to)
                   VALUES (?, ?, ?, ?, ?)""",
                (search.query, search.origin, search.destination, search.date_from, search.date_to)
            )
            return cursor.lastrowid

    def get_search(self, search_id: int) -> Optional[Search]:
        """Get search by ID."""
        conn = self.db.connect()
        row = conn.execute("SELECT * FROM searches WHERE id = ?", (search_id,)).fetchone()
        if row:
            return Search(**dict(row))
        return None

    def get_all_searches(self, limit: int = 50) -> List[Search]:
        """Get recent searches."""
        conn = self.db.connect()
        rows = conn.execute(
            "SELECT * FROM searches ORDER BY created_at DESC LIMIT ?",
            (limit,)
        ).fetchall()
        return [Search(**dict(row)) for row in rows]

    # ===== PRICES =====

    def create_price(self, price: Price) -> int:
        """Create new price record."""
        with self.db.transaction() as conn:
            cursor = conn.execute(
                """INSERT INTO prices (search_id, source_ota, item_type, price, details_json)
                   VALUES (?, ?, ?, ?, ?)""",
                (price.search_id, price.source_ota, price.item_type, price.price, price.details_json)
            )
            return cursor.lastrowid

    def get_prices_by_search(self, search_id: int) -> List[Price]:
        """Get all prices for a search."""
        conn = self.db.connect()
        rows = conn.execute(
            "SELECT * FROM prices WHERE search_id = ? ORDER BY price ASC",
            (search_id,)
        ).fetchall()
        return [Price(**dict(row)) for row in rows]

    # ===== PRICE HISTORY =====

    def add_price_history(self, item_id: str, price: float) -> int:
        """Add price history entry."""
        with self.db.transaction() as conn:
            cursor = conn.execute(
                "INSERT INTO price_history (item_identifier, price) VALUES (?, ?)",
                (item_id, price)
            )
            return cursor.lastrowid

    def get_price_history(self, item_id: str, days: int = 30) -> List[PriceHistory]:
        """Get price history for item."""
        conn = self.db.connect()
        rows = conn.execute(
            """SELECT * FROM price_history
               WHERE item_identifier = ?
               AND timestamp >= datetime('now', '-' || ? || ' days')
               ORDER BY timestamp DESC""",
            (item_id, days)
        ).fetchall()
        return [PriceHistory(**dict(row)) for row in rows]

    def calculate_price_drop(self, item_id: str) -> Optional[float]:
        """Calculate price drop percentage from historical average.

        Returns:
            Price drop percentage (positive = price dropped, negative = price increased)
        """
        history = self.get_price_history(item_id, days=30)
        if len(history) < 2:
            return None

        current_price = history[0].price
        avg_price = sum(h.price for h in history[1:]) / (len(history) - 1)

        if avg_price == 0:
            return None

        drop_percentage = ((avg_price - current_price) / avg_price) * 100
        return drop_percentage

    # ===== ITINERARIES (ENCRYPTED) =====

    def create_itinerary(self, itinerary_data: dict, destination: str, start_date: str, end_date: str) -> int:
        """Create encrypted itinerary."""
        encrypted_content = self.enc.encrypt(json.dumps(itinerary_data))

        with self.db.transaction() as conn:
            cursor = conn.execute(
                """INSERT INTO itineraries (destination, start_date, end_date, content_encrypted)
                   VALUES (?, ?, ?, ?)""",
                (destination, start_date, end_date, encrypted_content)
            )
            return cursor.lastrowid

    def get_itinerary(self, itinerary_id: int) -> Optional[dict]:
        """Get decrypted itinerary."""
        conn = self.db.connect()
        row = conn.execute("SELECT * FROM itineraries WHERE id = ?", (itinerary_id,)).fetchone()
        if row:
            decrypted_content = self.enc.decrypt(row['content_encrypted'])
            return {
                'id': row['id'],
                'destination': row['destination'],
                'start_date': row['start_date'],
                'end_date': row['end_date'],
                'content': json.loads(decrypted_content),
                'created_at': row['created_at']
            }
        return None

    def get_all_itineraries(self) -> List[dict]:
        """Get all itineraries (metadata only, not decrypted content)."""
        conn = self.db.connect()
        rows = conn.execute(
            "SELECT id, destination, start_date, end_date, created_at FROM itineraries ORDER BY created_at DESC"
        ).fetchall()
        return [dict(row) for row in rows]

    # ===== DOCUMENTS (ENCRYPTED) =====

    def create_document(self, doc_data: dict, doc_type: str, expiry_date: str) -> int:
        """Create encrypted document (passport/visa)."""
        encrypted_data = self.enc.encrypt(json.dumps(doc_data))

        with self.db.transaction() as conn:
            cursor = conn.execute(
                """INSERT INTO documents (doc_type, data_encrypted, expiry_date)
                   VALUES (?, ?, ?)""",
                (doc_type, encrypted_data, expiry_date)
            )
            return cursor.lastrowid

    def get_document(self, doc_id: int) -> Optional[dict]:
        """Get decrypted document."""
        conn = self.db.connect()
        row = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
        if row:
            decrypted_data = self.enc.decrypt(row['data_encrypted'])
            return {
                'id': row['id'],
                'doc_type': row['doc_type'],
                'data': json.loads(decrypted_data),
                'expiry_date': row['expiry_date'],
                'created_at': row['created_at']
            }
        return None

    def get_expiring_documents(self, months: int = 6) -> List[dict]:
        """Get documents expiring within specified months."""
        conn = self.db.connect()
        rows = conn.execute(
            """SELECT * FROM documents
               WHERE date(expiry_date) <= date('now', '+' || ? || ' months')
               ORDER BY expiry_date""",
            (months,)
        ).fetchall()
        return [self.get_document(row['id']) for row in rows]

    # ===== VENUES =====

    def create_venue(self, venue: Venue) -> int:
        """Create venue record."""
        with self.db.transaction() as conn:
            cursor = conn.execute(
                """INSERT INTO venues (destination, name, description, coordinates, entrance_fee, operating_hours)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (venue.destination, venue.name, venue.description, venue.coordinates,
                 venue.entrance_fee, venue.operating_hours)
            )
            return cursor.lastrowid

    def get_venues_by_destination(self, destination: str) -> List[Venue]:
        """Get all venues for destination."""
        conn = self.db.connect()
        rows = conn.execute(
            "SELECT * FROM venues WHERE destination = ? ORDER BY name",
            (destination,)
        ).fetchall()
        return [Venue(**dict(row)) for row in rows]

    def update_venue_cache(self, destination: str):
        """Update cached_at timestamp for all venues in destination."""
        with self.db.transaction() as conn:
            conn.execute(
                "UPDATE venues SET cached_at = CURRENT_TIMESTAMP WHERE destination = ?",
                (destination,)
            )

    # ===== GEO CACHE (Fase 2) =====

    def upsert_geo_cache(self, entry: GeoCacheEntry) -> None:
        """Simpan/segarkan hasil geocoding untuk sebuah destinasi."""
        with self.db.transaction() as conn:
            conn.execute(
                """INSERT INTO geo_cache
                       (query_norm, lat, lon, display_name, provider, fetched_at, expires_at)
                   VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP, ?)
                   ON CONFLICT(query_norm) DO UPDATE SET
                       lat = excluded.lat,
                       lon = excluded.lon,
                       display_name = excluded.display_name,
                       provider = excluded.provider,
                       fetched_at = CURRENT_TIMESTAMP,
                       expires_at = excluded.expires_at""",
                (
                    entry.query_norm,
                    entry.lat,
                    entry.lon,
                    entry.display_name,
                    entry.provider,
                    entry.expires_at,
                ),
            )

    def get_geo_cache(self, query_norm: str) -> Optional[GeoCacheEntry]:
        """Ambil hasil geocoding dari cache (None bila belum ada)."""
        conn = self.db.connect()
        row = conn.execute(
            "SELECT * FROM geo_cache WHERE query_norm = ?", (query_norm,)
        ).fetchone()
        if row:
            return GeoCacheEntry(**dict(row))
        return None

    # ===== PLACES (Fase 2) =====

    def upsert_places(self, places: List[Place]) -> int:
        """Simpan/segarkan tempat wisata & kuliner nyata (OSM/Google).

        Nilai ``rating``/``photo_url`` yang sudah ada dipertahankan bila data
        baru kosong (agar hasil enrichment Google tidak tertimpa data OSM).
        """
        if not places:
            return 0

        rows = [
            (
                place.place_key,
                place.destination_norm,
                place.category,
                place.name,
                place.description,
                place.lat,
                place.lon,
                place.address,
                place.rating,
                place.rating_count,
                place.photo_url,
                place.opening_hours,
                place.entrance_fee,
                place.source,
                place.raw_json,
                place.fetched_at,
                place.expires_at,
            )
            for place in places
        ]

        with self.db.transaction() as conn:
            conn.executemany(
                """INSERT INTO places (
                       place_key, destination_norm, category, name, description,
                       lat, lon, address, rating, rating_count, photo_url,
                       opening_hours, entrance_fee, source, raw_json, fetched_at, expires_at
                   ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                             COALESCE(?, CURRENT_TIMESTAMP), ?)
                   ON CONFLICT(place_key) DO UPDATE SET
                       destination_norm = excluded.destination_norm,
                       category = excluded.category,
                       name = excluded.name,
                       description = excluded.description,
                       lat = excluded.lat,
                       lon = excluded.lon,
                       address = excluded.address,
                       rating = COALESCE(excluded.rating, places.rating),
                       rating_count = COALESCE(excluded.rating_count, places.rating_count),
                       photo_url = COALESCE(excluded.photo_url, places.photo_url),
                       opening_hours = excluded.opening_hours,
                       entrance_fee = excluded.entrance_fee,
                       source = excluded.source,
                       raw_json = excluded.raw_json,
                       fetched_at = COALESCE(excluded.fetched_at, CURRENT_TIMESTAMP),
                       expires_at = excluded.expires_at""",
                rows,
            )
        return len(rows)

    def clear_place_photos(self, place_keys: List[str]) -> int:
        """Kosongkan ``photo_url`` untuk tempat tertentu (foto salah/ambigu)."""
        keys = [key for key in place_keys if key]
        if not keys:
            return 0
        with self.db.transaction() as conn:
            conn.executemany(
                "UPDATE places SET photo_url = NULL WHERE place_key = ?",
                [(key,) for key in keys],
            )
        return len(keys)

    def get_places(
        self, destination_norm: str, categories: Optional[List[str]] = None
    ) -> List[Place]:
        """Ambil tempat nyata untuk sebuah destinasi (opsional per kategori)."""
        conn = self.db.connect()
        if categories:
            placeholders = ",".join("?" for _ in categories)
            rows = conn.execute(
                f"""SELECT * FROM places
                    WHERE destination_norm = ? AND category IN ({placeholders})
                    ORDER BY name""",
                (destination_norm, *categories),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM places WHERE destination_norm = ? ORDER BY name",
                (destination_norm,),
            ).fetchall()
        return [Place(**dict(row)) for row in rows]

    def get_api_usage(self, usage_key: str) -> int:
        """Ambil jumlah pemakaian API untuk kunci tertentu (mis. per bulan)."""
        conn = self.db.connect()
        row = conn.execute(
            "SELECT count FROM api_usage WHERE usage_key = ?", (usage_key,)
        ).fetchone()
        return int(row["count"]) if row else 0

    def try_consume_api_quota(self, usage_key: str, limit: int) -> tuple[bool, int]:
        """Coba pakai 1 kuota secara atomik. Kembalikan ``(allowed, current_count)``.

        Bila ``count >= limit`` (atau ``limit <= 0``), mengembalikan ``(False, count)``
        tanpa menambah counter — bertindak sebagai kunci keras (hard block).
        """
        if limit <= 0:
            return False, self.get_api_usage(usage_key)

        with self.db.transaction() as conn:
            row = conn.execute(
                "SELECT count FROM api_usage WHERE usage_key = ?", (usage_key,)
            ).fetchone()
            current = int(row["count"]) if row else 0
            if current >= limit:
                return False, current
            new_count = current + 1
            conn.execute(
                """INSERT INTO api_usage (usage_key, count, updated_at)
                   VALUES (?, ?, CURRENT_TIMESTAMP)
                   ON CONFLICT(usage_key) DO UPDATE SET
                       count = excluded.count,
                       updated_at = CURRENT_TIMESTAMP""",
                (usage_key, new_count),
            )
            return True, new_count

    def get_place_by_key(self, place_key: str) -> Optional[Place]:
        """Ambil satu tempat berdasarkan ``place_key`` (dipakai proxy foto)."""
        conn = self.db.connect()
        row = conn.execute(
            "SELECT * FROM places WHERE place_key = ?", (place_key,)
        ).fetchone()
        return Place(**dict(row)) if row else None

    def count_places(self, destination_norm: Optional[str] = None) -> int:
        """Hitung jumlah tempat nyata yang tersimpan."""
        conn = self.db.connect()
        if destination_norm:
            row = conn.execute(
                "SELECT COUNT(*) AS total FROM places WHERE destination_norm = ?",
                (destination_norm,),
            ).fetchone()
        else:
            row = conn.execute("SELECT COUNT(*) AS total FROM places").fetchone()
        return int(row["total"]) if row else 0