"""Ollama provider — local inference via the Ollama HTTP API."""

from __future__ import annotations

import json

import httpx
from loguru import logger

from app.ai.base import (
    AIProvider,
    GrammarExplanation,
    QuizItem,
    SentenceAnalysis,
    WordAnalysis,
)
from app.ai.prompts import (
    examples_prompt,
    grammar_prompt,
    quiz_prompt,
    sentence_analysis_prompt,
    word_analysis_prompt,
)
from app.ai.providers import parse_llm_json

_OLLAMA_BASE = "http://localhost:11434"
_DEFAULT_MODEL = "llama3.1"


class OllamaProvider(AIProvider):
    def __init__(self, model: str = _DEFAULT_MODEL, base_url: str = _OLLAMA_BASE) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=httpx.Timeout(120.0, connect=5.0),
        )

    # ── connection check ──────────────────────────────────────────────────────

    async def ping(self) -> bool:
        """Return True if the Ollama server is reachable and the model exists."""
        try:
            resp = await self._client.get("/api/tags")
            if resp.status_code != 200:
                return False
            data = resp.json()
            available = [m["name"] for m in data.get("models", [])]
            if not any(self.model in name for name in available):
                logger.warning(
                    "Ollama: model '{}' not found locally. Available: {}",
                    self.model, available,
                )
                return False
            return True
        except Exception as exc:
            logger.error("Ollama ping failed: {}", exc)
            return False

    # ── internal ──────────────────────────────────────────────────────────────

    async def _chat(self, system: str, user: str) -> dict | list:
        """Send a chat request to Ollama and return parsed JSON."""
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user",   "content": user},
            ],
            "format": "json",
            "stream": False,
            "options": {
                "temperature": 0.3,
                "num_predict": 2048,
            },
        }

        resp = await self._client.post("/api/chat", json=payload)
        resp.raise_for_status()
        data = resp.json()
        content = data["message"]["content"]
        logger.debug(
            "Ollama [{}] eval tokens: {}",
            self.model, data.get("eval_count", "?"),
        )
        return parse_llm_json(content)

    async def close(self) -> None:
        await self._client.aclose()

    # ── AIProvider interface ──────────────────────────────────────────────────

    async def analyze_word(
        self,
        word: str,
        context: str,
        source_lang: str,
        target_lang: str,
    ) -> WordAnalysis:
        p = word_analysis_prompt(word, context, source_lang, target_lang)
        data = await self._chat(p.system, p.user)
        return WordAnalysis(**data)

    async def analyze_sentence(
        self,
        sentence: str,
        source_lang: str,
        target_lang: str,
    ) -> SentenceAnalysis:
        p = sentence_analysis_prompt(sentence, source_lang, target_lang)
        data = await self._chat(p.system, p.user)
        return SentenceAnalysis(**data)

    async def generate_examples(
        self,
        word: str,
        target_lang: str,
        count: int = 5,
    ) -> list[str]:
        p = examples_prompt(word, target_lang, count)
        data = await self._chat(p.system, p.user)
        if isinstance(data, list):
            return data
        return data.get("examples", [])

    async def explain_grammar(
        self,
        sentence: str,
        target_lang: str,
    ) -> GrammarExplanation:
        p = grammar_prompt(sentence, target_lang)
        data = await self._chat(p.system, p.user)
        return GrammarExplanation(**data)

    async def generate_quiz(
        self,
        vocabulary: list[str],
        quiz_type: str,
    ) -> list[QuizItem]:
        p = quiz_prompt(vocabulary, quiz_type)
        data = await self._chat(p.system, p.user)
        if isinstance(data, list):
            items = data
        else:
            items = data.get("items", [])
        return [QuizItem(**item) for item in items]
