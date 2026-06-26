from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class FlashcardDeckBase(BaseModel):
    name:          str           = Field(min_length=1, max_length=200)
    description:   Optional[str] = None
    language_code: str           = Field(min_length=2, max_length=10)


class FlashcardDeckCreate(FlashcardDeckBase):
    pass


class FlashcardDeckUpdate(BaseModel):
    name:        Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = None


class FlashcardDeckResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:            str
    name:          str
    description:   Optional[str] = None
    language_code: str
    card_count:    int
    created_at:    str


# ─── Flashcard ────────────────────────────────────────────────────────────────

class FlashcardBase(BaseModel):
    deck_id:       str
    vocabulary_id: Optional[str] = None
    front:         str           = Field(min_length=1)
    back:          str           = Field(min_length=1)
    example:       Optional[str] = None
    audio_path:    Optional[str] = None


class FlashcardCreate(FlashcardBase):
    pass


class FlashcardUpdate(BaseModel):
    front:      Optional[str] = Field(default=None, min_length=1)
    back:       Optional[str] = Field(default=None, min_length=1)
    example:    Optional[str] = None
    audio_path: Optional[str] = None


class FlashcardResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:            str
    deck_id:       str
    vocabulary_id: Optional[str] = None
    front:         str
    back:          str
    example:       Optional[str] = None
    audio_path:    Optional[str] = None
    created_at:    str
