-- Travel OS Database Schema
-- Created for privacy-first travel management system

-- searches: user search queries
CREATE TABLE IF NOT EXISTS searches (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 query TEXT,
 origin TEXT,
 destination TEXT,
 date_from TEXT,
 date_to TEXT,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- prices: scraped flight/hotel prices
CREATE TABLE IF NOT EXISTS prices (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 search_id INTEGER,
 source_ota TEXT,
 item_type TEXT,
 price REAL,
 details_json TEXT,
 scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY (search_id) REFERENCES searches(id)
);

-- price_history: for trend analysis and error fare detection
CREATE TABLE IF NOT EXISTS price_history (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 item_identifier TEXT,
 price REAL,
 timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- itineraries: AI-generated itineraries
CREATE TABLE IF NOT EXISTS itineraries (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 destination TEXT,
 start_date TEXT,
 end_date TEXT,
 content_encrypted BLOB,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- documents: passport/visa data (ENCRYPTED)
CREATE TABLE IF NOT EXISTS documents (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 doc_type TEXT,
 data_encrypted BLOB,
 expiry_date TEXT,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- venues: offline cached tourist spots
CREATE TABLE IF NOT EXISTS venues (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 destination TEXT,
 name TEXT,
 description TEXT,
 coordinates TEXT,
 entrance_fee TEXT,
 operating_hours TEXT,
 cached_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- geo_cache: cached geocoding results (Nominatim) with TTL
CREATE TABLE IF NOT EXISTS geo_cache (
 query_norm TEXT PRIMARY KEY,
 lat REAL,
 lon REAL,
 display_name TEXT,
 provider TEXT,
 fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 expires_at TIMESTAMP
);

-- places: real places (OSM/Google) with TTL. Never fabricated.
CREATE TABLE IF NOT EXISTS places (
 place_key TEXT PRIMARY KEY,
 destination_norm TEXT,
 category TEXT,
 name TEXT,
 description TEXT,
 lat REAL,
 lon REAL,
 address TEXT,
 rating REAL,
 rating_count INTEGER,
 photo_url TEXT,
 opening_hours TEXT,
 entrance_fee TEXT,
 source TEXT,
 raw_json TEXT,
 fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 expires_at TIMESTAMP
);

-- Create indexes for common queries
CREATE INDEX IF NOT EXISTS idx_searches_destination ON searches(destination);
CREATE INDEX IF NOT EXISTS idx_prices_search_id ON prices(search_id);
CREATE INDEX IF NOT EXISTS idx_price_history_identifier ON price_history(item_identifier);
CREATE INDEX IF NOT EXISTS idx_itineraries_destination ON itineraries(destination);
CREATE INDEX IF NOT EXISTS idx_documents_type ON documents(doc_type);
CREATE INDEX IF NOT EXISTS idx_venues_destination ON venues(destination);
CREATE INDEX IF NOT EXISTS idx_places_destination ON places(destination_norm, category);

-- Monthly API quota tracking (prevents exceeding free-tier limits)
CREATE TABLE IF NOT EXISTS api_usage (
 usage_key TEXT PRIMARY KEY,
 count INTEGER NOT NULL DEFAULT 0,
 updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
