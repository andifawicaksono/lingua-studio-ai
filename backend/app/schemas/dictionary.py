from __future__ import annotations

import json
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class WordBase(BaseModel):
    word:             str           = Field(min_length=1)
    language_code:    str           = Field(min_length=2, max_length=10)
    reading:          Optional[str] = None
    pronunciation_ipa: Optional[str] = None
    word_class:       Optional[str] = None
    definition:       Optional[str] = None
    examples:         Optional[list[str]] = None
    synonyms:         Optional[list[str]] = None
    antonyms:         Optional[list[str]] = None
    cefr_level:       Optional[str] = None
    grammar_notes:    Optional[str] = None
    usage_context:    Optional[str] = None
    ai_provider:      Optional[str] = None


class WordCreate(WordBase):
    pass


class WordUpdate(BaseModel):
    reading:           Optional[str]       = None
    pronunciation_ipa: Optional[str]       = None
    word_class:        Optional[str]       = None
    definition:        Optional[str]       = None
    examples:          Optional[list[str]] = None
    synonyms:          Optional[list[str]] = None
    antonyms:          Optional[list[str]] = None
    cefr_level:        Optional[str]       = None
    grammar_notes:     Optional[str]       = None
    usage_context:     Optional[str]       = None
    ai_provider:       Optional[str]       = None


class WordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:                str
    word:              str
    language_code:     str
    reading:           Optional[str]       = None
    pronunciation_ipa: Optional[str]       = None
    word_class:        Optional[str]       = None
    definition:        Optional[str]       = None
    examples:          Optional[list[str]] = None
    synonyms:          Optional[list[str]] = None
    antonyms:          Optional[list[str]] = None
    cefr_level:        Optional[str]       = None
    grammar_notes:     Optional[str]       = None
    usage_context:     Optional[str]       = None
    ai_provider:       Optional[str]       = None
    created_at:        str

    @field_validator("examples", "synonyms", "antonyms", mode="before")
    @classmethod
    def _parse_json_list(cls, v: object) -> list[str] | None:
        """SQLite stores these as JSON text; deserialise before validation."""
        if isinstance(v, str):
            try:
                parsed = json.loads(v)
                return parsed if isinstance(parsed, list) else []
            except (ValueError, TypeError):
                return []
        return v


# ─── Request schemas ──────────────────────────────────────────────────────────

class WordAnalysisRequest(BaseModel):
    word:        str = Field(min_length=1)
    context:     str = Field(min_length=1, description="Surrounding sentence for usage context")
    source_lang: str = Field(min_length=2, max_length=10)
    target_lang: str = Field(min_length=2, max_length=10)


class WordSearchRequest(BaseModel):
    query:         str           = Field(min_length=1)
    language_code: Optional[str] = None
    limit:         int           = Field(default=20, ge=1, le=100)
    offset:        int           = Field(default=0,  ge=0)
