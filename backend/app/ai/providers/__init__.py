"""Shared utilities for all AI provider implementations."""

from __future__ import annotations

import json
import re


def parse_llm_json(text: str) -> dict | list:
    """Extract and parse JSON from an LLM response.

    Strips markdown code fences if present, then parses JSON.
    Raises json.JSONDecodeError on invalid JSON.
    """
    text = text.strip()
    # Strip opening fence  ```json  or  ```
    text = re.sub(r"^```(?:json)?\s*\n?", "", text, flags=re.IGNORECASE)
    # Strip closing fence
    text = re.sub(r"\n?```\s*$", "", text)
    return json.loads(text.strip())
