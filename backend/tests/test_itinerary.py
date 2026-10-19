"""Unit tests for itinerary parser and formatter."""

import pytest
from src.itinerary.parser import ItineraryParser
from src.itinerary.formatter import ItineraryFormatter
from src.itinerary.validator import ItineraryValidator

class TestItineraryParser:
    """Test itinerary parser."""

    def test_parse_simple_itinerary(self):
        """Test parsing simple itinerary."""
        text = """
        Hari 1 - 01/08/2026
        09:00 - Sarapan di Hotel Rp 50000
        10:00 - Mengunjungi Museum Rp 25000

        Hari 2 - 02/08/2026
        08:00 - Pantai Rp 0
        """

        parser = ItineraryParser()
        result = parser.parse(text, destination="Bandung", start_date="01/08/2026", end_date="02/08/2026")

        assert result['destination'] == "Bandung"
        assert len(result['days']) == 2
        assert result['total_budget'] == 75000

    def test_parse_empty_text_raises_error(self):
        """Test that empty text raises ValueError."""
        parser = ItineraryParser()

        with pytest.raises(ValueError):
            parser.parse("")

    def test_parse_no_days_raises_error(self):
        """Test that text without days raises ValueError."""
        parser = ItineraryParser()

        with pytest.raises(ValueError):
            parser.parse("This is just random text without any day structure")

class TestItineraryFormatter:
    """Test itinerary formatter."""

    def test_format_indonesian(self):
        """Test formatting in Indonesian."""
        data = {
            'destination': 'Bali',
            'dates': {'start': '01/08/2026', 'end': '03/08/2026'},
            'days': [
                {
                    'day': 1,
                    'date': '01/08/2026',
                    'activities': [
                        {'time': '09:00', 'activity': 'Check-in hotel', 'cost': 500000}
                    ],
                    'total_cost': 500000
                }
            ],
            'total_budget': 500000,
            'currency': 'IDR'
        }

        formatter = ItineraryFormatter()
        result = formatter.format(data, language='id')

        assert 'BALI' in result
        assert 'HARI 1' in result
        assert 'Check-in hotel' in result
        assert '500,000' in result

    def test_format_compact(self):
        """Test compact formatting."""
        data = {
            'destination': 'Jakarta',
            'days': [{}, {}],
            'total_budget': 1000000
        }

        formatter = ItineraryFormatter()
        result = formatter.format_compact(data)

        assert 'Jakarta' in result
        assert '2 hari' in result
        assert '1,000,000' in result

class TestItineraryValidator:
    """Test itinerary validator."""

    def test_validate_valid_itinerary(self):
        """Test validating valid itinerary."""
        data = {
            'destination': 'Bandung',
            'days': [
                {
                    'day': 1,
                    'activities': [{'cost': 100000}],
                    'total_cost': 100000
                }
            ],
            'total_budget': 100000
        }

        validator = ItineraryValidator()
        valid, msg = validator.validate(data)

        assert valid is True
        assert msg == "Valid"

    def test_validate_missing_days(self):
        """Test validation fails for missing days."""
        data = {'destination': 'Test'}

        validator = ItineraryValidator()
        valid, msg = validator.validate(data)

        assert valid is False
        assert 'days' in msg

    def test_validate_budget_mismatch(self):
        """Test validation fails for budget mismatch."""
        data = {
            'days': [
                {'day': 1, 'activities': [{'cost': 100}], 'total_cost': 100}
            ],
            'total_budget': 999
        }

        validator = ItineraryValidator()
        valid, msg = validator.validate(data)

        assert valid is False
        assert 'mismatch' in msg.lower()

class TestRoundTripProperty:
    """Test round-trip property: parse(format(data)) ≈ data."""

    def test_round_trip_preserves_essential_fields(self):
        """Test that parse(format(data)) preserves essential fields."""
        original = {
            'destination': 'Yogyakarta',
            'dates': {'start': '15/07/2026', 'end': '17/07/2026'},
            'days': [
                {
                    'day': 1,
                    'date': '15/07/2026',
                    'activities': [
                        {'time': '10:00', 'activity': 'Borobudur Temple', 'cost': 50000, 'location': '', 'notes': ''}
                    ],
                    'total_cost': 50000
                }
            ],
            'total_budget': 50000,
            'currency': 'IDR'
        }

        formatter = ItineraryFormatter()
        parser = ItineraryParser()

        text = formatter.format(original, language='id')
        parsed = parser.parse(text, destination=original['destination'],
                             start_date=original['dates']['start'],
                             end_date=original['dates']['end'])

        assert parsed['destination'] == original['destination']
        assert parsed['total_budget'] == original['total_budget']
        assert len(parsed['days']) == len(original['days'])
        assert parsed['days'][0]['day'] == original['days'][0]['day']
