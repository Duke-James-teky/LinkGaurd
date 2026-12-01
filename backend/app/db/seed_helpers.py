"""Compact builders for seed content."""
from __future__ import annotations


def article(
    category: str,
    title: str,
    summary: str,
    content: str,
    *,
    difficulty: str = "beginner",
    minutes: int = 5,
    signs: tuple[str, ...] = (),
    tips: tuple[str, ...] = (),
    takeaways: tuple[str, ...] = (),
    examples: tuple[str, ...] = (),
) -> dict:
    return {
        "category": category,
        "slug": category,
        "title": title,
        "summary": summary,
        "content": content.strip(),
        "difficulty": difficulty,
        "reading_minutes": minutes,
        "warning_signs": list(signs),
        "prevention_tips": list(tips),
        "key_takeaways": list(takeaways),
        "examples": list(examples),
    }


def question(
    category: str,
    text: str,
    options: tuple[str, ...],
    explanation: str,
    hint: str,
    *,
    difficulty: str = "beginner",
    qtype: str = "single",
    tags: tuple[str, ...] = (),
) -> dict:
    """Options prefixed with '*' are the correct answers."""
    parsed = []
    for option in options:
        correct = option.startswith("*")
        parsed.append({"text": option.lstrip("*").strip(), "is_correct": correct})
    return {
        "category": category,
        "text": text,
        "options": parsed,
        "explanation": explanation,
        "hint": hint,
        "difficulty": difficulty,
        "question_type": qtype,
        "tags": list(tags) or [category],
    }
