#!/usr/bin/env python3
"""Parse an MWG customer Excel export (.xlsx) and emit idempotent PostgreSQL seed SQL.

Uses only the Python standard library so it works anywhere without extra packages.

Usage:
    python3 db/import_excel.py data/KH_1053047337.xlsx -o db/init/02_seed.sql
    python3 db/import_excel.py /path/to/another.xlsx | docker compose exec -T postgres psql -U mwg -d mwg_recap
"""

from __future__ import annotations

import argparse
import datetime
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from typing import Any

NS = {
    "main": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}
DATE_NUM_FMT_IDS = {14, 15, 16, 17, 18, 19, 20, 21, 22}


def excel_serial_to_timestamp(serial: str) -> str:
    base = datetime.datetime(1899, 12, 30)
    seconds = round(float(serial) * 86400)
    dt = base + datetime.timedelta(seconds=seconds)
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def is_date_format(num_fmt_id: int, format_code: str) -> bool:
    if num_fmt_id in DATE_NUM_FMT_IDS:
        return True
    lower = format_code.lower()
    return "#" not in lower and any(ch in lower for ch in ("y", "d", "h", "s"))


def read_xlsx_sheets(xlsx_path: Path) -> dict[str, list[dict[str, str | None]]]:
    with zipfile.ZipFile(xlsx_path) as zf:
        shared_strings: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            ss_root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in ss_root.findall("main:si", NS):
                shared_strings.append(
                    "".join(t.text or "" for t in si.findall(".//main:t", NS))
                )

        num_fmts: dict[int, str] = {}
        cell_xfs: list[int] = []
        if "xl/styles.xml" in zf.namelist():
            styles_root = ET.fromstring(zf.read("xl/styles.xml"))
            nfs = styles_root.find("main:numFmts", NS)
            if nfs is not None:
                for nf in nfs.findall("main:numFmt", NS):
                    num_fmts[int(nf.attrib["numFmtId"])] = nf.attrib["formatCode"]
            xfs = styles_root.find("main:cellXfs", NS)
            if xfs is not None:
                cell_xfs = [
                    int(xf.attrib.get("numFmtId", 0))
                    for xf in xfs.findall("main:xf", NS)
                ]

        wb_root = ET.fromstring(zf.read("xl/workbook.xml"))
        rels_root = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        rel_map = {rel.attrib["Id"]: rel.attrib["Target"] for rel in rels_root}

        sheets: dict[str, list[dict[str, str | None]]] = {}
        for sheet_el in wb_root.findall(".//main:sheet", NS):
            name = sheet_el.attrib["name"]
            rid = sheet_el.attrib[
                "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
            ]
            target = "xl/" + rel_map[rid].lstrip("/")
            sheet_root = ET.fromstring(zf.read(target))
            rows = sheet_root.findall(".//main:sheetData/main:row", NS)

            headers: dict[str, str] = {}
            records: list[dict[str, str | None]] = []
            for idx, row_el in enumerate(rows):
                row_values: dict[str, str | None] = {}
                for cell in row_el.findall("main:c", NS):
                    col_match = re.match(r"[A-Z]+", cell.attrib["r"])
                    if not col_match:
                        continue
                    col = col_match.group(0)
                    cell_type = cell.attrib.get("t")
                    style_idx = int(cell.attrib.get("s", 0))
                    v_el = cell.find("main:v", NS)
                    is_el = cell.find("main:is", NS)

                    val: str | None = None
                    if cell_type == "s" and v_el is not None and v_el.text is not None:
                        val = shared_strings[int(v_el.text)]
                    elif cell_type == "inlineStr" and is_el is not None:
                        val = "".join(
                            t.text or "" for t in is_el.findall(".//main:t", NS)
                        )
                    elif v_el is not None and v_el.text is not None:
                        val = v_el.text
                        if cell_type != "str":
                            nf_id = cell_xfs[style_idx] if style_idx < len(cell_xfs) else 0
                            fmt = num_fmts.get(nf_id, "")
                            if is_date_format(nf_id, fmt):
                                val = excel_serial_to_timestamp(val)
                    row_values[col] = val

                if idx == 0:
                    headers = {k: (v or k).strip() for k, v in row_values.items()}
                else:
                    record = {
                        headers[col]: val
                        for col, val in row_values.items()
                        if col in headers
                    }
                    if any(v not in (None, "") for v in record.values()):
                        records.append(record)
            sheets[name] = records

    return sheets


