"""Build knowledge_base articles from RCA, docs, and feedback."""

from __future__ import annotations

import json
import re
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from autoresolve_dbx.knowledge.contracts import (
    APPROVED_RCA_SOURCES,
    KnowledgeIngestConfig,
)


def stable_article_id(source_type: str, source_ref_id: str, title: str) -> str:
    """Deterministic article id for idempotent upserts."""

    slug = re.sub(r"[^a-z0-9]+", "-", title.strip().lower()).strip("-")[:80]
    material = f"kb:{source_type}:{source_ref_id}:{slug}"
    return str(uuid.uuid5(uuid.NAMESPACE_URL, material))


@dataclass(frozen=True, slots=True)
class KnowledgeArticle:
    """One knowledge_base row."""

    article_id: str
    title: str
    body: str
    service_id: str | None
    environment: str | None
    tags: list[str]
    source: str
    source_type: str
    source_ref_id: str
    approved: bool
    confidence: float | None
    incident_id: str | None
    created_at: datetime
    updated_at: datetime
    batch_id: str

    def as_row(self) -> dict[str, Any]:
        return {
            "article_id": self.article_id,
            "title": self.title,
            "body": self.body,
            "service_id": self.service_id,
            "environment": self.environment,
            "tags": json.dumps(self.tags),
            "source": self.source,
            "source_type": self.source_type,
            "source_ref_id": self.source_ref_id,
            "approved": self.approved,
            "confidence": self.confidence,
            "incident_id": self.incident_id,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "_batch_id": self.batch_id,
        }


def article_from_rca(
    rca: dict[str, Any],
    config: KnowledgeIngestConfig,
    *,
    batch_id: str,
    processed_at: datetime | None = None,
) -> KnowledgeArticle | None:
    """Curate an article from a historical_rca row, or None if ineligible."""

    source = str(rca.get("source") or "")
    confidence = float(rca.get("confidence") or 0.0)
    status = str(rca.get("status") or "")

    approved = False
    if source in APPROVED_RCA_SOURCES:
        approved = bool(config.auto_approve_engineer_rca)
    elif source == "system_draft":
        if not config.include_system_draft_candidates:
            return None
        # Only emit draft candidates for resolved incidents meeting confidence.
        if status != "resolved" or confidence < config.min_rca_confidence:
            return None
        approved = False
    else:
        return None

    rca_id = str(rca["rca_id"])
    title = f"RCA: {rca.get('service_id', 'service')} — {str(rca.get('root_cause_summary', ''))[:80]}"
    factors = rca.get("contributing_factors")
    if isinstance(factors, str):
        try:
            factors_list = json.loads(factors)
        except json.JSONDecodeError:
            factors_list = [factors]
    elif isinstance(factors, list):
        factors_list = factors
    else:
        factors_list = []

    body_parts = [
        str(rca.get("root_cause_summary") or "").strip(),
        f"Contributing factors: {', '.join(str(f) for f in factors_list)}" if factors_list else "",
        f"Resolution: {rca['resolution_summary']}" if rca.get("resolution_summary") else "",
    ]
    body = "\n\n".join(p for p in body_parts if p)
    now = processed_at or datetime.now(tz=UTC)
    tags = ["rca", source, str(rca.get("severity") or "unknown")]

    return KnowledgeArticle(
        article_id=stable_article_id("historical_rca", rca_id, title),
        title=title[:240],
        body=body,
        service_id=rca.get("service_id"),
        environment=rca.get("environment"),
        tags=tags,
        source=source,
        source_type="historical_rca",
        source_ref_id=rca_id,
        approved=approved,
        confidence=confidence,
        incident_id=rca.get("incident_id"),
        created_at=now,
        updated_at=now,
        batch_id=batch_id,
    )


