"""AI feature routes — configure provider, analyse words/sentences, generate quizzes."""

from __future__ import annotations

from typing import Literal, Optional

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.ai.base import QuizItem, SentenceAnalysis, WordAnalysis
from app.ai.manager import ai_manager
from app.database.connection import get_session_factory
from app.models.dictionary import Word
from app.schemas.dictionary import WordAnalysisRequest

router = APIRouter(prefix="/api/ai", tags=["ai"])


# ─── Request / response helpers ───────────────────────────────────────────────

class ConfigureRequest(BaseModel):
    provider: str = Field(
        description="Provider name: openai | anthropic | gemini | openrouter | ollama"
    )
    api_key: str  = Field(default="", description="API key (leave empty for Ollama)")
    model:   Optional[str] = Field(default=None, description="Override the default model")


class ConfigureResponse(BaseModel):
    success:  bool
    provider: str


class AIStatusResponse(BaseModel):
    configured:    bool
    provider_name: Optional[str]


class SentenceAnalysisRequest(BaseModel):
    sentence:    str = Field(min_length=1)
    source_lang: str = Field(min_length=2, max_length=10)
    target_lang: str = Field(min_length=2, max_length=10)


class QuizGenerateRequest(BaseModel):
    vocabulary_ids: list[str]  = Field(min_length=1, description="Word IDs from user_vocabulary")
    quiz_type:      Literal["multiple_choice", "fill_blank", "listening"] = "multiple_choice"


# ─── Endpoints ────────────────────────────────────────────────────────────────

@router.post(
    "/configure",
    response_model=ConfigureResponse,
    summary="Configure the active AI provider",
)
async def configure_provider(body: ConfigureRequest) -> ConfigureResponse:
    try:
        await ai_manager.configure(
            provider_name=body.provider,
            api_key=body.api_key,
            model=body.model,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc

    return ConfigureResponse(success=True, provider=body.provider)


@router.get(
    "/status",
    response_model=AIStatusResponse,
    summary="Check whether an AI provider is active",
)
async def get_status() -> AIStatusResponse:
    return AIStatusResponse(
        configured=ai_manager.is_configured(),
        provider_name=ai_manager.get_provider_name(),
    )


@router.post(
    "/analyze/word",
    response_model=WordAnalysis,
    summary="Analyse a word with full lexical breakdown",
)
async def analyse_word(body: WordAnalysisRequest) -> WordAnalysis:
    if not ai_manager.is_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI provider not configured. Call POST /api/ai/configure first.",
        )
    try:
        return await ai_manager.get_word_analysis(
            word=body.word,
            context=body.context,
            source_lang=body.source_lang,
            target_lang=body.target_lang,
        )
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)
        ) from exc


@router.post(
    "/analyze/sentence",
    response_model=SentenceAnalysis,
    summary="Analyse grammar and meaning of a sentence",
)
async def analyse_sentence(body: SentenceAnalysisRequest) -> SentenceAnalysis:
    if not ai_manager.is_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI provider not configured. Call POST /api/ai/configure first.",
        )
    try:
        return await ai_manager.get_sentence_analysis(
            sentence=body.sentence,
            source_lang=body.source_lang,
            target_lang=body.target_lang,
        )
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)
        ) from exc


@router.post(
    "/generate/quiz",
    response_model=list[QuizItem],
    summary="Generate quiz items from saved vocabulary",
)
async def generate_quiz(body: QuizGenerateRequest) -> list[QuizItem]:
    if not ai_manager.is_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI provider not configured. Call POST /api/ai/configure first.",
        )

    # Fetch word strings from DB
    factory = get_session_factory()
    async with factory() as session:
        # vocabulary_ids refer to user_vocabulary rows; join through to Word
        from app.models.vocabulary import UserVocabulary  # avoid circular at module level

        stmt = (
            select(Word.word)
            .join(UserVocabulary, UserVocabulary.word_id == Word.id)
            .where(UserVocabulary.id.in_(body.vocabulary_ids))
        )
        result = await session.execute(stmt)
        words = [row[0] for row in result.fetchall()]

    if not words:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No words found for the given vocabulary IDs.",
        )

    provider = ai_manager._require_provider()
    try:
        return await provider.generate_quiz(words, body.quiz_type)
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)
        ) from exc
