"""Parse AI-generated itinerary text into structured data."""

import re
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime

logger = logging.getLogger(__name__)

class ItineraryParser:
    """Parser for converting AI text output to structured itinerary data."""

    def __init__(self):
        self.cost_pattern = re.compile(r'Rp\s*([0-9.,]+)|([0-9.,]+)\s*rupiah', re.IGNORECASE)
        self.time_pattern = re.compile(r'(\d{1,2})[:.،](\d{2})\s*(am|pm|WIB)?', re.IGNORECASE)
        self.day_pattern = re.compile(r'(?:^|---)\s*Hari\s*(\d+)|(?:^|---)\s*Day\s*(\d+)', re.IGNORECASE)
        self.date_pattern = re.compile(r'(\d{1,2})[/-](\d{1,2})[/-](\d{4})')

    def parse(self, text: str, destination: str = None, start_date: str = None, end_date: str = None) -> Dict[str, Any]:
        """Parse itinerary text into structured data."""
        if not text or len(text.strip()) < 20:
            raise ValueError("Itinerary text is too short or empty")

        lines = text.strip().split('\n')
        days = self._parse_days(lines)

        if not days:
            raise ValueError("No valid days found in itinerary")

        total_budget = sum(day.get('total_cost', 0) for day in days)

        structured = {
            'destination': destination or self._extract_destination(text),
            'dates': {'start': start_date or '', 'end': end_date or ''},
            'days': days,
            'total_budget': total_budget,
            'currency': 'IDR',
            'raw_text': text[:500]
        }

        return structured

    def _parse_days(self, lines: List[str]) -> List[Dict[str, Any]]:
        """Extract days and activities from text lines."""
        days = []
        current_day = None
        current_activities = []

        for line in lines:
            line = line.strip()
            if not line:
                continue

            day_match = self.day_pattern.search(line)
            if day_match:
                if current_day is not None:
                    current_day['activities'] = current_activities
                    current_day['total_cost'] = sum(a.get('cost', 0) for a in current_activities)
                    days.append(current_day)

                day_num = int(day_match.group(1) or day_match.group(2))
                date_match = self.date_pattern.search(line)
                date_str = f"{date_match.group(1)}/{date_match.group(2)}/{date_match.group(3)}" if date_match else ''

                current_day = {'day': day_num, 'date': date_str, 'activities': []}
                current_activities = []
            else:
                activity = self._parse_activity(line)
                if activity:
                    current_activities.append(activity)

        if current_day is not None:
            current_day['activities'] = current_activities
            current_day['total_cost'] = sum(a.get('cost', 0) for a in current_activities)
            days.append(current_day)

        return days

    def _parse_activity(self, line: str) -> Optional[Dict[str, Any]]:
        """Parse a single activity line."""
        if len(line) < 5:
            return None
        if re.search(r'(?:^|\s)(?:Total|TOTAL)\s', line):
            return None
        if re.search(r'^[=]{5,}', line):
            return None

        time_match = self.time_pattern.search(line)
        time_str = f"{time_match.group(1)}:{time_match.group(2)}" if time_match else ''

        cost_match = self.cost_pattern.search(line)
        cost = 0.0
        if cost_match:
            cost_str = (cost_match.group(1) or cost_match.group(2)).replace(',', '').replace('.', '')
            try:
                cost = float(cost_str)
            except ValueError:
                cost = 0.0

        activity_text = line
        if time_match:
            activity_text = activity_text.replace(time_match.group(0), '').strip()
        if cost_match:
            activity_text = activity_text.replace(cost_match.group(0), '').strip()

        activity_text = activity_text.strip(' -:•')

        if not activity_text:
            return None

        return {
            'time': time_str,
            'activity': activity_text,
            'location': '',
            'cost': cost,
            'notes': ''
        }

    def _extract_destination(self, text: str) -> str:
        """Try to extract destination from text."""
        patterns = [
            r'di\s+([A-Z][a-z]+)',
            r'ke\s+([A-Z][a-z]+)',
            r'([A-Z][a-z]+)\s+trip',
        ]

        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1)

        return 'Unknown'
