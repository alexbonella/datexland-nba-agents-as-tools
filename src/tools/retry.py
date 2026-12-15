"""Retry policy with exponential backoff and structured execution logging,
shared by every tool in every specialist agent. Ported from
01-nba-bedrock-agent (see DECISIONS.md)."""

import json
import sys
import time
import uuid
from datetime import datetime, timezone

import requests

from src.tools.policies import MAX_RETRIES


class ToolExecutionError(Exception):
    """Raised when a tool call exhausts its retries or fails non-retryably.

    Carries error_type so the agent (and the routing eval) can report *why*
    without re-parsing the original exception's message.
    """

    def __init__(self, message: str, error_type: str):
        super().__init__(message)
        self.error_type = error_type


def log_event(**fields) -> None:
    """Emit one JSON line per tool-call attempt, to stderr.

    stderr (not stdout) so structured logs never mix with the CLI's own
    stdout prompts/answers; redirect stderr to a file to collect them.
    """
    event = {"timestamp": datetime.now(timezone.utc).isoformat(), **fields}
    print(json.dumps(event, default=str), file=sys.stderr)


def default_is_retryable(exc: Exception) -> bool:
    """Classify a failure as retryable.

    Tools that simulate failures set a `.retryable` attribute on their
    exception so this stays the single source of truth for both real and
    simulated failures. Real transport failures are classified by type.
    """
    if hasattr(exc, "retryable"):
        return bool(exc.retryable)
    return isinstance(
        exc,
        (
            requests.exceptions.Timeout,
            requests.exceptions.ConnectionError,
            json.JSONDecodeError,
        ),
    )


def retry(
    fn,
    *,
    tool_name: str,
    arguments: dict,
    is_retryable=default_is_retryable,
    max_retries: int = MAX_RETRIES,
):
    """Call fn() with exponential backoff (1s, 2s, ...) on retryable failures.

    fn takes no arguments (callers wrap their real call in a lambda) and
    must raise on failure. Logs one structured event per attempt. Raises
    ToolExecutionError once retries are exhausted or the failure is not
    retryable.
    """
    request_id = uuid.uuid4().hex[:12]
    attempt = 0

    while True:
        start = time.monotonic()
        try:
            result = fn()
        except Exception as exc:
            latency_ms = int((time.monotonic() - start) * 1000)
            will_retry = is_retryable(exc) and attempt < max_retries
            log_event(
                request_id=request_id,
                tool_name=tool_name,
                arguments=arguments,
                latency_ms=latency_ms,
                retry_count=attempt,
                status="retrying" if will_retry else "failed",
                error_type=type(exc).__name__,
            )
            if will_retry:
                time.sleep(2**attempt)
                attempt += 1
                continue
            raise ToolExecutionError(str(exc), type(exc).__name__) from exc
        else:
            latency_ms = int((time.monotonic() - start) * 1000)
            log_event(
                request_id=request_id,
                tool_name=tool_name,
                arguments=arguments,
                latency_ms=latency_ms,
                retry_count=attempt,
                status="success",
                error_type=None,
            )
            return result
