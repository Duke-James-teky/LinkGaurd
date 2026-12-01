"""Question Bank: validation, duplicates, CRUD, bulk import and analytics."""
from __future__ import annotations

import csv
import difflib
import hashlib
import io
import re

from sqlalchemy import Integer, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.errors import ConflictError, NotFoundError, ValidationAppError
from app.db.base import utcnow
from app.models.quiz import Question, QuestionOption, QuizAttempt, QuizCategory
from app.services.audit_service import record_audit

TEMPLATE_COLUMNS = [
    "category", "question", "option_a", "option_b", "option_c", "option_d",
    "correct", "explanation", "hint", "difficulty", "type", "tags", "source",
    "subcategory", "topic",
]

COLUMN_ALIASES = {
    "category": "category", "quiz_category": "category",
    "question": "question", "question_text": "question", "text": "question",
    "option_a": "option_a", "a": "option_a", "answer_a": "option_a",
    "option_b": "option_b", "b": "option_b", "answer_b": "option_b",
    "option_c": "option_c", "c": "option_c", "answer_c": "option_c",
    "option_d": "option_d", "d": "option_d", "answer_d": "option_d",
    "correct": "correct", "correct_answer": "correct", "answer": "correct",
    "explanation": "explanation", "hint": "hint", "difficulty": "difficulty",
    "type": "type", "question_type": "type", "tags": "tags", "source": "source",
    "subcategory": "subcategory", "topic": "topic",
}

DIFFICULTIES = {"beginner", "intermediate", "advanced"}
TYPES = {"single", "multi", "true_false"}
STATUSES = {"DRAFT", "PENDING_REVIEW", "PUBLISHED", "ARCHIVED"}