def article_from_approved_doc(
    *,
    doc_id: str,
    title: str,
    body: str,
    service_id: str | None,
    environment: str | None,
    tags: list[str],
    config: KnowledgeIngestConfig,
    batch_id: str,
    processed_at: datetime | None = None,
) -> KnowledgeArticle:
    """Build an article from an approved documentation payload."""

    if not title.strip() or not body.strip():
        raise ValueError("approved docs require non-empty title and body")
    now = processed_at or datetime.now(tz=UTC)
    return KnowledgeArticle(
        article_id=stable_article_id("approved_doc", doc_id, title),
        title=title.strip()[:240],
        body=body.strip(),
        service_id=service_id,
        environment=environment,
        tags=sorted(set([*tags, "approved_doc"])),
        source="approved_doc",
        source_type="approved_doc",
        source_ref_id=doc_id,
        approved=bool(config.auto_approve_docs),
        confidence=1.0,
        incident_id=None,
        created_at=now,
        updated_at=now,
        batch_id=batch_id,
    )


def article_from_feedback(
    feedback: dict[str, Any],
    config: KnowledgeIngestConfig,
    *,
    batch_id: str,
    processed_at: datetime | None = None,
) -> KnowledgeArticle | None:
    """Build an unapproved candidate from agreeable feedback with corrections."""

    if not config.include_feedback_candidates:
        return None
    rating = str(feedback.get("rating") or "").strip().lower()
    corrected = (feedback.get("corrected_root_cause") or "").strip()
    if rating not in {"agree", "partial"} or not corrected:
        return None

    feedback_id = str(feedback["feedback_id"])
    title = f"Feedback correction for incident {feedback.get('incident_id', '')}".strip()
    notes = (feedback.get("notes") or "").strip()
    body = corrected if not notes else f"{corrected}\n\nNotes: {notes}"
    now = processed_at or datetime.now(tz=UTC)

    return KnowledgeArticle(
        article_id=stable_article_id("feedback", feedback_id, title),
        title=title[:240],
        body=body,
        service_id=feedback.get("service_id"),
        environment=feedback.get("environment"),
        tags=["feedback", rating],
        source="engineer_feedback",
        source_type="feedback",
        source_ref_id=feedback_id,
        approved=False,
        confidence=0.7 if rating == "agree" else 0.5,
        incident_id=feedback.get("incident_id"),
        created_at=now,
        updated_at=now,
        batch_id=batch_id,
    )


def load_approved_docs_from_directory(path: Path) -> list[dict[str, Any]]:
    """Load markdown/JSON approved docs from a directory.

    Markdown: optional YAML-like header lines ``title:``, ``service_id:``, ``environment:``, ``tags: a,b``
    JSON: ``{doc_id,title,body,service_id,environment,tags}``
    """

    if not path.exists():
        return []
    docs: list[dict[str, Any]] = []
    for file in sorted(path.iterdir()):
        if file.suffix.lower() == ".json":
            data = json.loads(file.read_text(encoding="utf-8"))
            data.setdefault("doc_id", file.stem)
            docs.append(data)
        elif file.suffix.lower() in {".md", ".markdown"}:
            text = file.read_text(encoding="utf-8")
            meta: dict[str, Any] = {"doc_id": file.stem, "tags": []}
            body_lines: list[str] = []
            for line in text.splitlines():
                lower = line.lower()
                if lower.startswith("title:"):
                    meta["title"] = line.split(":", 1)[1].strip()
                elif lower.startswith("service_id:"):
                    meta["service_id"] = line.split(":", 1)[1].strip()
                elif lower.startswith("environment:"):
                    meta["environment"] = line.split(":", 1)[1].strip()
                elif lower.startswith("tags:"):
                    meta["tags"] = [t.strip() for t in line.split(":", 1)[1].split(",") if t.strip()]
                else:
                    body_lines.append(line)
            meta["body"] = "\n".join(body_lines).strip()
            meta.setdefault("title", file.stem.replace("-", " ").title())
            docs.append(meta)
    return docs
