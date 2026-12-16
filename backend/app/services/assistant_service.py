"""LinkGuard Assistant: OpenAI Responses (preferred) and legacy Gemini provider.

Design:
- The frontend never sees a provider key. Only this backend calls the model.
- The scanner stays authoritative. The model receives a redacted, structured
  summary of a scan and explains it; it never produces a verdict.
- History is bounded and coalesced into alternating turns.
- Provider failures map to clear, honest errors. There is no static answer
  substituted for a failed model call.
"""
from __future__ import annotations

import contextlib
from dataclasses import dataclass, field
from urllib.parse import urlparse

import httpx

from app.core.config import settings
from app.core.errors import ServiceUnavailableError, ValidationAppError
from app.core.logging import get_logger
from app.services.assistant_knowledge import (
    ALLOWED_ROUTES,
    build_system_prompt,
    retrieve_context,
)
from app.services.scan_service import get_scan_for_user, scan_detail

logger = get_logger(__name__)

MAX_REPLY_TOKENS = 1200


@dataclass
class ProviderReply:
    """One model answer plus any sources the provider grounded it in."""

    text: str
    sources: list[dict] = field(default_factory=list)


def _source_from_chunk(chunk: dict, index: int) -> dict | None:
    web = chunk.get("web") or {}
    url = str(web.get("uri") or "").strip()
    if not url.startswith(("http://", "https://")):
        return None
    title = str(web.get("title") or "").strip() or urlparse(url).netloc
    return {"index": index, "title": title[:200], "url": url[:1000], "domain": urlparse(url).netloc or None}


def _extract_sources(candidate: dict) -> list[dict]:
    """Convert Gemini grounding metadata into de-duplicated clickable sources."""
    metadata = candidate.get("groundingMetadata") or {}
    sources: list[dict] = []
    seen: set[str] = set()
    for chunk in metadata.get("groundingChunks") or []:
        source = _source_from_chunk(chunk, len(sources) + 1)
        if source is None or source["url"] in seen:
            continue
        seen.add(source["url"])
        sources.append(source)
        if len(sources) >= 6:
            break
    return sources


def _scan_context(db, user, scan_id: str | None) -> dict | None:
    """Minimum, redacted scan facts. Never the full URL or query string."""
    if not scan_id:
        return None
    scan = get_scan_for_user(db, scan_id, user)
    detail = scan_detail(scan)
    technical = detail.get("technical") or {}
    findings = [
        {
            "severity": item.get("severity"),
            "title": item.get("title"),
            "recommendation": item.get("recommendation"),
        }
        for item in (detail.get("findings") or [])[:8]
    ]
    return {
        "domain": detail.get("domain"),
        "risk_score": detail.get("risk_score"),
        "risk_band": detail.get("risk_band"),
        "verdict": detail.get("verdict"),
        "verdict_label": detail.get("verdict_label"),
        "summary": detail.get("summary"),
        "status": detail.get("status"),
        "findings": findings,
        "checks_performed": [str(item) for item in (detail.get("checks_performed") or [])][:12],
        "unavailable_checks": [str(item) for item in (detail.get("unavailable_checks") or [])][:12],
        "tls_issuer": (technical.get("tls") or {}).get("issuer"),
        "domain_age_days": (technical.get("rdap") or {}).get("age_days"),
        "redirect_count": (technical.get("http") or {}).get("redirect_count"),
    }


def _scan_prompt(context: dict) -> str:
    lines = [
        "<scan_result source=\"linkguard_engine\" authoritative=\"true\">",
        f"domain: {context['domain']}",
        f"risk_score: {context['risk_score']}/100 ({context['risk_band']})",
        f"verdict: {context['verdict_label']} [{context['verdict']}]",
        f"scan_status: {context['status']}",
        f"engine_summary: {context['summary']}",
    ]
    if context["findings"]:
        lines.append("findings:")
        for item in context["findings"]:
            lines.append(f"  - {item['severity']}: {item['title']}")
    if context["unavailable_checks"]:
        lines.append("checks_unavailable: " + ", ".join(context["unavailable_checks"]))
    if context["tls_issuer"]:
        lines.append(f"tls_issuer: {context['tls_issuer']}")
    if context["domain_age_days"] is not None:
        lines.append(f"domain_age_days: {context['domain_age_days']}")
    if context["redirect_count"] is not None:
        lines.append(f"redirect_count: {context['redirect_count']}")
    lines.append("</scan_result>")
    return "\n".join(lines)


