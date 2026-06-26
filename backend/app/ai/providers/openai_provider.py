"""OpenAI provider — uses httpx.AsyncClient directly (no SDK dependency)."""

from __future__ import annotations

import asyncio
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

_OPENAI_API_BASE = "https://api.openai.com/v1"
_MAX_RETRIES = 2


class OpenAIProvider(AIProvider):
    def __init__(self, api_key: str, model: str = "gpt-4o-mini") -> None:
        self.model = model
        self._client = httpx.AsyncClient(
            base_url=_OPENAI_API_BASE,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            timeout=httpx.Timeout(60.0, connect=10.0),
        )

    # ── internal ──────────────────────────────────────────────────────────────

    async def _chat(self, system: str, user: str) -> dict | list:
        """Send a chat completion request and return the parsed JSON response."""
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user",   "content": user},
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.3,
        }

        for attempt in range(_MAX_RETRIES + 1):
            try:
                resp = await self._client.post("/chat/completions", json=payload)

                if resp.status_code == 429:
                    wait = 2 ** attempt
                    logger.warning("OpenAI rate-limited (attempt {}); retrying in {}s", attempt + 1, wait)
                    if attempt < _MAX_RETRIES:
                        await asyncio.sleep(wait)
                        continue
                    raise RuntimeError("OpenAI rate limit exceeded after retries")

                resp.raise_for_status()
                data = resp.json()

                usage = data.get("usage", {})
                logger.debug(
                    "OpenAI [{model}] tokens — prompt: {p}, completion: {c}, total: {t}",
                    model=self.model,
                    p=usage.get("prompt_tokens", "?"),
                    c=usage.get("completion_tokens", "?"),
                    t=usage.get("total_tokens", "?"),
                )

                content = data["choices"][0]["message"]["content"]
                return parse_llm_json(content)

            except httpx.HTTPStatusError as exc:
                code = exc.response.status_code
                if code == 429 and attempt < _MAX_RETRIES:
                    await asyncio.sleep(2 ** attempt)
                    continue
                raise RuntimeError(f"OpenAI HTTP error {code}: {exc.response.text}") from exc

        raise RuntimeError("OpenAI: exceeded retry limit")

    async def close(self) -> None:
        await self._client.aclose()

    async def ping(self) -> bool:
        """Check API key validity without consuming chat tokens."""
        try:
            resp = await self._client.get("/models")
            return resp.status_code == 200
        except Exception:
            return False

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
        items = data.get("items", data) if isinstance(data, dict) else data
        return [QuizItem(**item) for item in items]
