"""Claude (Anthropic) provider — uses the anthropic SDK."""

from __future__ import annotations

import anthropic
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

_DEFAULT_MODEL = "claude-haiku-4-5-20251001"
_MAX_TOKENS = 2048


class ClaudeProvider(AIProvider):
    def __init__(self, api_key: str, model: str = _DEFAULT_MODEL) -> None:
        self.model = model
        self._client = anthropic.AsyncAnthropic(api_key=api_key)

    # ── internal ──────────────────────────────────────────────────────────────

    async def _message(self, system: str, user: str) -> dict | list:
        """Send a messages API request and return the parsed JSON response."""
        response = await self._client.messages.create(
            model=self.model,
            max_tokens=_MAX_TOKENS,
            temperature=0.3,
            system=system,
            messages=[{"role": "user", "content": user}],
        )

        logger.debug(
            "Claude [{}] usage — input: {}, output: {}",
            self.model,
            response.usage.input_tokens,
            response.usage.output_tokens,
        )

        text = response.content[0].text
        return parse_llm_json(text)

    async def ping(self) -> bool:
        """Send a minimal request to validate the API key."""
        try:
            resp = await self._client.messages.create(
                model=self.model,
                max_tokens=10,
                messages=[{"role": "user", "content": "hi"}],
            )
            return len(resp.content) > 0
        except Exception:
            return False

    async def close(self) -> None:
        await self._client.close()

    # ── AIProvider interface ──────────────────────────────────────────────────

    async def analyze_word(
        self,
        word: str,
        context: str,
        source_lang: str,
        target_lang: str,
    ) -> WordAnalysis:
        p = word_analysis_prompt(word, context, source_lang, target_lang)
        data = await self._message(p.system, p.user)
        return WordAnalysis(**data)

    async def analyze_sentence(
        self,
        sentence: str,
        source_lang: str,
        target_lang: str,
    ) -> SentenceAnalysis:
        p = sentence_analysis_prompt(sentence, source_lang, target_lang)
        data = await self._message(p.system, p.user)
        return SentenceAnalysis(**data)

    async def generate_examples(
        self,
        word: str,
        target_lang: str,
        count: int = 5,
    ) -> list[str]:
        p = examples_prompt(word, target_lang, count)
        data = await self._message(p.system, p.user)
        if isinstance(data, list):
            return data
        return data.get("examples", [])

    async def explain_grammar(
        self,
        sentence: str,
        target_lang: str,
    ) -> GrammarExplanation:
        p = grammar_prompt(sentence, target_lang)
        data = await self._message(p.system, p.user)
        return GrammarExplanation(**data)

    async def generate_quiz(
        self,
        vocabulary: list[str],
        quiz_type: str,
    ) -> list[QuizItem]:
        p = quiz_prompt(vocabulary, quiz_type)
        data = await self._message(p.system, p.user)
        if isinstance(data, list):
            items = data
        else:
            items = data.get("items", [])
        return [QuizItem(**item) for item in items]
