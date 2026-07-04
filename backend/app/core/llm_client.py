"""Thin wrapper around the Groq client so callers don't touch the SDK
directly. Centralizes model name, JSON-mode setup, and API key handling.
"""

import json
import os
from functools import lru_cache
from typing import Optional

MODEL_NAME = "llama-3.3-70b-versatile"


@lru_cache(maxsize=1)
def _get_client():
    from groq import Groq

    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GROQ_API_KEY is not set. Copy backend/.env.example to backend/.env "
            "and add your key from console.groq.com."
        )
    return Groq(api_key=api_key)


def call_json(
    system_prompt: str,
    user_prompt: str,
    temperature: float,
    max_tokens: int = 400,
) -> dict:
    """Call Groq with JSON-mode structured output. Returns the parsed dict.
    Raises on API failure or unparseable output — callers decide fallback
    behavior (e.g. a template-based phrasing fallback).
    """
    client = _get_client()
    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=temperature,
        max_tokens=max_tokens,
        response_format={"type": "json_object"},
    )
    content = response.choices[0].message.content
    return json.loads(content)
