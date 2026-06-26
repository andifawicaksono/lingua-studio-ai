"""Export and backup endpoints — Anki, CSV, JSON vocabulary, full backup, restore."""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Annotated, Optional

from fastapi import APIRouter, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse

from app.services import export_service

router = APIRouter(prefix="/api/export", tags=["export"])


# ── Helpers ───────────────────────────────────────────────────────────────────

def _file_response(path: Path, media_type: str, filename: str) -> FileResponse:
    if not path.exists():
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Export file was not created.",
        )
    return FileResponse(
        path=str(path),
        media_type=media_type,
        filename=filename,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ── Flashcard exports ─────────────────────────────────────────────────────────

@router.get(
    "/flashcards/{deck_id}/anki",
    summary="Export a flashcard deck as an Anki .apkg package",
)
async def export_anki(deck_id: str) -> FileResponse:
    try:
        path = await export_service.export_flashcards_anki(deck_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return _file_response(path, "application/zip", path.name)


@router.get(
    "/flashcards/{deck_id}/csv",
    summary="Export a flashcard deck as a CSV file",
)
async def export_csv(deck_id: str) -> FileResponse:
    try:
        path = await export_service.export_flashcards_csv(deck_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return _file_response(path, "text/csv", path.name)


# ── Vocabulary export ─────────────────────────────────────────────────────────

@router.get(
    "/vocabulary",
    summary="Export saved vocabulary as JSON",
)
async def export_vocabulary(
    language: Annotated[Optional[str], Query(description="Filter by language code")] = None,
) -> FileResponse:
    path = await export_service.export_vocabulary_json(language=language)
    return _file_response(path, "application/json", path.name)


# ── Backup / restore ──────────────────────────────────────────────────────────

@router.get(
    "/backup",
    summary="Download a full backup ZIP (database + exports, excludes video files)",
)
async def download_backup() -> FileResponse:
    path = await export_service.backup_all()
    return _file_response(path, "application/zip", path.name)


@router.post(
    "/restore",
    status_code=status.HTTP_200_OK,
    summary="Restore database from a backup ZIP (replaces current database)",
)
async def restore_backup(file: UploadFile) -> dict:
    if file.content_type not in (
        "application/zip",
        "application/x-zip-compressed",
        "application/octet-stream",
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Uploaded file must be a ZIP archive.",
        )

    content = await file.read()

    with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as tmp:
        tmp.write(content)
        tmp_path = Path(tmp.name)

    try:
        result = await export_service.restore_backup(tmp_path)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc
    finally:
        tmp_path.unlink(missing_ok=True)

    return result
