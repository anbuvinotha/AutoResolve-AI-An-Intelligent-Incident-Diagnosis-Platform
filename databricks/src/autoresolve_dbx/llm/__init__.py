"""LLM diagnosis helpers for AutoResolve AI."""

from autoresolve_dbx.llm.assemble import (
    assemble_from_model_text,
    build_failed_diagnosis,
    build_succeeded_diagnosis,
    merge_evidence,
)
from autoresolve_dbx.llm.contracts import DEFAULT_MODEL_VERSION, PROMPT_VERSION
from autoresolve_dbx.llm.heuristic import generate_heuristic_diagnosis
from autoresolve_dbx.llm.parse import LlmParseError, parse_llm_output
from autoresolve_dbx.llm.prompt import build_chat_messages, build_serving_request

__all__ = [
    "DEFAULT_MODEL_VERSION",
    "LlmParseError",
    "PROMPT_VERSION",
    "assemble_from_model_text",
    "build_chat_messages",
    "build_failed_diagnosis",
    "build_serving_request",
    "build_succeeded_diagnosis",
    "generate_heuristic_diagnosis",
    "merge_evidence",
    "parse_llm_output",
]
