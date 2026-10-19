test_content = '''# Unit tests for Travel OS AI module
import pytest
from src.ai.ollama_client import OllamaClient
from src.ai.rag_controller import build_rag_prompt, validate_response, RAGController
from src.ai.itinerary_service import ItineraryService


class TestOllamaClient:
 def test_initialization(self):
 client = OllamaClient()
 assert client.model_name == 'qwen2.5:1.5b'
 assert client.timeout == 120


class TestRAGController:
 def test_build_rag_prompt_valid_data(self):
 data = {'hotels': [{'name': 'Hotel A'}], 'transport': [], 'venues': []}
 prompt = build_rag_prompt('Plan trip to Bandung', data)
 assert 'Plan trip to Bandung' in prompt
 assert 'Hotel A' in prompt
 
 def test_build_rag_prompt_empty_raises_error(self):
 with pytest.raises(ValueError):
 build_rag_prompt('Test query', {})
 
 def test_validate_response_valid(self):
 data = {'hotels': [{'name': 'Hotel Bandung'}], 'venues': []}
 response = 'You will stay at Hotel Bandung during your trip'
 assert validate_response(response, data) is True
 
 def test_validate_response_too_short(self):
 data = {'hotels': []}
 assert validate_response('Short', data) is False
 
 def test_rag_controller_initialization(self):
 controller = RAGController()
 assert controller is not None


class TestItineraryService:
 def test_initialization(self):
 service = ItineraryService()
 assert service.ollama is not None
 assert service.rag is not None
'''
with open(r'd:\Travel OS\backend\tests\test_ai.py', 'w', encoding='utf-8') as f:
 f.write(test_content)
print('Test file created successfully')
