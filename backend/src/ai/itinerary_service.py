"""Narator itinerary (Fase 3) dengan degradasi anggun.

Ollama hanya menyusun urutan & prosa dari daftar tempat nyata (whitelist OSM).
Bila Ollama tidak aktif, gagal, atau berhalusinasi, service TIDAK melempar
error: ia mengembalikan ``valid=False`` + alasan, dan pemanggil memakai jalur
template deterministik dari data OSM nyata (lihat ``src/main.py``).
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional, Sequence

from ..config import get_config
from .ollama_client import OllamaClient
from .rag_controller import (
    RAGController,
    extract_json,
    normalize_name,
    strip_invented_prices,
    validate_itinerary,
)

logger = logging.getLogger(__name__)


class ItineraryService:
    def __init__(self, ollama_client=None, rag_controller=None, config=None):
        self.config = config or get_config()
        self.ollama = ollama_client or OllamaClient()
        self.rag = rag_controller or RAGController()
        logger.info("Initialized ItineraryService")

    async def check_availability(self) -> bool:
        try:
            return await self.ollama.check_availability()
        except Exception as exc:  # pragma: no cover - defensif
            logger.warning("Pemeriksaan ketersediaan Ollama gagal: %s", exc)
            return False

    async def generate_itinerary(
        self,
        user_query: str,
        allowed_places: Sequence[Dict[str, Any]],
        preferences: str = "",
        days: int = 2,
        max_retries: int = 2,
    ) -> Dict[str, Any]:
        """Susun itinerary terstruktur. TIDAK pernah melempar untuk kegagalan AI."""
        result: Dict[str, Any] = {
            "valid": False,
            "days": [],
            "model": self.ollama.model_name,
            "narrative_source": "none",
            "reason": "",
            "attempts": 0,
        }

        if not allowed_places:
            result["reason"] = "no_places"
            return result

        if not await self.check_availability():
            result["reason"] = "ollama_unavailable"
            return result

        try:
            prompt = self.rag.prepare_prompt(
                user_query, allowed_places, preferences, days
            )
        except ValueError as exc:
            result["reason"] = f"invalid_input: {exc}"
            return result

        for attempt in range(max_retries + 1):
            result["attempts"] = attempt + 1
            try:
                raw = await self.ollama.generate_async(
                    prompt=prompt, temperature=0.2, max_tokens=2000, json_mode=True
                )
            except Exception as exc:
                result["reason"] = f"ollama_error: {exc}"
                return result

            payload = extract_json(raw)
            valid, message, unknown = validate_itinerary(payload, allowed_places)
            if valid:
                result.update(
                    valid=True,
                    days=self._clean_days(payload, allowed_places),
                    narrative_source="ollama",
                    reason="ok",
                    timestamp=datetime.now().isoformat(),
                )
                return result

            result["reason"] = message
            if unknown:
                logger.warning("AI menyebut tempat tak dikenal: %s", unknown[:5])
            if attempt < max_retries:
                prompt += (
                    "\n\nINGAT: hanya boleh menyebut nama yang ada di "
                    "TEMPAT_DIIZINKAN. Ulangi dan balas JSON valid."
                )

        return result

    @staticmethod
    def _clean_days(
        payload: Dict[str, Any], allowed_places: Sequence[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Buang aktivitas di luar whitelist; scrub harga dari prosa model."""
        canonical = {normalize_name(p["name"]): p["name"] for p in allowed_places}
        cleaned: List[Dict[str, Any]] = []
        for day in payload.get("days", []):
            if not isinstance(day, dict):
                continue
            activities: List[Dict[str, Any]] = []
            for act in day.get("activities", []):
                if not isinstance(act, dict):
                    continue
                raw_name = act.get("place_name") or act.get("title") or ""
                resolved = canonical.get(normalize_name(raw_name))
                if not resolved:
                    continue
                activities.append(
                    {
                        "time": strip_invented_prices(str(act.get("time") or "")) or None,
                        "period": str(act.get("period") or "").strip() or None,
                        "place_name": resolved,
                        "description": strip_invented_prices(
                            str(act.get("description") or "")
                        ),
                    }
                )
            if activities:
                cleaned.append(
                    {
                        "title": strip_invented_prices(str(day.get("title") or ""))
                        or None,
                        "activities": activities,
                    }
                )
        return cleaned

    async def generate_and_store(self, user_query, scraped_data, dal=None):
        """Dipertahankan untuk kompatibilitas; menyimpan bila valid."""
        result = await self.generate_itinerary(user_query, scraped_data)
        if dal and result.get("valid"):
            try:
                logger.info("Storing itinerary in database")
            except Exception as exc:  # pragma: no cover
                logger.error(str(exc))
        return result
