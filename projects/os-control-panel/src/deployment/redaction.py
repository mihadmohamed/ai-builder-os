from __future__ import annotations

import re
from collections.abc import Iterable


SECRET_ASSIGNMENT = re.compile(
    r"(?i)(password|passwd|secret|token|api[_-]?key|private[_-]?key)\s*[:=]\s*([^\s,;]+)"
)


def redact_text(value: str, *, secret_values: Iterable[str] = (), limit: int = 32_000) -> str:
    bounded = value[-max(0, limit) :] if limit else ""
    redacted = SECRET_ASSIGNMENT.sub(lambda match: f"{match.group(1)}=[REDACTED]", bounded)
    for secret in sorted({item for item in secret_values if item}, key=len, reverse=True):
        redacted = redacted.replace(secret, "[REDACTED]")
    return redacted
