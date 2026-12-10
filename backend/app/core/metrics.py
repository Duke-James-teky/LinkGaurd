"""Minimal Prometheus-compatible metrics registry (no external dependency)."""
from __future__ import annotations

import threading
from collections import defaultdict


class Metrics:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._counters: dict[tuple[str, str, str, int], int] = defaultdict(int)
        self._duration_sum: dict[tuple[str, str, str], float] = defaultdict(float)
        self._duration_count: dict[tuple[str, str, str], int] = defaultdict(int)
        self._started_at = 0.0

    def observe(self, *, method: str, path: str, status: int, duration: float) -> None:
        # Collapse path parameters so cardinality stays bounded.
        safe_path = _normalise_path(path)
        with self._lock:
            self._counters[(method, safe_path, str(status), 0)] += 1
            self._duration_sum[(method, safe_path, str(status))] += duration
            self._duration_count[(method, safe_path, str(status))] += 1

    def render(self) -> str:
        lines: list[str] = []
        lines.append("# HELP linkguard_http_requests_total Total HTTP requests processed.")
        lines.append("# TYPE linkguard_http_requests_total counter")
        with self._lock:
            counters = dict(self._counters)
            duration_sum = dict(self._duration_sum)
            duration_count = dict(self._duration_count)
        for (method, path, status, _), value in sorted(counters.items()):
            labels = (
                f'method="{_escape_label(method)}",'
                f'path="{_escape_label(path)}",'
                f'status="{_escape_label(status)}"'
            )
            lines.append(f"linkguard_http_requests_total{{{labels}}} {value}")
        lines.append("# HELP linkguard_http_request_duration_seconds_sum Cumulative request duration.")
        lines.append("# TYPE linkguard_http_request_duration_seconds_sum counter")
        for (method, path, status), value in sorted(duration_sum.items()):
            labels = (
                f'method="{_escape_label(method)}",'
                f'path="{_escape_label(path)}",'
                f'status="{_escape_label(status)}"'
            )
            lines.append(f"linkguard_http_request_duration_seconds_sum{{{labels}}} {value:.6f}")
        lines.append("# HELP linkguard_http_request_duration_seconds_count Request duration sample count.")
        lines.append("# TYPE linkguard_http_request_duration_seconds_count counter")
        for (method, path, status), value in sorted(duration_count.items()):
            labels = (
                f'method="{_escape_label(method)}",'
                f'path="{_escape_label(path)}",'
                f'status="{_escape_label(status)}"'
            )
            lines.append(f"linkguard_http_request_duration_seconds_count{{{labels}}} {value}")
        return "\n".join(lines) + "\n"


def _escape_label(value: str) -> str:
    """Escape untrusted values before placing them in Prometheus labels."""
    return value.replace("\\", "\\\\").replace("\n", "\\n").replace('"', '\\"')


def _normalise_path(path: str) -> str:
    parts = []
    for part in path.split("/"):
        if (part and (("-" in part and len(part) >= 32) or part.isdigit())) or (part and len(part) == 36 and part.count("-") == 4):
            parts.append(":id")
        else:
            parts.append(part)
    return "/".join(parts)


metrics = Metrics()
