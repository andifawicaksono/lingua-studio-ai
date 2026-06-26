"""Vocabulary management and SM-2 spaced-repetition scheduling service."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import uuid4

from loguru import logger
from sqlalchemy import func, select

from app.ai.manager import ai_manager
from app.database.connection import get_session_factory
from app.models.dictionary import Word
from app.models.vocabulary import UserVocabulary
from app.schemas.vocabulary import VocabularySaveRequest


# ── helpers ───────────────────────────────────────────────────────────────────

def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _add_days(days: float) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat(timespec="seconds")


def _status_from_interval(interval_days: int) -> str:
    if interval_days >= 21:
        return "mastered"
    if interval_days >= 7:
        return "reviewing"
    return "learning"


# ── save word ─────────────────────────────────────────────────────────────────

async def save_word(
    request: VocabularySaveRequest,
    source_lang: str,
) -> UserVocabulary:
    """Look up or AI-analyse a word, then upsert it into the user's vocabulary."""
    factory = get_session_factory()

    # Step 1 — check words cache
    async with factory() as session:
        word_row: Optional[Word] = (
            await session.execute(
                select(Word).where(
                    Word.word == request.word,
                    Word.language_code == source_lang,
                )
            )
        ).scalar_one_or_none()

    # Step 2 — AI analysis (also caches the word in DB)
    if word_row is None:
        try:
            await ai_manager.get_word_analysis(
                word=request.word,
                context=request.context,
                source_lang=source_lang,
                target_lang=request.target_lang,
            )
        except RuntimeError as exc:
            logger.warning("AI analysis unavailable for '{}': {}", request.word, exc)

        # Re-fetch (AI manager may have inserted it)
        async with factory() as session:
            word_row = (
                await session.execute(
                    select(Word).where(
                        Word.word == request.word,
                        Word.language_code == source_lang,
                    )
                )
            ).scalar_one_or_none()

    # Step 3 — create minimal word record if AI was unavailable
    if word_row is None:
        async with factory() as session:
            word_row = Word(
                id=str(uuid4()),
                word=request.word,
                language_code=source_lang,
            )
            session.add(word_row)
            try:
                await session.commit()
                await session.refresh(word_row)
            except Exception:
                await session.rollback()
                word_row = (
                    await session.execute(
                        select(Word).where(
                            Word.word == request.word,
                            Word.language_code == source_lang,
                        )
                    )
                ).scalar_one()

    word_id: str = word_row.id

    # Step 4 — upsert UserVocabulary
    vocab_id: str
    async with factory() as session:
        existing: Optional[UserVocabulary] = (
            await session.execute(
                select(UserVocabulary).where(UserVocabulary.word_id == word_id)
            )
        ).scalar_one_or_none()

        if existing:
            # Update context linkage if richer context is provided
            if request.video_id and not existing.video_id:
                existing.video_id = request.video_id
            if request.segment_id and not existing.segment_id:
                existing.segment_id = request.segment_id
            await session.commit()
            vocab_id = existing.id
        else:
            vocab = UserVocabulary(
                id=str(uuid4()),
                word_id=word_id,
                video_id=request.video_id,
                segment_id=request.segment_id,
                status="new",
            )
            session.add(vocab)
            await session.commit()
            vocab_id = vocab.id
            logger.info("Saved word '{}' ({}) to vocabulary", request.word, source_lang)

    # Step 5 — reload with selectin relationships
    async with factory() as session:
        return (
            await session.execute(
                select(UserVocabulary).where(UserVocabulary.id == vocab_id)
            )
        ).scalar_one()


# ── list / get ────────────────────────────────────────────────────────────────

