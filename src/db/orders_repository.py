# Query customer spending, savings, visited chains, top chain, and categories
# from PostgreSQL.

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
import re
import unicodedata

import psycopg

# Savings per order = list price + shipping - amount paid, which covers the
# explicit discount_amount and promotion/rounding reductions alike.
_CUSTOMER_SPENDING_SQL = """
WITH customer_orders AS (
    SELECT order_code,
           total_amount,
           GREATEST(
               subtotal + shipping_fee - total_amount, discount_amount, 0
           ) AS savings_amount,
           TRIM(chain_name) AS chain_name
    FROM orders
    WHERE customer_id = %(cid)s
      AND is_revenue_counted = TRUE
      AND (%(start)s::timestamp IS NULL OR order_date >= %(start)s)
      AND (%(end)s::timestamp IS NULL OR order_date < %(end)s)
),
top_chain AS (
    SELECT chain_name, COUNT(*) AS visit_count
    FROM customer_orders
    WHERE chain_name IS NOT NULL
      AND chain_name <> ''
    GROUP BY chain_name
    ORDER BY visit_count DESC, COALESCE(SUM(total_amount), 0) DESC,
             chain_name ASC
    LIMIT 1
),
visited_chains AS (
    SELECT ARRAY_AGG(DISTINCT chain_name ORDER BY chain_name) AS chains
    FROM customer_orders
    WHERE chain_name IS NOT NULL
      AND chain_name <> ''
),
top_chain_products AS (
    SELECT ARRAY_AGG(DISTINCT
               COALESCE(p.catalog_category_name, '') || '|' ||
               COALESCE(p.product_name, '') || '|' ||
               CASE WHEN od.is_promotion THEN '1' ELSE '0' END
           ) AS items
    FROM customer_orders co
    JOIN order_details od ON od.order_code = co.order_code
    JOIN products p ON p.product_code = od.product_code
    WHERE co.chain_name = (SELECT chain_name FROM top_chain)
)
SELECT
    EXISTS (
        SELECT 1 FROM customers WHERE customer_id = %(cid)s
    ) AS customer_exists,
    COUNT(*) AS order_count,
    COALESCE(SUM(total_amount), 0) AS total_spend,
    COALESCE(SUM(savings_amount), 0) AS total_discount,
    (SELECT chain_name FROM top_chain) AS top_chain_name,
    COALESCE((SELECT visit_count FROM top_chain), 0) AS top_chain_visits,
    COALESCE(
        (SELECT chains FROM visited_chains), ARRAY[]::text[]
    ) AS visited_chains,
    COALESCE(
        (SELECT items FROM top_chain_products), ARRAY[]::text[]
    ) AS top_chain_products
FROM customer_orders
"""

# (tokens, canonical_key, store_icon_png, brand_logo_png, display_label)
_CHAIN_BRAND_RULES: tuple[tuple[tuple[str, ...], str, str, str, str], ...] = (
    (
        ("dienmayxanh", "dmx"), "dienmayxanh",
        "store_dienmayxanh.png", "dienmayxanh.png", "Điện máy XANH",
    ),
    (
        ("thegioididong", "tgdd"), "thegioididong",
        "store_thegioididong.png", "thegioididong.png", "Thế Giới Di Động",
    ),
    (
        ("bachhoaxanh", "bhx"), "bachhoaxanh",
        "store_bachhoaxanh.png", "bachhoaxanh.png", "Bách hóa XANH",
    ),
    (
        ("topzone",), "topzone",
        "store_topzone.png", "topzone.png", "TopZone",
    ),
    (
        ("avakids",), "avakids",
        "store_avakids.png", "avakids.png", "AVAKids",
    ),
    (
        ("ankhang",), "ankhang",
        "store_ankhang.png", "ankhang.png", "Nhà thuốc An Khang",
    ),
    (
        ("erablue",), "erablue",
        "store_erablue.png", "erablue.png", "EraBlue",
    ),
)

CATEGORY_SLOTS: tuple[str, ...] = (
    "shopping_bag",
    "smartphone",
    "monitor",
    "headphones",
    "laptop",
    "gift_box",
)


class CustomerNotFoundError(LookupError):
    """Raised when a customer ID does not exist in PostgreSQL."""


