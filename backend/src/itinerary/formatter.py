"""Format structured itinerary data into human-readable text."""

from typing import Dict, List, Any

class ItineraryFormatter:
    """Formatter for converting structured itinerary to readable text."""

    def format(self, data: Dict[str, Any], language: str = 'id') -> str:
        """Format structured itinerary into human-readable text."""
        if language == 'id':
            return self._format_indonesian(data)
        else:
            return self._format_english(data)

    def _format_indonesian(self, data: Dict[str, Any]) -> str:
        """Format in Indonesian."""
        lines = []

        destination = data.get('destination', 'Destinasi')
        lines.append(f"=== ITINERARY PERJALANAN KE {destination.upper()} ===\n")

        dates = data.get('dates', {})
        if dates.get('start') and dates.get('end'):
            lines.append(f"Tanggal: {dates['start']} - {dates['end']}\n")

        for day in data.get('days', []):
            day_num = day.get('day', 0)
            date_str = f" ({day.get('date')})" if day.get('date') else ''
            lines.append(f"\n--- HARI {day_num}{date_str} ---")

            activities = day.get('activities', [])
            for activity in activities:
                time = activity.get('time', '')
                text = activity.get('activity', '')
                cost = activity.get('cost', 0)

                time_str = f"{time} - " if time else "• "
                cost_str = f" (Rp {cost:,.0f})" if cost > 0 else ""

                lines.append(f"{time_str}{text}{cost_str}")

            day_cost = day.get('total_cost', 0)
            if day_cost > 0:
                lines.append(f"Total Hari {day_num}: Rp {day_cost:,.0f}")

        total = data.get('total_budget', 0)
        if total > 0:
            lines.append(f"\n{'='*50}")
            lines.append(f"TOTAL ESTIMASI BIAYA: Rp {total:,.0f}")
            lines.append(f"{'='*50}")

        return '\n'.join(lines)

    def _format_english(self, data: Dict[str, Any]) -> str:
        """Format in English."""
        lines = []

        destination = data.get('destination', 'Destination')
        lines.append(f"=== TRAVEL ITINERARY TO {destination.upper()} ===\n")

        dates = data.get('dates', {})
        if dates.get('start') and dates.get('end'):
            lines.append(f"Dates: {dates['start']} - {dates['end']}\n")

        for day in data.get('days', []):
            day_num = day.get('day', 0)
            date_str = f" ({day.get('date')})" if day.get('date') else ''
            lines.append(f"\n--- DAY {day_num}{date_str} ---")

            for activity in day.get('activities', []):
                time = activity.get('time', '')
                text = activity.get('activity', '')
                cost = activity.get('cost', 0)

                time_str = f"{time} - " if time else "• "
                cost_str = f" (Rp {cost:,.0f})" if cost > 0 else ""

                lines.append(f"{time_str}{text}{cost_str}")

            day_cost = day.get('total_cost', 0)
            if day_cost > 0:
                lines.append(f"Day {day_num} Total: Rp {day_cost:,.0f}")

        total = data.get('total_budget', 0)
        if total > 0:
            lines.append(f"\n{'='*50}")
            lines.append(f"TOTAL ESTIMATED COST: Rp {total:,.0f}")
            lines.append(f"{'='*50}")

        return '\n'.join(lines)

    def format_compact(self, data: Dict[str, Any]) -> str:
        """Format as compact one-liner summary."""
        destination = data.get('destination', 'Unknown')
        num_days = len(data.get('days', []))
        total = data.get('total_budget', 0)

        return f"{destination} - {num_days} hari - Rp {total:,.0f}"
