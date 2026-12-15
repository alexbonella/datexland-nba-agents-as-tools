"""Langfuse (OTel) observability wiring. Strands auto-instruments
agent/tool/model spans once a global OTel tracer provider is configured —
there is no manual span/metric code here, unlike the previous
Jaeger+Prometheus scaffold this replaces (see DECISIONS.md).

Requires LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY (free Langfuse Cloud
project). Call init_observability() once, before building any agent.
"""

import base64
import os


def init_observability() -> bool:
    """Returns True if Langfuse export was configured, False if the
    required env vars are missing (agents still run, just unobserved —
    this should never block the demo from running without a Langfuse
    account)."""
    public_key = os.environ.get("LANGFUSE_PUBLIC_KEY")
    secret_key = os.environ.get("LANGFUSE_SECRET_KEY")
    if not public_key or not secret_key:
        return False

    # Support both LANGFUSE_HOST and LANGFUSE_BASE_URL (some Langfuse instances use regional URLs)
    host = os.environ.get("LANGFUSE_HOST") or os.environ.get(
        "LANGFUSE_BASE_URL", "https://cloud.langfuse.com"
    )
    auth = base64.b64encode(f"{public_key}:{secret_key}".encode()).decode()

    os.environ.setdefault("OTEL_EXPORTER_OTLP_ENDPOINT", f"{host}/api/public/otel")
    os.environ.setdefault(
        "OTEL_EXPORTER_OTLP_HEADERS", f"Authorization=Basic {auth}"
    )

    from strands.telemetry import StrandsTelemetry

    StrandsTelemetry().setup_otlp_exporter()
    return True
