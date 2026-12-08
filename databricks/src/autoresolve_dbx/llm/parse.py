"""Parse and validate structured LLM diagnosis JSON."""

from __future__ import annotations

import json
import re
from typing import Any

from autoresolve_dbx.llm.contracts import REQUIRED_LLM_FIELDS


class LlmParseError(ValueError):
    """Raised when Model Serving output cannot be turned into a diagnosis draft."""


_FENCE_RE = re.compile(r"```(?:json)?\s*([\s\S]*?)\s*```", re.IGNORECASE)


def extract_json_object(text: str) -> dict[str, Any]:
    """Extract the first JSON object from model text (fences or raw)."""

    if not text or not str(text).strip():
        raise LlmParseError("empty model output")
    cleaned = str(text).strip()
    fence = _FENCE_RE.search(cleaned)
    if fence:
        cleaned = fence.group(1).strip()
    # Prefer direct parse; otherwise slice first {...} block.
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start < 0 or end <= start:
            raise LlmParseError("no JSON object found in model output") from None
        try:
            parsed = json.loads(cleaned[start : end + 1])
        except json.JSONDecodeError as exc:
            raise LlmParseError(f"invalid JSON: {exc}") from exc
    if not isinstance(parsed, dict):
        raise LlmParseError("model output JSON must be an object")
    return parsed


def _clamp_confidence(value: Any) -> float:
    try:
        conf = float(value)
    except (TypeError, ValueError) as exc:
        raise LlmParseError("confidence must be a number") from exc
    if conf < 0.0:
        return 0.0
    if conf > 1.0:
        return 1.0
    return round(conf, 4)


def _as_str_list(value: Any, *, field: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise LlmParseError(f"{field} must be an array")
    out: list[str] = []
    for item in value:
        text = str(item).strip()
        if text:
            out.append(text)
    return out


def _as_obj_list(value: Any, *, field: str) -> list[dict[str, Any]]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise LlmParseError(f"{field} must be an array")
    out: list[dict[str, Any]] = []
    for item in value:
        if isinstance(item, dict):
            out.append(item)
        else:
            out.append({"value": str(item)})
    return out


def normalize_llm_draft(raw: dict[str, Any]) -> dict[str, Any]:
    """Validate required fields and normalize types for assembly."""

    missing = [k for k in REQUIRED_LLM_FIELDS if k not in raw]
    if missing:
        raise LlmParseError(f"missing required fields: {', '.join(missing)}")

    hypothesis = str(raw.get("root_cause_hypothesis") or "").strip()
    if not hypothesis:
        raise LlmParseError("root_cause_hypothesis must be non-empty")

    actions = _as_str_list(raw.get("recommended_actions"), field="recommended_actions")
    if not actions:
        raise LlmParseError("recommended_actions must contain at least one action")

    return {
        "root_cause_hypothesis": hypothesis,
        "confidence": _clamp_confidence(raw.get("confidence")),
        "recommended_actions": actions,
        "similar_incidents": _as_obj_list(raw.get("similar_incidents"), field="similar_incidents"),
        "evidence": _as_obj_list(raw.get("evidence"), field="evidence"),
        "notes": str(raw.get("notes") or "").strip() or None,
    }


def parse_llm_output(text: str) -> dict[str, Any]:
    """Parse model text into a normalized diagnosis draft."""

    return normalize_llm_draft(extract_json_object(text))