def normalize_text(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", (text or "").lower().strip())


def fingerprint(text: str) -> str:
    return hashlib.sha256(normalize_text(text).encode()).hexdigest()


def validate_question(
    *,
    text: str,
    question_type: str,
    options: list[dict],
    explanation: str,
    difficulty: str,
    status: str | None = None,
) -> list[str]:
    errors: list[str] = []
    if len(normalize_text(text)) < 10:
        errors.append("Question text must be at least 10 characters.")
    if question_type not in TYPES:
        errors.append("Question type must be single, multi or true_false.")
    if difficulty not in DIFFICULTIES:
        errors.append("Difficulty must be beginner, intermediate or advanced.")
    if status and status not in STATUSES:
        errors.append("Invalid question status.")
    if len(options) < 2:
        errors.append("At least two answer options are required.")
    if len(options) > 8:
        errors.append("A question may have at most eight options.")

    normalised_options = [normalize_text(option.get("text", "")) for option in options]
    if any(not value for value in normalised_options):
        errors.append("Answer options cannot be empty.")
    if len(set(normalised_options)) != len(normalised_options):
        errors.append("Answer options must be unique.")

    correct = sum(1 for option in options if option.get("is_correct"))
    if question_type in ("single", "true_false") and correct != 1:
        errors.append("Single-answer and true/false questions need exactly one correct option.")
    if question_type == "multi" and correct < 2:
        errors.append("Select-all questions need at least two correct options.")
    if question_type == "true_false" and len(options) != 2:
        errors.append("True/false questions must have exactly two options.")
    if (status == "PENDING_REVIEW" or status == "PUBLISHED") and len((explanation or "").strip()) < 10:
        errors.append("An explanation is required before review or publication.")
    return errors


def find_duplicates(
    db: Session, *, text: str, category_id: str | None = None, exclude_id: str | None = None
) -> list[Question]:
    text_fp = fingerprint(text)
    stmt = select(Question).where(Question.fingerprint == text_fp)
    if exclude_id:
        stmt = stmt.where(Question.id != exclude_id)
    exact = list(db.execute(stmt.limit(5)).scalars())
    if exact:
        return exact

    candidate_stmt = select(Question).where(Question.status != "ARCHIVED")
    if category_id:
        candidate_stmt = candidate_stmt.where(Question.category_id == category_id)
    if exclude_id:
        candidate_stmt = candidate_stmt.where(Question.id != exclude_id)
    candidates = list(db.execute(candidate_stmt.order_by(Question.updated_at.desc()).limit(400)).scalars())
    needle = normalize_text(text)
    matches = []
    for candidate in candidates:
        ratio = difflib.SequenceMatcher(None, needle, normalize_text(candidate.text)).ratio()
        if ratio >= 0.9:
            matches.append(candidate)
        if len(matches) >= 5:
            break
    return matches


def get_category(db: Session, slug: str) -> QuizCategory:
    category = db.scalar(select(QuizCategory).where(QuizCategory.slug == slug))
    if not category:
        raise ValidationAppError("Choose a valid quiz category.", code="invalid_category")
    return category


def get_question(db: Session, question_id: str) -> Question:
    question = db.scalar(
        select(Question).options(selectinload(Question.options)).where(Question.id == question_id)
    )
    if not question:
        raise NotFoundError("That question could not be found.")
    return question


def _apply_options(db: Session, question: Question, options: list[dict]) -> None:
    question.options.clear()
    db.flush()
    for index, option in enumerate(options):
        db.add(
            QuestionOption(
                question_id=question.id,
                text=option["text"].strip(),
                is_correct=bool(option.get("is_correct")),
                order_index=index,
            )
        )


def create_question(
    db: Session,
    *,
    actor,
    category_slug: str,
    text: str,
    options: list[dict],
    question_type: str = "single",
    difficulty: str = "beginner",
    explanation: str = "",
    hint: str | None = None,
    tags: list[str] | None = None,
    source: str | None = None,
    subcategory: str | None = None,
    topic: str | None = None,
    status: str = "DRAFT",
    origin: str = "manual",
    allow_duplicate: bool = False,
) -> Question:
    errors = validate_question(
        text=text, question_type=question_type, options=options,
        explanation=explanation, difficulty=difficulty, status=status,
    )
    if errors:
        raise ValidationAppError(" ".join(errors), code="question_invalid", details={"errors": errors})

    category = get_category(db, category_slug)
    if not allow_duplicate:
        duplicates = find_duplicates(db, text=text, category_id=category.id)
        if duplicates:
            raise ConflictError(
                "A very similar question already exists in the bank.",
                code="duplicate_question",
                details={"existing": [{"id": item.id, "text": item.text[:140]} for item in duplicates]},
            )

    question = Question(
        category_id=category.id,
        text=text.strip(),
        question_type=question_type,
        difficulty=difficulty,
        explanation=explanation.strip(),
        hint=(hint or "").strip() or None,
        tags=tags or [],
        source=source,
        subcategory=subcategory,
        topic=topic,
        status=status,
        origin=origin,
        created_by=getattr(actor, "id", None),
        fingerprint=fingerprint(text),
    )
    db.add(question)
    db.flush()
    _apply_options(db, question, options)
    record_audit(db, action="question.created", actor=actor, entity_type="question", entity_id=question.id,
                 meta={"status": status, "origin": origin})
    db.commit()
    db.refresh(question)
    return get_question(db, question.id)


def update_question(db: Session, *, actor, question: Question, payload: dict) -> Question:
    if payload.get("category"):
        question.category_id = get_category(db, payload["category"]).id
    if payload.get("text"):
        question.text = payload["text"].strip()
        question.fingerprint = fingerprint(question.text)
    for field in ("question_type", "difficulty", "explanation", "hint", "source", "subcategory", "topic", "review_note"):
        if field in payload and payload[field] is not None:
            setattr(question, field, payload[field])
    if "tags" in payload and payload["tags"] is not None:
        question.tags = payload["tags"]
    if payload.get("status"):
        question.status = payload["status"]
    if "options" in payload and payload["options"] is not None:
        _apply_options(db, question, [option if isinstance(option, dict) else option.model_dump() for option in payload["options"]])

    db.flush()
    db.refresh(question)
    options = [{"text": option.text, "is_correct": option.is_correct} for option in question.options]
    errors = validate_question(
        text=question.text,
        question_type=question.question_type,
        options=options,
        explanation=question.explanation,
        difficulty=question.difficulty,
        status=question.status,
    )
    if errors:
        db.rollback()
        raise ValidationAppError(" ".join(errors), code="question_invalid", details={"errors": errors})
    record_audit(db, action="question.updated", actor=actor, entity_type="question", entity_id=question.id)
    db.commit()
    return get_question(db, question.id)


def review_question(db: Session, *, actor, question: Question, action: str, note: str | None = None) -> Question:
    action = action.lower()
    if action == "approve":
        if question.status not in ("PENDING_REVIEW", "DRAFT"):
            raise ValidationAppError("Only draft or pending questions can be approved.", code="invalid_transition")
        question.status = "PUBLISHED"
        question.reviewed_by = getattr(actor, "id", None)
        question.reviewed_at = utcnow()
    elif action == "reject":
        question.status = "DRAFT"
        question.review_note = note
        question.reviewed_by = getattr(actor, "id", None)
        question.reviewed_at = utcnow()
    elif action == "publish":
        question.status = "PUBLISHED"
        question.reviewed_by = getattr(actor, "id", None)
        question.reviewed_at = utcnow()
    elif action == "archive":
        question.status = "ARCHIVED"
    elif action == "submit":
        if question.status not in ("DRAFT", "ARCHIVED"):
            raise ValidationAppError("Only drafts can be submitted for review.", code="invalid_transition")
        question.status = "PENDING_REVIEW"
    else:
        raise ValidationAppError("Unknown review action.", code="invalid_action")
    if note and action != "reject":
        question.review_note = note
    record_audit(db, action=f"question.{action}", actor=actor, entity_type="question", entity_id=question.id,
                 meta={"note": note})
    db.commit()
    return get_question(db, question.id)


def question_payload(question: Question) -> dict:
    accuracy = (
        round((question.times_correct or 0) / question.times_answered * 100, 1)
        if question.times_answered else 0.0
    )
    return {
        "id": question.id,
        "category": question.category.slug if question.category else "",
        "category_name": question.category.name if question.category else "",
        "subcategory": question.subcategory,
        "topic": question.topic,
        "text": question.text,
        "question_type": question.question_type,
        "difficulty": question.difficulty,
        "explanation": question.explanation,
        "hint": question.hint,
        "tags": question.tags or [],
        "source": question.source,
        "status": question.status,
        "origin": question.origin,
        "review_note": question.review_note,
        "options": [
            {"id": option.id, "text": option.text, "is_correct": option.is_correct}
            for option in question.options
        ],
        "times_served": question.times_served,
        "times_answered": question.times_answered,
        "accuracy": accuracy,
        "created_at": question.created_at,
        "updated_at": question.updated_at,
    }


def list_questions(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    status: str | None = None,
    category: str | None = None,
    difficulty: str | None = None,
    origin: str | None = None,
    search: str | None = None,
    sort: str = "newest",
) -> tuple[list[Question], int]:
    stmt = select(Question).options(selectinload(Question.options), selectinload(Question.category))
    conditions = []
    if status:
        conditions.append(Question.status == status)
    if difficulty:
        conditions.append(Question.difficulty == difficulty)
    if origin:
        conditions.append(Question.origin == origin)
    if category:
        stmt = stmt.join(QuizCategory)
        conditions.append(QuizCategory.slug == category)
    if search:
        needle = f"%{search.strip().lower()}%"
        conditions.append(
            or_(func.lower(Question.text).like(needle), func.lower(Question.explanation).like(needle))
        )
    if conditions:
        stmt = stmt.where(*conditions)
    total = db.scalar(select(func.count(Question.id)).where(*conditions)) or 0
    order = {
        "newest": Question.created_at.desc(),
        "oldest": Question.created_at.asc(),
        "difficulty": Question.difficulty.asc(),
        "accuracy": Question.times_answered.desc(),
    }.get(sort, Question.created_at.desc())
    stmt = stmt.order_by(order).offset((page - 1) * page_size).limit(page_size)
    return list(db.execute(stmt).unique().scalars()), total


def delete_question(db: Session, *, actor, question: Question) -> None:
    record_audit(db, action="question.deleted", actor=actor, entity_type="question", entity_id=question.id,
                 meta={"text": question.text[:120]})
    db.delete(question)
    db.commit()


def analytics(db: Session) -> dict:
    total = db.scalar(select(func.count(Question.id))) or 0
    published = db.scalar(select(func.count(Question.id)).where(Question.status == "PUBLISHED")) or 0
    pending = db.scalar(select(func.count(Question.id)).where(Question.status == "PENDING_REVIEW")) or 0
    attempts = db.scalar(select(func.count(QuizAttempt.id)).where(QuizAttempt.is_correct.isnot(None))) or 0
    correct = db.scalar(select(func.count(QuizAttempt.id)).where(QuizAttempt.is_correct.is_(True))) or 0
    avg_time = db.scalar(select(func.avg(QuizAttempt.time_spent_ms)).where(QuizAttempt.time_spent_ms > 0)) or 0

    def _performance(order, limit=10):
        rows = db.execute(
            select(Question, QuizCategory.name)
            .join(QuizCategory, QuizCategory.id == Question.category_id)
            .where(Question.times_answered > 0)
            .order_by(order)
            .limit(limit)
        ).all()
        return [
            {
                "question_id": question.id,
                "text": question.text[:160],
                "category": name,
                "attempts": question.times_answered,
                "accuracy": round((question.times_correct or 0) / question.times_answered * 100, 1)
                if question.times_answered else 0.0,
                "difficulty": question.difficulty,
            }
            for question, name in rows
        ]

    by_category = db.execute(
        select(
            QuizCategory.name,
            func.count(QuizAttempt.id),
            func.sum(func.cast(QuizAttempt.is_correct, Integer)),
        )
        .join(Question, Question.category_id == QuizCategory.id)
        .join(QuizAttempt, QuizAttempt.question_id == Question.id)
        .where(QuizAttempt.is_correct.isnot(None))
        .group_by(QuizCategory.name)
        .order_by(func.count(QuizAttempt.id).desc())
    ).all()

    return {
        "total_questions": total,
        "published_questions": published,
        "pending_review": pending,
        "total_attempts": attempts,
        "overall_accuracy": round(correct / attempts * 100, 1) if attempts else 0.0,
        "average_response_ms": int(avg_time or 0),
        "most_attempted": _performance(Question.times_answered.desc()),
        "most_missed": _performance((Question.times_answered - Question.times_correct).desc()),
        "by_category": [
            {
                "category": name,
                "attempts": int(count),
                "accuracy": round((correct_count or 0) / count * 100, 1) if count else 0.0,
            }
            for name, count, correct_count in by_category
        ],
    }


def _parse_bool(value: str) -> bool:
    return str(value).strip().lower() in ("true", "yes", "1", "y")


def _correct_indexes(raw: str, option_count: int) -> list[int]:
    indexes: list[int] = []
    for token in re.split(r"[,;|/ ]+", (raw or "").strip()):
        token = token.strip()
        if not token:
            continue
        upper = token.upper()
        if upper in ("A", "B", "C", "D", "E", "F", "G", "H"):
            indexes.append(ord(upper) - ord("A"))
        elif token.isdigit():
            indexes.append(int(token) - 1)
    return [index for index in indexes if 0 <= index < option_count]


def _parse_csv_rows(content: bytes) -> list[dict]:
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            text = content.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:  # pragma: no cover - defensive
        raise ValidationAppError("The file could not be decoded as CSV.", code="invalid_file")

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValidationAppError("The file has no header row.", code="invalid_file")
    mapping = {}
    for field in reader.fieldnames:
        key = COLUMN_ALIASES.get((field or "").strip().lower())
        if key:
            mapping[field] = key
    if "question" not in mapping.values() or "category" not in mapping.values():
        raise ValidationAppError(
            "The file must include at least 'category' and 'question' columns.",
            code="invalid_columns",
            details={"detected": reader.fieldnames, "expected": TEMPLATE_COLUMNS},
        )
    rows = []
    for row in reader:
        normalised = {mapping[key]: (value or "").strip() for key, value in row.items() if key in mapping}
        if not any(normalised.values()):
            continue
        rows.append(normalised)
    return rows


def import_preview(db: Session, content: bytes, filename: str) -> dict:
    if filename.lower().endswith((".xlsx", ".xlsm")):
        try:
            from openpyxl import load_workbook
        except ImportError as exc:  # pragma: no cover - optional dependency
            raise ValidationAppError(
                "Excel import is not available on this server. Export the sheet as CSV and upload that.",
                code="excel_unavailable",
            ) from exc
        workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        sheet = workbook.active
        values = list(sheet.iter_rows(values_only=True))
        if not values:
            raise ValidationAppError("The spreadsheet is empty.", code="invalid_file")
        headers = [str(value or "").strip() for value in values[0]]
        mapping = {header: COLUMN_ALIASES.get(header.lower()) for header in headers if COLUMN_ALIASES.get(header.lower())}
        reader_rows = []
        for raw_row in values[1:]:
            row = {}
            for header, alias in mapping.items():
                index = headers.index(header)
                row[alias] = str(raw_row[index] if index < len(raw_row) else "" or "").strip()
            if any(row.values()):
                reader_rows.append(row)
        rows = reader_rows
    else:
        rows = _parse_csv_rows(content)

    valid_rows: list[dict] = []
    errors: list[dict] = []
    duplicates: list[dict] = []

    for index, row in enumerate(rows, start=2):
        question_text = row.get("question", "")
        option_values = [row.get(f"option_{key}", "") for key in ("a", "b", "c", "d")]
        options = [{"text": text, "is_correct": False} for text in option_values if text]
        question_type = (row.get("type") or "single").strip().lower()
        if question_type in ("truefalse", "bf", "boolean"):
            question_type = "true_false"
        if question_type == "multiple":
            question_type = "multi"
        if question_type not in TYPES:
            question_type = "single"
        correct_indexes = _correct_indexes(row.get("correct", ""), len(options))
        for idx in correct_indexes:
            options[idx]["is_correct"] = True
        if len(correct_indexes) > 1:
            question_type = "multi"

        difficulty = (row.get("difficulty") or "beginner").strip().lower()
        if difficulty not in DIFFICULTIES:
            difficulty = "beginner"
        explanation = row.get("explanation", "")
        row_errors = validate_question(
            text=question_text,
            question_type=question_type,
            options=options,
            explanation=explanation,
            difficulty=difficulty,
            status="DRAFT",
        )
        if not row.get("correct"):
            row_errors.append("A 'correct' answer (A, B, C or option text index) is required.")
        if row_errors:
            errors.append({"row": index, "errors": row_errors, "question": question_text[:160]})
            continue

        category_slug = (row.get("category") or "").strip().lower().replace(" ", "-")
        category = db.scalar(select(QuizCategory).where(
            or_(QuizCategory.slug == category_slug, func.lower(QuizCategory.name) == category_slug.replace("-", " "))
        ))
        if not category:
            errors.append({
                "row": index,
                "errors": [f"Unknown category '{row.get('category')}'."],
                "question": question_text[:160],
            })
            continue

        existing = find_duplicates(db, text=question_text, category_id=category.id)
        if existing:
            duplicates.append({
                "row": index,
                "question": question_text[:160],
                "existing_id": existing[0].id,
                "existing_text": existing[0].text[:160],
            })
            continue

        valid_rows.append({
            "row": index,
            "category": category_slug,
            "question": question_text,
            "options": options,
            "question_type": question_type,
            "difficulty": difficulty,
            "explanation": explanation,
            "hint": row.get("hint") or None,
            "tags": [tag.strip().lower() for tag in (row.get("tags") or "").split(",") if tag.strip()],
            "source": row.get("source") or None,
            "subcategory": row.get("subcategory") or None,
            "topic": row.get("topic") or None,
        })

    return {
        "detected_columns": list(rows[0].keys()) if rows else [],
        "total_rows": len(rows),
        "valid_rows": valid_rows,
        "errors": errors,
        "duplicates": duplicates,
        "template_columns": TEMPLATE_COLUMNS,
    }


def import_commit(db: Session, *, actor, rows: list[dict], status: str = "PENDING_REVIEW") -> dict:
    imported = 0
    skipped = 0
    errors: list[dict] = []
    for index, row in enumerate(rows, start=1):
        try:
            create_question(
                db,
                actor=actor,
                category_slug=row["category"],
                text=row["question"],
                options=[
                    option if isinstance(option, dict) else option.model_dump()
                    for option in row["options"]
                ],
                question_type=row.get("question_type", "single"),
                difficulty=row.get("difficulty", "beginner"),
                explanation=row.get("explanation", ""),
                hint=row.get("hint"),
                tags=row.get("tags") or [],
                source=row.get("source"),
                subcategory=row.get("subcategory"),
                topic=row.get("topic"),
                status=status,
                origin="bulk_import",
            )
            imported += 1
        except (ConflictError, ValidationAppError) as exc:
            skipped += 1
            errors.append({"row": index, "errors": [exc.message]})
    return {"imported": imported, "skipped": skipped, "errors": errors}


def template_csv() -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(TEMPLATE_COLUMNS)
    writer.writerow([
        "phishing", "Which sign most reliably indicates a phishing email?", "Urgent threats",
        "A mismatched sender domain", "A company logo", "A polite greeting",
        "A,B", "Mismatched sender domains and urgency are the strongest signals...",
        "Look at the domain, not the display name.", "beginner", "multi",
        "email,phishing", "LinkGuard", "Email security", "Sender verification",
    ])
    return buffer.getvalue()
