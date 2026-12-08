#!/usr/bin/env python3
"""Render Unity Catalog DDL for a target environment to stdout or files."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from autoresolve_dbx.uc_ddl import render_catalog_and_schemas_sql, render_volumes_sql


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--env",
        required=True,
        choices=["local", "dev", "staging", "prod"],
        help="Target environment",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="Optional directory to write 001/002 SQL files",
    )
    args = parser.parse_args()

    catalog_sql = render_catalog_and_schemas_sql(args.env)
    volumes_sql = render_volumes_sql(args.env)

    if args.out_dir is None:
        print(catalog_sql)
        print(volumes_sql)
        return 0

    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / f"001_catalog_and_schemas_{args.env}.sql").write_text(
        catalog_sql, encoding="utf-8"
    )
    (args.out_dir / f"002_volumes_{args.env}.sql").write_text(volumes_sql, encoding="utf-8")
    print(f"Wrote DDL for env={args.env} to {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
