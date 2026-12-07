# Generate animated MWG recap slides (intro + spending summary) via Playwright.
# All visual & temporary hardcoded spending parameters are loaded from .env.

import base64
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from threading import BoundedSemaphore
from time import perf_counter
from typing import Literal
from uuid import uuid4

from src.core.config import Settings
from src.core.paths import (
    BRANDS_DIR,
    DANCING_SCRIPT_BOLD_PATH,
    DANCING_SCRIPT_SEMIBOLD_PATH,
    INTRO_BACKGROUND_PATH,
    INTRO_ICONS_DIR,
)
from src.db.orders_repository import (
    PostgresOrdersRepository,
    format_vnd,
    resolve_brand_asset,
)
from src.imaging.intro_animation import (
    PlaywrightIntroRenderer,
    SUMMARY_BRAND_LAYOUT,
    build_intro_html,
    build_outro_html,
    build_products_html,
    build_summary_html,
    build_top_brand_html,
)
from src.imaging.svg_animation import (
    build_intro_svg,
    build_outro_svg,
    build_products_svg,
    build_summary_svg,
    build_top_brand_svg,
)
from src.services.recap_service import RecapBusyError

logger = logging.getLogger(__name__)

RecapOutputFormat = Literal["svg", "webp", "gif"]

DEFAULT_INTRO_TITLE = "Cùng MWG"
DEFAULT_INTRO_SUBTITLE_LINE1 = "nhìn lại năm qua bạn"
DEFAULT_INTRO_SUBTITLE_LINE2 = "đã mua những gì"
DEFAULT_INTRO_SIZE = "720x1280"
DEFAULT_OUTPUT_FORMAT: RecapOutputFormat = "svg"
DEFAULT_FRAMES = 50
DEFAULT_FPS = 10
DEFAULT_SUMMARY_YEAR = "2026"
DEFAULT_SUMMARY_TRANSACTIONS = "30"
DEFAULT_SUMMARY_TOTAL_SPEND = "20.000.000"
DEFAULT_SUMMARY_TOTAL_SAVINGS = "20000"
DEFAULT_SUMMARY_FRAMES = 30
DEFAULT_SUMMARY_FPS = 10
DEFAULT_PRODUCTS_TITLE_LINE1 = "Cùng nhìn lại các sản"
DEFAULT_PRODUCTS_TITLE_LINE2 = "phẩm tiêu biểu"
DEFAULT_PRODUCTS_TITLE_LINE3 = "bạn đã mua"
DEFAULT_TOP_BRAND_TITLE_LINE1 = "Địa điểm được bạn ghé"
DEFAULT_TOP_BRAND_TITLE_LINE2 = "thăm nhiều nhất"
DEFAULT_TOP_BRAND_CHAIN = "Điện Máy Xanh"
DEFAULT_TOP_BRAND_VISITS = 12
DEFAULT_OUTRO_TITLE_LINE1 = "Chúc mừng năm mới"
DEFAULT_OUTRO_YEAR = "2027"
DEFAULT_OUTRO_THANKS_LINE1 = "Cảm ơn bạn đã đồng"
DEFAULT_OUTRO_THANKS_LINE2 = "hành cùng MWG"
DEFAULT_OUTRO_FOOTER_LINE1 = "Cùng MWG tạo ra những trải nghiệm"
DEFAULT_OUTRO_FOOTER_LINE2 = "mua sắm đáng nhớ nhé !"

REQUIRED_ICONS = (
    "mwg_logo.png",
    "shopping_cart.png",
    "tet_goat.png",
    "coin_mwg_text.png",
    "coin_mwg_logo.png",
    "coin_mwg_cutout.png",
    "store_ankhang.png",
    "store_avakids.png",
    "store_bachhoaxanh.png",
    "store_dienmayxanh.png",
    "store_erablue.png",
    "store_thegioididong.png",
    "store_topzone.png",
    "star_4point_lavender.png",
    "star_4point_yellow.png",
    "star_5point_pink.png",
    "yellow_droplets.png",
    "dot_lavender.png",
)


