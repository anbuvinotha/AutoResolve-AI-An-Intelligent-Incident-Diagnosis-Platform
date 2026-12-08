"""Prometheus metrics registry for API / diagnosis observability (Phase 17)."""

from __future__ import annotations

import re

from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)

# Dedicated registry so tests/apps can isolate scrapes if needed.
REGISTRY = CollectorRegistry()

HTTP_REQUESTS = Counter(
    "autoresolve_http_requests_total",
    "Total HTTP requests",
    ["method", "path", "status"],
    registry=REGISTRY,
)
HTTP_LATENCY = Histogram(
    "autoresolve_http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "path"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0),
    registry=REGISTRY,
)
DIAGNOSIS_RUNS = Counter(
    "autoresolve_diagnosis_runs_total",
    "Diagnosis worker completions",
    ["status"],
    registry=REGISTRY,
)
DIAGNOSIS_LATENCY = Histogram(
    "autoresolve_diagnosis_duration_seconds",
    "End-to-end diagnosis duration (queued running → terminal)",
    ["status"],
    buckets=(0.5, 1.0, 2.5, 5.0, 10.0, 20.0, 45.0, 60.0, 120.0, 300.0),
    registry=REGISTRY,
)
RAG_RETRIEVALS = Counter(
    "autoresolve_rag_retrievals_total",
    "RAG retrieval attempts",
    ["outcome"],
    registry=REGISTRY,
)
RAG_EVIDENCE = Histogram(
    "autoresolve_rag_evidence_count",
    "Evidence items packed into RAG context",
    buckets=(0, 1, 2, 4, 8, 12, 16, 24),
    registry=REGISTRY,
)
DIAGNOSIS_QUEUE_DEPTH = Gauge(
    "autoresolve_diagnosis_queue_depth",
    "In-process diagnosis queue depth",
    registry=REGISTRY,
)

_UUID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)
_HEX_RE = re.compile(r"^[0-9a-fA-F]{16,}$")


def normalize_path(path: str) -> str:
    """Collapse path params to avoid Prometheus label cardinality blow-ups."""

    parts = path.split("?")[0].strip("/").split("/")
    out: list[str] = []
    for part in parts:
        if not part:
            continue
        if _UUID_RE.match(part) or _HEX_RE.match(part) or part.isdigit():
            out.append(":id")
        else:
            out.append(part)
    return "/" + "/".join(out) if out else "/"


def observe_http(*, method: str, path: str, status: int, duration_seconds: float) -> None:
    label_path = normalize_path(path)
    HTTP_REQUESTS.labels(method=method.upper(), path=label_path, status=str(status)).inc()
    HTTP_LATENCY.labels(method=method.upper(), path=label_path).observe(duration_seconds)


def observe_diagnosis(*, status: str, duration_seconds: float) -> None:
    normalized = status if status in {"succeeded", "failed"} else "failed"
    DIAGNOSIS_RUNS.labels(status=normalized).inc()
    DIAGNOSIS_LATENCY.labels(status=normalized).observe(max(0.0, duration_seconds))


def observe_rag(*, evidence_count: int, hit: bool) -> None:
    RAG_RETRIEVALS.labels(outcome="hit" if hit else "miss").inc()
    RAG_EVIDENCE.observe(float(max(0, evidence_count)))


def set_queue_depth(depth: int) -> None:
    DIAGNOSIS_QUEUE_DEPTH.set(max(0, depth))


def render_metrics() -> tuple[bytes, str]:
    return generate_latest(REGISTRY), CONTENT_TYPE_LATEST