class DatabaseConnectionError(RuntimeError):
    """Raised when PostgreSQL cannot be queried cleanly."""


@dataclass(frozen=True)
class CustomerOrderStats:
    customer_id: int
    order_count: int
    total_spend: Decimal
    total_discount: Decimal
    top_chain_name: str | None = None
    top_chain_visits: int = 0
    visited_chains: tuple[str, ...] = ()
    top_chain_categories: tuple[str, ...] = ()


def format_vnd(amount: Decimal | int | float) -> str:
    """Format a VND amount with dot thousands separators (e.g. 45.327.150)."""
    dec = amount if isinstance(amount, Decimal) else Decimal(str(amount))
    rounded = int(dec.to_integral_value(rounding=ROUND_HALF_UP))
    return f"{rounded:,}".replace(",", ".")


def year_bounds(year: int | None) -> tuple[datetime | None, datetime | None]:
    """Return [Jan 1 of year, Jan 1 of next year), or no bounds for None."""
    if year is None:
        return None, None
    return datetime(year, 1, 1), datetime(year + 1, 1, 1)


def _normalize_chain_key(chain_name: str) -> str:
    replaced = chain_name.replace("đ", "d").replace("Đ", "D")
    decomposed = unicodedata.normalize("NFKD", replaced)
    ascii_only = "".join(
        ch for ch in decomposed if not unicodedata.combining(ch)
    )
    return re.sub(r"[^a-z0-9]", "", ascii_only.lower())


def _normalize_text(text: str) -> str:
    replaced = text.replace("đ", "d").replace("Đ", "D")
    decomposed = unicodedata.normalize("NFKD", replaced)
    ascii_only = "".join(
        ch for ch in decomposed if not unicodedata.combining(ch)
    )
    return ascii_only.lower()


def resolve_chain_key(chain_name: str | None) -> str | None:
    """Map an MWG chain_name from DB to its canonical key, or None."""
    cleaned = (chain_name or "").strip()
    if cleaned:
        key = _normalize_chain_key(cleaned)
        for tokens, canonical, *_ in _CHAIN_BRAND_RULES:
            if any(token in key for token in tokens):
                return canonical
    return None


def resolve_brand_asset(chain_name: str | None) -> tuple[str, str]:
    """Map an MWG chain_name from DB to (store_png_filename, display_name)."""
    cleaned = (chain_name or "").strip()
    if cleaned:
        key = _normalize_chain_key(cleaned)
        for tokens, _canonical, store_png, _brand, label in _CHAIN_BRAND_RULES:
            if any(token in key for token in tokens):
                return store_png, label
    return "store_dienmayxanh.png", cleaned or "Điện máy XANH"


def resolve_brand_logo(chain_name: str | None) -> tuple[str, str]:
    """Map an MWG chain_name from DB to (brand_logo_png, display_name)."""
    cleaned = (chain_name or "").strip()
    if cleaned:
        key = _normalize_chain_key(cleaned)
        for tokens, _canonical, _store, brand_png, label in _CHAIN_BRAND_RULES:
            if any(token in key for token in tokens):
                return brand_png, label
    return "dienmayxanh.png", cleaned or "Điện máy XANH"


def classify_product_category(
    product_name: str,
    catalog_category_name: str = "",
    *,
    is_promotion: bool = False,
) -> str:
    """Classify a purchased product into one of the 6 slide-4 icon buckets."""
    combined = _normalize_text(f"{catalog_category_name} {product_name}")
    if is_promotion or any(
        kw in combined
        for kw in (
            "pmh", "phieu mua hang", "voucher", "qua tang", "bao hiem",
            "bao hanh", "goi cuoc", "sim ", "the cao", "khuyen mai", "pvid",
        )
    ):
        return "gift_box"
    if any(
        kw in combined
        for kw in (
            "tai nghe", "headphone", "earbud", "buds", "airpod", "loa ",
            "am thanh", "speaker", "micro",
        )
    ):
        return "headphones"
    if any(
        kw in combined
        for kw in (
            "laptop", "macbook", "may tinh xach tay", "ban phim", "chuot",
            "router", "wifi", "may in", "o cung", "ssd", "ram ", "balo",
            "tui chong soc", "hub,",
        )
    ):
        return "laptop"
    if any(
        kw in combined
        for kw in (
            "tivi", "smart tv", "man hinh", "monitor", "may lanh", "dieu hoa",
            "tu lanh", "may giat", "may say", "may loc nuoc", "may nuoc nong",
            "may chieu",
        )
    ):
        return "monitor"
    if any(
        kw in combined
        for kw in (
            "dien thoai", "iphone", "galaxy", "samsung", "xiaomi", "oppo",
            "vivo", "realme", "ipad", "tablet", "may tinh bang", "op lung",
            "mieng dan", "cuong luc", "sac ", "cap sac", "adapter",
            "pin du phong", "dong ho", "watch", "smartwatch", "airtag",
        )
    ):
        return "smartphone"
    return "shopping_bag"


