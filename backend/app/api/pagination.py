"""Shared pagination helpers."""
from __future__ import annotations

import math

from fastapi import Query


def pagination_params(
    page: int = Query(1, ge=1, le=10_000),
    page_size: int = Query(10, ge=1, le=100),
) -> tuple[int, int]:
    return page, page_size


def page_meta(total: int, page: int, page_size: int) -> dict:
    pages = math.ceil(total / page_size) if page_size else 0
    return {
        "page": page,
        "page_size": page_size,
        "total": total,
        "pages": pages,
        "has_next": page < pages,
        "has_prev": page > 1,
    }