async def get_user_vocabulary(
    status: Optional[str] = None,
    language: Optional[str] = None,
    page: int = 1,
    limit: int = 20,
) -> tuple[list[UserVocabulary], int]:
    """Paginated vocabulary list with optional status / language filters."""
    factory = get_session_factory()
    async with factory() as session:
        # Count
        count_stmt = select(func.count(UserVocabulary.id))
        page_stmt = select(UserVocabulary)

        if language:
            join_clause = UserVocabulary.word_id == Word.id
            count_stmt = count_stmt.join(Word, join_clause).where(Word.language_code == language)
            page_stmt = page_stmt.join(Word, join_clause).where(Word.language_code == language)

        if status:
            count_stmt = count_stmt.where(UserVocabulary.status == status)
            page_stmt = page_stmt.where(UserVocabulary.status == status)

        total: int = (await session.execute(count_stmt)).scalar_one()

        page_stmt = (
            page_stmt
            .order_by(UserVocabulary.saved_at.desc())
            .offset((page - 1) * limit)
            .limit(limit)
        )
        items = list((await session.execute(page_stmt)).scalars().all())

        return items, total


async def get_vocabulary_item(vocab_id: str) -> Optional[UserVocabulary]:
    factory = get_session_factory()
    async with factory() as session:
        return (
            await session.execute(
                select(UserVocabulary).where(UserVocabulary.id == vocab_id)
            )
        ).scalar_one_or_none()


async def delete_vocabulary(vocab_id: str) -> bool:
    factory = get_session_factory()
    async with factory() as session:
        item = (
            await session.execute(
                select(UserVocabulary).where(UserVocabulary.id == vocab_id)
            )
        ).scalar_one_or_none()
        if not item:
            return False
        await session.delete(item)
        await session.commit()
        return True


# ── status update ─────────────────────────────────────────────────────────────

async def update_status(vocab_id: str, status: str) -> Optional[UserVocabulary]:
    factory = get_session_factory()
    async with factory() as session:
        item = (
            await session.execute(
                select(UserVocabulary).where(UserVocabulary.id == vocab_id)
            )
        ).scalar_one_or_none()
        if not item:
            return None
        item.status = status
        await session.commit()

    async with factory() as session:
        return (
            await session.execute(
                select(UserVocabulary).where(UserVocabulary.id == vocab_id)
            )
        ).scalar_one()


# ── SM-2 spaced repetition ────────────────────────────────────────────────────

async def schedule_review(vocab_id: str, quality: int) -> Optional[UserVocabulary]:
    """Apply the SM-2 algorithm and persist the updated SRS fields.

    quality: 0–5 where 0 = complete blackout, 5 = perfect response.
    """
    if not 0 <= quality <= 5:
        raise ValueError(f"quality must be 0–5, got {quality}")

    factory = get_session_factory()
    async with factory() as session:
        item = (
            await session.execute(
                select(UserVocabulary).where(UserVocabulary.id == vocab_id)
            )
        ).scalar_one_or_none()
        if not item:
            return None

        ef = item.ease_factor
        interval = item.interval_days

        if quality < 3:
            new_interval = 1
            new_ef = max(1.3, ef - 0.2)
            new_status = "learning"
        else:
            new_ef = ef + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
            new_ef = max(1.3, new_ef)
            new_interval = max(1, round(interval * new_ef))
            new_status = _status_from_interval(new_interval)

        item.ease_factor = round(new_ef, 4)
        item.interval_days = new_interval
        item.next_review_at = _add_days(new_interval)
        item.last_reviewed_at = _now_iso()
        item.review_count = (item.review_count or 0) + 1
        item.status = new_status

        await session.commit()
        logger.debug(
            "SRS {}: q={} ef={:.2f} interval={}d next={}",
            vocab_id, quality, new_ef, new_interval, item.next_review_at,
        )

    async with factory() as session:
        return (
            await session.execute(
                select(UserVocabulary).where(UserVocabulary.id == vocab_id)
            )
        ).scalar_one()


# ── due for review ────────────────────────────────────────────────────────────

async def get_due_for_review(limit: int = 20) -> list[UserVocabulary]:
    """Return vocabulary items whose next_review_at is in the past."""
    now = _now_iso()
    factory = get_session_factory()
    async with factory() as session:
        result = await session.execute(
            select(UserVocabulary)
            .where(
                UserVocabulary.next_review_at.isnot(None),
                UserVocabulary.next_review_at <= now,
            )
            .order_by(UserVocabulary.next_review_at)
            .limit(limit)
        )
        return list(result.scalars().all())