def _history_messages(history: list[dict], latest_user: str) -> list[dict]:
    """Bounded history, coalesced so roles alternate (user -> model -> user)."""
    cleaned: list[dict] = []
    for item in history[-settings.ai_assistant_max_history :]:
        role = item.get("role")
        content = (item.get("content") or "").strip()
        if role not in ("user", "assistant") or not content:
            continue
        if cleaned and cleaned[-1]["role"] == role:
            cleaned[-1]["content"] = f"{cleaned[-1]['content']}\n\n{content[:1500]}"
        else:
            cleaned.append({"role": role, "content": content[:1500]})
    # The newest user turn is appended separately, so drop a trailing user turn
    # from history to avoid two user turns in a row.
    while cleaned and cleaned[-1]["role"] == "user":
        cleaned.pop()
    if latest_user:
        cleaned.append({"role": "user", "content": latest_user})
    return cleaned


def _provider_error(status_code: int) -> ServiceUnavailableError:
    """Map an HTTP status to a user-facing, honest message. Never includes a key."""
    if status_code == 429:
        return ServiceUnavailableError(
            "The AI provider has reached its current usage or rate limit. Please try again later. "
            "The Learn Center and the rest of LinkGuard remain available.",
            code="ai_quota_exhausted",
        )
    if status_code in (401, 403):
        return ServiceUnavailableError(
            "The AI provider rejected the server's credentials. An administrator must check "
            "the private provider configuration.",
            code="ai_configuration_error",
        )
    if status_code == 404:
        return ServiceUnavailableError(
            "The configured AI model is not available to this project. An administrator must "
            "check the selected model and project access.",
            code="ai_model_unavailable",
        )
    if status_code == 400:
        return ServiceUnavailableError(
            "The AI provider rejected the request. An administrator must check the provider "
            "settings.",
            code="ai_configuration_error",
        )
    if status_code in (500, 502, 503, 504):
        return ServiceUnavailableError(
            "The AI provider is temporarily unavailable. Please try again in a moment.",
            code="ai_provider_unavailable",
        )
    return ServiceUnavailableError(
        "The AI provider returned an error. Please try again.", code="ai_provider_error"
    )


def _gemini(
    messages: list[dict], *, system_prompt: str | None = None, grounding: bool = False
) -> ProviderReply:
    contents = [
        {
            "role": "model" if item["role"] == "assistant" else "user",
            "parts": [{"text": item["content"]}],
        }
        for item in messages
    ]
    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt or build_system_prompt()}]},
        "contents": contents,
        "generationConfig": {
            "temperature": 0.55,
            "maxOutputTokens": MAX_REPLY_TOKENS,
            "topP": 0.95,
        },
        # Explicitly enable adjustable safety classifiers. Google's core
        # protections, including child-safety protections, remain active too.
        "safetySettings": [
            {
                "category": "HARM_CATEGORY_HARASSMENT",
                "threshold": "BLOCK_MEDIUM_AND_ABOVE",
            },
            {
                "category": "HARM_CATEGORY_HATE_SPEECH",
                "threshold": "BLOCK_MEDIUM_AND_ABOVE",
            },
            {
                "category": "HARM_CATEGORY_SEXUALLY_EXPLICIT",
                "threshold": "BLOCK_LOW_AND_ABOVE",
            },
            {
                "category": "HARM_CATEGORY_DANGEROUS_CONTENT",
                "threshold": "BLOCK_LOW_AND_ABOVE",
            },
        ],
    }
    if grounding:
        # Google Search grounding. Only enabled when the owner approves the cost
        # and provider eligibility; the default is off.
        payload["tools"] = [{"google_search": {}}]
    url = f"{settings.gemini_base_url.rstrip('/')}/models/{settings.gemini_model}:generateContent"
    try:
        with httpx.Client(timeout=settings.ai_assistant_timeout_seconds, trust_env=False) as client:
            response = client.post(
                url,
                json=payload,
                headers={
                    "x-goog-api-key": settings.gemini_api_key,
                    "Content-Type": "application/json",
                },
            )
    except httpx.TimeoutException as exc:
        raise ServiceUnavailableError(
            "The AI provider took too long to answer. Please try again.", code="ai_timeout"
        ) from exc
    except httpx.HTTPError as exc:
        logger.warning("Gemini request failed: %s", type(exc).__name__)
        raise ServiceUnavailableError(
            "The AI provider could not be reached. Please try again.", code="ai_unreachable"
        ) from exc

    if response.status_code >= 400:
        provider_status = ""
        with contextlib.suppress(ValueError, AttributeError):
            provider_status = str((response.json().get("error") or {}).get("status") or "")
        logger.warning(
            "Gemini request failed (status=%s provider_status=%s)", response.status_code, provider_status
        )
        raise _provider_error(response.status_code)

    try:
        data = response.json()
        candidate = data["candidates"][0]
        parts = candidate["content"]["parts"]
        text = "".join(
            part.get("text", "") for part in parts if isinstance(part, dict)
        ).strip()
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        logger.warning("Gemini response could not be parsed: %s", type(exc).__name__)
        raise ServiceUnavailableError(
            "The AI provider returned an answer LinkGuard could not read. Please try again.",
            code="ai_invalid_response",
        ) from exc

    usage = data.get("usageMetadata") or {}
    if usage:
        logger.debug(
            "Gemini usage: prompt=%s output=%s", usage.get("promptTokenCount"), usage.get("candidatesTokenCount")
        )
    if candidate.get("finishReason") in ("SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST"):
        raise ServiceUnavailableError(
            "The AI provider declined to answer that request. Try rewording it as a defensive "
            "security question.",
            code="ai_blocked",
        )
    if not text:
        raise ServiceUnavailableError(
            "The AI provider returned an empty answer. Please try again.", code="ai_empty_response"
        )
    return ProviderReply(text=text, sources=_extract_sources(candidate))


