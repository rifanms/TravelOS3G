import asyncio
import logging
import json
from typing import List, Dict, Any, Optional
from datetime import datetime

try:
    import aiohttp
    HAS_AIOHTTP = True
except ImportError:
    HAS_AIOHTTP = False

logger = logging.getLogger(__name__)

WEATHER_CODES = {
    0: ('clear', False), 1: ('mainly_clear', False), 2: ('partly_cloudy', False),
    3: ('overcast', False), 45: ('fog', False), 48: ('depositing_rime_fog', False),
    51: ('light_drizzle', True), 53: ('moderate_drizzle', True), 55: ('dense_drizzle', True),
    56: ('light_freezing_drizzle', True), 57: ('dense_freezing_drizzle', True),
    61: ('slight_rain', True), 63: ('moderate_rain', True), 65: ('heavy_rain', True),
    66: ('light_freezing_rain', True), 67: ('heavy_freezing_rain', True),
    71: ('slight_snow', True), 73: ('moderate_snow', True), 75: ('heavy_snow', True),
    77: ('snow_grains', True),
    80: ('slight_rain_showers', True), 81: ('moderate_rain_showers', True),
    82: ('violent_rain_showers', True),
    85: ('slight_snow_showers', True), 86: ('heavy_snow_showers', True),
    95: ('thunderstorm', True), 96: ('thunderstorm_slight_hail', True),
    99: ('thunderstorm_heavy_hail', True),
}

