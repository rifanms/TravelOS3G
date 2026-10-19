"""Pembungkus API Ollama (Fase 3).

Bila paket ``ollama`` tidak terpasang, server Ollama mati, atau ``ENABLE_OLLAMA``
dimatikan, klien tetap importable dan melaporkan ketidaktersediaan lewat
``check_availability()`` — backend tidak pernah crash karena AI.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Optional

from ..config import get_config

try:  # pragma: no cover - bergantung lingkungan
    import ollama
except ImportError:  # pragma: no cover
    ollama = None  # biarkan backend tetap boot; AI cukup tidak tersedia

logger = logging.getLogger(__name__)


class OllamaClient:
    def __init__(
        self,
        model_name: Optional[str] = None,
        timeout: Optional[float] = None,
        base_url: Optional[str] = None,
        enabled: Optional[bool] = None,
    ):
        cfg = get_config().ollama
        self.model_name = model_name or cfg.model
        self.timeout = float(timeout if timeout is not None else cfg.timeout_seconds)
        self.base_url = (base_url or cfg.base_url).rstrip("/")
        self.enabled = cfg.enabled if enabled is None else bool(enabled)
        self.last_error: Optional[str] = None
        logger.info(
            "Initialized OllamaClient (model=%s, enabled=%s)", self.model_name, self.enabled
        )

    async def generate_async(
        self,
        prompt: str,
        temperature: float = 0.2,
        max_tokens: Optional[int] = None,
        json_mode: bool = False,
    ) -> str:
        if not self.enabled:
            raise RuntimeError("Ollama dinonaktifkan (ENABLE_OLLAMA=false)")
        loop = asyncio.get_running_loop()
        try:
            return await asyncio.wait_for(
                loop.run_in_executor(
                    None, self._generate_sync, prompt, temperature, max_tokens, json_mode
                ),
                timeout=self.timeout,
            )
        except asyncio.TimeoutError:
            raise TimeoutError(f"Ollama generation exceeded {self.timeout}s timeout")

    def _generate_sync(
        self,
        prompt: str,
        temperature: float,
        max_tokens: Optional[int],
        json_mode: bool = False,
    ) -> str:
        if ollama is None:
            raise RuntimeError("ollama-python tidak terpasang")
        options = {"temperature": temperature}
        if max_tokens:
            options["num_predict"] = max_tokens
        kwargs = {"model": self.model_name, "prompt": prompt, "options": options}
        if json_mode:
            kwargs["format"] = "json"
        client = ollama.Client(host=self.base_url) if self.base_url else ollama
        response = client.generate(**kwargs)
        if isinstance(response, dict):
            return response.get("response", "")
        return str(response)

    async def check_availability(self) -> bool:
        if not self.enabled:
            self.last_error = "Ollama dinonaktifkan (ENABLE_OLLAMA=false)"
            return False
        if ollama is None:
            self.last_error = "ollama-python tidak terpasang"
            return False
        try:
            loop = asyncio.get_running_loop()
            client = ollama.Client(host=self.base_url) if self.base_url else ollama
            models = await loop.run_in_executor(None, client.list)
            names = [m.get("name", "") for m in (models or {}).get("models", [])]
            ok = self.model_name in names or any(
                self.model_name.split(":")[0] in name for name in names
            )
            if not ok:
                self.last_error = f"model '{self.model_name}' tidak ditemukan di Ollama"
            return ok
        except Exception as exc:  # pragma: no cover - jalur jaringan
            self.last_error = str(exc)
            logger.warning("Ollama tidak dapat diakses: %s", exc)
            return False