@dataclass(frozen=True)
class RecapSlideResult:
    slide: str
    image_base64: str
    mime_type: str
    data_uri: str
    output_path: Path
    is_animated: bool = True
    frames: int = DEFAULT_FRAMES


@dataclass(frozen=True)
class IntroRecapResult:
    customer_id: str
    images: list[RecapSlideResult]


def _parse_size(size: str) -> tuple[int, int]:
    width_str, sep, height_str = size.lower().partition("x")
    if not sep:
        raise ValueError(f"Invalid image size: {size!r}")
    width, height = int(width_str), int(height_str)
    if width <= 0 or height <= 0:
        raise ValueError(f"Invalid image dimensions: {size!r}")
    return width, height


def _parse_year(value: str) -> int | None:
    """SUMMARY_YEAR as an int for DB filtering, or None to skip the filter."""
    text = value.strip()
    if text.isdigit() and 1900 <= int(text) <= 9999:
        return int(text)
    return None


def _safe_filename_segment(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_-]", "_", value.strip())
    return cleaned[:48] or "guest"


class IntroRecapService:
    """Render intro and spending summary recap slides using .env config."""

    def __init__(
        self,
        *,
        background_path: Path,
        icons_dir: Path,
        brands_dir: Path,
        title_font_path: Path,
        subtitle_font_path: Path,
        output_dir: Path,
        title: str = DEFAULT_INTRO_TITLE,
        subtitle_line1: str = DEFAULT_INTRO_SUBTITLE_LINE1,
        subtitle_line2: str = DEFAULT_INTRO_SUBTITLE_LINE2,
        size: str = DEFAULT_INTRO_SIZE,
        output_format: RecapOutputFormat = DEFAULT_OUTPUT_FORMAT,
        frames: int = DEFAULT_FRAMES,
        fps: int = DEFAULT_FPS,
        include_stars: bool = True,
        include_cart: bool = True,
        summary_year: str = DEFAULT_SUMMARY_YEAR,
        summary_transactions: str = DEFAULT_SUMMARY_TRANSACTIONS,
        summary_total_spend: str = DEFAULT_SUMMARY_TOTAL_SPEND,
        summary_total_savings: str = DEFAULT_SUMMARY_TOTAL_SAVINGS,
        summary_frames: int = DEFAULT_SUMMARY_FRAMES,
        summary_fps: int = DEFAULT_SUMMARY_FPS,
        products_title_line1: str = DEFAULT_PRODUCTS_TITLE_LINE1,
        products_title_line2: str = DEFAULT_PRODUCTS_TITLE_LINE2,
        products_title_line3: str = DEFAULT_PRODUCTS_TITLE_LINE3,
        top_brand_title_line1: str = DEFAULT_TOP_BRAND_TITLE_LINE1,
        top_brand_title_line2: str = DEFAULT_TOP_BRAND_TITLE_LINE2,
        top_brand_default_chain: str = DEFAULT_TOP_BRAND_CHAIN,
        top_brand_default_visits: int = DEFAULT_TOP_BRAND_VISITS,
        outro_title_line1: str = DEFAULT_OUTRO_TITLE_LINE1,
        outro_year: str = DEFAULT_OUTRO_YEAR,
        outro_thanks_line1: str = DEFAULT_OUTRO_THANKS_LINE1,
        outro_thanks_line2: str = DEFAULT_OUTRO_THANKS_LINE2,
        outro_footer_line1: str = DEFAULT_OUTRO_FOOTER_LINE1,
        outro_footer_line2: str = DEFAULT_OUTRO_FOOTER_LINE2,
        orders_repo: PostgresOrdersRepository | None = None,
        renderer: PlaywrightIntroRenderer | None = None,
    ) -> None:
        self.background_path = background_path
        self.icons_dir = icons_dir
        self.brands_dir = brands_dir
        self.title_font_path = title_font_path
        self.subtitle_font_path = subtitle_font_path
        self.output_dir = output_dir
        self.title = title
        self.subtitle_line1 = subtitle_line1
        self.subtitle_line2 = subtitle_line2
        self.size = size
        self.output_format = output_format
        self.frames = frames
        self.fps = fps
        self.include_stars = include_stars
        self.include_cart = include_cart
        self.summary_year = summary_year
        self.summary_transactions = summary_transactions
        self.summary_total_spend = summary_total_spend
        self.summary_total_savings = summary_total_savings
        self.summary_frames = summary_frames
        self.summary_fps = summary_fps
        self.products_title_line1 = products_title_line1
        self.products_title_line2 = products_title_line2
        self.products_title_line3 = products_title_line3
        self.top_brand_title_line1 = top_brand_title_line1
        self.top_brand_title_line2 = top_brand_title_line2
        self.top_brand_default_chain = top_brand_default_chain
        self.top_brand_default_visits = top_brand_default_visits
        self.outro_title_line1 = outro_title_line1
        self.outro_year = outro_year
        self.outro_thanks_line1 = outro_thanks_line1
        self.outro_thanks_line2 = outro_thanks_line2
        self.outro_footer_line1 = outro_footer_line1
        self.outro_footer_line2 = outro_footer_line2
        self._orders_repo = orders_repo
        self._renderer = renderer
        self._capacity = BoundedSemaphore(1)

    @classmethod
    def from_settings(cls, settings: Settings) -> "IntroRecapService":
        if not INTRO_BACKGROUND_PATH.is_file():
            raise FileNotFoundError(
                f"Intro background not found: {INTRO_BACKGROUND_PATH}"
            )
        for font_path in (
            DANCING_SCRIPT_BOLD_PATH,
            DANCING_SCRIPT_SEMIBOLD_PATH,
        ):
            if not font_path.is_file():
                raise FileNotFoundError(
                    f"Dancing Script font not found: {font_path}"
                )
        for icon_name in REQUIRED_ICONS:
            icon_path = INTRO_ICONS_DIR / icon_name
            if not icon_path.is_file():
                raise FileNotFoundError(f"Intro icon not found: {icon_path}")
        for brand_name, *_ in SUMMARY_BRAND_LAYOUT:
            brand_path = BRANDS_DIR / brand_name
            if not brand_path.is_file():
                raise FileNotFoundError(
                    f"Brand logo not found: {brand_path}"
                )
        return cls(
            background_path=INTRO_BACKGROUND_PATH,
            icons_dir=INTRO_ICONS_DIR,
            brands_dir=BRANDS_DIR,
            title_font_path=DANCING_SCRIPT_BOLD_PATH,
            subtitle_font_path=DANCING_SCRIPT_SEMIBOLD_PATH,
            output_dir=settings.OUTPUT_DIR,
            title=settings.INTRO_TITLE,
            subtitle_line1=settings.INTRO_SUBTITLE_LINE1,
            subtitle_line2=settings.INTRO_SUBTITLE_LINE2,
            size=settings.INTRO_IMAGE_SIZE,
            output_format=settings.INTRO_OUTPUT_FORMAT,
            frames=settings.INTRO_FRAMES,
            fps=settings.INTRO_FPS,
            include_stars=settings.INTRO_INCLUDE_STARS,
            include_cart=settings.INTRO_INCLUDE_CART,
            summary_year=settings.SUMMARY_YEAR,
            summary_transactions=settings.SUMMARY_TRANSACTIONS,
            summary_total_spend=settings.SUMMARY_TOTAL_SPEND,
            summary_total_savings=settings.SUMMARY_TOTAL_SAVINGS,
            summary_frames=settings.SUMMARY_FRAMES,
            summary_fps=settings.SUMMARY_FPS,
            products_title_line1=settings.PRODUCTS_TITLE_LINE1,
            products_title_line2=settings.PRODUCTS_TITLE_LINE2,
            products_title_line3=settings.PRODUCTS_TITLE_LINE3,
            top_brand_title_line1=settings.TOP_BRAND_TITLE_LINE1,
            top_brand_title_line2=settings.TOP_BRAND_TITLE_LINE2,
            top_brand_default_chain=settings.TOP_BRAND_DEFAULT_CHAIN,
            top_brand_default_visits=settings.TOP_BRAND_DEFAULT_VISITS,
            outro_title_line1=settings.OUTRO_TITLE_LINE1,
            outro_year=settings.OUTRO_YEAR,
            outro_thanks_line1=settings.OUTRO_THANKS_LINE1,
            outro_thanks_line2=settings.OUTRO_THANKS_LINE2,
            outro_footer_line1=settings.OUTRO_FOOTER_LINE1,
            outro_footer_line2=settings.OUTRO_FOOTER_LINE2,
            orders_repo=PostgresOrdersRepository(
                dsn=settings.resolved_database_url(),
                connect_timeout=settings.DB_CONNECT_TIMEOUT_SECONDS,
            ),
        )

    def close(self) -> None:
        if self._renderer is not None:
            self._renderer.close()

    def _get_renderer(self) -> PlaywrightIntroRenderer:
        if self._renderer is None:
            self._renderer = PlaywrightIntroRenderer()
        return self._renderer

    def generate(self, customer_id: str) -> IntroRecapResult:
        if not self._capacity.acquire(blocking=False):
            raise RecapBusyError("A recap is already being generated")
        try:
            return self._generate(customer_id)
        finally:
            self._capacity.release()

    def _encode_svg_slide(
        self,
        *,
        slide_name: str,
        svg_content: str,
        safe_id: str,
        batch_id: str,
    ) -> RecapSlideResult:
        svg_bytes = svg_content.encode("utf-8")
        output_path = (
            self.output_dir / f"{slide_name}_{safe_id}_{batch_id}.svg"
        )
        output_path.write_bytes(svg_bytes)
        encoded = base64.b64encode(svg_bytes).decode("ascii")
        mime_type = "image/svg+xml"
        return RecapSlideResult(
            slide=slide_name,
            image_base64=encoded,
            mime_type=mime_type,
            data_uri=f"data:{mime_type};base64,{encoded}",
            output_path=output_path,
            is_animated=True,
            frames=1,
        )

    def _render_slide(
        self,
        *,
        slide_name: str,
        html_content: str,
        width: int,
        height: int,
        frames: int,
        fps: int,
        safe_id: str,
        batch_id: str,
        loop: int = 0,
    ) -> RecapSlideResult:
        duration_ms = max(20, round(1000 / max(1, fps)))
        animated_bytes, mime_type = self._get_renderer().render_animation(
            html_content,
            width=width,
            height=height,
            frame_count=frames,
            duration_ms=duration_ms,
            output_format=(
                "gif" if self.output_format == "gif" else "webp"
            ),
            loop=loop,
        )
        ext = "gif" if self.output_format == "gif" else "webp"
        output_path = (
            self.output_dir / f"{slide_name}_{safe_id}_{batch_id}.{ext}"
        )
        output_path.write_bytes(animated_bytes)
        encoded = base64.b64encode(animated_bytes).decode("ascii")
        return RecapSlideResult(
            slide=slide_name,
            image_base64=encoded,
            mime_type=mime_type,
            data_uri=f"data:{mime_type};base64,{encoded}",
            output_path=output_path,
            is_animated=True,
            frames=frames,
        )

    def _generate(self, customer_id: str) -> IntroRecapResult:
        started = perf_counter()
        width, height = _parse_size(self.size)
        total_spend = self.summary_total_spend
        total_savings = self.summary_total_savings
        top_chain_name: str | None = self.top_brand_default_chain
        top_chain_visits = self.top_brand_default_visits
        transaction_count = self.summary_transactions
        if self._orders_repo is not None:
            stats = self._orders_repo.get_customer_spending(
                customer_id, year=_parse_year(self.summary_year),
            )
            transaction_count = str(stats.order_count)
            total_spend = format_vnd(stats.total_spend)
            total_savings = format_vnd(stats.total_discount)
            top_chain_name = stats.top_chain_name
            top_chain_visits = stats.top_chain_visits

        brand_filename, brand_label = resolve_brand_asset(top_chain_name)

        self.output_dir.mkdir(parents=True, exist_ok=True)
        safe_id = _safe_filename_segment(customer_id)
        batch_id = uuid4().hex

        if self.output_format == "svg":
            svg_1 = build_intro_svg(
                width=width,
                height=height,
                background_path=self.background_path,
                icons_dir=self.icons_dir,
                title_font_path=self.title_font_path,
                subtitle_font_path=self.subtitle_font_path,
                title=self.title,
                subtitle_line1=self.subtitle_line1,
                subtitle_line2=self.subtitle_line2,
                include_stars=self.include_stars,
                include_cart=self.include_cart,
            )
            svg_2 = build_summary_svg(
                width=width,
                height=height,
                background_path=self.background_path,
                icons_dir=self.icons_dir,
                brands_dir=self.brands_dir,
                title_font_path=self.title_font_path,
                subtitle_font_path=self.subtitle_font_path,
                year=self.summary_year,
                transaction_count=transaction_count,
                total_spend=total_spend,
                total_savings=total_savings,
                include_stars=self.include_stars,
            )
            svg_3 = build_products_svg(
                width=width,
                height=height,
                background_path=self.background_path,
                icons_dir=self.icons_dir,
                title_font_path=self.title_font_path,
                subtitle_font_path=self.subtitle_font_path,
                title_line1=self.products_title_line1,
                title_line2=self.products_title_line2,
                title_line3=self.products_title_line3,
                include_stars=self.include_stars,
            )
            svg_4 = build_top_brand_svg(
                width=width,
                height=height,
                background_path=self.background_path,
                icons_dir=self.icons_dir,
                brands_dir=self.brands_dir,
                title_font_path=self.title_font_path,
                subtitle_font_path=self.subtitle_font_path,
                brand_filename=brand_filename,
                brand_label=brand_label,
                visit_count=top_chain_visits,
                title_line1=self.top_brand_title_line1,
                title_line2=self.top_brand_title_line2,
                include_stars=self.include_stars,
            )
            svg_5 = build_outro_svg(
                width=width,
                height=height,
                background_path=self.background_path,
                icons_dir=self.icons_dir,
                title_font_path=self.title_font_path,
                subtitle_font_path=self.subtitle_font_path,
                title_line1=self.outro_title_line1,
                year=self.outro_year,
                thanks_line1=self.outro_thanks_line1,
                thanks_line2=self.outro_thanks_line2,
                footer_line1=self.outro_footer_line1,
                footer_line2=self.outro_footer_line2,
                include_stars=self.include_stars,
            )
            slides = [
                self._encode_svg_slide(
                    slide_name="image_1",
                    svg_content=svg_1,
                    safe_id=safe_id,
                    batch_id=batch_id,
                ),
                self._encode_svg_slide(
                    slide_name="image_2",
                    svg_content=svg_2,
                    safe_id=safe_id,
                    batch_id=batch_id,
                ),
                self._encode_svg_slide(
                    slide_name="image_3",
                    svg_content=svg_3,
                    safe_id=safe_id,
                    batch_id=batch_id,
                ),
                self._encode_svg_slide(
                    slide_name="image_4",
                    svg_content=svg_4,
                    safe_id=safe_id,
                    batch_id=batch_id,
                ),
                self._encode_svg_slide(
                    slide_name="image_5",
                    svg_content=svg_5,
                    safe_id=safe_id,
                    batch_id=batch_id,
                ),
            ]
        else:
            intro_html = build_intro_html(
                width=width,
                height=height,
                background_path=self.background_path,
                icons_dir=self.icons_dir,
                title_font_path=self.title_font_path,
                subtitle_font_path=self.subtitle_font_path,
                title=self.title,
                subtitle_line1=self.subtitle_line1,
                subtitle_line2=self.subtitle_line2,
                include_stars=self.include_stars,
                include_cart=self.include_cart,
            )
            summary_html = build_summary_html(
                width=width,
                height=height,
                background_path=self.background_path,
                icons_dir=self.icons_dir,
                brands_dir=self.brands_dir,
                title_font_path=self.title_font_path,
                subtitle_font_path=self.subtitle_font_path,
                year=self.summary_year,
                transaction_count=transaction_count,
                total_spend=total_spend,
                total_savings=total_savings,
                include_stars=self.include_stars,
            )
            products_html = build_products_html(
                width=width,
                height=height,
                background_path=self.background_path,
                icons_dir=self.icons_dir,
                title_font_path=self.title_font_path,
                subtitle_font_path=self.subtitle_font_path,
                title_line1=self.products_title_line1,
                title_line2=self.products_title_line2,
                title_line3=self.products_title_line3,
                include_stars=self.include_stars,
            )
            top_brand_html = build_top_brand_html(
                width=width,
                height=height,
                background_path=self.background_path,
                icons_dir=self.icons_dir,
                brands_dir=self.brands_dir,
                title_font_path=self.title_font_path,
                subtitle_font_path=self.subtitle_font_path,
                brand_filename=brand_filename,
                visit_count=top_chain_visits,
                title_line1=self.top_brand_title_line1,
                title_line2=self.top_brand_title_line2,
                include_stars=self.include_stars,
            )
            outro_html = build_outro_html(
                width=width,
                height=height,
                background_path=self.background_path,
                icons_dir=self.icons_dir,
                title_font_path=self.title_font_path,
                subtitle_font_path=self.subtitle_font_path,
                title_line1=self.outro_title_line1,
                year=self.outro_year,
                thanks_line1=self.outro_thanks_line1,
                thanks_line2=self.outro_thanks_line2,
                footer_line1=self.outro_footer_line1,
                footer_line2=self.outro_footer_line2,
                include_stars=self.include_stars,
            )
            slides = [
                self._render_slide(
                    slide_name="image_1",
                    html_content=intro_html,
                    width=width,
                    height=height,
                    frames=self.frames,
                    fps=self.fps,
                    safe_id=safe_id,
                    batch_id=batch_id,
                    loop=0,
                ),
                self._render_slide(
                    slide_name="image_2",
                    html_content=summary_html,
                    width=width,
                    height=height,
                    frames=self.summary_frames,
                    fps=self.summary_fps,
                    safe_id=safe_id,
                    batch_id=batch_id,
                    loop=1,
                ),
                self._render_slide(
                    slide_name="image_3",
                    html_content=products_html,
                    width=width,
                    height=height,
                    frames=self.summary_frames,
                    fps=self.summary_fps,
                    safe_id=safe_id,
                    batch_id=batch_id,
                    loop=0,
                ),
                self._render_slide(
                    slide_name="image_4",
                    html_content=top_brand_html,
                    width=width,
                    height=height,
                    frames=self.summary_frames,
                    fps=self.summary_fps,
                    safe_id=safe_id,
                    batch_id=batch_id,
                    loop=0,
                ),
                self._render_slide(
                    slide_name="image_5",
                    html_content=outro_html,
                    width=width,
                    height=height,
                    frames=self.summary_frames,
                    fps=self.summary_fps,
                    safe_id=safe_id,
                    batch_id=batch_id,
                    loop=0,
                ),
            ]

        logger.info(
            "Rendered %s animated recap slides for customer=%s in %.2fs",
            len(slides), customer_id, perf_counter() - started,
        )
        return IntroRecapResult(customer_id=customer_id, images=slides)
