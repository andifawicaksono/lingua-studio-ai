"""Flashcard deck management, quiz session handling, and SRS integration."""

from __future__ import annotations

import json
import random
from datetime import datetime, timezone
from typing import Optional, TypedDict
from uuid import uuid4

from loguru import logger
from sqlalchemy import select

from app.database.connection import get_session_factory
from app.models.flashcard import Flashcard, FlashcardDeck
from app.models.quiz import QuizAnswer, QuizSession
from app.models.vocabulary import UserVocabulary
from app.services.vocabulary_service import schedule_review


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class QuizAnswerInput(TypedDict):
    flashcard_id: str
    vocabulary_id: Optional[str]
    user_answer: str
    correct_answer: str
    is_correct: bool
    quality: int
    time_taken_ms: Optional[int]


# ── deck management ───────────────────────────────────────────────────────────

async def create_deck(
    name: str,
    description: Optional[str],
    language: str,
) -> FlashcardDeck:
    factory = get_session_factory()
    async with factory() as session:
        deck = FlashcardDeck(
            id=str(uuid4()),
            name=name,
            description=description,
            language_code=language,
            card_count=0,
        )
        session.add(deck)
        await session.commit()

    async with factory() as session:
        return (
            await session.execute(select(FlashcardDeck).where(FlashcardDeck.id == deck.id))
        ).scalar_one()


async def get_decks() -> list[FlashcardDeck]:
    factory = get_session_factory()
    async with factory() as session:
        result = await session.execute(
            select(FlashcardDeck).order_by(FlashcardDeck.created_at.desc())
        )
        return list(result.scalars().all())


async def get_deck(deck_id: str) -> Optional[FlashcardDeck]:
    factory = get_session_factory()
    async with factory() as session:
        return (
            await session.execute(select(FlashcardDeck).where(FlashcardDeck.id == deck_id))
        ).scalar_one_or_none()


async def delete_deck(deck_id: str) -> bool:
    factory = get_session_factory()
    async with factory() as session:
        deck = (
            await session.execute(select(FlashcardDeck).where(FlashcardDeck.id == deck_id))
        ).scalar_one_or_none()
        if not deck:
            return False
        await session.delete(deck)
        await session.commit()
        return True


# ── card management ───────────────────────────────────────────────────────────

async def add_to_deck(deck_id: str, vocabulary_id: str) -> Flashcard:
    """Create a flashcard from a vocabulary item and add it to the deck."""
    factory = get_session_factory()

    async with factory() as session:
        # Verify deck exists
        deck = (
            await session.execute(select(FlashcardDeck).where(FlashcardDeck.id == deck_id))
        ).scalar_one_or_none()
        if deck is None:
            raise ValueError(f"Deck {deck_id!r} not found")

        # Verify not already in deck
        dup = (
            await session.execute(
                select(Flashcard).where(
                    Flashcard.deck_id == deck_id,
                    Flashcard.vocabulary_id == vocabulary_id,
                )
            )
        ).scalar_one_or_none()
        if dup is not None:
            return dup

        # Load vocabulary with word
        vocab: Optional[UserVocabulary] = (
            await session.execute(
                select(UserVocabulary).where(UserVocabulary.id == vocabulary_id)
            )
        ).scalar_one_or_none()
        if vocab is None:
            raise ValueError(f"Vocabulary {vocabulary_id!r} not found")

        word = vocab.word  # selectin loaded

        # Build front / back
        front = word.word
        if word.reading:
            front += f"  [{word.reading}]"

        examples: list[str] = []
        if word.examples:
            try:
                examples = json.loads(word.examples)
            except (ValueError, TypeError):
                pass

        back_parts = [word.definition or ""]
        if examples:
            back_parts.append(f"Ex: {examples[0]}")
        back = "\n\n".join(p for p in back_parts if p)

        card_id = str(uuid4())
        card = Flashcard(
            id=card_id,
            deck_id=deck_id,
            vocabulary_id=vocabulary_id,
            front=front,
            back=back or front,
            example=examples[0] if examples else None,
        )
        session.add(card)

        deck.card_count = (deck.card_count or 0) + 1
        await session.commit()

    async with factory() as session:
        return (
            await session.execute(select(Flashcard).where(Flashcard.id == card_id))
        ).scalar_one()


async def get_deck_cards(deck_id: str, shuffled: bool = False) -> list[Flashcard]:
    factory = get_session_factory()
    async with factory() as session:
        result = await session.execute(
            select(Flashcard)
            .where(Flashcard.deck_id == deck_id)
            .order_by(Flashcard.created_at)
        )
        cards = list(result.scalars().all())

    if shuffled:
        random.shuffle(cards)
    return cards


# ── quiz sessions ─────────────────────────────────────────────────────────────

async def create_quiz_session(
    deck_id: Optional[str],
    quiz_type: str = "flashcard",
    total_questions: int = 0,
) -> QuizSession:
    factory = get_session_factory()
    session_id = str(uuid4())
    async with factory() as session:
        qs = QuizSession(
            id=session_id,
            deck_id=deck_id,
            quiz_type=quiz_type,
            total_questions=total_questions,
            correct_answers=0,
        )
        session.add(qs)
        await session.commit()

    async with factory() as session:
        return (
            await session.execute(select(QuizSession).where(QuizSession.id == session_id))
        ).scalar_one()


async def record_quiz_result(
    session_id: str,
    answers: list[QuizAnswerInput],
    duration_seconds: Optional[int] = None,
) -> Optional[QuizSession]:
    """Persist quiz answers, compute score, and update SRS for each item."""
    factory = get_session_factory()

    # Persist answers
    async with factory() as session:
        qs = (
            await session.execute(select(QuizSession).where(QuizSession.id == session_id))
        ).scalar_one_or_none()
        if qs is None:
            return None

        correct = 0
        for ans in answers:
            is_correct_int = 1 if ans["is_correct"] else 0
            if ans["is_correct"]:
                correct += 1
            session.add(QuizAnswer(
                id=str(uuid4()),
                session_id=session_id,
                flashcard_id=ans["flashcard_id"],
                user_answer=ans.get("user_answer", ""),
                correct_answer=ans["correct_answer"],
                is_correct=is_correct_int,
                time_taken_ms=ans.get("time_taken_ms"),
            ))

        total = max(len(answers), 1)
        score_percent = (correct / total) * 100.0

        qs.correct_answers = correct
        qs.total_questions = len(answers)
        qs.score_percent = round(score_percent, 1)
        qs.completed_at = _now_iso()
        if duration_seconds is not None:
            qs.duration_seconds = duration_seconds

        await session.commit()

    # Update SRS for each answer (outside the main session to avoid conflicts)
    for ans in answers:
        vid = ans.get("vocabulary_id")
        if vid:
            try:
                await schedule_review(vid, ans["quality"])
            except Exception as exc:
                logger.warning("SRS update failed for vocab {}: {}", vid, exc)

    async with factory() as session:
        return (
            await session.execute(select(QuizSession).where(QuizSession.id == session_id))
        ).scalar_one()


async def get_deck_due_count(deck_id: str) -> int:
    """Count flashcards in a deck whose vocabulary is due for review."""
    now = _now_iso()
    factory = get_session_factory()
    async with factory() as session:
        deck = (
            await session.execute(select(FlashcardDeck).where(FlashcardDeck.id == deck_id))
        ).scalar_one_or_none()
        if not deck:
            return 0

        due = 0
        for card in (deck.flashcards or []):
            vi = card.vocabulary_item
            if vi and vi.next_review_at and vi.next_review_at <= now:
                due += 1
        return due
