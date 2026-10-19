"""Validate structured itinerary data."""

from typing import Dict, List, Any, Tuple

class ItineraryValidator:
    """Validator for structured itinerary data."""

    def validate(self, data: Dict[str, Any]) -> Tuple[bool, str]:
        """Validate itinerary structure."""
        if not isinstance(data, dict):
            return False, "Data must be a dictionary"

        if 'days' not in data:
            return False, "Missing 'days' field"

        days = data.get('days', [])
        if not isinstance(days, list):
            return False, "'days' must be a list"

        if len(days) == 0:
            return False, "Itinerary must have at least one day"

        for i, day in enumerate(days):
            valid, msg = self._validate_day(day, i + 1)
            if not valid:
                return False, f"Day {i + 1}: {msg}"

        calculated_total = sum(day.get('total_cost', 0) for day in days)
        declared_total = data.get('total_budget', 0)

        if abs(calculated_total - declared_total) > 1.0:
            return False, f"Total budget mismatch: calculated {calculated_total}, declared {declared_total}"

        return True, "Valid"

    def _validate_day(self, day: Dict[str, Any], day_num: int) -> Tuple[bool, str]:
        """Validate a single day."""
        if not isinstance(day, dict):
            return False, "Day must be a dictionary"

        if 'day' not in day:
            return False, "Missing 'day' number"

        if day.get('day') != day_num:
            return False, f"Day number mismatch: expected {day_num}, got {day.get('day')}"

        if 'activities' not in day:
            return False, "Missing 'activities' list"

        activities = day.get('activities', [])
        if not isinstance(activities, list):
            return False, "'activities' must be a list"

        if 'total_cost' in day:
            calculated = sum(a.get('cost', 0) for a in activities)
            declared = day.get('total_cost', 0)
            if abs(calculated - declared) > 1.0:
                return False, f"Day cost mismatch: calculated {calculated}, declared {declared}"

        return True, "Valid"
