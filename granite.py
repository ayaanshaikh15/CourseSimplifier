"""
granite.py — IBM Granite AI client for CourseSimplifier.  # noqa

Responsibilities:
  - Load credentials from .env
  - Initialize ibm-watsonx-ai ModelInference
  - simplify_content()  → structured simplification dict
  - chat()              → multi-turn conversation with optional PDF context
  - is_configured()     → credential presence check for UI warnings

Model is read from WATSONX_MODEL_ID env var; falls back to ibm/granite-4-h-small.
"""

from __future__ import annotations
import os
import json
import re
from typing import List, Dict, Optional

import warnings
# Suppress ibm-watsonx-ai token-limit advisory warnings
from ibm_watsonx_ai.utils.warnings import WatsonxAPIWarning
warnings.filterwarnings("ignore", category=WatsonxAPIWarning)

from dotenv import load_dotenv

load_dotenv()

# ─────────────────────────────────────────────────────────────────────────────
# Level → system prompt instructions
# ─────────────────────────────────────────────────────────────────────────────
LEVEL_INSTRUCTIONS: Dict[str, str] = {
    "Beginner": (
        "Explain everything using very simple words, short sentences, and easy everyday examples. "
        "Avoid jargon. Write as if explaining to a 12-year-old who has never studied this topic."
    ),
    "Intermediate": (
        "Explain concepts clearly with moderate technical detail. "
        "Use examples and analogies where helpful. Assume the reader has basic subject knowledge."
    ),
    "Advanced": (
        "Use precise technical terminology and provide deeper, more nuanced explanations. "
        "Include relevant technical details, mechanisms, and relationships between concepts. "
        "Assume the reader is a university student or professional in the field."
    ),
}

# ─────────────────────────────────────────────────────────────────────────────
# Simplification prompt template
# ─────────────────────────────────────────────────────────────────────────────
SIMPLIFY_SYSTEM = """You are an expert educational assistant that helps students understand academic content.
{level_instruction}

When given academic text, you MUST respond with a valid JSON object (and nothing else) in exactly this format:
{{
  "explanation": "A clear, flowing paragraph that explains the main idea.",
  "key_points": ["Point 1", "Point 2", "Point 3", "Point 4", "Point 5"],
  "terms": {{"Term1": "Definition1", "Term2": "Definition2", "Term3": "Definition3"}},
  "examples": ["Example 1", "Example 2", "Example 3"]
}}

Rules:
- explanation: 2–4 sentences, plain prose, no bullet points
- key_points: 3–6 bullet-ready strings
- terms: 3–6 difficult/technical words with plain-language definitions
- examples: 2–4 real-world or relatable examples
- Return ONLY the JSON — no preamble, no markdown fences, no extra text
"""

SIMPLIFY_USER = """Please simplify the following academic content:

---
{text}
---

Respond with the JSON object only."""

# ─────────────────────────────────────────────────────────────────────────────
# Chat system prompt
# ─────────────────────────────────────────────────────────────────────────────
CHAT_SYSTEM = """You are Granite Learning Assistant, an expert AI tutor built into EduEase AI.
Your job is to help students understand their study material clearly and accurately.

{level_instruction}

{context_block}
Guidelines:
- Be helpful, accurate, and encouraging
- If the student asks about content from their document, refer to it specifically
- Keep responses concise but complete
- Use clear structure (short paragraphs, bullet points where appropriate)
- Never make up facts; say "I'm not sure" when uncertain
"""


# ─────────────────────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────────────────────
def is_configured() -> bool:
    """Return True if all required env vars are present."""
    return all([
        os.getenv("WATSONX_API_KEY"),
        os.getenv("WATSONX_PROJECT_ID"),
        os.getenv("WATSONX_URL"),
    ])


def _get_model():
    """Initialise and return a ModelInference instance."""
    from ibm_watsonx_ai import Credentials
    from ibm_watsonx_ai.foundation_models import ModelInference

    api_key    = os.getenv("WATSONX_API_KEY", "")
    project_id = os.getenv("WATSONX_PROJECT_ID", "")
    url        = os.getenv("WATSONX_URL", "https://eu-de.ml.cloud.ibm.com")
    model_id   = os.getenv("WATSONX_MODEL_ID", "ibm/granite-4-h-small")

    credentials = Credentials(url=url, api_key=api_key)
    model = ModelInference(
        model_id   = model_id,
        credentials= credentials,
        project_id = project_id,
    )
    return model


