code = '''
import pytest
import asyncio
from unittest.mock import Mock, patch, MagicMock
from src.ai.ollama_client import OllamaClient
from src.ai.rag_controller import RAGController, build_rag_prompt, validate_response
from src.ai.itinerary_service import ItineraryService


class TestOllamaClient:
 """Tests for OllamaClient with mocked Ollama responses."""
 
 @pytest.mark.asyncio
 async def test_generate_async_success(self):
 """Test successful generation."""
 client = OllamaClient()
 with patch('src.ai.ollama_client.ollama.generate') as mock_gen:
 mock_gen.return_value = {'response': 'Test itinerary response'}
 result = await client.generate_async('Test prompt')
 assert result == 'Test itinerary response'
 mock_gen.assert_called_once()
 
 @pytest.mark.asyncio
 async def test_generate_async_timeout(self):
 """Test timeout handling."""
 client = OllamaClient(timeout=1)
 with patch('src.ai.ollama_client.ollama.generate') as mock_gen:
 mock_gen.side_effect = lambda *args, **kwargs: asyncio.sleep(10)
 with pytest.raises(TimeoutError):
 await client.generate_async('Test prompt')
 
 @pytest.mark.asyncio
 async def test_check_availability_success(self):
 """Test Ollama availability check."""
 client = OllamaClient(model_name='qwen2.5:1.5b')
 with patch('src.ai.ollama_client.ollama.list') as mock_list:
 mock_list.return_value = {'models': [{'name': 'qwen2.5:1.5b'}]}
 result = await client.check_availability()
 assert result is True
 
 @pytest.mark.asyncio
 async def test_check_availability_not_found(self):
 """Test when model is not available."""
 client = OllamaClient(model_name='nonexistent:model')
 with patch('src.ai.ollama_client.ollama.list') as mock_list:
 mock_list.return_value = {'models': [{'name': 'other:model'}]}
 result = await client.check_availability()
 assert result is False


class TestRAGController:
 """Tests for RAG prompt building and validation."""
 
 def test_build_rag_prompt_valid_data(self):
 """Test RAG prompt construction with valid data."""
 scraped_data = {
 'hotels': [{'name': 'Hotel A', 'price': 500000}],
 'transport': [{'type': 'Bus', 'price': 50000}],
 'venues': [{'name': 'Museum X', 'fee': 25000}]
 }
 prompt = build_rag_prompt('Plan 2-day trip', scraped_data)
 assert 'Plan 2-day trip' in prompt
 assert 'Hotel A' in prompt
 assert 'Museum X' in prompt
 assert 'FACTUAL DATA' in prompt or 'factual data' in prompt.lower()
 
 def test_build_rag_prompt_empty_data(self):
 """Test that empty data raises error."""
 with pytest.raises(ValueError):
 build_rag_prompt('Test query', {})
 
 def test_validate_response_valid(self):
 """Test validation passes for valid response."""
 scraped_data = {
 'hotels': [{'name': 'Hotel Bandung'}],
 'venues': [{'name': 'Tangkuban Perahu'}]
 }
 response = 'Your itinerary includes staying at Hotel Bandung and visiting Tangkuban Perahu volcano.'
 assert validate_response(response, scraped_data) is True
 
 def test_validate_response_too_short(self):
 """Test validation fails for too short response."""
 scraped_data = {'hotels': [{'name': 'Hotel A'}]}
 response = 'Short'
 assert validate_response(response, scraped_data) is False
 
 def test_validate_response_no_valid_references(self):
 """Test validation fails when no scraped data is referenced."""
 scraped_data = {
 'hotels': [{'name': 'Hotel A'}],
 'venues': [{'name': 'Museum X'}]
 }
 response = 'You should stay at Hotel B and visit Museum Y which are great places.'
 assert validate_response(response, scraped_data) is False
 
 def test_rag_controller_prepare_prompt(self):
 """Test RAGController prepare_prompt method."""
 controller = RAGController()
 scraped_data = {'hotels': [{'name': 'Hotel A'}]}
 prompt = controller.prepare_prompt('Test query', scraped_data)
 assert 'Test query' in prompt
 
 def test_rag_controller_prepare_prompt_empty_query(self):
 """Test RAGController rejects empty query."""
 controller = RAGController()
 with pytest.raises(ValueError):
 controller.prepare_prompt('', {'hotels': []})


class TestItineraryService:
 """Tests for ItineraryService integration."""
 
 @pytest.mark.asyncio
 async def test_generate_itinerary_success(self):
 """Test successful itinerary generation."""
 mock_ollama = Mock(spec=OllamaClient)
 mock_ollama.check_availability = asyncio.coroutine(lambda: True)
 mock_ollama.generate_async = asyncio.coroutine(lambda **kwargs: 'Stay at Hotel Bandung')
 mock_ollama.model_name = 'test-model'
 
 service = ItineraryService(ollama_client=mock_ollama)
 scraped_data = {
 'hotels': [{'name': 'Hotel Bandung', 'price': 500000}],
 'transport': [],
 'venues': []
 }
 
 result = await service.generate_itinerary('Plan trip', scraped_data)
 assert result['valid'] is True
 assert 'itinerary' in result
 assert 'metadata' in result
 
 @pytest.mark.asyncio
 async def test_generate_itinerary_ollama_unavailable(self):
 """Test error when Ollama is not available."""
 mock_ollama = Mock(spec=OllamaClient)
 mock_ollama.check_availability = asyncio.coroutine(lambda: False)
 
 service = ItineraryService(ollama_client=mock_ollama)
 scraped_data = {'hotels': [{'name': 'Hotel A'}]}
 
 with pytest.raises(RuntimeError, match='Ollama service not available'):
 await service.generate_itinerary('Test', scraped_data)
 
 @pytest.mark.asyncio
 async def test_generate_itinerary_invalid_data(self):
 """Test error handling for invalid input data."""
 mock_ollama = Mock(spec=OllamaClient)
 mock_ollama.check_availability = asyncio.coroutine(lambda: True)
 
 service = ItineraryService(ollama_client=mock_ollama)
 
 with pytest.raises(ValueError):
 await service.generate_itinerary('', {})
'''
with open(r'd:\Travel OS\backend\tests\test_ai.py', 'w') as f:
 f.write(code)
print('test_ai.py created')
