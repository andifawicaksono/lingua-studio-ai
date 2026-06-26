"""Abstract AI provider interface and shared response models."""

from __future__ import annotations

from abc import ABC, abstractmethod

from pydantic import BaseModel, Field


# ─── Response Models ──────────────────────────────────────────────────────────

class WordAnalysis(BaseModel):
    word: str
    reading: str = Field(description="Phonetic reading (e.g. furigana for Japanese)")
    pronunciation_ipa: str = Field(description="IPA pronunciation string")
    word_class: str = Field(description="Part of speech: noun, verb, adjective, etc.")
    definition: str
    examples: list[str] = Field(default_factory=list)
    synonyms: list[str] = Field(default_factory=list)
    antonyms: list[str] = Field(default_factory=list)
    cefr_level: str = Field(description="CEFR level: A1, A2, B1, B2, C1, C2")
    grammar_notes: str = Field(default="")
    usage_context: str = Field(default="", description="Register, formality, domain notes")


class SentenceAnalysis(BaseModel):
    sentence: str
    translation: str
    grammar_structure: str = Field(description="Structural parse description")
    sentence_pattern: str = Field(description="Core grammatical pattern label")
    context_explanation: str
    usage_variations: list[str] = Field(default_factory=list)


class GrammarExplanation(BaseModel):
    rule_name: str
    explanation: str
    examples: list[str] = Field(default_factory=list)
    related_patterns: list[str] = Field(default_factory=list)


class QuizItem(BaseModel):
    question: str
    options: list[str] = Field(min_length=2, max_length=6)
    correct_answer: str
    explanation: str


# ─── Abstract Provider ────────────────────────────────────────────────────────

class AIProvider(ABC):
    """Plugin interface every AI provider must implement."""

    @abstractmethod
    async def analyze_word(
        self,
        word: str,
        context: str,
        source_lang: str,
        target_lang: str,
    ) -> WordAnalysis:
        """Return a full lexical analysis of *word* as it appears in *context*.

        Args:
            word: The target word/token to analyse.
            context: The surrounding sentence or passage providing usage context.
            source_lang: BCP-47 language code of the content (e.g. "ja", "ko").
            target_lang: BCP-47 language code of the learner's native language.
        """
        ...

    @abstractmethod
    async def analyze_sentence(
        self,
        sentence: str,
        source_lang: str,
        target_lang: str,
    ) -> SentenceAnalysis:
        """Return grammar and translation analysis for *sentence*."""
        ...

    @abstractmethod
    async def generate_examples(
        self,
        word: str,
        target_lang: str,
        count: int = 5,
    ) -> list[str]:
        """Return *count* natural example sentences using *word*."""
        ...

    @abstractmethod
    async def explain_grammar(
        self,
        sentence: str,
        target_lang: str,
    ) -> GrammarExplanation:
        """Return an explanation of the dominant grammar pattern in *sentence*."""
        ...

    @abstractmethod
    async def generate_quiz(
        self,
        vocabulary: list[str],
        quiz_type: str,
    ) -> list[QuizItem]:
        """Generate quiz items from *vocabulary*.

        Args:
            vocabulary: List of words/expressions to test.
            quiz_type: One of "multiple_choice", "fill_blank", "translation".
        """
        ...
