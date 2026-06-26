"""OpenRouter provider — OpenAI-compatible proxy to 100+ models."""

from __future__ import annotations

import asyncio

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

_OPENROUTER_BASE = "https://openrouter.ai/api/v1"
_DEFAULT_MODEL = "meta-llama/llama-3.1-8b-instruct:free"
_MAX_RETRIES = 2


class OpenRouterProvider(AIProvider):
    def __init__(
        self,
        api_key: str,
        model: str = _DEFAULT_MODEL,
        site_url: str = "http://localhost",
        site_name: str = "Lingua Studio AI",
    ) -> None:
        self.model = model
        self._client = httpx.AsyncClient(
            base_url=_OPENROUTER_BASE,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": site_url,
                "X-Title": site_name,
            },
            timeout=httpx.Timeout(90.0, connect=10.0),
        )

    # ── internal ──────────────────────────────────────────────────────────────

    async def _chat(self, system: str, user: str) -> dict | list:
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user",   "content": user},
            ],
            "temperature": 0.3,
            "response_format": {"type": "json_object"},
        }

        for attempt in range(_MAX_RETRIES + 1):
            try:
                resp = await self._client.post("/chat/completions", json=payload)

                if resp.status_code == 429:
                    wait = 2 ** attempt
                    logger.warning("OpenRouter rate-limited (attempt {}); retrying in {}s", attempt + 1, wait)
                    if attempt < _MAX_RETRIES:
                        await asyncio.sleep(wait)
                        continue
                    raise RuntimeError("OpenRouter rate limit exceeded after retries")

                resp.raise_for_status()
                data = resp.json()

                usage = data.get("usage", {})
                logger.debug(
                    "OpenRouter [{}] tokens — total: {}",
                    self.model,
                    usage.get("total_tokens", "?"),
                )

                content = data["choices"][0]["message"]["content"]
                return parse_llm_json(content)

            except httpx.HTTPStatusError as exc:
                code = exc.response.status_code
                if code == 429 and attempt < _MAX_RETRIES:
                    await asyncio.sleep(2 ** attempt)
                    continue
                raise RuntimeError(
                    f"OpenRouter HTTP {code}: {exc.response.text}"
                ) from exc

        raise RuntimeError("OpenRouter: exceeded retry limit")

    async def close(self) -> None:
        await self._client.aclose()

    async def ping(self) -> bool:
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
        return data.get("examples", []) if isinstance(data, dict) else data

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
