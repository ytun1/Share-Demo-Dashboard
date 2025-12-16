"""
OpenRouter helper for translating natural language questions into SQL.

This module is intentionally dependency-light (standard library only) so the
Streamlit app can run without extra installs.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

OPENROUTER_CHAT_COMPLETIONS_URL = "https://openrouter.ai/api/v1/chat/completions"

DEFAULT_MODEL_ID = "google/gemini-2.5-flash"

# Curated (top 5) text/NL reasoning models for text-to-SQL tasks via OpenRouter.
RECOMMENDED_MODELS: List[Dict[str, str]] = [
    {"label": "Google Gemini 2.5 Flash (default)", "id": "google/gemini-2.5-flash"},
    {"label": "Google Gemini 2.5 Pro", "id": "google/gemini-2.5-pro"},
    {"label": "Anthropic Claude 3.5 Sonnet", "id": "anthropic/claude-3.5-sonnet"},
    {"label": "OpenAI GPT-4o", "id": "openai/gpt-4o"},
    {"label": "OpenAI GPT-4o-mini", "id": "openai/gpt-4o-mini"},
]


class OpenRouterError(RuntimeError):
    pass


@dataclass(frozen=True)
class ChatMessage:
    role: str
    content: str

    def to_dict(self) -> Dict[str, str]:
        return {"role": self.role, "content": self.content}


@lru_cache(maxsize=1)
def load_schema_guide_md(path: str = "docs/DATABASE_SCHEMA_GUIDE.md") -> str:
    try:
        return Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        return ""


def _strip_code_fences(text: str) -> str:
    stripped = text.strip()
    if stripped.startswith("```"):
        # Remove opening fence line.
        stripped = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", stripped)
        # Remove closing fence.
        stripped = re.sub(r"\s*```$", "", stripped)
    return stripped.strip()


def build_text_to_sql_system_prompt(
    schema_guide_md: str,
    *,
    location_id: str,
    start_date: str,
    end_date: str,
) -> str:
    snapshot_date = end_date
    return "\n".join(
        [
            "You convert English questions into BigQuery Standard SQL for a restaurant analytics dataset.",
            "",
            "Output rules:",
            "- Return ONLY SQL (no Markdown, no explanation).",
            "- Read-only: SELECT or WITH ... SELECT only. No INSERT/UPDATE/DELETE/MERGE/DDL.",
            "- Use only the tables/columns in the schema below.",
            "- Use unqualified table names only (no project.dataset prefixes).",
            "",
            "Filtering rules (apply unless the question explicitly asks otherwise):",
            "- If a table has location_id, filter with: location_id = @location_id",
            "- Date-range tables (orders, order_items, payments, time_entries): business_date BETWEEN @start_date AND @end_date",
            "- Reviews: review_date BETWEEN @start_date AND @end_date",
            "- Inventory: snapshot_date = @snapshot_date (use the provided snapshot date)",
            "",
            "Date format:",
            "- business_date/review_date/snapshot_date are STRING in YYYYMMDD; lexical BETWEEN works.",
            "",
            "Available parameters (use these exact names):",
            f"- @location_id (STRING) = {location_id}",
            f"- @start_date (STRING) = {start_date}",
            f"- @end_date (STRING) = {end_date}",
            f"- @snapshot_date (STRING) = {snapshot_date}",
            "",
            "Schema guide:",
            schema_guide_md or "(Schema guide file not found; use table/column names provided in the question context.)",
        ]
    ).strip()


def _validate_sql_is_safe(sql: str) -> None:
    normalized = re.sub(r"\s+", " ", sql.strip()).lower()

    if ";" in normalized:
        raise OpenRouterError("SQL must be a single statement (no semicolons).")

    if not re.match(r"^(with|select)\b", normalized):
        raise OpenRouterError("SQL must start with SELECT or WITH.")

    disallowed = [
        "insert",
        "update",
        "delete",
        "merge",
        "create",
        "alter",
        "drop",
        "truncate",
        "grant",
        "revoke",
        "call",
        "execute",
    ]
    if any(re.search(rf"\b{kw}\b", normalized) for kw in disallowed):
        raise OpenRouterError("Only read-only SELECT queries are allowed.")


def openrouter_chat_completion(
    *,
    api_key: str,
    model_id: str,
    messages: List[ChatMessage],
    temperature: float = 0.0,
    max_tokens: int = 700,
    timeout_s: int = 60,
    app_title: str = "DoughZone Analytics Dashboard",
    referrer: str = "http://localhost:8501",
) -> str:
    payload: Dict[str, Any] = {
        "model": model_id,
        "messages": [m.to_dict() for m in messages],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        # Optional but helpful for OpenRouter analytics/attribution
        "HTTP-Referer": referrer,
        "X-Title": app_title,
    }

    req = Request(
        OPENROUTER_CHAT_COMPLETIONS_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )

    try:
        with urlopen(req, timeout=timeout_s) as resp:
            raw = resp.read().decode("utf-8")
    except HTTPError as e:
        detail = e.read().decode("utf-8") if hasattr(e, "read") else str(e)
        raise OpenRouterError(f"OpenRouter HTTP error: {e.code} {e.reason} - {detail}") from e
    except URLError as e:
        raise OpenRouterError(f"OpenRouter connection error: {e.reason}") from e

    try:
        data = json.loads(raw)
        return data["choices"][0]["message"]["content"]
    except Exception as e:
        raise OpenRouterError(f"Unexpected OpenRouter response: {raw[:400]}") from e


def generate_sql_via_openrouter(
    *,
    api_key: str,
    model_id: str,
    question: str,
    location_id: str,
    start_date: str,
    end_date: str,
    schema_guide_md: Optional[str] = None,
) -> str:
    schema_text = schema_guide_md if schema_guide_md is not None else load_schema_guide_md()
    system_prompt = build_text_to_sql_system_prompt(
        schema_text,
        location_id=location_id,
        start_date=start_date,
        end_date=end_date,
    )

    content = openrouter_chat_completion(
        api_key=api_key,
        model_id=model_id or DEFAULT_MODEL_ID,
        messages=[
            ChatMessage(role="system", content=system_prompt),
            ChatMessage(role="user", content=question.strip()),
        ],
        temperature=0.0,
        max_tokens=700,
    )

    sql = _strip_code_fences(content)
    _validate_sql_is_safe(sql)
    return sql