class WeatherScheduler:
    def __init__(self, dal=None):
        self.dal = dal
        self.geo_url = "https://geocoding-api.open-meteo.com/v1/search"
        self.forecast_url = "https://api.open-meteo.com/v1/forecast"

    async def _geocode(self, destination: str) -> Optional[Dict[str, float]]:
        if not HAS_AIOHTTP:
            logger.warning("aiohttp not installed, using mock geocode")
            return {'latitude': -6.9175, 'longitude': 107.6191}
        try:
            async with aiohttp.ClientSession() as session:
                params = {'name': destination, 'count': 1, 'language': 'en', 'format': 'json'}
                async with session.get(self.geo_url, params=params, timeout=10) as resp:
                    if resp.status != 200:
                        logger.warning(f"Geocode failed: {resp.status}")
                        return None
                    data = await resp.json()
                    results = data.get('results', [])
                    if not results:
                        logger.warning(f"No geocode results for {destination}")
                        return None
                    return {
                        'latitude': results[0]['latitude'],
                        'longitude': results[0]['longitude'],
                        'name': results[0].get('name', destination),
                        'country': results[0].get('country', '')
                    }
        except asyncio.TimeoutError:
            logger.warning(f"Geocode timeout for {destination}")
            return None
        except Exception as e:
            logger.error(f"Geocode error: {e}")
            return None

    def _weather_code_to_condition(self, code: int) -> str:
        return WEATHER_CODES.get(code, ('unknown', False))[0]

    def _is_rain_code(self, code: int) -> bool:
        return WEATHER_CODES.get(code, ('', False))[1]

    def _build_hourly_forecast(self, times: List[str], precip_probs: List[float],
                               temps: List[float], codes: List[int]) -> List[Dict]:
        forecast = []
        for i, t in enumerate(times):
            try:
                dt = datetime.fromisoformat(t)
                hour_str = dt.strftime('%H:%M')
            except:
                hour_str = t[-5:] if len(t) >= 5 else t
            code = codes[i] if i < len(codes) else 0
            forecast.append({
                'hour': hour_str,
                'rain': self._is_rain_code(code) or (precip_probs[i] if i < len(precip_probs) else 0) > 50,
                'temp': temps[i] if i < len(temps) else 0,
                'precip_prob': precip_probs[i] if i < len(precip_probs) else 0,
                'weather_code': code
            })
        return forecast

    async def get_weather_forecast(self, destination: str, date: str) -> Dict[str, Any]:
        logger.info(f"Fetching real weather for {destination} on {date}")
        coords = await self._geocode(destination)
        if not coords:
            logger.warning(f"Falling back to mock weather for {destination}")
            return self._mock_forecast(destination, date)

        if not HAS_AIOHTTP:
            logger.warning("aiohttp not installed, using mock weather")
            return self._mock_forecast(destination, date)

        try:
            async with aiohttp.ClientSession() as session:
                params = {
                    'latitude': coords['latitude'],
                    'longitude': coords['longitude'],
                    'daily': 'temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max,weather_code',
                    'hourly': 'temperature_2m,precipitation_probability,precipitation,weather_code',
                    'timezone': 'auto',
                    'forecast_days': '16',
                    'start_date': date,
                    'end_date': date
                }
                async with session.get(self.forecast_url, params=params, timeout=15) as resp:
                    if resp.status != 200:
                        logger.warning(f"Weather API error: {resp.status}")
                        return self._mock_forecast(destination, date)
                    data = await resp.json()

            daily = data.get('daily', {})
            hourly = data.get('hourly', {})

            daily_temps_max = daily.get('temperature_2m_max', [None])
            daily_temps_min = daily.get('temperature_2m_min', [None])
            daily_precip_sum = daily.get('precipitation_sum', [0])
            daily_precip_prob = daily.get('precipitation_probability_max', [0])
            daily_codes = daily.get('weather_code', [0])

            hourly_forecast = self._build_hourly_forecast(
                hourly.get('time', []),
                hourly.get('precipitation_probability', []),
                hourly.get('temperature_2m', []),
                hourly.get('weather_code', []))

            weather_code = daily_codes[0] if daily_codes else 0
            return {
                'date': date,
                'destination': destination,
                'temperature_max': daily_temps_max[0] if daily_temps_max[0] is not None else 0,
                'temperature_min': daily_temps_min[0] if daily_temps_min[0] is not None else 0,
                'precipitation_probability': daily_precip_prob[0] if daily_precip_prob else 0,
                'precipitation_sum': daily_precip_sum[0] if daily_precip_sum else 0,
                'weather_code': weather_code,
                'weather_condition': self._weather_code_to_condition(weather_code),
                'is_rainy': self._is_rain_code(weather_code),
                'hourly_forecast': hourly_forecast,
                'source': 'open-meteo',
                'coordinates': {'lat': coords['latitude'], 'lon': coords['longitude']}
            }

        except asyncio.TimeoutError:
            logger.warning(f"Weather API timeout for {destination}")
            return self._mock_forecast(destination, date)
        except Exception as e:
            logger.error(f"Weather API error: {e}")
            return self._mock_forecast(destination, date)

    def _mock_forecast(self, destination: str, date: str) -> Dict[str, Any]:
        logger.info(f"Using mock weather data for {destination}")
        return {
            'date': date, 'destination': destination,
            'temperature_max': 32, 'temperature_min': 24,
            'precipitation_probability': 60, 'precipitation_sum': 5.2,
            'weather_code': 61, 'weather_condition': 'slight_rain', 'is_rainy': True,
            'hourly_forecast': [
                {'hour': '06:00', 'rain': False, 'temp': 24, 'precip_prob': 10, 'weather_code': 0},
                {'hour': '09:00', 'rain': False, 'temp': 28, 'precip_prob': 20, 'weather_code': 1},
                {'hour': '12:00', 'rain': True, 'temp': 30, 'precip_prob': 70, 'weather_code': 61},
                {'hour': '15:00', 'rain': True, 'temp': 31, 'precip_prob': 80, 'weather_code': 63},
                {'hour': '18:00', 'rain': False, 'temp': 27, 'precip_prob': 30, 'weather_code': 2},
                {'hour': '21:00', 'rain': False, 'temp': 25, 'precip_prob': 5, 'weather_code': 0},
            ],
            'source': 'mock',
            'coordinates': {'lat': -6.9175, 'lon': 107.6191}
        }

    async def analyze_itinerary_weather(self, itinerary: Dict[str, Any]) -> Dict[str, Any]:
        destination = itinerary.get('destination', '')
        days = itinerary.get('days', [])
        conflicts = []
        suggestions = []

        for day in days:
            date = day.get('date', '')
            if not date:
                continue
            weather = await self.get_weather_forecast(destination, date)
            activities = day.get('activities', [])
            for activity in activities:
                conflict = self._check_activity_weather_conflict(activity, weather)
                if conflict:
                    conflicts.append({
                        'day': day.get('day'), 'date': date,
                        'activity': activity.get('activity'), 'time': activity.get('time'),
                        'issue': conflict['issue'], 'severity': conflict['severity']
                    })
                    suggestion = self._generate_weather_suggestion(activity, weather, day, activities)
                    if suggestion:
                        suggestions.append(suggestion)

        return {
            'has_conflicts': len(conflicts) > 0,
            'conflicts': conflicts, 'suggestions': suggestions,
            'analysis_timestamp': datetime.now().isoformat()
        }

    def _check_activity_weather_conflict(self, activity: Dict[str, Any],
                                        weather: Dict[str, Any]) -> Optional[Dict[str, str]]:
        activity_text = activity.get('activity', '').lower()
        activity_time = activity.get('time', '')

        outdoor_keywords = [
            'pantai', 'gunung', 'taman', 'hiking', 'outdoor',
            'trekking', 'camping', 'piknik', 'bersepeda',
            'jalan-jalan', 'kebun', 'danau'
        ]
        is_outdoor = any(keyword in activity_text for keyword in outdoor_keywords)
        if not is_outdoor:
            return None

        hourly = weather.get('hourly_forecast', [])
        for hour_data in hourly:
            if activity_time and activity_time.startswith(hour_data['hour'][:2]):
                if hour_data.get('rain', False):
                    return {
                        'issue': f"Kemungkinan hujan pada {hour_data['hour']}",
                        'severity': 'high'
                    }

        precip_prob = weather.get('precipitation_probability', 0)
        if precip_prob > 50:
            return {
                'issue': f"Kemungkinan hujan {precip_prob}% sepanjang hari",
                'severity': 'medium'
            }
        return None

    def _generate_weather_suggestion(self, activity, weather, day, all_activities):
        hourly = weather.get('hourly_forecast', [])
        clear_slots = [h for h in hourly if not h.get('rain', False)]
        if clear_slots:
            return {
                'type': 'reschedule', 'original_time': activity.get('time'),
                'suggested_time': clear_slots[0]['hour'],
                'reason': 'Pindah ke waktu tanpa hujan', 'activity': activity.get('activity')
            }
        else:
            return {
                'type': 'alternative', 'original_activity': activity.get('activity'),
                'suggested_alternative': self._get_indoor_alternative(activity),
                'reason': 'Hujan sepanjang hari - disarankan aktivitas indoor'
            }

    def _get_indoor_alternative(self, outdoor_activity: Dict[str, Any]) -> str:
        activity_text = outdoor_activity.get('activity', '').lower()
        alternatives = {
            'pantai': 'Kunjungi museum atau galeri seni',
            'gunung': 'Eksplorasi pusat kota dan arsitektur',
            'taman': 'Kunjungi shopping mall atau pasar indoor',
            'hiking': 'Museum sejarah atau science center',
            'piknik': 'Cafe atau restoran dengan pemandangan',
        }
        for outdoor_key, indoor_alt in alternatives.items():
            if outdoor_key in activity_text:
                return indoor_alt
        return 'Aktivitas indoor (museum, shopping, kuliner)'
