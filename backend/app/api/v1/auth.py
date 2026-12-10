"""Authentication endpoints."""
from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Request, Response, status

from app.api.deps_helpers import session_payload
from app.core.config import settings
from app.core.deps import CurrentUser, DbSession
from app.core.errors import UnauthorizedError
from app.core.rate_limit import check_rate_limit, client_ip
from app.core.security import (
    REFRESH_COOKIE,
    clear_auth_cookies,
    create_token,
    decode_token,
    set_auth_cookies,
)
from app.models.user import User
from app.schemas.auth import (
    AuthResponse,
    ChangePasswordRequest,
    EmailVerificationResponse,
    ForgotPasswordRequest,
    GoogleLinkRequest,
    GoogleSignInRequest,
    GoogleStatusResponse,
    GoogleUnlinkRequest,
    LoginRequest,
    PasswordResetResponse,
    RegisterRequest,
    ResetPasswordRequest,
    SessionUser,
    VerifyEmailRequest,
)
from app.schemas.common import MessageResponse
from app.services import google_auth_service as google_auth
from app.services.auth_service import (
    authenticate,
    change_password,
    create_user,
    request_password_reset,
    reset_password,
    send_verification,
    verify_email,
)
from app.services.brevo_service import send_transactional_sms

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _queue_security_sms(background_tasks: BackgroundTasks, user: User, message: str) -> None:
    profile = user.profile
    if (
        profile
        and profile.phone_number
        and profile.phone_verified_at
        and profile.sms_security_alerts
    ):
        background_tasks.add_task(send_transactional_sms, profile.phone_number, message)



def _issue(response: Response, user: User) -> str:
    access = create_token(user.id, "access", token_version=user.token_version)
    refresh = create_token(user.id, "refresh", token_version=user.token_version)
    return set_auth_cookies(response, access, refresh)


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest, request: Request, response: Response, db: DbSession
) -> dict:
    check_rate_limit(
        "auth:register", client_ip(request), settings.register_rate_limit, settings.register_rate_window_seconds
    )
    user = create_user(
        db,
        email=str(payload.email),
        password=payload.password,
        full_name=payload.full_name,
        request=request,
        marketing_opt_in=payload.marketing_opt_in,
    )
    verification_token = await send_verification(db, user)
    csrf = _issue(response, user)
    data = session_payload(db, user)
    data["csrf_token"] = csrf
    data["verification_token"] = verification_token
    return data


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, request: Request, response: Response, db: DbSession) -> dict:
    check_rate_limit(
        "auth:login",
        f"{client_ip(request)}:{str(payload.email).lower()}",
        settings.login_rate_limit,
        settings.login_rate_window_seconds,
    )
    user = authenticate(db, email=str(payload.email), password=payload.password, request=request)
    csrf = _issue(response, user)
    data = session_payload(db, user)
    data["csrf_token"] = csrf
    return data


@router.post("/google", response_model=AuthResponse)
def google_sign_in(
    payload: GoogleSignInRequest, request: Request, response: Response, db: DbSession
) -> dict:
    """Verify a Google ID token, then issue a normal LinkGuard session.

    Exempt from the CSRF double-submit check because no session exists yet; the
    Google ID token is the credential, verified server-side against our audience.
    """
    check_rate_limit(
        "auth:google",
        client_ip(request),
        settings.google_login_rate_limit,
        settings.google_login_rate_window_seconds,
    )
    identity = google_auth.verify_google_credential(payload.credential)
    user = google_auth.sign_in_with_google(
        db,
        identity,
        accept_terms=payload.accept_terms,
        marketing_opt_in=payload.marketing_opt_in,
        request=request,
    )
    csrf = _issue(response, user)
    data = session_payload(db, user)
    data["csrf_token"] = csrf
    return data


@router.get("/google/status", response_model=GoogleStatusResponse)
def google_status(user: CurrentUser, db: DbSession) -> dict:
    return google_auth.status_payload(db, user)


@router.post("/google/link", response_model=GoogleStatusResponse)
def google_link(
    payload: GoogleLinkRequest, request: Request, user: CurrentUser, db: DbSession
) -> dict:
    check_rate_limit("auth:google-link", user.id, 10, 900)
    identity = google_auth.verify_google_credential(payload.credential)
    google_auth.link_google_identity(
        db, user, identity, password=payload.password, request=request
    )
    return google_auth.status_payload(db, user)


