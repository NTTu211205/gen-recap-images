# Render the 4 animated MWG recap slides as self-contained SVG.
# Text comes from .env; spend, savings and top chain come from PostgreSQL.

import base64
import hashlib
import logging
import os
import re
import threading
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from threading import BoundedSemaphore
from time import perf_counter
from uuid import uuid4

from src.core.config import Settings
from src.core.paths import (
    BRANDS_DIR,
    INTRO_BACKGROUND_PATH,
    INTRO_ICONS_DIR,
)
from src.db.orders_repository import (
    DatabaseConnectionError,
    PostgresOrdersRepository,
    format_vnd,
    resolve_brand_asset,
)
from src.imaging.gif_render import GifSlide, SvgGifRenderer
from src.imaging.svg_animation import (
    SUMMARY_BRAND_LAYOUT,
    build_intro_svg,
    build_outro_svg,
    build_summary_svg,
    build_top_brand_svg,
)

logger = logging.getLogger(__name__)


class RecapBusyError(RuntimeError):
    """The process is already generating a recap."""


class NoOrdersInYearError(LookupError):
    """The customer exists but has no counted order in SUMMARY_YEAR."""

    def __init__(self, customer_id: str, message: str) -> None:
        super().__init__(message)
        self.customer_id = customer_id
        self.message = message


DEFAULT_INTRO_TITLE = "Cùng MWG"
DEFAULT_INTRO_SUBTITLE_LINE1 = "Nhìn lại năm qua"
DEFAULT_INTRO_SUBTITLE_LINE2 = "bạn đã mua những gì?"
DEFAULT_INTRO_SIZE = "720x1280"
DEFAULT_SUMMARY_YEAR = "2026"
DEFAULT_SUMMARY_TRANSACTIONS = "30"
DEFAULT_SUMMARY_TOTAL_SPEND = "20.000.000"
DEFAULT_SUMMARY_TOTAL_SAVINGS = "20000"
DEFAULT_NO_ORDERS_MESSAGE = "Bạn không có đơn hàng nào trong năm {year}"
DEFAULT_TOP_BRAND_TITLE_LINE1 = "Chuỗi cửa hàng bạn"
DEFAULT_TOP_BRAND_TITLE_LINE2 = "mua nhiều nhất"
DEFAULT_TOP_BRAND_CHAIN = "Điện Máy Xanh"
DEFAULT_TOP_BRAND_VISITS = 12
DEFAULT_OUTRO_TITLE_LINE1 = "Chúc mừng năm mới"
DEFAULT_OUTRO_YEAR = "2027"
DEFAULT_OUTRO_THANKS_LINE1 = "Cảm ơn bạn đã đồng hành"
DEFAULT_OUTRO_THANKS_LINE2 = "cùng MWG"
DEFAULT_OUTRO_FOOTER_LINE1 = "Cùng MWG tạo ra những trải nghiệm"
DEFAULT_OUTRO_FOOTER_LINE2 = "mua sắm đáng nhớ nhé!"

# The outro intro (fireworks + typed lines) lasts ~5.3s; play slightly faster
# so the whole reveal finishes with a brief hold inside the 5s GIF slot.
GIF_SLIDE_SPEED = {"image_4": 1.25}
# Slides built only from .env text (no customer data): identical for every
# customer, so the GIF renderer captures them once and reuses the frames.
GIF_STATIC_SLIDES = frozenset({"image_1", "image_4"})
_GIF_CACHE_VERSION = "fastoctree-fs-v3"
_MP4_CACHE_VERSION = "x264-bt709-v1"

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
    frames: int = 1


@dataclass(frozen=True)
class GifRecapResult:
    customer_id: str
    gif: bytes
    output_path: Path


