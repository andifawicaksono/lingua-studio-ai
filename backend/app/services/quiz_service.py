"""Quiz question generation and session completion."""

from __future__ import annotations

import random
from datetime import datetime, timezone
from typing import Optional, TypedDict
from uuid import uuid4

from loguru import logger
from sqlalchemy import func, select

from app.database.connection import get_session_factory
from app.models.dictionary import Word
from app.models.flashcard import Flashcard
from app.models.quiz import QuizAnswer, QuizSession
from app.services.vocabulary_service import schedule_review


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ── Data structures ────────────────────────────────────────────────────────────

class GeneratedQuestion(TypedDict):
    id: str
    quiz_type: str
    question_type: str
    prompt: str
    options: list[str]
    correct_answer: str
    flashcard_id: str
    vocabulary_id: Optional[str]
    word: str
    explanation: str


class QuizAnswerInput(TypedDict):
    flashcard_id: str
    vocabulary_id: Optional[str]
    user_answer: str
    correct_answer: str
    is_correct: bool
    quality: int
    time_taken_ms: Optional[int]


# ── Internal helpers ───────────────────────────────────────────────────────────

def _word_from_front(front: str) -> str:
    return front.split("[")[0].strip()


def _defn_from_back(back: str) -> str:
    return back.split("\n\nEx:")[0].strip()


async def _get_distractors(
    deck_id: str,
    exclude_ids: list[str],
    needed: int = 3,
    use_definitions: bool = True,
) -> list[str]:
    """Collect distractor texts from other deck cards, then from global words table."""
    factory = get_session_factory()

    async with factory() as session:
        rows = list(
            (
                await session.execute(
                    select(Flashcard)
                    .where(
                        Flashcard.deck_id == deck_id,
                        Flashcard.id.not_in(exclude_ids),
                    )
                    .order_by(func.random())
                    .limit(needed * 3)
                )
            ).scalars().all()
        )

    out: list[str] = []
    for c in rows:
        txt = _defn_from_back(c.back) if use_definitions else _word_from_front(c.front)
        if txt and txt not in out:
            out.append(txt)
        if len(out) >= needed:
            break

    if len(out) < needed:
        async with factory() as session:
            w_rows = list(
                (
                    await session.execute(
                        select(Word)
                        .order_by(func.random())
                        .limit(needed * 2)
                    )
                ).scalars().all()
            )
        for w in w_rows:
            txt = (w.definition or "") if use_definitions else w.word
            if txt and txt not in out:
                out.append(txt)
            if len(out) >= needed:
                break

    fallbacks = ["tidak relevan", "kata lain", "opsi keliru", "jawaban lain"]
    fi = 0
    while len(out) < needed and fi < len(fallbacks):
        if fallbacks[fi] not in out:
            out.append(fallbacks[fi])
        fi += 1

    return out[:needed]


# ── Question generators ────────────────────────────────────────────────────────

async def _gen_multiple_choice(
    cards: list[Flashcard], deck_id: str
) -> list[GeneratedQuestion]:
    questions: list[GeneratedQuestion] = []
    for card in cards:
        word = _word_from_front(card.front)
        defn = _defn_from_back(card.back)
        ask_for_meaning = random.random() < 0.5

        if ask_for_meaning:
            prompt = f"Apa arti \"{word}\"?"
            correct = defn or word
            dists = await _get_distractors(deck_id, [card.id], use_definitions=True)
        else:
            prompt = f"Kata apa yang berarti:\n\"{defn}\""
            correct = word
            dists = await _get_distractors(deck_id, [card.id], use_definitions=False)

        dists = [d for d in dists if d != correct][:3]
        while len(dists) < 3:
            dists.append(f"pilihan {len(dists) + 1}")

        options = [correct] + dists
        random.shuffle(options)

        questions.append(GeneratedQuestion(
            id=str(uuid4()),
            quiz_type="multiple_choice",
            question_type="meaning" if ask_for_meaning else "word",
            prompt=prompt,
            options=options,
            correct_answer=correct,
            flashcard_id=card.id,
            vocabulary_id=card.vocabulary_id,
            word=word,
            explanation=f"{word}: {defn}" if defn else word,
        ))
    return questions


