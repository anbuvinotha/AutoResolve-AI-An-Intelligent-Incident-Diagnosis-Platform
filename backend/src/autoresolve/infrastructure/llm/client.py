"""Databricks Model Serving / offline LLM adapters implementing LlmDiagnosisPort."""

from __future__ import annotations

import json
import logging
from typing import Any

import httpx

from autoresolve.core.config import Settings
from autoresolve.core.errors import DependencyUnavailableError, ValidationError

logger = logging.getLogger(__name__)


def _extract_text_from_serving_response(payload: dict[str, Any]) -> str:
    """Normalize common Databricks / OpenAI-compatible response shapes."""

    if "choices" in payload and isinstance(payload["choices"], list) and payload["choices"]:
        choice = payload["choices"][0]
        if isinstance(choice, dict):
            message = choice.get("message")
            if isinstance(message, dict) and message.get("content"):
                return str(message["content"])
            if choice.get("text"):
                return str(choice["text"])
    if isinstance(payload.get("predictions"), list) and payload["predictions"]:
        first = payload["predictions"][0]
        if isinstance(first, str):
            return first
        if isinstance(first, dict):
            for key in ("content", "text", "generated_text"):
                if first.get(key):
                    return str(first[key])
            return json.dumps(first)
    if payload.get("content"):
        return str(payload["content"])
    if payload.get("text"):
        return str(payload["text"])
    # Some endpoints return the diagnosis object directly.
    if "root_cause_hypothesis" in payload:
        return json.dumps(payload)
    raise DependencyUnavailableError(
        "unrecognized Model Serving response shape",
        code="llm_unavailable",
    )


class HeuristicLlmClient:
    """Offline LlmDiagnosisPort using deterministic heuristic generation."""

    def __init__(self, *, model_version: str = "offline-heuristic-v1") -> None:
        self._model_version = model_version

    async def generate(self, prompt_payload: dict[str, object]) -> dict[str, object]:
        try:
            from autoresolve_dbx.llm.heuristic import (  # type: ignore[import-not-found]
                generate_heuristic_diagnosis,
            )
        except ImportError:
            # Minimal fallback without dbx package.
            raw_incident = prompt_payload.get("incident")
            incident: dict[str, Any] = raw_incident if isinstance(raw_incident, dict) else {}
            title = str(incident.get("title") or "incident")
            draft: dict[str, object] = {
                "root_cause_hypothesis": f"Insufficient offline evidence for '{title}'.",
                "confidence": 0.2,
                "recommended_actions": [
                    "Gather additional telemetry.",
                    "Retry diagnosis once Vector Search is available.",
                ],
                "similar_incidents": [],
                "evidence": [],
                "notes": "Heuristic fallback without autoresolve_dbx.",
                "model_version": self._model_version,
                "raw_text": "",
            }
            draft["raw_text"] = json.dumps(
                {
                    "root_cause_hypothesis": draft["root_cause_hypothesis"],
                    "confidence": draft["confidence"],
                    "recommended_actions": draft["recommended_actions"],
                    "similar_incidents": [],
                    "evidence": [],
                }
            )
            return draft

        result = dict(generate_heuristic_diagnosis(dict(prompt_payload)))
        result["model_version"] = self._model_version
        return result


class ModelServingLlmClient:
    """HTTP client for Databricks Model Serving chat/completions endpoints."""

    def __init__(
        self,
        *,
        endpoint_url: str,
        token: str | None,
        model_version: str,
        timeout_seconds: float = 60.0,
        max_tokens: int = 1024,
        temperature: float = 0.1,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        if not endpoint_url.strip():
            raise ValidationError("LLM endpoint URL is required")
        self._endpoint_url = endpoint_url.rstrip("/")
        self._token = token
        self._model_version = model_version
        self._timeout = timeout_seconds
        self._max_tokens = max_tokens
        self._temperature = temperature
        self._client = client

    @classmethod
    def from_settings(
        cls,
        settings: Settings,
        *,
        client: httpx.AsyncClient | None = None,
    ) -> ModelServingLlmClient:
        if not settings.llm_endpoint_url:
            raise ValidationError("LLM_ENDPOINT_URL is not configured")
        return cls(
            endpoint_url=settings.llm_endpoint_url,
            token=settings.databricks_token,
            model_version=settings.llm_model_version,
            timeout_seconds=settings.llm_timeout_seconds,
            max_tokens=settings.llm_max_tokens,
            temperature=settings.llm_temperature,
            client=client,
        )

    async def generate(self, prompt_payload: dict[str, object]) -> dict[str, object]:
        try:
            from autoresolve_dbx.llm.prompt import (  # type: ignore[import-not-found]
                build_serving_request,
            )
        except ImportError as exc:
            raise DependencyUnavailableError(
                "LLM prompt helpers unavailable",
                code="llm_unavailable",
            ) from exc

        body = build_serving_request(
            dict(prompt_payload),
            max_tokens=self._max_tokens,
            temperature=self._temperature,
        )
        headers = {"Content-Type": "application/json"}
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"

        owns_client = self._client is None
        http = self._client or httpx.AsyncClient(timeout=self._timeout)
        try:
            response = await http.post(self._endpoint_url, headers=headers, json=body)
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict):
                raise DependencyUnavailableError(
                    "Model Serving returned non-object JSON",
                    code="llm_unavailable",
                )
            text = _extract_text_from_serving_response(payload)
            return {
                "raw_text": text,
                "model_version": self._model_version,
                "serving_response_keys": sorted(payload.keys()),
            }
        except DependencyUnavailableError:
            raise
        except httpx.HTTPError as exc:
            logger.warning("model_serving_http_error error=%s", exc)
            raise DependencyUnavailableError(
                f"Model Serving request failed: {exc}",
                code="llm_unavailable",
            ) from exc
        except Exception as exc:
            raise DependencyUnavailableError(
                f"Model Serving invoke failed: {exc}",
                code="llm_unavailable",
            ) from exc
        finally:
            if owns_client:
                await http.aclose()


def build_llm_client(settings: Settings, *, client: Any | None = None) -> Any:
    """Select heuristic or Model Serving client from settings."""

    backend = (settings.llm_backend or "auto").strip().lower()
    if backend == "heuristic":
        return HeuristicLlmClient(model_version=settings.llm_model_version)
    if backend == "serving":
        return ModelServingLlmClient.from_settings(settings, client=client)
    # auto
    if settings.llm_endpoint_url:
        return ModelServingLlmClient.from_settings(settings, client=client)
    return HeuristicLlmClient(model_version=settings.llm_model_version or "offline-heuristic-v1")
