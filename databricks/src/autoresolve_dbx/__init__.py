"""AutoResolve AI Databricks helpers package.

Phase 4 adds UC naming, DDL rendering, warehouse connection params, and landing paths.
"""

from autoresolve_dbx.config import DatabricksConfig, load_databricks_config_from_env
from autoresolve_dbx.naming import catalog_name, fq_table, fq_volume, volume_path

__version__ = "0.12.0"

__all__ = [
    "DatabricksConfig",
    "catalog_name",
    "fq_table",
    "fq_volume",
    "load_databricks_config_from_env",
    "volume_path",
    "__version__",
]