def simplify_content(text: str, level: str = "Beginner") -> dict:
    """
    Ask Granite to simplify the given academic text at the specified level.

    Returns a dict with keys: explanation, key_points, terms, examples.
    On failure, returns {"error": "<message>"}.
    """
    if not is_configured():
        return {"error": "IBM watsonx credentials are not configured. Please check your .env file."}

    if not text or not text.strip():
        return {"error": "No text provided for simplification."}

    level_instruction = LEVEL_INSTRUCTIONS.get(level, LEVEL_INSTRUCTIONS["Beginner"])
    system_prompt     = SIMPLIFY_SYSTEM.format(level_instruction=level_instruction)
    user_prompt       = SIMPLIFY_USER.format(text=text[:4000])  # hard cap for safety

    try:
        model    = _get_model()
        messages = [
            {"role": "system",  "content": system_prompt},
            {"role": "user",    "content": user_prompt},
        ]
        response = model.chat(
            messages   = messages,
            params     = {"temperature": 0.3},
        )
        raw   = _extract_content(response)
        usage = _extract_usage(response)
        result = _parse_simplification(raw)
        result["_usage"] = usage          # attach token counts to result dict
        return result

    except Exception as exc:
        return {"error": f"Granite API error: {exc}"}


def chat(
    messages: List[Dict[str, str]],
    pdf_context: str = "",
    level: str = "Beginner",
) -> tuple:
    """
    Multi-turn chat with the Granite model.

    Parameters
    ----------
    messages    : list of {"role": "user"|"assistant", "content": "..."}
                  The conversation history (most recent last).
    pdf_context : optional excerpt from the current PDF page shown to the user.
    level       : learning level string.

    Returns
    -------
    (str, dict) — the assistant's reply and a token usage dict.
                  On error, reply starts with "⚠️" and usage counts are zero.
    """
    _empty_usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
    if not is_configured():
        return "⚠️ IBM watsonx credentials are not configured. Please check your .env file.", _empty_usage

    level_instruction = LEVEL_INSTRUCTIONS.get(level, LEVEL_INSTRUCTIONS["Beginner"])

    context_block = ""
    if pdf_context and pdf_context.strip():
        excerpt = pdf_context.strip()[:2000]
        context_block = (
            f"The student is currently viewing this document excerpt:\n"
            f"---\n{excerpt}\n---\n\n"
        )

    system_prompt = CHAT_SYSTEM.format(
        level_instruction=level_instruction,
        context_block=context_block,
    )

    # Build the full message list for the API
    api_messages = [{"role": "system", "content": system_prompt}]
    for msg in messages:
        role = "assistant" if msg.get("role") == "ai" else msg.get("role", "user")
        api_messages.append({"role": role, "content": msg.get("content", "")})

    try:
        model    = _get_model()
        response = model.chat(
            messages = api_messages,
            params   = {"temperature": 0.5},
        )
        text  = _extract_content(response)
        usage = _extract_usage(response)
        return text, usage

    except Exception as exc:
        return f"⚠️ Granite API error: {exc}", {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}


# ─────────────────────────────────────────────────────────────────────────────
# Internal helpers
# ─────────────────────────────────────────────────────────────────────────────
def _extract_content(response) -> str:
    """Pull the assistant text out of an ibm-watsonx-ai chat response."""
    try:
        return response["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError):
        pass
    return str(response)


def _extract_usage(response) -> dict:
    """Extract token usage from an ibm-watsonx-ai chat response.
    Returns {"prompt_tokens": int, "completion_tokens": int, "total_tokens": int}.
    """
    try:
        u = response.get("usage", {})
        prompt     = int(u.get("prompt_tokens",     u.get("input_tokens",  0)))
        completion = int(u.get("completion_tokens", u.get("output_tokens", 0)))
        total      = int(u.get("total_tokens", prompt + completion))
        return {"prompt_tokens": prompt, "completion_tokens": completion, "total_tokens": total}
    except Exception:
        return {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}


def _parse_simplification(raw: str) -> dict:
    """
    Parse the JSON block Granite returns for simplification requests.
    Falls back to a plain-text explanation if JSON parsing fails.
    """
    # Strip markdown code fences if present
    cleaned = re.sub(r"^```(?:json)?\s*", "", raw.strip(), flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned.strip())

    # Try direct JSON parse
    try:
        data = json.loads(cleaned)
        # Normalise: ensure all expected keys exist
        return {
            "explanation": str(data.get("explanation", "")),
            "key_points":  list(data.get("key_points", [])),
            "terms":       dict(data.get("terms", {})),
            "examples":    list(data.get("examples", [])),
        }
    except (json.JSONDecodeError, ValueError):
        pass

    # Try to find a JSON object anywhere in the response
    match = re.search(r"\{[\s\S]*\}", cleaned)
    if match:
        try:
            data = json.loads(match.group())
            return {
                "explanation": str(data.get("explanation", "")),
                "key_points":  list(data.get("key_points", [])),
                "terms":       dict(data.get("terms", {})),
                "examples":    list(data.get("examples", [])),
            }
        except (json.JSONDecodeError, ValueError):
            pass

    # Final fallback: return raw text as explanation
    return {
        "explanation": raw,
        "key_points":  [],
        "terms":       {},
        "examples":    [],
    }
