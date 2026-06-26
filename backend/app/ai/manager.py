"""AIManager — singleton that wraps the active provider and handles DB caching."""

from __future__ import annotations

import json

from loguru import logger
from sqlalchemy import select

from app.ai.base import AIProvider, SentenceAnalysis, WordAnalysis
from app.ai.providers.claude_provider import ClaudeProvider
from app.ai.providers.gemini_provider import GeminiProvider
from app.ai.providers.ollama_provider import OllamaProvider
from app.ai.providers.openai_provider import OpenAIProvider
from app.ai.providers.openrouter_provider import OpenRouterProvider

# Resolved lazily at call time (after init_db has run)
from app.database.connection import get_session_factory
from app.models.dictionary import Word
from app.models.settings import Settings

_PROVIDER_MAP: dict[str, type[AIProvider]] = {
    "openai":      OpenAIProvider,
    "anthropic":   ClaudeProvider,
    "gemini":      GeminiProvider,
    "openrouter":  OpenRouterProvider,
    "ollama":      OllamaProvider,
}


def _word_to_analysis(word: Word) -> WordAnalysis:
    """Convert a cached Word ORM row → WordAnalysis Pydantic model."""
    def _json_list(raw: str | None) -> list[str]:
        if not raw:
            return []
        try:
            return json.loads(raw)
        except (ValueError, TypeError):
            return []

    return WordAnalysis(
        word=word.word,
        reading=word.reading or "",
        pronunciation_ipa=word.pronunciation_ipa or "",
        word_class=word.word_class or "",
        definition=word.definition or "",
        examples=_json_list(word.examples),
        synonyms=_json_list(word.synonyms),
        antonyms=_json_list(word.antonyms),
        cefr_level=word.cefr_level or "",
        grammar_notes=word.grammar_notes or "",
        usage_context=word.usage_context or "",
    )


class AIManager:
    """Thread-safe singleton that manages the active AI provider."""

    def __init__(self) -> None:
        self._provider: AIProvider | None = None
        self._provider_name: str | None = None

    # ── configuration ─────────────────────────────────────────────────────────

    async def configure(
        self,
        provider_name: str,
        api_key: str,
        model: str | None = None,
    ) -> None:
        """Instantiate a provider, test its connection, and persist the config."""
        provider_cls = _PROVIDER_MAP.get(provider_name)
        if provider_cls is None:
            raise ValueError(
                f"Unknown provider '{provider_name}'. "
                f"Valid options: {list(_PROVIDER_MAP)}"
            )

        # Close the previous provider if it owns an HTTP client
        await self._close_current()

        # Build kwargs — Ollama doesn't use api_key
        kwargs: dict = {}
        if provider_name != "ollama":
            kwargs["api_key"] = api_key
        if model:
            kwargs["model"] = model

        provider = provider_cls(**kwargs)  # type: ignore[arg-type]

        # Test connection (non-fatal — log warning and continue)
        if hasattr(provider, "ping"):
            ok = await provider.ping()
            if not ok:
                logger.warning(
                    "Provider '{}' ping failed — continuing anyway.", provider_name
                )

        self._provider = provider
        self._provider_name = provider_name
        logger.info("AI provider configured: {}", provider_name)

        # Persist settings
        await self._save_settings(provider_name, api_key, model)

    async def _close_current(self) -> None:
        if self._provider and hasattr(self._provider, "close"):
            try:
                await self._provider.close()  # type: ignore[attr-defined]
            except Exception as exc:
                logger.warning("Error closing previous provider: {}", exc)
        self._provider = None
        self._provider_name = None

    async def _save_settings(
        self,
        provider_name: str,
        api_key: str,
        model: str | None,
    ) -> None:
        updates = {"ai_provider": provider_name}
        if model:
            updates["ai_model"] = model
        # We deliberately do NOT persist the api_key to the database to
        # avoid storing credentials in plaintext beyond the current session.

        factory = get_session_factory()
        async with factory() as session:
            for key, value in updates.items():
                stmt = select(Settings).where(Settings.key == key)
                result = await session.execute(stmt)
                setting = result.scalar_one_or_none()
                if setting:
                    setting.value = value
                    setting.updated_at = __import__("datetime").datetime.now(
                        __import__("datetime").timezone.utc
                    ).isoformat(timespec="seconds")
                else:
                    session.add(Settings(key=key, value=value))
            await session.commit()

    # ── public helpers ────────────────────────────────────────────────────────

    def is_configured(self) -> bool:
        return self._provider is not None

    def get_provider_name(self) -> str | None:
        return self._provider_name

    def _require_provider(self) -> AIProvider:
        if self._provider is None:
            raise RuntimeError(
                "No AI provider is configured. "
                "Call POST /api/ai/configure first."
            )
        return self._provider

    # ── word analysis with DB caching ─────────────────────────────────────────

    async def get_word_analysis(
        self,
        word: str,
        context: str,
        source_lang: str,
        target_lang: str,
    ) -> WordAnalysis:
        provider = self._require_provider()

        # Check cache (word + language pair is unique)
        factory = get_session_factory()
        async with factory() as session:
            stmt = select(Word).where(
                Word.word == word,
                Word.language_code == source_lang,
            )
            result = await session.execute(stmt)
            cached = result.scalar_one_or_none()

        if cached is not None:
            logger.debug("Word cache hit: '{}' ({})", word, source_lang)
            return _word_to_analysis(cached)

        # Call AI provider
        analysis = await provider.analyze_word(word, context, source_lang, target_lang)

        # Persist to cache
        async with factory() as session:
            word_row = Word(
                word=analysis.word,
                language_code=source_lang,
                reading=analysis.reading or None,
                pronunciation_ipa=analysis.pronunciation_ipa or None,
                word_class=analysis.word_class or None,
                definition=analysis.definition or None,
                examples=json.dumps(analysis.examples, ensure_ascii=False),
                synonyms=json.dumps(analysis.synonyms, ensure_ascii=False),
                antonyms=json.dumps(analysis.antonyms, ensure_ascii=False),
                cefr_level=analysis.cefr_level or None,
                grammar_notes=analysis.grammar_notes or None,
                usage_context=analysis.usage_context or None,
                ai_provider=self._provider_name,
            )
            session.add(word_row)
            try:
                await session.commit()
                logger.debug("Word cached: '{}' ({})", word, source_lang)
            except Exception:
                await session.rollback()
                logger.debug("Word already cached by concurrent request (ignored)")

        return analysis

    # ── sentence analysis (not cached — sentences are contextual) ─────────────

    async def get_sentence_analysis(
        self,
        sentence: str,
        source_lang: str,
        target_lang: str,
    ) -> SentenceAnalysis:
        provider = self._require_provider()
        return await provider.analyze_sentence(sentence, source_lang, target_lang)


# ── module-level singleton ────────────────────────────────────────────────────

ai_manager = AIManager()