async def _gen_fill_blank(cards: list[Flashcard]) -> list[GeneratedQuestion]:
    questions: list[GeneratedQuestion] = []
    for card in cards:
        word = _word_from_front(card.front)
        defn = _defn_from_back(card.back)
        example = card.example or ""

        if example and word.lower() in example.lower():
            idx = example.lower().index(word.lower())
            blanked = example[:idx] + "_____" + example[idx + len(word):]
            prompt = f"Lengkapi kalimat:\n\"{blanked}\""
        else:
            prompt = f"Tulis kata untuk:\n\"{defn}\""

        questions.append(GeneratedQuestion(
            id=str(uuid4()),
            quiz_type="fill_blank",
            question_type="fill_blank",
            prompt=prompt,
            options=[],
            correct_answer=word,
            flashcard_id=card.id,
            vocabulary_id=card.vocabulary_id,
            word=word,
            explanation=f"Jawaban: {word}" + (f"\nContoh: {example}" if example else ""),
        ))
    return questions


async def _gen_listening(
    cards: list[Flashcard], deck_id: str
) -> list[GeneratedQuestion]:
    questions: list[GeneratedQuestion] = []
    for card in cards:
        word = _word_from_front(card.front)
        defn = _defn_from_back(card.back)

        dists = await _get_distractors(deck_id, [card.id], use_definitions=False)
        dists = [d for d in dists if d != word][:3]
        while len(dists) < 3:
            dists.append(f"pilihan {len(dists) + 1}")

        options = [word] + dists
        random.shuffle(options)

        questions.append(GeneratedQuestion(
            id=str(uuid4()),
            quiz_type="listening",
            question_type="listening",
            prompt="Dengarkan dan pilih kata yang kamu dengar:",
            options=options,
            correct_answer=word,
            flashcard_id=card.id,
            vocabulary_id=card.vocabulary_id,
            word=word,
            explanation=f"{word}: {defn}" if defn else word,
        ))
    return questions


# ── Public API ─────────────────────────────────────────────────────────────────

async def generate_and_start(
    deck_id: str,
    quiz_type: str,
    count: int = 10,
) -> tuple[str, list[GeneratedQuestion]]:
    """Generate questions for a deck and create a QuizSession record."""
    factory = get_session_factory()
    async with factory() as session:
        all_cards = list(
            (
                await session.execute(
                    select(Flashcard).where(Flashcard.deck_id == deck_id)
                )
            ).scalars().all()
        )

    if not all_cards:
        raise ValueError(f"Deck {deck_id!r} has no cards")

    sample = random.sample(all_cards, min(count, len(all_cards)))

    if quiz_type == "fill_blank":
        questions = await _gen_fill_blank(sample)
    elif quiz_type == "listening":
        questions = await _gen_listening(sample, deck_id)
    else:
        questions = await _gen_multiple_choice(sample, deck_id)

    session_id = str(uuid4())
    async with factory() as session:
        session.add(QuizSession(
            id=session_id,
            deck_id=deck_id,
            quiz_type=quiz_type,
            total_questions=len(questions),
            correct_answers=0,
        ))
        await session.commit()

    return session_id, questions


async def complete_quiz_session(
    session_id: str,
    answers: list[QuizAnswerInput],
    duration_seconds: Optional[int] = None,
) -> Optional[dict]:
    """Persist all answers, compute score, and trigger SRS updates."""
    factory = get_session_factory()

    async with factory() as session:
        qs = (
            await session.execute(
                select(QuizSession).where(QuizSession.id == session_id)
            )
        ).scalar_one_or_none()
        if qs is None:
            return None

        correct = sum(1 for a in answers if a["is_correct"])
        total = max(len(answers), 1)
        score = round((correct / total) * 100.0, 1)

        for ans in answers:
            session.add(QuizAnswer(
                id=str(uuid4()),
                session_id=session_id,
                flashcard_id=ans["flashcard_id"],
                user_answer=ans.get("user_answer") or "",
                correct_answer=ans["correct_answer"],
                is_correct=1 if ans["is_correct"] else 0,
                time_taken_ms=ans.get("time_taken_ms"),
            ))

        qs.correct_answers = correct
        qs.total_questions = len(answers)
        qs.score_percent = score
        qs.completed_at = _now_iso()
        if duration_seconds is not None:
            qs.duration_seconds = duration_seconds

        await session.commit()

    for ans in answers:
        vid = ans.get("vocabulary_id")
        if vid:
            try:
                await schedule_review(vid, ans["quality"])
            except Exception as exc:
                logger.warning("SRS update failed for vocab {}: {}", vid, exc)

    return {
        "session_id": session_id,
        "correct_answers": correct,
        "total_questions": len(answers),
        "score_percent": score,
        "duration_seconds": duration_seconds,
        "completed_at": _now_iso(),
    }


async def get_recent_sessions(limit: int = 10) -> list[QuizSession]:
    factory = get_session_factory()
    async with factory() as session:
        result = await session.execute(
            select(QuizSession)
            .where(QuizSession.completed_at.isnot(None))
            .order_by(QuizSession.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())