@router.post("/google/unlink", response_model=GoogleStatusResponse)
def google_unlink(
    payload: GoogleUnlinkRequest, request: Request, user: CurrentUser, db: DbSession
) -> dict:
    check_rate_limit("auth:google-link", user.id, 10, 900)
    google_auth.unlink_google_identity(db, user, password=payload.password, request=request)
    return google_auth.status_payload(db, user)


@router.post("/refresh", response_model=SessionUser)
def refresh(request: Request, response: Response, db: DbSession) -> dict:
    token = request.cookies.get(REFRESH_COOKIE)
    if not token:
        raise UnauthorizedError("Your session has ended. Please sign in again.", code="no_session")
    payload = decode_token(token, "refresh")
    user = db.get(User, payload.get("sub"))
    if not user or not user.is_active or user.deleted_at:
        raise UnauthorizedError("This account is not available.", code="account_unavailable")
    if int(payload.get("ver", 0)) != int(user.token_version):
        raise UnauthorizedError("Your session has ended. Please sign in again.", code="session_ended")
    access = create_token(user.id, "access", token_version=user.token_version)
    new_refresh = create_token(user.id, "refresh", token_version=user.token_version)
    set_auth_cookies(response, access, new_refresh)
    return session_payload(db, user)


@router.post("/logout", response_model=MessageResponse)
def logout(response: Response) -> dict:
    clear_auth_cookies(response)
    return {"message": "You have been signed out."}


@router.get("/me", response_model=SessionUser)
def me(user: CurrentUser, db: DbSession) -> dict:
    return session_payload(db, user)


@router.post("/forgot-password", response_model=PasswordResetResponse)
async def forgot_password(payload: ForgotPasswordRequest, request: Request, db: DbSession) -> dict:
    check_rate_limit(
        "auth:forgot", f"{client_ip(request)}:{str(payload.email).lower()}", 5, 3600
    )
    token = await request_password_reset(db, str(payload.email), request=request)
    return {
        "message": (
            "If an account exists for that address, a password reset link has been sent. "
            "Check your inbox and spam folder."
        ),
        "reset_token": token,
    }


@router.post("/reset-password", response_model=MessageResponse)
def reset_password_endpoint(
    payload: ResetPasswordRequest,
    request: Request,
    response: Response,
    background_tasks: BackgroundTasks,
    db: DbSession,
) -> dict:
    check_rate_limit("auth:reset", client_ip(request), 10, 3600)
    updated_user = reset_password(db, token=payload.token, password=payload.password, request=request)
    _queue_security_sms(
        background_tasks,
        updated_user,
        "LinkGuard security alert: your password was reset. If this wasn't you, contact LinkGuard support.",
    )
    clear_auth_cookies(response)
    return {"message": "Your password has been reset. Please sign in with the new password."}


@router.post("/verify-email", response_model=MessageResponse)
def verify_email_endpoint(payload: VerifyEmailRequest, request: Request, db: DbSession) -> dict:
    check_rate_limit("auth:verify", client_ip(request), 20, 3600)
    verify_email(db, token=payload.token, request=request)
    return {"message": "Your email address is verified."}


@router.post("/resend-verification", response_model=EmailVerificationResponse)
async def resend_verification(request: Request, user: CurrentUser, db: DbSession) -> dict:
    check_rate_limit("auth:resend", f"{client_ip(request)}:{user.id}", 3, 3600)
    if user.is_email_verified:
        return {"message": "Your email address is already verified."}
    token = await send_verification(db, user)
    return {
        "message": "A new verification link has been sent to your email address.",
        "verification_token": token,
    }


@router.post("/change-password", response_model=MessageResponse)
def change_password_endpoint(
    payload: ChangePasswordRequest,
    request: Request,
    response: Response,
    background_tasks: BackgroundTasks,
    user: CurrentUser,
    db: DbSession,
) -> dict:
    change_password(
        db,
        user,
        current_password=payload.current_password,
        new_password=payload.new_password,
        request=request,
    )
    _queue_security_sms(
        background_tasks,
        user,
        "LinkGuard security alert: your password was changed. If this wasn't you, contact LinkGuard support.",
    )
    clear_auth_cookies(response)
    return {"message": "Password updated. Please sign in again with your new password."}
