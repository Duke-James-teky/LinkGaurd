"""HTTP middleware: security headers, CSRF protection and request metrics."""
from __future__ import annotations

import hmac
import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.config import settings
from app.core.metrics import metrics
from app.core.security import ACCESS_COOKIE, CSRF_COOKIE, CSRF_HEADER, REFRESH_COOKIE

UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
CSRF_EXEMPT_PREFIXES = ("/api/v1/public/",)
CSRF_EXEMPT_PATHS = {
    "/api/v1/auth/login",
    "/api/v1/auth/register",
    # Google sign-in arrives before a LinkGuard session exists. It is protected
    # by the Google ID token itself, like the password login endpoint.
    "/api/v1/auth/google",
    "/api/v1/auth/refresh",
    "/api/v1/auth/forgot-password",
    "/api/v1/auth/reset-password",
    "/api/v1/auth/verify-email",
    "/api/v1/auth/resend-verification",
    "/api/v1/webhooks/paystack",
}


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy", "camera=(self), microphone=(self), geolocation=()"
        )
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        )
        response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        response.headers.setdefault("Cross-Origin-Resource-Policy", "same-site")
        if settings.is_production:
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        if request.url.path.startswith("/api/"):
            response.headers.setdefault("Cache-Control", "no-store")
        return response


class CSRFMiddleware(BaseHTTPMiddleware):
    """Origin verification plus double-submit cookie checks for cookie sessions."""

    async def dispatch(self, request: Request, call_next) -> Response:
        is_mutation = request.method in UNSAFE_METHODS and request.url.path.startswith("/api/v1")

        if is_mutation and request.headers.get("origin"):
            origin = request.headers["origin"].rstrip("/")
            allowed = {value.rstrip("/") for value in settings.cors_origin_list}
            if origin not in allowed:
                return JSONResponse(
                    status_code=403,
                    content={
                        "error": {
                            "code": "origin_not_allowed",
                            "message": "Request blocked: unexpected request origin.",
                        }
                    },
                )

        has_session_cookie = bool(
            request.cookies.get(ACCESS_COOKIE) or request.cookies.get(REFRESH_COOKIE)
        )
        requires_csrf = (
            is_mutation
            and has_session_cookie
            and request.url.path not in CSRF_EXEMPT_PATHS
            and not request.url.path.startswith(CSRF_EXEMPT_PREFIXES)
        )
        if requires_csrf:
            header_token = request.headers.get(CSRF_HEADER, "")
            cookie_token = request.cookies.get(CSRF_COOKIE, "")
            if not header_token or not cookie_token or not hmac.compare_digest(header_token, cookie_token):
                return JSONResponse(
                    status_code=403,
                    content={
                        "error": {
                            "code": "csrf_failed",
                            "message": "Request blocked: missing or invalid CSRF token.",
                        }
                    },
                )
        return await call_next(request)


class MetricsMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        start = time.perf_counter()
        response = await call_next(request)
        if settings.metrics_enabled:
            metrics.observe(
                method=request.method,
                path=request.url.path,
                status=response.status_code,
                duration=time.perf_counter() - start,
            )
        return response