def clean_str(val: Any) -> str | None:
    if val is None:
        return None
    text = str(val).strip()
    return text if text != "" else None


def clean_int(val: Any, *, default: int | None = None) -> int | None:
    text = clean_str(val)
    if text is None:
        return default
    return int(Decimal(text).to_integral_value(rounding=ROUND_HALF_UP))


def clean_decimal(val: Any, *, default: Decimal | None = None) -> Decimal | None:
    text = clean_str(val)
    if text is None:
        return default
    try:
        dec = Decimal(text)
    except InvalidOperation as exc:
        raise ValueError(f"Invalid decimal value: {val!r}") from exc
    return dec.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def clean_bool(val: Any) -> bool:
    text = clean_str(val)
    return text in {"1", "true", "True", "TRUE", "yes", "Y"}


def sql_literal(val: Any) -> str:
    if val is None:
        return "NULL"
    if isinstance(val, bool):
        return "TRUE" if val else "FALSE"
    if isinstance(val, (int, Decimal)):
        return str(val)
    escaped = str(val).replace("'", "''")
    return f"'{escaped}'"


def generate_seed_sql(xlsx_path: Path) -> str:
    sheets = read_xlsx_sheets(xlsx_path)

    if "Thong_tin" not in sheets or "Don_hang" not in sheets or "San_pham" not in sheets:
        missing = {"Thong_tin", "Don_hang", "San_pham"} - set(sheets)
        raise ValueError(f"Missing expected sheets in {xlsx_path.name}: {sorted(missing)}")

    # 1. Customer from Thong_tin (key-value sheet)
    info_map: dict[str, str | None] = {}
    for row in sheets["Thong_tin"]:
        key = clean_str(row.get("Thông tin"))
        if key:
            info_map[key.upper()] = clean_str(row.get("Giá trị"))

    customer_id = clean_int(info_map.get("CUSTOMERID"))
    if customer_id is None:
        raise ValueError("CUSTOMERID is missing in sheet Thong_tin")

    customer = {
        "customer_id": customer_id,
        "full_name": info_map.get("FULLNAME") or "",
        "gender": clean_int(info_map.get("GENDER")),
        "mobile": info_map.get("MOBILE"),
        "birthday": info_map.get("BIRTHDAY"),
        "country_id": clean_int(info_map.get("COUNTRYID")),
        "ship_province_id": clean_int(info_map.get("SHIPPROVINCEID")),
        "ship_district_id": clean_int(info_map.get("SHIPDISTRICTID")),
        "ship_ward_id": clean_int(info_map.get("SHIPWARDID")),
        "ship_address": info_map.get("SHIPADDRESS"),
    }

    # 2. Unique products from San_pham (preserving order of first appearance)
    products: dict[str, dict[str, Any]] = {}
    for row in sheets["San_pham"]:
        product_code = clean_str(row.get("MA_HANG"))
        if not product_code:
            continue
        if product_code not in products:
            products[product_code] = {
                "product_code": product_code,
                "product_name": clean_str(row.get("TEN_HANG")) or "",
                "category_code": clean_str(row.get("NGANH_HANG")),
            }

    # 3. Orders from Don_hang
    orders: list[dict[str, Any]] = []
    for row in sheets["Don_hang"]:
        order_code = clean_str(row.get("MA_DON"))
        if not order_code:
            continue
        orders.append(
            {
                "order_code": order_code,
                "customer_id": clean_int(row.get("CUSTOMERID"), default=customer_id),
                "mobile": clean_str(row.get("MOBILE")),
                "order_date": clean_str(row.get("NGAY_MUA")),
                "chain_name": clean_str(row.get("CHUOI")),
                "store_code": clean_str(row.get("MA_CH")),
                "store_name": clean_str(row.get("CUA_HANG")),
                "purchase_method": clean_str(row.get("HINH_THUC")),
                "status": clean_str(row.get("TRANG_THAI")),
                "subtotal": clean_decimal(row.get("TIEN_HANG"), default=Decimal("0.00")),
                "discount_amount": clean_decimal(row.get("GIAM_GIA"), default=Decimal("0.00")),
                "shipping_fee": clean_decimal(row.get("PHI_SHIP"), default=Decimal("0.00")),
                "total_amount": clean_decimal(row.get("THANH_TIEN"), default=Decimal("0.00")),
                "paid_amount": clean_decimal(row.get("DA_THANH_TOAN"), default=None),
                "loyalty_points": clean_decimal(row.get("DIEM_TICH_LUY"), default=Decimal("0.00")),
                "payment_method": clean_str(row.get("HINH_THUC_TT")),
                "customer_name_on_order": clean_str(row.get("TEN_KH_TREN_DON")),
                "shipping_address": clean_str(row.get("DIA_CHI_GIAO")),
                "shipping_ward": clean_str(row.get("PHUONG_XA")),
                "shipping_province": clean_str(row.get("TINH_TP")),
                "order_type": clean_int(row.get("LOAI_DON")),
                "note": clean_str(row.get("GHI_CHU")),
                "matched_by": clean_str(row.get("KHOP_THEO")),
                "is_revenue_counted": clean_bool(row.get("TINH_DOANH_THU")),
                "order_sequence": clean_int(row.get("DON_THU")),
            }
        )

    # 4. Order details from San_pham (preserve every line item with per-order line_no)
    line_counter: dict[str, int] = defaultdict(int)
    order_details: list[dict[str, Any]] = []
    for row in sheets["San_pham"]:
        order_code = clean_str(row.get("MA_DON"))
        product_code = clean_str(row.get("MA_HANG"))
        if not order_code or not product_code:
            continue
        line_counter[order_code] += 1
        source_path = clean_str(row.get("NGUON"))
        order_details.append(
            {
                "order_code": order_code,
                "product_code": product_code,
                "line_no": line_counter[order_code],
                "quantity": clean_int(row.get("SO_LUONG"), default=1),
                "unit_price": clean_decimal(row.get("DON_GIA"), default=Decimal("0.00")),
                "discount_amount": clean_decimal(row.get("GIAM_GIA"), default=Decimal("0.00")),
                "line_total": clean_decimal(row.get("THANH_TIEN"), default=Decimal("0.00")),
                "imei": clean_str(row.get("IMEI")),
                "promotion_note": clean_str(row.get("KHUYEN_MAI")),
                "source_path": source_path,
                "is_promotion": bool(source_path and "promotions" in source_path.lower()),
                "detail_type": clean_str(row.get("LOAI")),
                "order_date": clean_str(row.get("NGAY_MUA")),
                "chain_name": clean_str(row.get("CHUOI")),
            }
        )

    lines: list[str] = [
        f"-- Auto-generated seed SQL from {xlsx_path.name}",
        f"-- Summary: 1 customer, {len(products)} products, {len(orders)} orders, {len(order_details)} order_details",
        "BEGIN;",
        "",
        "-- 1. customers",
        (
            "INSERT INTO customers ("
            "customer_id, full_name, gender, mobile, birthday, "
            "country_id, ship_province_id, ship_district_id, ship_ward_id, ship_address"
            ") VALUES ("
            + ", ".join(
                sql_literal(customer[col])
                for col in (
                    "customer_id",
                    "full_name",
                    "gender",
                    "mobile",
                    "birthday",
                    "country_id",
                    "ship_province_id",
                    "ship_district_id",
                    "ship_ward_id",
                    "ship_address",
                )
            )
            + ") ON CONFLICT (customer_id) DO UPDATE SET "
            "full_name = EXCLUDED.full_name, "
            "gender = EXCLUDED.gender, "
            "mobile = EXCLUDED.mobile, "
            "birthday = EXCLUDED.birthday, "
            "country_id = EXCLUDED.country_id, "
            "ship_province_id = EXCLUDED.ship_province_id, "
            "ship_district_id = EXCLUDED.ship_district_id, "
            "ship_ward_id = EXCLUDED.ship_ward_id, "
            "ship_address = EXCLUDED.ship_address;"
        ),
        "",
        f"-- 2. products ({len(products)} rows)",
    ]

    for prod in products.values():
        lines.append(
            "INSERT INTO products (product_code, product_name, category_code) VALUES ("
            f"{sql_literal(prod['product_code'])}, "
            f"{sql_literal(prod['product_name'])}, "
            f"{sql_literal(prod['category_code'])}"
            ") ON CONFLICT (product_code) DO UPDATE SET "
            "product_name = EXCLUDED.product_name, "
            "category_code = EXCLUDED.category_code;"
        )

    lines.append("")
    lines.append(f"-- 3. orders ({len(orders)} rows)")
    order_cols = (
        "order_code",
        "customer_id",
        "mobile",
        "order_date",
        "chain_name",
        "store_code",
        "store_name",
        "purchase_method",
        "status",
        "subtotal",
        "discount_amount",
        "shipping_fee",
        "total_amount",
        "paid_amount",
        "loyalty_points",
        "payment_method",
        "customer_name_on_order",
        "shipping_address",
        "shipping_ward",
        "shipping_province",
        "order_type",
        "note",
        "matched_by",
        "is_revenue_counted",
        "order_sequence",
    )
    order_update_clause = ", ".join(
        f"{col} = EXCLUDED.{col}" for col in order_cols if col != "order_code"
    )
    for order in orders:
        vals = ", ".join(sql_literal(order[col]) for col in order_cols)
        lines.append(
            f"INSERT INTO orders ({', '.join(order_cols)}) VALUES ({vals}) "
            f"ON CONFLICT (order_code) DO UPDATE SET {order_update_clause};"
        )

    lines.append("")
    lines.append(f"-- 4. order_details ({len(order_details)} rows)")
    detail_cols = (
        "order_code",
        "product_code",
        "line_no",
        "quantity",
        "unit_price",
        "discount_amount",
        "line_total",
        "imei",
        "promotion_note",
        "source_path",
        "is_promotion",
        "detail_type",
        "order_date",
        "chain_name",
    )
    detail_update_clause = ", ".join(
        f"{col} = EXCLUDED.{col}"
        for col in detail_cols
        if col not in ("order_code", "line_no")
    )
    for detail in order_details:
        vals = ", ".join(sql_literal(detail[col]) for col in detail_cols)
        lines.append(
            f"INSERT INTO order_details ({', '.join(detail_cols)}) VALUES ({vals}) "
            f"ON CONFLICT (order_code, line_no) DO UPDATE SET {detail_update_clause};"
        )

    lines.append("")
    lines.append("COMMIT;")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate PostgreSQL seed SQL from an MWG customer Excel file."
    )
    parser.add_argument("xlsx", type=Path, help="Path to the .xlsx file")
    parser.add_argument(
        "-o", "--output", type=Path, default=None, help="Output .sql file path (defaults to stdout)"
    )
    args = parser.parse_args()

    sql = generate_seed_sql(args.xlsx)
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(sql, encoding="utf-8")
        print(f"Wrote seed SQL to {args.output}", file=sys.stderr)
    else:
        sys.stdout.write(sql)


if __name__ == "__main__":
    main()
