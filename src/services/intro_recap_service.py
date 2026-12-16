# Render the 5 animated MWG recap slides as self-contained SVG from .env
# text and the customer's orders in SUMMARY_YEAR: the cover (image_1), the
# order count, savings and total spend (image_2), the chains the customer
# bought at (image_3), the most bought chain (image_4) and the Tết greeting
# (image_5).

import base64
import hashlib
import logging
import os
import re
import threading
from decimal import ROUND_HALF_UP, Decimal
from dataclasses import dataclass
from pathlib import Path
from threading import BoundedSemaphore
from time import perf_counter
from uuid import uuid4

from src.core.config import Settings
from src.core.paths import (
    BACKGROUND_DIR,
    BRANDS_DIR,
    DEFAULT_FONT_FILES,
    INTRO_ICONS_DIR,
)
from src.db.orders_repository import (
    DatabaseConnectionError,
    PostgresOrdersRepository,
    resolve_brand_asset,
)
from src.imaging.gif_render import GifSlide, SvgGifRenderer
from src.imaging.infographic_slides import (
    CHAINS,
    SLIDE_ICONS,
    PosterFonts,
    SlideText,
    SpendingData,
    build_cover_svg,
    build_network_svg,
    build_outro_svg,
    build_spending_svg,
    build_top_chain_svg,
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


DEFAULT_POSTER_FONTS = PosterFonts(
    medium=BACKGROUND_DIR / DEFAULT_FONT_FILES["FONT_MEDIUM_FILE"],
    semibold=BACKGROUND_DIR / DEFAULT_FONT_FILES["FONT_SEMIBOLD_FILE"],
    black=BACKGROUND_DIR / DEFAULT_FONT_FILES["FONT_BLACK_FILE"],
)
DEFAULT_INTRO_SIZE = "720x1280"
DEFAULT_SUMMARY_YEAR = "2026"
DEFAULT_NO_ORDERS_MESSAGE = "Bạn không có đơn hàng nào trong năm {year}"

SLIDE_NAMES = ("image_1", "image_2", "image_3", "image_4", "image_5")
# Per-slide playback speed in the GIF (every slide fits its slot at 1x).
GIF_SLIDE_SPEED: dict[str, float] = {}
# Slides built only from .env text (no customer data): identical for every
# customer, so the GIF renderer captures them once and reuses the frames.
GIF_STATIC_SLIDES = frozenset({"image_1", "image_5"})
_GIF_CACHE_VERSION = "infographic-recap-v16-nosave-cnt"


@dataclass(frozen=True)
class CustomerSlideData:
    """What image_2-4 show about the customer."""
    spending: SpendingData  # image_2
    # CHAINS keys the customer bought at, by first visit (image_3)
    visited_chains: tuple[str, ...]
    top_chain: str  # a key of infographic_slides.CHAINS (image_4)
    top_chain_label: str  # its display name
    top_chain_visits: int


def chain_key(chain_name: str | None) -> str:
    """DB chain_name -> CHAINS key (unknown chains count as Điện máy
    XANH, like resolve_brand_asset)."""
    filename, _ = resolve_brand_asset(chain_name)
    key = filename.removeprefix("store_").removesuffix(".png")
    return key if key in CHAINS else "dienmayxanh"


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


def _whole_vnd(amount: Decimal) -> int:
    """Round a DB amount to whole đồng, like format_vnd."""
    return int(Decimal(amount).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _safe_filename_segment(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_-]", "_", value.strip())
    return cleaned[:48] or "guest"


class IntroRecapService:
    """Render the 5 recap slides (SVG) from .env text and DB stats."""

    def __init__(
        self,
        *,
        icons_dir: Path,
        output_dir: Path,
        brands_dir: Path = BRANDS_DIR,
        fonts: PosterFonts = DEFAULT_POSTER_FONTS,
        slide_text: SlideText | None = None,
        size: str = DEFAULT_INTRO_SIZE,
        summary_year: str = DEFAULT_SUMMARY_YEAR,
        no_orders_message: str = DEFAULT_NO_ORDERS_MESSAGE,
        orders_repo: PostgresOrdersRepository | None = None,
        gif_size: str = "1080x1920",
        gif_fps: int = 12,
        gif_slide_seconds: tuple[float, ...] = (4.0, 6.0, 7.0, 6.0, 5.0),
        gif_workers: int = 4,
        gif_cache: bool = True,
        gif_renderer: SvgGifRenderer | None = None,
    ) -> None:
        self.icons_dir = icons_dir
        self.brands_dir = brands_dir
        self.output_dir = output_dir
        self.fonts = fonts
        self.slide_text = slide_text or SlideText(year=summary_year)
        self.size = size
        self.summary_year = summary_year
        self.no_orders_message = no_orders_message
        self._orders_repo = orders_repo
        self.gif_size = gif_size
        self.gif_fps = gif_fps
        self.gif_slide_seconds = gif_slide_seconds
        self.gif_workers = gif_workers
        self.gif_cache = gif_cache
        self._gif_renderer = gif_renderer
        self._capacity = BoundedSemaphore(1)

    @classmethod
    def from_settings(cls, settings: Settings) -> "IntroRecapService":
        font_paths = settings.font_paths()
        for env_name, font_path in font_paths.items():
            if not font_path.is_file():
                raise FileNotFoundError(
                    f"Font not found: {font_path} (check {env_name} in .env)"
                )
        images = [INTRO_ICONS_DIR / name for name in SLIDE_ICONS] + [
            BRANDS_DIR / f"{key}.png" for key in CHAINS
        ]
        for image_path in images:
            if not image_path.is_file():
                raise FileNotFoundError(f"Slide image not found: {image_path}")
        return cls(
            icons_dir=INTRO_ICONS_DIR,
            output_dir=settings.OUTPUT_DIR,
            fonts=PosterFonts(
                medium=font_paths["FONT_MEDIUM_FILE"],
                semibold=font_paths["FONT_SEMIBOLD_FILE"],
                black=font_paths["FONT_BLACK_FILE"],
            ),
            slide_text=SlideText(
                year=settings.SUMMARY_YEAR,
                next_year=settings.OUTRO_YEAR,
                cover_title=settings.COVER_TITLE,
                cover_ribbon=settings.COVER_RIBBON,
                orders_title=settings.ORDERS_TITLE,
                orders_subtitle=settings.ORDERS_SUBTITLE,
                savings_label=settings.SAVINGS_LABEL,
                spend_label=settings.SPEND_LABEL,
                network_title=settings.NETWORK_TITLE,
                network_unit=settings.NETWORK_UNIT,
                network_footer=settings.NETWORK_FOOTER,
                top_chain_title=settings.TOP_CHAIN_TITLE,
                top_chain_orders=settings.TOP_CHAIN_ORDERS,
                outro_title=settings.OUTRO_TITLE,
                outro_wish=settings.OUTRO_WISH,
            ),
            size=settings.INTRO_IMAGE_SIZE,
            summary_year=settings.SUMMARY_YEAR,
            no_orders_message=settings.NO_ORDERS_MESSAGE,
            orders_repo=PostgresOrdersRepository(
                dsn=settings.resolved_database_url(),
                connect_timeout=settings.DB_CONNECT_TIMEOUT_SECONDS,
            ),
            gif_size=settings.GIF_SIZE,
            gif_fps=settings.GIF_FPS,
            gif_slide_seconds=settings.gif_slide_seconds(),
            gif_workers=settings.GIF_WORKERS,
            gif_cache=settings.GIF_CACHE,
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
        """Launch Chromium and capture the static slides (image_1 and
        image_5, the same for every customer) in the background."""
        self._get_gif_renderer().warm_up()
        threading.Thread(
            target=self._prepare_static_gif_slides,
            name="gif-static-warmup", daemon=True,
        ).start()

    def _prepare_static_gif_slides(self) -> None:
        try:
            self._get_gif_renderer().prepare(
                self._gif_slides(self._build_static_svgs()),
            )
        except Exception as error:
            logger.warning(
                "Preparing static GIF slides failed (%s)",
                type(error).__name__,
            )

    def _gif_slides(self, svgs: list[tuple[str, str]]) -> list[GifSlide]:
        seconds = dict(zip(SLIDE_NAMES, self.gif_slide_seconds))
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

    def _customer_data(self, customer_id: str) -> CustomerSlideData:
        """Orders, savings, spend, chains and the most bought chain in
        SUMMARY_YEAR; raise NoOrdersInYearError when the customer has no
        order in it."""
        if self._orders_repo is None:
            return CustomerSlideData(
                SpendingData(0, 0, 0), ("dienmayxanh",), "dienmayxanh",
                "Điện máy XANH", 0,
            )
        stats = self._orders_repo.get_customer_spending(
            customer_id, year=_parse_year(self.summary_year),
        )
        if stats.order_count == 0:
            raise NoOrdersInYearError(
                customer_id,
                self.no_orders_message.replace("{year}", self.summary_year),
            )
        top_chain = chain_key(stats.top_chain_name)
        # orders without a chain_name light no chain; then light the top
        # chain (Điện máy XANH when unknown) so at least one is checked
        visited = tuple(dict.fromkeys(
            chain_key(name) for name in stats.visited_chains
        )) or (top_chain,)
        _, top_chain_label = resolve_brand_asset(stats.top_chain_name)
        return CustomerSlideData(
            spending=SpendingData(
                order_count=stats.order_count,
                savings=_whole_vnd(stats.total_discount),
                total_spend=_whole_vnd(stats.total_spend),
            ),
            visited_chains=visited,
            top_chain=top_chain,
            top_chain_label=top_chain_label,
            # orders without a chain still count as visits
            top_chain_visits=stats.top_chain_visits or stats.order_count,
        )

    def _build_svgs(self, customer_id: str) -> list[tuple[str, str]]:
        """The 5 slides, in order, for this customer."""
        data = self._customer_data(customer_id)
        width, height = _parse_size(self.size)
        static = dict(self._build_static_svgs())
        common = dict(
            width=width, height=height, icons_dir=self.icons_dir,
            fonts=self.fonts, text=self.slide_text,
        )
        return [
            ("image_1", static["image_1"]),
            ("image_2", build_spending_svg(**common, data=data.spending)),
            ("image_3", build_network_svg(
                **common, brands_dir=self.brands_dir,
                visited=data.visited_chains,
            )),
            ("image_4", build_top_chain_svg(
                **common, brands_dir=self.brands_dir, chain=data.top_chain,
                chain_label=data.top_chain_label,
                orders=data.top_chain_visits,
            )),
            ("image_5", static["image_5"]),
        ]

    def _build_static_svgs(self) -> list[tuple[str, str]]:
        """The slides built from .env text only (GIF_STATIC_SLIDES)."""
        width, height = _parse_size(self.size)
        common = dict(
            width=width, height=height, icons_dir=self.icons_dir,
            fonts=self.fonts, text=self.slide_text,
        )
        return [
            ("image_1", build_cover_svg(**common)),
            ("image_5", build_outro_svg(**common)),
        ]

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

    def _gif_cache_path(self, slides: list[GifSlide]) -> Path:
        """Content address: same SVGs (same DB numbers, same .env text) and
        same GIF settings give the same file, so a repeat call is instant."""
        digest = hashlib.sha256(
            repr((_GIF_CACHE_VERSION, self.gif_size, self.gif_fps,
                  [(s.speed, s.seconds) for s in slides])).encode("utf-8"),
        )
        for slide in slides:
            digest.update(slide.svg.encode("utf-8"))
        return self.output_dir / "gif_cache" / f"{digest.hexdigest()[:32]}.gif"

    def generate_gif(self, customer_id: str) -> GifRecapResult:
        """All 5 slides in one looping GIF, timed by GIF_SLIDE_SECONDS."""
        if not self._capacity.acquire(blocking=False):
            raise RecapBusyError("A recap is already being generated")
        try:
            started = perf_counter()
            svgs = self._build_svgs(customer_id)
            slides = self._gif_slides(svgs)
            output_path = self._gif_cache_path(slides)
            if self.gif_cache and output_path.is_file():
                gif = output_path.read_bytes()
                source = "cache"
            else:
                gif = self._get_gif_renderer().render(slides)
                output_path.parent.mkdir(parents=True, exist_ok=True)
                temp = output_path.with_name(
                    f"{output_path.stem}.{os.getpid()}.tmp",
                )
                temp.write_bytes(gif)
                os.replace(temp, output_path)
                source = "rendered"
            logger.info(
                "Recap GIF (%.1f MB, %s) for customer=%s in %.2fs",
                len(gif) / 1e6, source, customer_id,
                perf_counter() - started,
            )
            return GifRecapResult(customer_id, gif, output_path)
        finally:
            self._capacity.release()