@dataclass(frozen=True)
class VideoRecapResult:
    customer_id: str
    video: bytes
    output_path: Path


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
    """Render the 4 recap slides (SVG) from .env text and DB metrics."""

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
        include_stars: bool = True,
        include_cart: bool = True,
        summary_year: str = DEFAULT_SUMMARY_YEAR,
        summary_transactions: str = DEFAULT_SUMMARY_TRANSACTIONS,
        summary_total_spend: str = DEFAULT_SUMMARY_TOTAL_SPEND,
        summary_total_savings: str = DEFAULT_SUMMARY_TOTAL_SAVINGS,
        no_orders_message: str = DEFAULT_NO_ORDERS_MESSAGE,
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
        gif_size: str = "1080x1920",
        gif_fps: int = 12,
        gif_slide_seconds: tuple[float, ...] = (3.0, 8.0, 8.0, 5.0),
        gif_workers: int = 4,
        gif_cache: bool = True,
        video_fps: int = 24,
        video_crf: int = 20,
        video_preset: str = "veryfast",
        gif_renderer: SvgGifRenderer | None = None,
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
        self.include_stars = include_stars
        self.include_cart = include_cart
        self.summary_year = summary_year
        self.summary_transactions = summary_transactions
        self.summary_total_spend = summary_total_spend
        self.summary_total_savings = summary_total_savings
        self.no_orders_message = no_orders_message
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
        self.gif_size = gif_size
        self.gif_fps = gif_fps
        self.gif_slide_seconds = gif_slide_seconds
        self.gif_workers = gif_workers
        self.gif_cache = gif_cache
        self.video_fps = video_fps
        self.video_crf = video_crf
        self.video_preset = video_preset
        self._gif_renderer = gif_renderer
        self._capacity = BoundedSemaphore(1)

    @classmethod
    def from_settings(cls, settings: Settings) -> "IntroRecapService":
        if not INTRO_BACKGROUND_PATH.is_file():
            raise FileNotFoundError(
                f"Intro background not found: {INTRO_BACKGROUND_PATH}"
            )
        title_font_path, subtitle_font_path = settings.font_paths()
        for env_name, font_path in (
            ("FONT_FILE", title_font_path),
            ("FONT_SUBTITLE_FILE", subtitle_font_path),
        ):
            if not font_path.is_file():
                raise FileNotFoundError(
                    f"Font not found: {font_path} (check {env_name} in .env)"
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
            title_font_path=title_font_path,
            subtitle_font_path=subtitle_font_path,
            output_dir=settings.OUTPUT_DIR,
            title=settings.INTRO_TITLE,
            subtitle_line1=settings.INTRO_SUBTITLE_LINE1,
            subtitle_line2=settings.INTRO_SUBTITLE_LINE2,
            size=settings.INTRO_IMAGE_SIZE,
            include_stars=settings.INTRO_INCLUDE_STARS,
            include_cart=settings.INTRO_INCLUDE_CART,
            summary_year=settings.SUMMARY_YEAR,
            summary_transactions=settings.SUMMARY_TRANSACTIONS,
            summary_total_spend=settings.SUMMARY_TOTAL_SPEND,
            summary_total_savings=settings.SUMMARY_TOTAL_SAVINGS,
            no_orders_message=settings.NO_ORDERS_MESSAGE,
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
            gif_size=settings.GIF_SIZE,
            gif_fps=settings.GIF_FPS,
            gif_slide_seconds=settings.gif_slide_seconds(),
            gif_workers=settings.GIF_WORKERS,
            gif_cache=settings.GIF_CACHE,
            video_fps=settings.VIDEO_FPS,
            video_crf=settings.VIDEO_CRF,
            video_preset=settings.VIDEO_PRESET,
        )

    def check_database_connection(self) -> None:
        """Fail fast if PostgreSQL is not configured or unreachable."""
        if self._orders_repo is None:
            raise DatabaseConnectionError(
                "Database repository is not configured",
            )
        self._orders_repo.check_connection()

    def close(self) -> None:
        if self._gif_renderer is not None:
            self._gif_renderer.close()

    def warm_up_gif(self) -> None:
        """Launch Chromium and capture the customer-independent slides
        (GIF frames, then MP4 segments) in the background, so the first
        GIF/MP4 only captures image_2/image_3."""
        self._get_gif_renderer().warm_up()
        threading.Thread(
            target=self._prepare_static_gif_slides,
            name="gif-static-warmup", daemon=True,
        ).start()

    def _prepare_static_gif_slides(self) -> None:
        renderer = self._get_gif_renderer()
        slides = self._gif_slides(self._build_static_svgs())
        for label, prepare in (
            ("GIF", renderer.prepare), ("MP4", renderer.prepare_video),
        ):
            try:
                prepare(slides)
            except Exception as error:
                logger.warning(
                    "Preparing static %s slides failed (%s)",
                    label, type(error).__name__,
                )

    def _gif_slides(self, svgs: list[tuple[str, str]]) -> list[GifSlide]:
        seconds = dict(zip(
            ("image_1", "image_2", "image_3", "image_4"),
            self.gif_slide_seconds,
        ))
        return [
            GifSlide(
                svg, GIF_SLIDE_SPEED.get(name, 1.0), seconds[name],
                reuse=name in GIF_STATIC_SLIDES,
            )
            for name, svg in svgs
        ]

    def _get_gif_renderer(self) -> SvgGifRenderer:
        if self._gif_renderer is None:
            width, height = _parse_size(self.gif_size)
            self._gif_renderer = SvgGifRenderer(
                width=width, height=height, fps=self.gif_fps,
                seconds_per_slide=3.0, workers=self.gif_workers,
                video_fps=self.video_fps, video_crf=self.video_crf,
                video_preset=self.video_preset,
            )
        return self._gif_renderer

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

    def _build_svgs(self, customer_id: str) -> list[tuple[str, str]]:
        """Query the DB once and build the 4 slides as SVG markup."""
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
            if stats.order_count == 0:
                raise NoOrdersInYearError(
                    customer_id,
                    self.no_orders_message.replace(
                        "{year}", self.summary_year,
                    ),
                )
            transaction_count = str(stats.order_count)
            total_spend = format_vnd(stats.total_spend)
            total_savings = format_vnd(stats.total_discount)
            top_chain_name = stats.top_chain_name
            top_chain_visits = stats.top_chain_visits

        brand_filename, brand_label = resolve_brand_asset(top_chain_name)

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
        svg_3 = build_top_brand_svg(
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
        svg_1, svg_4 = (svg for _, svg in self._build_static_svgs())
        return [
            ("image_1", svg_1), ("image_2", svg_2),
            ("image_3", svg_3), ("image_4", svg_4),
        ]

    def _build_static_svgs(self) -> list[tuple[str, str]]:
        """image_1 and image_4: built from .env text only."""
        width, height = _parse_size(self.size)
        svg_1 = build_intro_svg(
            width=width,
            height=height,
            background_path=self.background_path,
            icons_dir=self.icons_dir,
            title_font_path=self.title_font_path,
            subtitle_font_path=self.subtitle_font_path,
            title=self.title,
            year=self.summary_year,
            subtitle_line1=self.subtitle_line1,
            subtitle_line2=self.subtitle_line2,
            include_stars=self.include_stars,
            include_cart=self.include_cart,
        )
        svg_4 = build_outro_svg(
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
        return [("image_1", svg_1), ("image_4", svg_4)]

    def _generate(self, customer_id: str) -> IntroRecapResult:
        started = perf_counter()
        svgs = self._build_svgs(customer_id)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        safe_id = _safe_filename_segment(customer_id)
        batch_id = uuid4().hex
        slides = [
            self._encode_svg_slide(
                slide_name=name, svg_content=svg,
                safe_id=safe_id, batch_id=batch_id,
            )
            for name, svg in svgs
        ]
        logger.info(
            "Rendered %s SVG recap slides for customer=%s in %.2fs",
            len(slides), customer_id, perf_counter() - started,
        )
        return IntroRecapResult(customer_id=customer_id, images=slides)

    def _media_cache_path(
        self, slides: list[GifSlide], kind: str, settings: tuple,
    ) -> Path:
        """Content address: same SVGs (same DB numbers, same .env text) and
        same output settings give the same file, so a repeat call is
        instant."""
        digest = hashlib.sha256(
            repr((settings[0], self.gif_size, *settings[1:],
                  [(s.speed, s.seconds) for s in slides])).encode("utf-8"),
        )
        for slide in slides:
            digest.update(slide.svg.encode("utf-8"))
        return (
            self.output_dir / f"{kind}_cache"
            / f"{digest.hexdigest()[:32]}.{kind}"
        )

    def _gif_cache_path(self, slides: list[GifSlide]) -> Path:
        return self._media_cache_path(
            slides, "gif", (_GIF_CACHE_VERSION, self.gif_fps),
        )

    def _mp4_cache_path(self, slides: list[GifSlide]) -> Path:
        return self._media_cache_path(
            slides, "mp4",
            (_MP4_CACHE_VERSION, self.video_fps, self.video_crf,
             self.video_preset),
        )

    def _generate_media(
        self, customer_id: str, kind: str,
        cache_path: Callable[[list[GifSlide]], Path],
        render: Callable[[list[GifSlide]], bytes],
    ) -> tuple[bytes, Path]:
        if not self._capacity.acquire(blocking=False):
            raise RecapBusyError("A recap is already being generated")
        try:
            started = perf_counter()
            slides = self._gif_slides(self._build_svgs(customer_id))
            output_path = cache_path(slides)
            if self.gif_cache and output_path.is_file():
                data = output_path.read_bytes()
                source = "cache"
            else:
                data = render(slides)
                output_path.parent.mkdir(parents=True, exist_ok=True)
                temp = output_path.with_name(
                    f"{output_path.stem}.{os.getpid()}.tmp",
                )
                temp.write_bytes(data)
                os.replace(temp, output_path)
                source = "rendered"
            logger.info(
                "Recap %s (%.1f MB, %s) for customer=%s in %.2fs",
                kind.upper(), len(data) / 1e6, source, customer_id,
                perf_counter() - started,
            )
            return data, output_path
        finally:
            self._capacity.release()

    def generate_gif(self, customer_id: str) -> GifRecapResult:
        """All 4 slides in one looping GIF, timed by GIF_SLIDE_SECONDS."""
        gif, path = self._generate_media(
            customer_id, "gif", self._gif_cache_path,
            lambda slides: self._get_gif_renderer().render(slides),
        )
        return GifRecapResult(customer_id, gif, path)

    def generate_mp4(self, customer_id: str) -> VideoRecapResult:
        """All 4 slides back to back in one H.264 MP4 (VIDEO_FPS),
        timed by GIF_SLIDE_SECONDS."""
        video, path = self._generate_media(
            customer_id, "mp4", self._mp4_cache_path,
            lambda slides: self._get_gif_renderer().render_video(slides),
        )
        return VideoRecapResult(customer_id, video, path)
