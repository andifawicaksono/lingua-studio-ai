"""Vocabulary management endpoints."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field

from app.schemas.dictionary import WordResponse
from app.schemas.vocabulary import UserVocabularyResponse, VocabularySaveRequest
from app.services import vocabulary_service

router = APIRouter(prefix="/api/vocabulary", tags=["vocabulary"])


# ── extended request/response types ──────────────────────────────────────────

class SaveWordRequest(VocabularySaveRequest):
    source_lang: str = Field(default="en", min_length=2, max_length=10)


class VocabularyWithWordResponse(BaseModel):
    """Vocabulary item with full word detail (definitions, SRS fields, etc.)."""
    model_config = ConfigDict(from_attributes=True)

    id:               str
    word_id:          str
    video_id:         Optional[str]   = None
    segment_id:       Optional[str]   = None
    status:           str
    notes:            Optional[str]   = None
    saved_at:         str
    last_reviewed_at: Optional[str]   = None
    review_count:     int
    ease_factor:      float
    interval_days:    int
    next_review_at:   Optional[str]   = None
    word:             WordResponse


class VocabularyListResponse(BaseModel):
    items:    list[VocabularyWithWordResponse]
    total:    int
    page:     int
    per_page: int


class UpdateStatusRequest(BaseModel):
    status: str = Field(description="new | learning | reviewing | mastered")


class ScheduleReviewRequest(BaseModel):
    quality: int = Field(ge=0, le=5, description="0=fail, 5=perfect")


# ── endpoints ─────────────────────────────────────────────────────────────────

@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    summary="Save a word to vocabulary (with AI analysis)",
)
async def save_word(body: SaveWordRequest) -> VocabularyWithWordResponse:
    try:
        vocab = await vocabulary_service.save_word(
            request=body,
            source_lang=body.source_lang,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)
        ) from exc
    return VocabularyWithWordResponse.model_validate(vocab)


@router.get("", summary="List vocabulary with optional filters")
async def list_vocabulary(
    status: Optional[str] = None,
    language: Optional[str] = None,
    page: int = 1,
    per_page: int = 20,
) -> VocabularyListResponse:
    items, total = await vocabulary_service.get_user_vocabulary(
        status=status, language=language, page=page, limit=per_page,
    )
    return VocabularyListResponse(
        items=[VocabularyWithWordResponse.model_validate(v) for v in items],
        total=total,
        page=page,
        per_page=per_page,
    )


@router.get("/due", summary="Get vocabulary items due for review")
async def get_due(limit: int = 20) -> list[VocabularyWithWordResponse]:
    items = await vocabulary_service.get_due_for_review(limit=limit)
    return [VocabularyWithWordResponse.model_validate(v) for v in items]


@router.get("/{vocab_id}", summary="Get a single vocabulary item")
async def get_vocabulary_item(vocab_id: str) -> VocabularyWithWordResponse:
    item = await vocabulary_service.get_vocabulary_item(vocab_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vocabulary item not found")
    return VocabularyWithWordResponse.model_validate(item)


@router.patch("/{vocab_id}/status", summary="Update vocabulary status")
async def update_status(vocab_id: str, body: UpdateStatusRequest) -> VocabularyWithWordResponse:
    valid = {"new", "learning", "reviewing", "mastered"}
    if body.status not in valid:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"status must be one of {sorted(valid)}",
        )
    item = await vocabulary_service.update_status(vocab_id, body.status)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vocabulary item not found")
    return VocabularyWithWordResponse.model_validate(item)


@router.post("/{vocab_id}/review", summary="Record a review and update SRS schedule")
async def schedule_review(vocab_id: str, body: ScheduleReviewRequest) -> VocabularyWithWordResponse:
    item = await vocabulary_service.schedule_review(vocab_id, body.quality)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vocabulary item not found")
    return VocabularyWithWordResponse.model_validate(item)


@router.delete("/{vocab_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Remove from vocabulary")
async def delete_vocabulary(vocab_id: str) -> None:
    deleted = await vocabulary_service.delete_vocabulary(vocab_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vocabulary item not found")
