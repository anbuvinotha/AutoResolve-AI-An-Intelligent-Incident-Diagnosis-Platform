# ADR-003: RAG via Databricks Vector Search and Model Serving

**Status:** Accepted  
**Date:** 2026-08-10

## Context

Diagnosis quality depends on grounding LLM output in historical RCAs and curated knowledge. The stack already includes Databricks Vector Search, Mosaic AI, Model Serving, and MLflow.

## Decision

Implement Retrieval-Augmented Generation as follows:

1. Embed Gold knowledge / RCA corpora.
2. Index and query with **Databricks Vector Search** (metadata filters: service, environment, severity, time).
3. Assemble prompts with incident context + retrieved evidence.
4. Generate structured diagnoses via **Model Serving**.
5. Track prompt/model versions with **MLflow**.

## Consequences

- Strong platform alignment and governance via UC
- Requires embedding job operations and index sync runbooks
- Structured output contracts are mandatory to keep API/UI stable
- Evaluation and feedback loops are required to control hallucination risk
