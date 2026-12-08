"""Unit tests for DiagnosisService and LLM clients."""

from __future__ import annotations

import json

import httpx
import pytest

from autoresolve.application.services import DiagnosisService, RagService
from autoresolve.core.config import Settings
from autoresolve.core.errors import DependencyUnavailableError
from autoresolve.domain.entities import DiagnosisIncidentInput
from autoresolve.infrastructure.llm import (
    HeuristicLlmClient,
    ModelServingLlmClient,
    build_llm_client,
)


class _FakeRetriever:
    async def search(self, query_text: str, *, top_k: int = 5, filters=None):
        return [
            {
                "doc_id": "d1",
                "score": 0.91,
                "text": "Scale the checkout DB pool after timeouts.",
                "metadata": {
                    "source_type": "knowledge_base",
                    "source_id": "a1",
                    "chunk_index": 0,
                    "service_id": "checkout",
                    "environment": "prod",
                },
            }
        ]


class _BrokenRetriever:
    async def search(self, query_text: str, *, top_k: int = 5, filters=None):
        raise DependencyUnavailableError("down", code="retriever_unavailable")


class _BadJsonLlm:
    async def generate(self, prompt_payload: dict[str, object]) -> dict[str, object]:
        return {"raw_text": "not-json", "model_version": "test-model"}


class _ServingJsonLlm:
    async def generate(self, prompt_payload: dict[str, object]) -> dict[str, object]:
        assert "incident" in prompt_payload
        body = {
            "root_cause_hypothesis": "DB pool exhaustion after deploy",
            "confidence": 0.88,
            "recommended_actions": ["Increase pool", "Verify deploy"],
            "evidence": [{"doc_id": "d1", "note": "matches KB"}],
            "similar_incidents": [],
        }
        return {"raw_text": json.dumps(body), "model_version": "serving-test"}


@pytest.mark.asyncio
async def test_diagnosis_service_heuristic_success() -> None:
    service = DiagnosisService(
        RagService(_FakeRetriever(), top_k=3, fetch_k=5), HeuristicLlmClient()
    )
    result = await service.diagnose(
        DiagnosisIncidentInput(
            incident_id="i1",
            service_id="checkout",
            environment="prod",
            title="High errors",
            diagnosis_id="diag-1",
        )
    )
    assert result["status"] == "succeeded"
    assert result["diagnosis_id"] == "diag-1"
    assert result["root_cause_hypothesis"]
    assert result["evidence"]
    assert result["prompt_version"]
    assert result["retriever_version"]


@pytest.mark.asyncio
async def test_diagnosis_service_retriever_failure() -> None:
    service = DiagnosisService(
        RagService(_BrokenRetriever(), top_k=3, fetch_k=5), HeuristicLlmClient()
    )
    result = await service.diagnose(
        DiagnosisIncidentInput(
            incident_id="i1",
            service_id="checkout",
            environment="prod",
            title="x",
        )
    )
    assert result["status"] == "failed"
    assert result["error_code"] == "retriever_unavailable"


@pytest.mark.asyncio
async def test_diagnosis_service_invalid_llm_output() -> None:
    service = DiagnosisService(RagService(_FakeRetriever(), top_k=3, fetch_k=5), _BadJsonLlm())
    result = await service.diagnose(
        DiagnosisIncidentInput(
            incident_id="i1",
            service_id="checkout",
            environment="prod",
            title="x",
        )
    )
    assert result["status"] == "failed"
    assert result["error_code"] == "llm_invalid_output"


@pytest.mark.asyncio
async def test_diagnosis_service_parsed_serving_shape() -> None:
    service = DiagnosisService(RagService(_FakeRetriever(), top_k=3, fetch_k=5), _ServingJsonLlm())
    result = await service.diagnose(
        DiagnosisIncidentInput(
            incident_id="i1",
            service_id="checkout",
            environment="prod",
            title="timeouts",
        )
    )
    assert result["status"] == "succeeded"
    assert "pool" in result["root_cause_hypothesis"].lower()
    assert result["model_version"] == "serving-test"


@pytest.mark.asyncio
async def test_model_serving_client_http() -> None:
    payload = {
        "choices": [
            {
                "message": {
                    "content": json.dumps(
                        {
                            "root_cause_hypothesis": "x",
                            "confidence": 0.5,
                            "recommended_actions": ["a"],
                        }
                    )
                }
            }
        ]
    }

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path.endswith("/invocations")
        return httpx.Response(200, json=payload)

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as http:
        client = ModelServingLlmClient(
            endpoint_url="https://example.databricks.com/serving-endpoints/diag/invocations",
            token="token",
            model_version="m1",
            client=http,
        )
        out = await client.generate({"incident": {"incident_id": "i1"}, "retrieved_context": "c"})
        assert "root_cause_hypothesis" in out["raw_text"]
        assert out["model_version"] == "m1"


def test_build_llm_client_auto_heuristic() -> None:
    settings = Settings(LLM_BACKEND="auto", LLM_ENDPOINT_URL=None)
    client = build_llm_client(settings)
    assert isinstance(client, HeuristicLlmClient)
