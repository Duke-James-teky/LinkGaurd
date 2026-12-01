"""Internal finding representation used by every analysis module."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

SEVERITY_ORDER = {"info": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}

SEVERITY_SCORE = {
    "info": 2,
    "low": 6,
    "medium": 12,
    "high": 22,
    "critical": 38,
}


@dataclass
class Finding:
    category: str
    code: str
    severity: str
    title: str
    description: str
    score: int
    recommendation: str | None = None
    evidence: dict[str, Any] = field(default_factory=dict)
    source: str = "linkguard"

    def as_dict(self) -> dict[str, Any]:
        return {
            "category": self.category,
            "code": self.code,
            "severity": self.severity,
            "title": self.title,
            "description": self.description,
            "recommendation": self.recommendation,
            "evidence": self.evidence,
            "score_impact": self.score,
            "source": self.source,
        }


def dedupe(findings: list[Finding]) -> list[Finding]:
    seen: dict[str, Finding] = {}
    for finding in findings:
        key = finding.code
        if key not in seen or finding.score > seen[key].score:
            seen[key] = finding
    return list(seen.values())
