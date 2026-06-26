from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class SettingsBase(BaseModel):
    key:   str = Field(min_length=1, max_length=100)
    value: str


class SettingsUpdate(BaseModel):
    key:   str = Field(min_length=1, max_length=100)
    value: str


class SettingsBulkUpdate(BaseModel):
    settings: dict[str, str] = Field(
        description="Map of setting keys to their new string values"
    )


class SettingsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    key:        str
    value:      str
    updated_at: str
