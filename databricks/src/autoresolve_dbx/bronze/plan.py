"""Pure helpers for Bronze Auto Loader option/select assembly (Spark-free)."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from autoresolve_dbx.bronze.contracts import BronzeSource, get_bronze_source
from autoresolve_dbx.bronze.paths import bad_records_path, checkpoint_path, schema_location_path
from autoresolve_dbx.landing import landing_source_path
from autoresolve_dbx.naming import fq_table


@dataclass(frozen=True, slots=True)
class BronzeIngestPlan:
    """Fully resolved ingest plan for one Bronze source."""

    env: str
    domain: str
    table_fqn: str
    landing_path: str
    checkpoint_path: str
    schema_location: str
    bad_records_path: str
    source_system: str
    batch_id: str
    cloud_files_format: str
    include_existing_files: bool


def new_batch_id() -> str:
    """Generate a UTC-prefixed batch identifier."""

    stamp = datetime.now(tz=UTC).strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}_{uuid.uuid4().hex[:12]}"


def build_ingest_plan(
    env: str,
    domain: str,
    *,
    batch_id: str | None = None,
    source_system: str | None = None,
    cloud_files_format: str = "text",
    include_existing_files: bool = True,
) -> BronzeIngestPlan:
    """Build an ingest plan for Auto Loader → Delta table."""

    source: BronzeSource = get_bronze_source(domain)
    resolved_batch = batch_id or new_batch_id()
    return BronzeIngestPlan(
        env=env,
        domain=source.domain,
        table_fqn=fq_table(env, "bronze", source.table),
        landing_path=landing_source_path(env, source.domain),
        checkpoint_path=checkpoint_path(env, source.domain),
        schema_location=schema_location_path(env, source.domain),
        bad_records_path=bad_records_path(env, source.domain, resolved_batch),
        source_system=source_system or source.default_source_system,
        batch_id=resolved_batch,
        cloud_files_format=cloud_files_format,
        include_existing_files=include_existing_files,
    )


def cloud_files_options(plan: BronzeIngestPlan) -> dict[str, str]:
    """Return Auto Loader reader options (no Spark dependency)."""

    fmt = plan.cloud_files_format.strip().lower()
    if fmt not in {"text", "json", "csv"}:
        raise ValueError(f"unsupported cloudFiles.format '{fmt}'")

    options: dict[str, str] = {
        "cloudFiles.format": fmt,
        "cloudFiles.schemaLocation": plan.schema_location,
        "cloudFiles.includeExistingFiles": str(plan.include_existing_files).lower(),
        "badRecordsPath": plan.bad_records_path,
    }
    if fmt == "json":
        # Preserve unknown fields; Silver interprets payload.
        options["cloudFiles.inferColumnTypes"] = "false"
        options["cloudFiles.schemaEvolutionMode"] = "addNewColumns"
        options["rescuedDataColumn"] = "_rescued_data"
    return options


def bronze_column_expressions(plan: BronzeIngestPlan) -> list[tuple[str, str]]:
    """Return (alias, spark_sql_expr) pairs for Bronze decoration.

    For ``text`` format, payload is the ``value`` column.
    For ``json`` format, payload is ``to_json(struct(*))`` excluding metadata helpers.
    """

    fmt = plan.cloud_files_format.strip().lower()
    if fmt == "text":
        payload_expr = "CAST(value AS STRING)"
    elif fmt == "json":
        payload_expr = "to_json(struct(*))"
    else:
        payload_expr = "to_json(struct(*))"

    source_system = plan.source_system.replace("'", "\\'")
    batch_id = plan.batch_id.replace("'", "\\'")
    return [
        ("raw_payload", payload_expr),
        ("_ingested_at", "current_timestamp()"),
        ("_source_system", f"'{source_system}'"),
        ("_source_file", "CAST(_metadata.file_path AS STRING)"),
        ("_batch_id", f"'{batch_id}'"),
    ]
