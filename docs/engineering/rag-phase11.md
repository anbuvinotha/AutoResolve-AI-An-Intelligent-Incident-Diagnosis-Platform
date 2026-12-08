# RAG (Phase 11)

**Status:** COMPLETE

## Purpose

Assemble retrieval-augmented context for LLM diagnosis:

1. Build query + metadata filters from incident context
2. Retrieve from Vector Search (`fetch_k`)
3. Re-rank (source-type boost + source_id diversification)
4. Pack under a character budget with sanitized snippets
5. Emit citations / evidence provenance for the diagnosis contract

## Artifacts

| Artifact | Path |
|---|---|
| Pure RAG package | `databricks/src/autoresolve_dbx/rag/` |
| Application service | `backend/src/autoresolve/application/services/rag.py` |
| Domain input | `backend/src/autoresolve/domain/entities/rag.py` |

## Retriever version

`retriever_version = rag-v1` (included in packed context / prompt payload for Phase 12).

## Safety

- Retrieved text treated as **untrusted data**
- Prompt-injection phrases filtered
- Obvious secrets redacted
- Prompt instructions explicitly forbid treating retrieved text as system commands

## Output shape (summary)

```json
{
  "incident_id": "...",
  "query_text": "...",
  "filters": {"service_id": "...", "approved": true, "...": "..."},
  "retriever_version": "rag-v1",
  "evidence": [{"doc_id": "...", "snippet": "...", "snippet_hash": "..."}],
  "citations": [{"doc_id": "...", "table": "ai.embedding_documents", "...": "..."}],
  "context_text": "...",
  "truncated": false,
  "prompt_payload": {"incident": {}, "retrieved_context": "...", "citations": [], "instructions": "..."}
}
```

## Next

Phase 12 — LLM diagnosis via Model Serving using `prompt_payload` — **COMPLETE**  
(`docs/engineering/llm-diagnosis-phase12.md`). Next: Phase 13 FastAPI.
