"""FastAPI application entry point."""

from __future__ import annotations

import asyncio
import shutil
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, AsyncGenerator

from fastapi import FastAPI, File, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from loguru import logger

from app.config import get_settings
from app.database.connection import close_db, init_db
from app.routers import (
    ai,
    dictionary,
    export,
    flashcards,
    progress,
    quiz,
    search,
    settings,
    subtitles,
    videos,
    vocabulary,
)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Initialise resources on startup and release on shutdown."""
    logger.info("Starting Lingua Studio AI backend v{}", get_settings().APP_VERSION)
    await init_db()
    yield
    logger.info("Shutting down backend")
    await close_db()


app = FastAPI(
    title="Lingua Studio AI",
    version=get_settings().APP_VERSION,
    description="Backend API for the Lingua Studio AI local web application",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ─── CORS ─────────────────────────────────────────────────────────────────────
# Local web app: allow Next.js dev server (3000) and same-origin prod (8000).
# LAN access is intentionally allowed via 0.0.0.0 binding in run.py;
# this app must never be exposed to the public internet.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",    # Next.js dev server
        "http://127.0.0.1:3000",
        "http://localhost:8000",    # Same-origin in production
        "http://127.0.0.1:8000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Domain routers ────────────────────────────────────────────────────────────
app.include_router(videos)
app.include_router(subtitles)
app.include_router(vocabulary)
app.include_router(flashcards)
app.include_router(quiz)
app.include_router(progress)
app.include_router(dictionary)
app.include_router(ai)
app.include_router(settings)
app.include_router(search)
app.include_router(export)


# ─── Web upload endpoints (replaces Tauri native file dialogs) ─────────────────
# Saves the uploaded file to the appropriate app-data directory and returns
# the server-side path, which the existing /import endpoints then consume.

def _save_upload_sync(src_file: UploadFile, dest: Path) -> None:
    with open(dest, "wb") as out:
        shutil.copyfileobj(src_file.file, out)


@app.post("/api/videos/upload", tags=["videos"], summary="Upload a video file (web version)")
async def upload_video(file: Annotated[UploadFile, File()]) -> dict:
    cfg = get_settings()
    ext = Path(file.filename or "").suffix or ".mp4"
    dest = cfg.VIDEOS_DIR / f"{uuid.uuid4()}{ext}"  # type: ignore[operator]
    await asyncio.to_thread(_save_upload_sync, file, dest)
    return {"file_path": str(dest)}


@app.post("/api/subtitles/upload", tags=["subtitles"], summary="Upload a subtitle file (web version)")
async def upload_subtitle(file: Annotated[UploadFile, File()]) -> dict:
    cfg = get_settings()
    ext = Path(file.filename or "").suffix or ".srt"
    dest = cfg.SUBTITLES_DIR / f"{uuid.uuid4()}{ext}"  # type: ignore[operator]
    await asyncio.to_thread(_save_upload_sync, file, dest)
    return {"file_path": str(dest), "filename": file.filename}


# ─── Health ────────────────────────────────────────────────────────────────────

@app.get("/api/health", tags=["health"])
async def health() -> dict:
    cfg = get_settings()
    return {
        "status": "ok",
        "version": cfg.APP_VERSION,
        "ffmpeg_available": shutil.which("ffmpeg") is not None,
    }


# ─── Next.js static assets (production) ───────────────────────────────────────
# Run `cd frontend && npm run build` first.
# In production, nginx should proxy / → Next.js and /api → this FastAPI server.
# This mount lets FastAPI serve /_next/static directly as a fallback.

_next_static = Path(__file__).parent.parent.parent / "frontend" / ".next" / "static"
if _next_static.exists():
    app.mount("/_next/static", StaticFiles(directory=str(_next_static)), name="next-static")
    logger.info("Serving Next.js static assets from {}", _next_static)


# ─── Global exception handler ──────────────────────────────────────────────────

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled exception on {} {}", request.method, request.url)
    return JSONResponse(
        status_code=500,
        content={"detail": str(exc), "code": "internal_server_error"},
    )
