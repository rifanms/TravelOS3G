code = '''
import asyncio
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime

from .ollama_client import OllamaClient
from .rag_controller import RAGController

logger = logging.getLogger(__name__)

class ItineraryService:
 def __init__(self, ollama_client: Optional[OllamaClient] = None, rag_controller: Optional[RAGController] = None):
 self.ollama = ollama_client or OllamaClient()
 self.rag = rag_controller or RAGController()
 logger.info('Initialized ItineraryService')
 
 async def generate_itinerary(self, user_query: str, scraped_data: Dict[str, List[Dict[str, Any]]], max_retries: int = 2) -> Dict[str, Any]:
 logger.info("Generating itinerary")
 available = await self.ollama.check_availability()
 if not available:
 raise RuntimeError("Ollama service not available")
 
 try:
 prompt = self.rag.prepare_prompt(user_query, scraped_data)
 except ValueError as e:
 logger.error(str(e))
 raise
 
 for attempt in range(max_retries + 1):
 try:
 response = await self.ollama.generate_async(prompt=prompt, temperature=0.7, max_tokens=2000)
 is_valid = self.rag.validate_output(response, scraped_data)
 
 if is_valid:
 return {
 'itinerary': response,
 'valid': True,
 'metadata': {'model': self.ollama.model_name, 'timestamp': datetime.now().isoformat(), 'attempts': attempt + 1}
 }
 else:
 if attempt < max_retries:
 prompt = prompt.replace('strict', 'EXTREMELY strict')
 except Exception as e:
 logger.error(str(e))
 if attempt == max_retries:
 raise
 
 return {
 'itinerary': response if 'response' in locals() else '',
 'valid': False,
 'metadata': {'error': 'Validation failed'}
 }
 
 async def generate_and_store(self, user_query: str, scraped_data: Dict[str, List[Dict[str, Any]]], dal=None) -> Dict[str, Any]:
 result = await self.generate_itinerary(user_query, scraped_data)
 if dal and result['valid']:
 try:
 logger.info('Storing itinerary in database')
 except Exception as e:
 logger.error(str(e))
 return result
'''
with open(r'd:\Travel OS\backend\src\ai\itinerary_service.py', 'w') as f:
 f.write(code)
print('itinerary_service.py created')
