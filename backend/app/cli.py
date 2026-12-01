"""Administrative command-line helpers.

Usage:
    python -m app.cli create-admin --email admin@example.com --password '...'
    python -m app.cli seed
    python -m app.cli promote --email user@example.com
"""
from __future__ import annotations

import argparse
import getpass
import sys

from sqlalchemy import select

from app.core.security import hash_password
from app.db.base import Base, utcnow
from app.db.session import SessionLocal, engine
from app.models.subscription import Subscription
from app.models.user import LearningProgress, OnboardingProgress, Profile, User


def _ensure_tables() -> None:
    Base.metadata.create_all(bind=engine)


def create_admin(email: str, password: str) -> int:
    _ensure_tables()
    email = email.strip().lower()
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == email))
        if user:
            user.role = "admin"
            user.is_active = True
            user.is_email_verified = True
            user.password_hash = hash_password(password)
            user.token_version += 1
            user.deleted_at = None
            db.commit()
            print(f"Updated existing account {email} as administrator.")
            return 0
        user = User(
            email=email,
            password_hash=hash_password(password),
            full_name="LinkGuard Administrator",
            role="admin",
            is_active=True,
            is_email_verified=True,
            email_verified_at=utcnow(),
        )
        db.add(user)
        db.flush()
        db.add(Profile(user_id=user.id, headline="Platform administrator"))
        db.add(OnboardingProgress(user_id=user.id, completed=True, skipped=True, current_step=6))
        db.add(Subscription(user_id=user.id, plan="free", status="free", trial_used=False))
        db.add(LearningProgress(user_id=user.id))
        db.commit()
        print(f"Administrator {email} created.")
    return 0


def promote(email: str) -> int:
    _ensure_tables()
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == email.strip().lower()))
        if not user:
            print("No account with that email.", file=sys.stderr)
            return 1
        user.role = "admin"
        db.commit()
        print(f"{email} is now an administrator.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="linkguard", description="LinkGuard CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    admin_parser = sub.add_parser("create-admin", help="Create or update an administrator")
    admin_parser.add_argument("--email", required=True)
    admin_parser.add_argument("--password", help="Prompted for when omitted")

    promote_parser = sub.add_parser("promote", help="Grant administrator rights to an existing account")
    promote_parser.add_argument("--email", required=True)

    sub.add_parser("seed", help="Insert default education and quiz content")

    args = parser.parse_args(argv)
    if args.command == "create-admin":
        password = args.password or getpass.getpass("Password: ")
        if len(password) < 10:
            print("Password must be at least 10 characters.", file=sys.stderr)
            return 1
        return create_admin(args.email, password)
    if args.command == "promote":
        return promote(args.email)
    if args.command == "seed":
        _ensure_tables()
        from app.db.seed import ensure_seed_data

        with SessionLocal() as db:
            ensure_seed_data(db)
        print("Seed data applied.")
        return 0
    return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
