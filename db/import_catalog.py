#!/usr/bin/env python3
"""Merge the crawled product catalog JSON into the PostgreSQL products table.

Adds url_image / brand / catalog category columns when missing, then upserts
every catalog record by product_code. Rows already loaded from customer Excel
files keep their product_name and category_code; only catalog fields are
filled in. Uses only the Python standard library.

Links missing from the crawl can be added by hand in
data/product_url_overrides.csv (product_code,product_name,url_image,...);
they are applied last and win over the catalog.

Usage:
    python3 db/import_catalog.py data/api_crawl_infor_new.json -o db/init/03_catalog.sql
    python3 db/import_catalog.py data/api_crawl_infor_new.json \\
        | docker compose exec -T postgres psql -v ON_ERROR_STOP=1 -U mwg -d mwg_recap
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

BATCH_SIZE = 500

ALTER_SQL = """\
ALTER TABLE products ADD COLUMN IF NOT EXISTS url_image TEXT;
ALTER TABLE products ADD COLUMN IF NOT EXISTS brand VARCHAR(255);
ALTER TABLE products ADD COLUMN IF NOT EXISTS catalog_category_id VARCHAR(32);
ALTER TABLE products ADD COLUMN IF NOT EXISTS catalog_category_name VARCHAR(255);
CREATE INDEX IF NOT EXISTS idx_products_catalog_category_id
    ON products(catalog_category_id);
"""

UPSERT_SUFFIX = (
    "ON CONFLICT (product_code) DO UPDATE SET "
    "url_image = COALESCE(EXCLUDED.url_image, products.url_image), "
    "brand = COALESCE(EXCLUDED.brand, products.brand), "
    "catalog_category_id = COALESCE("
    "EXCLUDED.catalog_category_id, products.catalog_category_id), "
    "catalog_category_name = COALESCE("
    "EXCLUDED.catalog_category_name, products.catalog_category_name);"
)


def normalize_code(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def clean(value: Any, max_len: int | None = None) -> str | None:
    text = str(value).strip() if value is not None else ""
    if not text:
        return None
    return text[:max_len] if max_len else text


def sql_literal(value: str | None) -> str:
    if value is None:
        return "NULL"
    return "'" + value.replace("'", "''") + "'"


def load_records(path: Path) -> list[dict[str, str | None]]:
    records = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(records, list):
        raise ValueError("Product catalog must be a JSON array")
    rows: dict[str, dict[str, str | None]] = {}
    for record in records:
        code = normalize_code(record.get("productcode"))
        name = clean(record.get("tên sản phẩm"))
        if not code or len(code) > 32 or not name or code in rows:
            continue  # first record wins, same as src.catalog.load_catalog
        rows[code] = {
            "product_code": code,
            "product_name": name,
            "url_image": clean(record.get("url_image")),
            "brand": clean(record.get("brand"), 255),
            "catalog_category_id": clean(record.get("category_id"), 32),
            "catalog_category_name": clean(record.get("category_name"), 255),
        }
    return list(rows.values())


def unwrap_image_url(url: str) -> str:
    """img.tgdd.vn/imgt/<resize opts>/https://cdn... -> the original cdn URL."""
    marker = url.rfind("/https://")
    if url.startswith("https://img.tgdd.vn/imgt/") and marker > 0:
        return url[marker + 1:]
    return url


def load_overrides(path: Path | None) -> list[dict[str, str | None]]:
    if path is None or not path.is_file():
        return []
    rows = []
    with path.open(encoding="utf-8", newline="") as handle:
        for record in csv.DictReader(handle):
            code = normalize_code(record.get("product_code"))
            url = clean(record.get("url_image"))
            if not code or not url:
                continue
            rows.append({
                "product_code": code,
                "product_name": clean(record.get("product_name")) or code,
                "url_image": unwrap_image_url(url),
            })
    return rows


def generate_catalog_sql(
    path: Path, overrides_path: Path | None = None,
) -> str:
    rows = load_records(path)
    overrides = load_overrides(overrides_path)
    columns = (
        "product_code", "product_name", "url_image", "brand",
        "catalog_category_id", "catalog_category_name",
    )
    lines = [
        f"-- Auto-generated from {path.name}: {len(rows)} catalog products",
        "BEGIN;",
        ALTER_SQL,
    ]
    for start in range(0, len(rows), BATCH_SIZE):
        batch = rows[start:start + BATCH_SIZE]
        values = ",\n".join(
            "(" + ", ".join(sql_literal(row[col]) for col in columns) + ")"
            for row in batch
        )
        lines.append(
            f"INSERT INTO products ({', '.join(columns)}) VALUES\n"
            f"{values}\n{UPSERT_SUFFIX}"
        )
    if overrides:
        values = ",\n".join(
            "(" + ", ".join(sql_literal(row[col]) for col in (
                "product_code", "product_name", "url_image",
            )) + ")"
            for row in overrides
        )
        lines.append(
            f"-- {len(overrides)} manual links from {overrides_path.name}\n"
            "INSERT INTO products (product_code, product_name, url_image) "
            f"VALUES\n{values}\n"
            "ON CONFLICT (product_code) DO UPDATE SET "
            "url_image = EXCLUDED.url_image;"
        )
    lines += ["COMMIT;", ""]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Merge api_crawl_infor_new.json into the products table.",
    )
    parser.add_argument("catalog", type=Path, help="Path to the catalog JSON")
    parser.add_argument("-o", "--output", type=Path, default=None,
                        help="Output .sql file (defaults to stdout)")
    parser.add_argument(
        "--overrides", type=Path, default=None,
        help="CSV of manual image links (default: "
             "product_url_overrides.csv next to the catalog)",
    )
    args = parser.parse_args()
    overrides = args.overrides or (
        args.catalog.parent / "product_url_overrides.csv"
    )
    sql = generate_catalog_sql(args.catalog, overrides)
    if args.output is None:
        sys.stdout.write(sql)
        return
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(sql, encoding="utf-8")
    print(f"Wrote catalog SQL to {args.output}", file=sys.stderr)


if __name__ == "__main__":
    main()