def _openai(messages: list[dict], *, system_prompt: str | None = None) -> ProviderReply:
    """Call the OpenAI Responses API with input/output moderation enabled.

    Responses are deliberately not stored by this application. This request-level
    setting does not itself provide Zero Data Retention or override the provider's
    abuse-monitoring retention policies.
    """
    input_items = [
        {
            "role": item["role"],
            "content": [{"type": "input_text", "text": item["content"]}],
        }
        for item in messages
    ]
    payload = {
        "model": settings.openai_assistant_model,
        "instructions": system_prompt or build_system_prompt(),
        "input": input_items,
        "reasoning": {"effort": "medium"},
        "max_output_tokens": MAX_REPLY_TOKENS,
        "store": False,
        "moderation": {
            "model": settings.openai_moderation_model,
            "policy": {
                "input": {"mode": "block"},
                "output": {"mode": "block"},
            },
        },
    }
    try:
        with httpx.Client(
            base_url=settings.openai_base_url.rstrip("/"),
            timeout=settings.ai_assistant_timeout_seconds,
            trust_env=False,
            headers={
                "Authorization": f"Bearer {settings.openai_api_key}",
                "Content-Type": "application/json",
            },
        ) as client:
            response = client.post("/responses", json=payload)
    except httpx.TimeoutException as exc:
        raise ServiceUnavailableError(
            "The AI provider took too long to answer. Please try again.", code="ai_timeout"
        ) from exc
    except httpx.HTTPError as exc:
        logger.warning("OpenAI Responses request failed: %s", type(exc).__name__)
        raise ServiceUnavailableError(
            "The AI provider could not be reached. Please try again.", code="ai_unreachable"
        ) from exc

    if response.status_code >= 400:
        logger.warning("OpenAI Responses request failed (status=%s)", response.status_code)
        raise _provider_error(response.status_code)

    try:
        data = response.json()
        text = str(data.get("output_text") or "").strip()
        if not text:
            chunks: list[str] = []
            for item in data.get("output") or []:
                if item.get("type") != "message" or item.get("role") != "assistant":
                    continue
                for part in item.get("content") or []:
                    if part.get("type") in ("output_text", "text"):
                        chunks.append(str(part.get("text") or ""))
            text = "".join(chunks).strip()
    except (AttributeError, KeyError, IndexError, TypeError, ValueError) as exc:
        logger.warning("OpenAI Responses payload could not be parsed: %s", type(exc).__name__)
        raise ServiceUnavailableError(
            "The AI provider returned an answer LinkGuard could not read.",
            code="ai_invalid_response",
        ) from exc
    if not text:
        raise ServiceUnavailableError(
            "The AI provider returned an empty answer. Please try again.",
            code="ai_empty_response",
        )
    return ProviderReply(text=text)

def _detect_actions(reply: str) -> list[dict]:
    found: list[dict] = []
    lowered = reply.lower()
    for name, path in ALLOWED_ROUTES.items():
        if path in reply or name.lower() in lowered:
            found.append({"label": name, "path": path})
        if len(found) >= 3:
            break
    return found


def _related_lessons(db, message: str, *, enabled: bool) -> list[dict]:
    """Only attach lessons when the question is about security or LinkGuard.

    A general question (for example about photosynthesis) must get a normal
    answer, not a LinkGuard lesson attached to it.
    """
    if not enabled:
        return []
    from app.services.education_service import list_articles

    items, _ = list_articles(db, search=None, page=1, page_size=6)
    needle = message.lower()
    ranked = sorted(
        items,
        key=lambda item: sum(
            1
            for word in (item["title"] + " " + item["summary"]).lower().split()
            if len(word) > 4 and word.strip(".,:;()") in needle
        ),
        reverse=True,
    )
    relevant = [item for item in ranked if item["title"] and _lesson_score(item, message) >= 4]
    return [
        {"title": item["title"], "slug": item["slug"], "category": item["category_name"]}
        for item in relevant[:3]
    ]


