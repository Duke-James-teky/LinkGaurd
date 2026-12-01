"""AI-assisted question generation (admin only).

Generated questions are always stored as PENDING_REVIEW. Nothing is published
automatically, and the service never invents usage statistics.
"""
from __future__ import annotations

import json
from typing import Any

import httpx

from app.core.config import settings
from app.core.errors import ServiceUnavailableError
from app.core.logging import get_logger
from app.services.question_bank_service import (
    ConflictError,
    ValidationAppError,
    create_question,
    find_duplicates,
    normalize_text,
)

logger = get_logger(__name__)

SYSTEM_PROMPT = (
    "You write accurate, non-alarmist cybersecurity awareness quiz questions. "
    "Every question must have exactly one or more defensible correct answers, a concise "
    "explanation, and avoid brand-specific claims that could change. "
    "Return JSON only."
)


def _prompt(category: str, difficulty: str, question_type: str, count: int, topic: str | None, subcategory: str | None) -> str:
    return (
        f"Create {count} {difficulty}-level multiple-choice questions for the category '{category}'"
        + (f", subcategory '{subcategory}'" if subcategory else "")
        + (f", topic '{topic}'" if topic else "")
        + f". Question type: {question_type}.\n"
        "Return JSON of the form:\n"
        '{"questions":[{"text":"...","question_type":"single|multi|true_false",'
        '"difficulty":"beginner|intermediate|advanced","explanation":"...","hint":"...",'
        '"options":[{"text":"...","is_correct":true}],"tags":["..."]}]}\n'
        "Rules: 4 options for single/multi (2 for true_false); exactly one correct option for "
        "single and true_false; at least two correct for multi; no duplicate options; no "
        "mentions of specific real victims or incidents; explanation at least one sentence."
    )


async def _call_model(prompt: str) -> tuple[list[dict], str]:
    if not settings.openai_api_key:
        raise ServiceUnavailableError(
            "AI question generation is not configured on this server. Add OPENAI_API_KEY in the "
            "backend environment (Sites → Secrets in production) to enable it. You can still write "
            "questions manually or import them from a CSV template.",
            code="ai_not_configured",
        )

    payload = {
        "model": settings.openai_model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.4,
        "response_format": {"type": "json_object"},
    }
    try:
        async with httpx.AsyncClient(
            base_url=settings.openai_base_url.rstrip("/"),
            timeout=httpx.Timeout(60.0),
            trust_env=False,
            headers={"Authorization": f"Bearer {settings.openai_api_key}"},
        ) as client:
            response = await client.post("/chat/completions", json=payload)
    except httpx.TimeoutException as exc:
        raise ServiceUnavailableError(
            "The AI provider timed out. Try again with fewer questions.", code="ai_timeout"
        ) from exc
    except httpx.HTTPError as exc:
        logger.warning("AI provider unreachable: %s", exc)
        raise ServiceUnavailableError("The AI provider could not be reached.", code="ai_unreachable") from exc

    if response.status_code == 401:
        raise ServiceUnavailableError("The AI provider rejected the API key.", code="ai_unauthorized")
    if response.status_code == 429:
        raise ServiceUnavailableError("The AI provider rate limit was reached. Try again later.", code="ai_rate_limited")
    if response.status_code >= 400:
        logger.warning("AI provider error %s: %s", response.status_code, response.text[:300])
        raise ServiceUnavailableError("The AI provider returned an error.", code="ai_error")

    try:
        content = response.json()["choices"][0]["message"]["content"]
        data = json.loads(content)
    except (KeyError, IndexError, ValueError, TypeError) as exc:
        raise ServiceUnavailableError("The AI response could not be parsed.", code="ai_invalid_response") from exc
    questions = data.get("questions") if isinstance(data, dict) else None
    if not isinstance(questions, list):
        raise ServiceUnavailableError("The AI response did not contain questions.", code="ai_invalid_response")
    return questions, settings.openai_model


def _normalise(raw: dict[str, Any], *, category: str, difficulty: str, question_type: str) -> dict | None:
    text = str(raw.get("text") or raw.get("question") or "").strip()
    options_raw = raw.get("options")
    if not text or not isinstance(options_raw, list):
        return None
    options = []
    for option in options_raw[:8]:
        if isinstance(option, dict):
            option_text = str(option.get("text") or "").strip()
            is_correct = bool(option.get("is_correct"))
        else:
            option_text = str(option).strip()
            is_correct = False
        if option_text:
            options.append({"text": option_text, "is_correct": is_correct})
    if not any(option["is_correct"] for option in options):
        return None
    return {
        "text": text,
        "question_type": str(raw.get("question_type") or question_type),
        "difficulty": str(raw.get("difficulty") or difficulty),
        "explanation": str(raw.get("explanation") or "").strip(),
        "hint": (str(raw.get("hint")).strip() if raw.get("hint") else None),
        "options": options,
        "tags": [str(tag).strip().lower() for tag in (raw.get("tags") or []) if str(tag).strip()][:10],
    }


async def generate_questions(
    db,
    *,
    actor,
    category: str,
    difficulty: str,
    question_type: str,
    count: int,
    require_explanation: bool,
    require_hint: bool,
    topic: str | None = None,
    subcategory: str | None = None,
) -> dict:
    if not settings.ai_question_generation_enabled:
        raise ServiceUnavailableError(
            "AI question generation is disabled by an administrator.", code="ai_disabled"
        )
    raw_questions, model = await _call_model(
        _prompt(category, difficulty, question_type, count, topic, subcategory)
    )

    saved = 0
    skipped_duplicates = 0
    invalid = 0
    created: list[dict] = []
    existing_texts: list[str] = []

    for raw in raw_questions[:count]:
        if not isinstance(raw, dict):
            invalid += 1
            continue
        candidate = _normalise(
            raw, category=category, difficulty=difficulty, question_type=question_type
        )
        if candidate is None:
            invalid += 1
            continue
        if require_explanation and len(candidate["explanation"]) < 10:
            invalid += 1
            continue
        if require_hint and not candidate["hint"]:
            invalid += 1
            continue
        normalised = normalize_text(candidate["text"])
        if any(normalised == normalize_text(item) for item in existing_texts):
            skipped_duplicates += 1
            continue
        duplicates = find_duplicates(db, text=candidate["text"])
        if duplicates:
            skipped_duplicates += 1
            continue
        try:
            question = create_question(
                db,
                actor=actor,
                category_slug=category,
                text=candidate["text"],
                options=candidate["options"],
                question_type=candidate["question_type"],
                difficulty=candidate["difficulty"],
                explanation=candidate["explanation"],
                hint=candidate["hint"],
                tags=candidate["tags"],
                source=f"AI assisted ({model}) — reviewed by a human before publication",
                subcategory=subcategory,
                topic=topic,
                status="PENDING_REVIEW",
                origin="ai",
                allow_duplicate=True,
            )
            saved += 1
            existing_texts.append(candidate["text"])
            created.append({"id": question.id, "text": question.text, "status": question.status})
        except (ConflictError, ValidationAppError) as exc:
            logger.info("AI question skipped: %s", exc.message)
            invalid += 1

    message = (
        f"Saved {saved} question(s) as pending review. "
        f"{skipped_duplicates} duplicate(s) and {invalid} invalid item(s) were skipped. "
        "Nothing is published until an administrator reviews it."
    )
    return {
        "generated": len(raw_questions),
        "saved": saved,
        "skipped_duplicates": skipped_duplicates,
        "questions": created,
        "model": model,
        "message": message,
    }
