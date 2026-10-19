import pytest
import os
import tempfile
import json
from pathlib import Path
from src.database.encryption import EncryptionManager
from src.database.connection import DatabaseConnection
from src.database.dal import DataAccessLayer
from src.database.models import Search, Price, Venue

@pytest.fixture
def temp_db():
    with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as f:
        db_path = f.name
    yield db_path
    if os.path.exists(db_path):
        os.unlink(db_path)

@pytest.fixture
def temp_key():
    key_path = os.path.join(tempfile.gettempdir(), next(tempfile._get_candidate_names()) + '.key')
    yield key_path
    if os.path.exists(key_path):
        os.unlink(key_path)

@pytest.fixture
def dal(temp_db, temp_key, monkeypatch):
    db = DatabaseConnection(temp_db)
    db.initialize_schema()
    enc = EncryptionManager(temp_key)
    dal = DataAccessLayer(db, enc)
    yield dal
    # Windows tidak bisa menghapus file .db selama koneksi masih terbuka.
    db.close()

def test_encryption(temp_key):
    em = EncryptionManager(temp_key)
    data = 'test_value'
    enc = em.encrypt(data)
    dec = em.decrypt(enc)
    assert dec == data

def test_database_tables(temp_db):
    conn = DatabaseConnection(temp_db)
    conn.initialize_schema()
    db_conn = conn.connect()
    cursor = db_conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in cursor.fetchall()]
    assert 'searches' in tables
    conn.close()

def test_search_crud(dal):
    search = Search(id=None, query='test', origin='A', destination='B',
                    date_from='2024-01-01', date_to='2024-01-10')
    sid = dal.create_search(search)
    assert sid > 0
    s = dal.get_search(sid)
    assert s is not None
    assert s.origin == 'A'

def test_price_crud(dal):
    search = Search(id=None, query='test', origin='A', destination='B',
                    date_from='2024-01-01', date_to='2024-01-10')
    sid = dal.create_search(search)
    price = Price(id=None, search_id=sid, source_ota='OTA', item_type='flight',
                  price=100.0, details_json='{}')
    pid = dal.create_price(price)
    assert pid > 0
    prices = dal.get_prices_by_search(sid)
    assert len(prices) == 1

def test_itinerary_encryption(dal):
    content = {'day1': 'activities'}
    iid = dal.create_itinerary(itinerary_data=content, destination='Paris',
                               start_date='2024-01-01', end_date='2024-01-10')
    assert iid > 0
    result = dal.get_itinerary(iid)
    assert result is not None
    assert result['content'] == content

def test_document_encryption(dal):
    data = {'passport_number': 'A12345678'}
    did = dal.create_document(doc_data=data, doc_type='passport', expiry_date='2030-01-01')
    assert did > 0
    result = dal.get_document(did)
    assert result is not None
    assert result['data'] == data

def test_venue_crud(dal):
    venue = Venue(id=None, destination='Paris', name='Eiffel Tower', description='desc',
                  coordinates='48.8584,2.2945', entrance_fee='10', operating_hours='9-5')
    vid = dal.create_venue(venue)
    assert vid > 0
    venues = dal.get_venues_by_destination('Paris')
    assert len(venues) == 1
    assert venues[0].name == 'Eiffel Tower'