def _lesson_score(item: dict, message: str) -> int:
    needle = message.lower()
    words = (item["title"] + " " + item["summary"]).lower().split()
    return sum(1 for word in words if len(word) > 4 and word.strip(".,:;()") in needle)


def chat(db, user, *, message: str, history: list[dict], scan_id: str | None) -> dict:
    message = (message or "").strip()
    if not message:
        raise ValidationAppError("Type a question first.", code="message_required")
    if len(message) > settings.ai_assistant_max_input_chars:
        raise ValidationAppError(
            f"Please shorten your question to {settings.ai_assistant_max_input_chars} characters.",
            code="message_too_long",
        )
    if not settings.ai_assistant_enabled:
        raise ServiceUnavailableError(
            "The LinkGuard Assistant is switched off by an administrator.", code="assistant_disabled"
        )

    provider = settings.ai_provider_name
    if provider == "none":
        # Never substitute a canned answer for a model response. Be explicit,
        # and never let a blocked provider look like a broken configuration.
        if not settings.ai_provider_allowed and (
            settings.gemini_api_key.strip() or settings.openai_api_key.strip()
        ):
            raise ServiceUnavailableError(
                "The LinkGuard Assistant is paused while the AI provider's terms are reviewed "
                "for LinkGuard's audience. No request was sent to any provider. The Learn "
                "Center, the scanner and the rest of LinkGuard still work.",
                code="ai_provider_under_review",
            )
        raise ServiceUnavailableError(
            "The AI assistant is temporarily unavailable because the AI provider is not "
            "configured on this server. The Learn Center and the rest of LinkGuard still work.",
            code="ai_not_configured",
        )

    context = _scan_context(db, user, scan_id)
    user_content = message if context is None else f"{message}\n\n{_scan_prompt(context)}"
    messages = _history_messages(history, user_content)

    # Retrieval only enriches the prompt; it never decides whether a question may
    # be answered. Unrelated questions receive no LinkGuard reference at all.
    retrieval = retrieve_context(message, has_scan=context is not None)
    system_prompt = build_system_prompt(retrieval) + (
        "\n\nAge-appropriate safety: LinkGuard may be used by children and teenagers. "
        "Use clear, age-appropriate language. Do not request a child's personal contact "
        "details, exact location, passwords, verification codes, or private school records. "
        "Do not provide instructions for self-harm, dangerous substances, violence, sexual "
        "content, or illegal access. For serious personal safety concerns, encourage the "
        "user to speak with a trusted adult or appropriate local professional."
    )
    grounding = bool(
        provider == "gemini" and settings.ai_grounding_enabled and settings.ai_provider_allowed
    )

    if provider == "gemini":
        reply = _gemini(messages, system_prompt=system_prompt, grounding=grounding)
    else:
        reply = _openai(messages, system_prompt=system_prompt)

    model = settings.gemini_model if provider == "gemini" else settings.openai_assistant_model
    attach_lessons = bool(retrieval["product_related"] or retrieval["security_related"])
    return {
        "reply": reply.text,
        "ai_generated": True,
        "mode": "ai",
        "provider": provider,
        "model": model,
        "scan": context,
        "actions": _detect_actions(reply.text),
        "related_lessons": _related_lessons(db, message, enabled=attach_lessons),
        "sources": reply.sources,
        "research_used": bool(reply.sources),
        "knowledge_topics": retrieval["topics"],
    }


def status_payload() -> dict:
    provider = settings.ai_provider_name
    notice = ""
    if provider == "none" and not settings.ai_provider_allowed:
        notice = (
            "The AI provider is paused while its terms are reviewed for LinkGuard's audience. "
            "No request is sent to the provider."
        )
    return {
        "enabled": settings.ai_assistant_enabled,
        "available": provider != "none",
        "provider": provider,
        "model": (
            settings.gemini_model
            if provider == "gemini"
            else settings.openai_assistant_model if provider == "openai" else None
        ),
        "max_input_chars": settings.ai_assistant_max_input_chars,
        "provider_allowed": settings.ai_provider_allowed,
        "image_generation_enabled": bool(
            provider == "openai" and settings.ai_image_generation_enabled
        ),
        "vision_enabled": False,
        "research_enabled": bool(provider == "gemini" and settings.ai_grounding_enabled),
        "research_note": (
            "Answers come from the model's built-in knowledge; no live web search is used."
            if not (provider == "gemini" and settings.ai_grounding_enabled)
            else "Live web research is enabled. Sources are cited."
        ),
        "notice": notice,
    }
