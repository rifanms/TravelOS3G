import os
code = '''
"""
Ollama API Wrapper
"""
import asyncio
from typing import Optional
import logging

try:
 import ollama
except ImportError:
 raise ImportError("ollama-python not installed")

logger = logging.getLogger(__name__)


class OllamaClient:
 def __init__(self, model_name: str = "qwen2.5:1.5b", timeout: int = 120):
 self.model_name = model_name
 self.timeout = timeout
 logger.info(f"Initialized OllamaClient with model: {model_name}")
 
 async def generate_async(self, prompt: str, temperature: float = 0.7, max_tokens: Optional[int] = None) -> str:
 try:
 loop = asyncio.get_event_loop()
 response = await asyncio.wait_for(
 loop.run_in_executor(None, self._generate_sync, prompt, temperature, max_tokens),
 timeout=self.timeout
 )
 return response
 except asyncio.TimeoutError:
 raise TimeoutError(f"Ollama generation exceeded {self.timeout}s timeout")
 except Exception as e:
 raise RuntimeError(f"Ollama error: {str(e)}")
 
 def _generate_sync(self, prompt: str, temperature: float, max_tokens: Optional[int]) -> str:
 options = {"temperature": temperature}
 if max_tokens:
 options["num_predict"] = max_tokens
 response = ollama.generate(model=self.model_name, prompt=prompt, options=options)
 return response["response"]
 
 async def check_availability(self) -> bool:
 try:
 loop = asyncio.get_event_loop()
 models = await loop.run_in_executor(None, ollama.list)
 model_names = [m["name"] for m in models.get("models", [])]
 return self.model_name in model_names or any(self.model_name.split(":")[0] in name for name in model_names)
 except:
 return False
'''
with open(r'd:\Travel OS\backend\src\ai\ollama_client.py', 'w') as f:
 f.write(code)
print('ollama_client.py created')
