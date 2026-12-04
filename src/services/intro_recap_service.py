# Generate an animated MWG intro image (rising stars) via Playwright.

import base64
import logging
from dataclasses import dataclass
from pathlib import Path
from threading import BoundedSemaphore
from time import perf_counter
from uuid import uuid4

from src.core.config import Settings
from src.core.paths import (
    DANCING_SCRIPT_BOLD_PATH,
    DANCING_SCRIPT_SEMIBOLD_PATH,
    INTRO_BACKGROUND_PATH,
    INTRO_ICONS_DIR,
)
from src.imaging.intro_animation import (
    OutputFormat,
    PlaywrightIntroRenderer,
    build_intro_html,
)
from src.services.recap_service import RecapBusyError

logger = logging.getLogger(__name__)

DEFAULT_INTRO_TITLE = "Cùng MWG"
DEFAULT_INTRO_SUBTITLE_LINE1 = "nhìn lại năm qua bạn"
DEFAULT_INTRO_SUBTITLE_LINE2 = "đã mua những gì"
DEFAULT_INTRO_SIZE = "720x1280"
DEFAULT_OUTPUT_FORMAT: OutputFormat = "webp"
DEFAULT_FRAMES = 50
DEFAULT_FPS = 10

REQUIRED_ICONS = (
    "mwg_logo.png",
    "shopping_cart.png",
    "star_4point_lavender.png",
    "star_4point_yellow.png",
    "star_5point_pink.png",
    "yellow_droplets.png",
    "yellow_circle.png",
    "dot_lavender.png",
    "bottom_wave.png",
)


@dataclass(frozen=True)
class IntroRecapResult:
    image_base64: str
    mime_type: str
    data_uri: str
    output_path: Path
    is_animated: bool = True
    frames: int = DEFAULT_FRAMES


def _parse_size(size: str) -> tuple[int, int]:
    width_str, sep, height_str = size.lower().partition("x")
    if not sep:
        raise ValueError(f"Invalid image size: {size!r}")
    width, height = int(width_str), int(height_str)
    if width <= 0 or height <= 0:
        raise ValueError(f"Invalid image dimensions: {size!r}")
    return width, height


class IntroRecapService:
    """Render an animated rising-star intro image using Playwright."""

    def __init__(
        self,
        *,
        background_path: Path,
        icons_dir: Path,
        title_font_path: Path,
        subtitle_font_path: Path,
        output_dir: Path,
        renderer: PlaywrightIntroRenderer | None = None,
    ) -> None:
        self.background_path = background_path
        self.icons_dir = icons_dir
        self.title_font_path = title_font_path
        self.subtitle_font_path = subtitle_font_path
        self.output_dir = output_dir
        self._renderer = renderer or PlaywrightIntroRenderer()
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
        return cls(
            background_path=INTRO_BACKGROUND_PATH,
            icons_dir=INTRO_ICONS_DIR,
            title_font_path=DANCING_SCRIPT_BOLD_PATH,
            subtitle_font_path=DANCING_SCRIPT_SEMIBOLD_PATH,
            output_dir=settings.OUTPUT_DIR,
        )

    def close(self) -> None:
        self._renderer.close()

    def generate(
        self,
        *,
        title: str = DEFAULT_INTRO_TITLE,
        subtitle_line1: str = DEFAULT_INTRO_SUBTITLE_LINE1,
        subtitle_line2: str = DEFAULT_INTRO_SUBTITLE_LINE2,
        size: str = DEFAULT_INTRO_SIZE,
        output_format: OutputFormat = DEFAULT_OUTPUT_FORMAT,
        frames: int = DEFAULT_FRAMES,
        fps: int = DEFAULT_FPS,
        include_stars: bool = True,
        include_cart: bool = True,
    ) -> IntroRecapResult:
        if not self._capacity.acquire(blocking=False):
            raise RecapBusyError("An intro image is already being generated")
        try:
            return self._generate(
                title=title,
                subtitle_line1=subtitle_line1,
                subtitle_line2=subtitle_line2,
                size=size,
                output_format=output_format,
                frames=frames,
                fps=fps,
                include_stars=include_stars,
                include_cart=include_cart,
            )
        finally:
            self._capacity.release()

    def _generate(
        self,
        *,
        title: str,
        subtitle_line1: str,
        subtitle_line2: str,
        size: str,
        output_format: OutputFormat,
        frames: int,
        fps: int,
        include_stars: bool,
        include_cart: bool,
    ) -> IntroRecapResult:
        started = perf_counter()
        width, height = _parse_size(size)
        html_content = build_intro_html(
            width=width,
            height=height,
            background_path=self.background_path,
            icons_dir=self.icons_dir,
            title_font_path=self.title_font_path,
            subtitle_font_path=self.subtitle_font_path,
            title=title,
            subtitle_line1=subtitle_line1,
            subtitle_line2=subtitle_line2,
            include_stars=include_stars,
            include_cart=include_cart,
        )
        duration_ms = max(20, round(1000 / max(1, fps)))
        animated_bytes, mime_type = self._renderer.render_animation(
            html_content,
            width=width,
            height=height,
            frame_count=frames,
            duration_ms=duration_ms,
            output_format=output_format,
        )

        ext = "gif" if output_format == "gif" else "webp"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        output_path = self.output_dir / f"intro_{uuid4().hex}.{ext}"
        output_path.write_bytes(animated_bytes)

        encoded = base64.b64encode(animated_bytes).decode("ascii")
        logger.info(
            "Animated intro (%s, %s frames) rendered in %.2fs (%s bytes): %s",
            output_format, frames, perf_counter() - started,
            len(animated_bytes), output_path,
        )
        return IntroRecapResult(
            image_base64=encoded,
            mime_type=mime_type,
            data_uri=f"data:{mime_type};base64,{encoded}",
            output_path=output_path,
            is_animated=True,
            frames=frames,
        )
