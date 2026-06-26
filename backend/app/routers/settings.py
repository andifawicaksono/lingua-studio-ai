"""Settings API — key-value store + storage stats + cache management."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from app.schemas.settings import SettingsBulkUpdate, SettingsResponse
from app.services import settings_service

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("", summary="Return all settings as a flat key→value dict")
async def get_all_settings() -> dict[str, str]:
    return await settings_service.get_all()


@router.get("/storage", summary="Return disk usage per app-data category")
async def get_storage_stats() -> dict:
    return await settings_service.get_storage_stats()


@router.get("/{key}", summary="Return a single setting by key")
async def get_setting(key: str) -> SettingsResponse:
    row = await settings_service.get_row(key)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Setting '{key}' not found",
        )
    return SettingsResponse.model_validate(row)


@router.put("", summary="Bulk-upsert settings; returns the complete settings dict")
async def update_settings(body: SettingsBulkUpdate) -> dict[str, str]:
    return await settings_service.bulk_update(body.settings)


@router.post("/clear-audio-cache", summary="Delete all cached audio files")
async def clear_audio_cache() -> dict:
    return await settings_service.clear_audio_cache()
