"""Progress tracking: dashboard stats and learning session management."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Annotated, Optional
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import func, select, union

from app.database.connection import get_session_factory
from app.models.progress import LearningSession
from app.models.quiz import QuizSession
from app.models.video import Video
from app.models.vocabulary import UserVocabulary
from app.schemas.progress import LearningSessionCreate, LearningSessionResponse, LearningSessionUpdate

router = APIRouter(prefix="/api/progress", tags=["progress"])


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ── Dashboard ─────────────────────────────────────────────────────────────────

@router.get("/dashboard", summary="Aggregated learning statistics")
async def get_dashboard(days: Annotated[int, Query(ge=1, le=365)] = 30) -> dict:
    factory = get_session_factory()
    now_str = _now_iso()
    today = date.today()
    period_start = (today - timedelta(days=days)).isoformat()
    heatmap_start = (today - timedelta(days=34)).isoformat()

    async with factory() as session:
        # ── Word counts ───────────────────────────────────────────────────────
        status_rows = list(
            (
                await session.execute(
                    select(UserVocabulary.status, func.count(UserVocabulary.id))
                    .group_by(UserVocabulary.status)
                )
            ).all()
        )
        words_by_status = {"new": 0, "learning": 0, "reviewing": 0, "mastered": 0}
        for s, cnt in status_rows:
            if s in words_by_status:
                words_by_status[s] = cnt

        total_words_saved = sum(words_by_status.values())
        total_words_learned = words_by_status["mastered"]

        # ── Due for review ────────────────────────────────────────────────────
        words_due = (
            await session.execute(
                select(func.count(UserVocabulary.id)).where(
                    UserVocabulary.next_review_at.isnot(None),
                    UserVocabulary.next_review_at <= now_str,
                )
            )
        ).scalar_one()

        # ── Watch time ────────────────────────────────────────────────────────
        total_seconds = (
            await session.execute(
                select(func.sum(LearningSession.watch_duration_seconds))
            )
        ).scalar_one() or 0
        total_watch_time_minutes = round(total_seconds / 60.0, 1)

        # ── Quiz accuracy ─────────────────────────────────────────────────────
        quiz_avg = (
            await session.execute(
                select(func.avg(QuizSession.score_percent)).where(
                    QuizSession.completed_at.isnot(None),
                    QuizSession.completed_at >= period_start,
                    QuizSession.score_percent.isnot(None),
                )
            )
        ).scalar_one()
        quiz_accuracy = round(quiz_avg, 1) if quiz_avg is not None else None

        # ── Daily streak ──────────────────────────────────────────────────────
        sub_vocab = (
            select(func.substr(UserVocabulary.last_reviewed_at, 1, 10).label("d"))
            .where(UserVocabulary.last_reviewed_at.isnot(None))
            .distinct()
        )
        sub_quiz = (
            select(func.substr(QuizSession.completed_at, 1, 10).label("d"))
            .where(QuizSession.completed_at.isnot(None))
            .distinct()
        )
        sub_ls = (
            select(func.substr(LearningSession.started_at, 1, 10).label("d"))
            .distinct()
        )
        combined = union(sub_vocab, sub_quiz, sub_ls)
        activity_dates: set[str] = {
            row[0] for row in (await session.execute(combined)).all() if row[0]
        }

        streak = 0
        current_day = today
        while current_day.isoformat() in activity_dates:
            streak += 1
            current_day -= timedelta(days=1)

        # ── Weekly heatmap (last 35 days) ─────────────────────────────────────
        vocab_per_day = {
            row[0]: row[1]
            for row in (
                await session.execute(
                    select(
                        func.substr(UserVocabulary.last_reviewed_at, 1, 10).label("d"),
                        func.count(UserVocabulary.id),
                    )
                    .where(
                        UserVocabulary.last_reviewed_at.isnot(None),
                        UserVocabulary.last_reviewed_at >= heatmap_start,
                    )
                    .group_by("d")
                )
            ).all()
        }
        minutes_per_day = {
            row[0]: round((row[1] or 0) / 60.0, 1)
            for row in (
                await session.execute(
                    select(
                        func.substr(LearningSession.started_at, 1, 10).label("d"),
                        func.sum(LearningSession.watch_duration_seconds),
                    )
                    .where(LearningSession.started_at >= heatmap_start)
                    .group_by("d")
                )
            ).all()
        }

        weekly_activity = [
            {
                "date": (
                    today - timedelta(days=34 - i)
                ).isoformat(),
                "words_studied": vocab_per_day.get(
                    (today - timedelta(days=34 - i)).isoformat(), 0
                ),
                "minutes_watched": minutes_per_day.get(
                    (today - timedelta(days=34 - i)).isoformat(), 0.0
                ),
            }
            for i in range(35)
        ]

        # ── Top 5 videos ──────────────────────────────────────────────────────
        top_rows = list(
            (
                await session.execute(
                    select(
                        Video.id,
                        Video.title,
                        func.count(LearningSession.id).label("sessions"),
                        func.sum(LearningSession.watch_duration_seconds).label("secs"),
                    )
                    .join(LearningSession, LearningSession.video_id == Video.id)
                    .group_by(Video.id, Video.title)
                    .order_by(func.count(LearningSession.id).desc())
                    .limit(5)
                )
            ).all()
        )
        top_videos = [
            {
                "id": r[0],
                "title": r[1],
                "watch_sessions": r[2],
                "total_minutes": round((r[3] or 0) / 60.0, 1),
            }
            for r in top_rows
        ]

    return {
        "total_words_learned": total_words_learned,
        "total_words_saved": total_words_saved,
        "total_watch_time_minutes": total_watch_time_minutes,
        "daily_streak": streak,
        "words_due_for_review": words_due,
        "quiz_accuracy_percent": quiz_accuracy,
        "words_by_status": words_by_status,
        "weekly_activity": weekly_activity,
        "top_videos": top_videos,
    }


# ── Learning sessions ──────────────────────────────────────────────────────────

@router.post(
    "/sessions",
    status_code=status.HTTP_201_CREATED,
    summary="Create a learning session (call when video playback starts)",
)
async def create_session(body: LearningSessionCreate) -> LearningSessionResponse:
    factory = get_session_factory()
    session_id = str(uuid4())
    async with factory() as session:
        ls = LearningSession(
            id=session_id,
            video_id=body.video_id,
            started_at=body.started_at,
        )
        session.add(ls)
        await session.commit()

    async with factory() as session:
        ls = (
            await session.execute(
                select(LearningSession).where(LearningSession.id == session_id)
            )
        ).scalar_one()
        return LearningSessionResponse.model_validate(ls)


@router.patch(
    "/sessions/{session_id}",
    summary="Update a learning session (call when video pauses or stops)",
)
async def update_session(
    session_id: str, body: LearningSessionUpdate
) -> LearningSessionResponse:
    factory = get_session_factory()
    async with factory() as session:
        ls = (
            await session.execute(
                select(LearningSession).where(LearningSession.id == session_id)
            )
        ).scalar_one_or_none()
        if ls is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

        if body.ended_at is not None:
            ls.ended_at = body.ended_at
        if body.watch_duration_seconds is not None:
            ls.watch_duration_seconds = body.watch_duration_seconds
        if body.words_clicked is not None:
            ls.words_clicked = body.words_clicked
        if body.words_saved is not None:
            ls.words_saved = body.words_saved
        if body.sentences_analyzed is not None:
            ls.sentences_analyzed = body.sentences_analyzed

        await session.commit()

    async with factory() as session:
        ls = (
            await session.execute(
                select(LearningSession).where(LearningSession.id == session_id)
            )
        ).scalar_one()
        return LearningSessionResponse.model_validate(ls)


@router.get("/sessions", summary="List recent learning sessions")
async def list_sessions(limit: int = 20) -> list[LearningSessionResponse]:
    factory = get_session_factory()
    async with factory() as session:
        rows = list(
            (
                await session.execute(
                    select(LearningSession)
                    .order_by(LearningSession.started_at.desc())
                    .limit(limit)
                )
            ).scalars().all()
        )
        return [LearningSessionResponse.model_validate(r) for r in rows]
