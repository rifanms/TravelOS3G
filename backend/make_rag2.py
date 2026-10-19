code = '''
import json
import logging
from typing import Dict, List, Any

logger = logging.getLogger(__name__)

def build_rag_prompt(user_query: str, scraped_data: Dict[str, List[Dict[str, Any]]]) -> str:
 if not scraped_data:
 raise ValueError("scraped_data cannot be empty")
 hotels_json = json.dumps(scraped_data.get('hotels', []), indent=2, ensure_ascii=False)
 transport_json = json.dumps(scraped_data.get('transport', []), indent=2, ensure_ascii=False)
 venues_json = json.dumps(scraped_data.get('venues', []), indent=2, ensure_ascii=False)
 prompt = """You are a strict travel planner. You MUST use ONLY the factual data provided.
DO NOT generate prices, venue names, or details not in this data.

USER REQUEST: {query}

FACTUAL DATA:
Hotels: {hotels}
Transport: {transport}
Venues: {venues}

Create detailed itinerary using ONLY the data above. Respond in Indonesian.
""".format(query=user_query, hotels=hotels_json, transport=transport_json, venues=venues_json)
 return prompt

def validate_response(response: str, scraped_data: Dict[str, List[Dict[str, Any]]]) -> bool:
 if not response or len(response) < 50:
 return False
 valid_hotels = {h.get('name', '').lower() for h in scraped_data.get('hotels', [])}
 valid_venues = {v.get('name', '').lower() for v in scraped_data.get('venues', [])}
 response_lower = response.lower()
 has_valid = any(h in response_lower for h in valid_hotels if h) or any(v in response_lower for v in valid_venues if v)
 return has_valid

class RAGController:
 def __init__(self):
 logger.info('Initialized RAGController')
 def prepare_prompt(self, user_query: str, scraped_data: Dict[str, List[Dict[str, Any]]]) -> str:
 if not user_query or not scraped_data:
 raise ValueError("Invalid input")
 return build_rag_prompt(user_query, scraped_data)
 def validate_output(self, response: str, scraped_data: Dict[str, List[Dict[str, Any]]]) -> bool:
 return validate_response(response, scraped_data)
'''
with open(r'd:\Travel OS\backend\src\ai\rag_controller.py', 'w') as f:
 f.write(code)
print('rag_controller.py created')
