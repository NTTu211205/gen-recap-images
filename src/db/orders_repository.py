# Query customer spending, savings, the top chain and every visited chain.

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
    SELECT total_amount,
           GREATEST(
               subtotal + shipping_fee - total_amount, discount_amount, 0
           ) AS savings_amount,
           TRIM(chain_name) AS chain_name,
           order_date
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
visited AS (
    SELECT chain_name, MIN(order_date) AS first_order
    FROM customer_orders
    WHERE chain_name IS NOT NULL
      AND chain_name <> ''
    GROUP BY chain_name
)
SELECT
    EXISTS (
        SELECT 1 FROM customers WHERE customer_id = %(cid)s
    ) AS customer_exists,
    (SELECT TRIM(full_name) FROM customers
     WHERE customer_id = %(cid)s) AS customer_name,
    COUNT(*) AS order_count,
    COALESCE(SUM(total_amount), 0) AS total_spend,
    COALESCE(SUM(savings_amount), 0) AS total_discount,
    (SELECT chain_name FROM top_chain) AS top_chain_name,
    COALESCE((SELECT visit_count FROM top_chain), 0) AS top_chain_visits,
    -- chains with at least one order, in the order they were first visited
    ARRAY(
        SELECT chain_name FROM visited ORDER BY first_order, chain_name
    ) AS visited_chains
FROM customer_orders
"""

_CHAIN_BRAND_RULES: tuple[tuple[tuple[str, ...], str, str], ...] = (
    (("dienmayxanh", "dmx"), "store_dienmayxanh.png", "Điện máy XANH"),
    (("thegioididong", "tgdd"), "store_thegioididong.png", "Thế Giới Di Động"),
    (("bachhoaxanh", "bhx"), "store_bachhoaxanh.png", "Bách hóa XANH"),
    (("topzone",), "store_topzone.png", "TopZone"),
    (("avakids",), "store_avakids.png", "AVAKids"),
    (("ankhang",), "store_ankhang.png", "Nhà thuốc An Khang"),
    (("erablue",), "store_erablue.png", "EraBlue"),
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
    # chain_name of every chain with an order, by first visit
    visited_chains: tuple[str, ...] = ()
    customer_name: str | None = None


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


def resolve_brand_asset(chain_name: str | None) -> tuple[str, str]:
    """Map an MWG chain_name from DB to (store_png_filename, display_name)."""
    cleaned = (chain_name or "").strip()
    if cleaned:
        key = _normalize_chain_key(cleaned)
        for tokens, filename, label in _CHAIN_BRAND_RULES:
            if any(token in key for token in tokens):
                return filename, label
    return "store_dienmayxanh.png", cleaned or "Điện máy XANH"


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
            customer_name,
            order_count,
            total_spend,
            total_discount,
            top_chain_name,
            top_chain_visits,
            visited_chains,
        ) = row
        count_val = int(order_count or 0)
        if not customer_exists and count_val == 0:
            raise CustomerNotFoundError(f"Customer {cid} not found")

        return CustomerOrderStats(
            customer_id=cid,
            order_count=count_val,
            total_spend=Decimal(str(total_spend or 0)),
            total_discount=Decimal(str(total_discount or 0)),
            top_chain_name=(
                str(top_chain_name).strip() if top_chain_name else None
            ),
            top_chain_visits=int(top_chain_visits or 0),
            visited_chains=tuple(
                str(name).strip() for name in visited_chains or ()
            ),
            customer_name=(
                str(customer_name).strip() if customer_name else None
            ),
        )