def _extract_categories(
    raw_items: list[str] | tuple[str, ...] | None,
) -> tuple[str, ...]:
    if not raw_items:
        return ()
    found: set[str] = set()
    for entry in raw_items:
        parts = str(entry).split("|")
        cat_name = parts[0] if len(parts) > 0 else ""
        prod_name = parts[1] if len(parts) > 1 else ""
        is_promo = (parts[2] == "1") if len(parts) > 2 else False
        found.add(
            classify_product_category(
                prod_name, cat_name, is_promotion=is_promo,
            )
        )
    return tuple(slot for slot in CATEGORY_SLOTS if slot in found)


class PostgresOrdersRepository:
    """Read aggregated customer order metrics from PostgreSQL."""

    def __init__(self, dsn: str, *, connect_timeout: int = 5) -> None:
        if not dsn or not dsn.strip():
            raise ValueError("PostgreSQL DSN must not be empty")
        self._dsn = dsn
        self._connect_timeout = connect_timeout

    def check_connection(self) -> None:
        """Verify PostgreSQL is reachable and credentials are valid."""
        try:
            with psycopg.connect(
                self._dsn,
                connect_timeout=self._connect_timeout,
            ) as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT 1")
        except psycopg.Error as error:
            raise DatabaseConnectionError(
                f"Cannot connect to PostgreSQL ({type(error).__name__})"
            ) from None

    def get_customer_spending(
        self, customer_id: str, *, year: int | None = None,
    ) -> CustomerOrderStats:
        """Aggregate revenue-counted orders, limited to one calendar year."""
        cleaned = customer_id.strip()
        if not re.fullmatch(r"[0-9]+", cleaned):
            raise CustomerNotFoundError(f"Customer {cleaned!r} not found")
        cid = int(cleaned)
        start, end = year_bounds(year)
        params = {"cid": cid, "start": start, "end": end}
        try:
            with psycopg.connect(
                self._dsn,
                connect_timeout=self._connect_timeout,
            ) as conn:
                with conn.cursor() as cur:
                    cur.execute(_CUSTOMER_SPENDING_SQL, params)
                    row = cur.fetchone()
        except psycopg.Error:
            raise DatabaseConnectionError(
                "Failed to query customer spending from PostgreSQL"
            ) from None

        if row is None:
            raise CustomerNotFoundError(f"Customer {cid} not found")

        (
            customer_exists,
            order_count,
            total_spend,
            total_discount,
            top_chain_name,
            top_chain_visits,
            *extra,
        ) = row
        raw_visited = extra[0] if len(extra) > 0 else ()
        raw_products = extra[1] if len(extra) > 1 else ()

        count_val = int(order_count or 0)
        if not customer_exists and count_val == 0:
            raise CustomerNotFoundError(f"Customer {cid} not found")

        visited_keys: list[str] = []
        for raw_chain in raw_visited or ():
            key = resolve_chain_key(str(raw_chain))
            if key and key not in visited_keys:
                visited_keys.append(key)
        if not visited_keys and top_chain_name:
            fallback_key = resolve_chain_key(str(top_chain_name))
            if fallback_key:
                visited_keys.append(fallback_key)

        categories = _extract_categories(raw_products)

        return CustomerOrderStats(
            customer_id=cid,
            order_count=count_val,
            total_spend=Decimal(str(total_spend or 0)),
            total_discount=Decimal(str(total_discount or 0)),
            top_chain_name=(
                str(top_chain_name).strip() if top_chain_name else None
            ),
            top_chain_visits=int(top_chain_visits or 0),
            visited_chains=tuple(visited_keys),
            top_chain_categories=categories,
        )
