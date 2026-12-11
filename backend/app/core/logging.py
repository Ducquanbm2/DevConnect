import json
import logging
import sys
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any

request_id_ctx: ContextVar[str] = ContextVar("request_id", default="-")


def _configure_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger


access_logger = _configure_logger("devconnect.access")
audit_logger = _configure_logger("devconnect.audit")


def log_access(
    *,
    request_id: str,
    method: str,
    path: str,
    status_code: int,
    duration_ms: float,
) -> None:
    """Emit structured HTTP access log without tokens, passwords, or private payloads."""
    payload: dict[str, Any] = {
        "timestamp": datetime.now(UTC).isoformat(),
        "event": "http_access",
        "request_id": request_id,
        "method": method,
        "path": path,
        "status_code": status_code,
        "duration_ms": round(duration_ms, 2),
    }
    access_logger.info(json.dumps(payload, ensure_ascii=False))


def log_moderation_event(
    *,
    actor_id: int,
    actor_username: str,
    target_article_id: int,
    action: str,
    reason: str,
    result: str,
) -> None:
    """Emit structured moderation audit log (NFR-11)."""
    payload: dict[str, Any] = {
        "timestamp": datetime.now(UTC).isoformat(),
        "event": "moderation_audit",
        "request_id": request_id_ctx.get("-"),
        "actor_id": actor_id,
        "actor_username": actor_username,
        "target_article_id": target_article_id,
        "action": action,
        "reason": reason[:200],
        "result": result,
    }
    audit_logger.info(json.dumps(payload, ensure_ascii=False))
