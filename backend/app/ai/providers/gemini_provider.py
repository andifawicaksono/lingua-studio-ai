"""Gemini provider — uses the google-generativeai SDK."""

from __future__ import annotations

import json

import google.generativeai as genai
from google.generativeai.types import GenerationConfig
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

_DEFAULT_MODEL = "gemini-1.5-flash"


class GeminiProvider(AIProvider):
    def __init__(self, api_key: str, model: str = _DEFAULT_MODEL) -> None:
        self.model_name = model
        genai.configure(api_key=api_key)
        self._model = genai.GenerativeModel(
            model_name=model,
            generation_config=GenerationConfig(
                temperature=0.3,
                response_mime_type="application/json",
            ),
        )

    # ── internal ──────────────────────────────────────────────────────────────

    async def _generate(self, system: str, user: str) -> dict | list:
        """Combine system + user into a single prompt and call Gemini async."""
        full_prompt = f"{system}\n\n---\n\n{user}"
        response = await self._model.generate_content_async(full_prompt)
        text = response.text
        logger.debug(
            "Gemini [{}] response length: {} chars",
            self.model_name, len(text),
        )
        return parse_llm_json(text)

    async def ping(self) -> bool:
        """List available models to validate the API key."""
        try:
            models = list(genai.list_models())
            return len(models) > 0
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
        data = await self._generate(p.system, p.user)
        return WordAnalysis(**data)

    async def analyze_sentence(
        self,
        sentence: str,
        source_lang: str,
        target_lang: str,
    ) -> SentenceAnalysis:
        p = sentence_analysis_prompt(sentence, source_lang, target_lang)
        data = await self._generate(p.system, p.user)
        return SentenceAnalysis(**data)

    async def generate_examples(
        self,
        word: str,
        target_lang: str,
        count: int = 5,
    ) -> list[str]:
        p = examples_prompt(word, target_lang, count)
        data = await self._generate(p.system, p.user)
        if isinstance(data, list):
            return data
        return data.get("examples", [])

    async def explain_grammar(
        self,
        sentence: str,
        target_lang: str,
    ) -> GrammarExplanation:
        p = grammar_prompt(sentence, target_lang)
        data = await self._generate(p.system, p.user)
        return GrammarExplanation(**data)

    async def generate_quiz(
        self,
        vocabulary: list[str],
        quiz_type: str,
    ) -> list[QuizItem]:
        p = quiz_prompt(vocabulary, quiz_type)
        data = await self._generate(p.system, p.user)
        if isinstance(data, list):
            items = data
        else:
            items = data.get("items", [])
        return [QuizItem(**item) for item in items]
