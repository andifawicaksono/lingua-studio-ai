"""Prompt builder functions for every AI method.

Each function returns a (system, user) pair so providers can map them
to whatever message format their API expects.
"""

from __future__ import annotations

from typing import NamedTuple


class Prompt(NamedTuple):
    system: str
    user: str


# ─── Language-specific reading guidance (injected into prompts) ───────────────

_READING_GUIDE = """Language-specific "reading" field rules:
- Japanese (ja): hiragana reading of the kanji, e.g. "たべる"; also include romaji in grammar_notes.
- Korean  (ko): Revised Romanization, e.g. "meokda".
- Mandarin (zh): pinyin with tone marks, e.g. "chī fàn".
- Arabic  (ar): ALA-LC transliteration.
- All others: set "reading" to null."""


# ─── Word Analysis ────────────────────────────────────────────────────────────

def word_analysis_prompt(
    word: str,
    context: str,
    source_lang: str,
    target_lang: str,
) -> Prompt:
    system = f"""\
You are an expert linguist and language teacher specialising in {source_lang} \
instruction for {target_lang} speakers.

{_READING_GUIDE}

CRITICAL: reply ONLY with a single raw JSON object — no markdown, no code fences, \
no prose. The JSON must match this schema exactly:
{{
  "word":             "<the exact word form found in the sentence>",
  "reading":          "<phonetic reading or null>",
  "pronunciation_ipa":"<IPA transcription enclosed in //>",
  "word_class":       "<noun|verb|adjective|adverb|particle|conjunction|pronoun|preposition|interjection|other>",
  "definition":       "<clear definition written in {target_lang}>",
  "examples": [
    "<natural sentence 1 in {source_lang}>",
    "<natural sentence 2 in {source_lang}>",
    "<natural sentence 3 in {source_lang}>"
  ],
  "synonyms":     ["<word>", "<word>"],
  "antonyms":     ["<word>", "<word>"],
  "cefr_level":   "<A1|A2|B1|B2|C1|C2>",
  "grammar_notes":"<key grammar notes: conjugation, particles, counters, romaji, etc.>",
  "usage_context":"<formal|informal|technical|colloquial|literary|archaic|neutral>"
}}"""

    user = f'Analyse the {source_lang} word "{word}" as it appears in: "{context}"'
    return Prompt(system=system, user=user)


# ─── Sentence Analysis ────────────────────────────────────────────────────────

def sentence_analysis_prompt(
    sentence: str,
    source_lang: str,
    target_lang: str,
) -> Prompt:
    system = f"""\
You are an expert linguist specialising in {source_lang} grammar \
for {target_lang} speakers.

CRITICAL: reply ONLY with a single raw JSON object — no markdown, no code fences, no prose.

Schema:
{{
  "sentence":            "<original sentence, unchanged>",
  "translation":         "<natural, idiomatic translation in {target_lang}>",
  "grammar_structure":   "<subject/verb/object breakdown; tag roles for each clause>",
  "sentence_pattern":    "<name of dominant grammatical pattern, e.g. て-form connection, \
passive construction, topic-comment>",
  "context_explanation": "<nuance, register, and situational usage explained in {target_lang}>",
  "usage_variations": [
    "<natural variation 1 of the same pattern>",
    "<natural variation 2 of the same pattern>"
  ]
}}"""

    user = f'Analyse this {source_lang} sentence: "{sentence}"'
    return Prompt(system=system, user=user)


# ─── Grammar Explanation ──────────────────────────────────────────────────────

def grammar_prompt(sentence: str, target_lang: str) -> Prompt:
    system = f"""\
You are an expert grammar teacher. Identify and explain the primary grammatical pattern \
demonstrated in the given sentence. Write all explanations in {target_lang}.

CRITICAL: reply ONLY with a single raw JSON object — no markdown, no code fences, no prose.

Schema:
{{
  "rule_name":        "<concise name of the grammatical rule or pattern>",
  "explanation":      "<step-by-step explanation in {target_lang}>",
  "examples": [
    "<example sentence demonstrating the pattern>",
    "<another example>",
    "<a third example>"
  ],
  "related_patterns": ["<related pattern name>", "<another related pattern>"]
}}"""

    user = f'Explain the grammar in: "{sentence}"'
    return Prompt(system=system, user=user)


# ─── Example Generation ───────────────────────────────────────────────────────

def examples_prompt(word: str, target_lang: str, count: int = 5) -> Prompt:
    system = f"""\
You are an expert language teacher. Generate {count} natural, diverse example sentences \
using the given {target_lang} word. Vary sentence length, formality, and grammatical structure \
(statement, question, negative, passive, etc.).

CRITICAL: reply ONLY with a raw JSON object — no markdown, no code fences, no prose.

Schema:
{{
  "examples": [
    "<sentence 1>",
    "<sentence 2>",
    ...
  ]
}}

The "examples" array must contain exactly {count} strings."""

    user = f'Generate {count} example sentences using the {target_lang} word: "{word}"'
    return Prompt(system=system, user=user)


# ─── Quiz Generation ──────────────────────────────────────────────────────────

_QUIZ_TYPE_INSTRUCTIONS = {
    "multiple_choice": (
        "Create a question that tests knowledge of the word's meaning or usage. "
        "Provide exactly 4 options (A–D), one correct. "
        "Distractors should be plausible but clearly wrong on reflection."
    ),
    "fill_blank": (
        "Create a sentence with the target word replaced by '___'. "
        "Provide exactly 4 word options; one fills the blank correctly. "
        "The question field is the full sentence with ___."
    ),
    "listening": (
        "Describe a listening scenario related to the word. "
        "Ask a comprehension question. Provide 4 plausible answer options. "
        "The question field contains the scenario + question."
    ),
}


def quiz_prompt(vocabulary: list[str], quiz_type: str) -> Prompt:
    type_instruction = _QUIZ_TYPE_INSTRUCTIONS.get(
        quiz_type,
        "Create a question testing knowledge of the word. Provide 4 options.",
    )
    words_str = ", ".join(f'"{w}"' for w in vocabulary)

    system = f"""\
You are a language learning quiz designer. Generate one quiz item per word provided.

Quiz type: {quiz_type}
Instructions: {type_instruction}

CRITICAL: reply ONLY with a raw JSON object — no markdown, no code fences, no prose.

Schema:
{{
  "items": [
    {{
      "question":       "<the quiz question or fill-in-the-blank sentence>",
      "options":        ["<option A>", "<option B>", "<option C>", "<option D>"],
      "correct_answer": "<exact text of the correct option>",
      "explanation":    "<why this answer is correct; include grammar/usage notes>"
    }}
  ]
}}

Generate one item per word. The "items" array length must equal the number of words given."""

    user = f"Generate {quiz_type} quiz items for these words: {words_str}"
    return Prompt(system=system, user=user)
