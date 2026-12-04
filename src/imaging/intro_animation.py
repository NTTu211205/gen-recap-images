# Render an animated MWG intro image with rising stars using Playwright.

import base64
import html as html_lib
import io
import json
import logging
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Literal

from PIL import Image
from playwright.sync_api import Browser, Playwright, sync_playwright

logger = logging.getLogger(__name__)

OutputFormat = Literal["webp", "gif"]

# Anchored corner/accent icons (icon_file, cx_ratio, cy_ratio, width_ratio)
STATIC_ACCENT_ICONS: tuple[tuple[str, float, float, float], ...] = (
    ("yellow_droplets.png", 0.870, 0.180, 0.120),
)

# Rising stars & sparkles: (icon_file, cx, start_cy, width_ratio, phase, sway)
StarSpec = tuple[str, float, float, float, float, float]
RISING_STAR_SPECS: tuple[StarSpec, ...] = (
    ("star_4point_lavender.png", 0.104, 0.193, 0.082, 0.00, 0.008),
    ("star_4point_lavender.png", 0.172, 0.150, 0.050, 0.15, -0.006),
    ("star_4point_lavender.png", 0.122, 0.453, 0.064, 0.30, 0.007),
    ("star_4point_lavender.png", 0.727, 0.498, 0.068, 0.45, -0.008),
    ("star_4point_lavender.png", 0.922, 0.404, 0.028, 0.60, 0.005),
    ("star_4point_lavender.png", 0.370, 0.483, 0.030, 0.72, -0.005),
    ("star_4point_lavender.png", 0.095, 0.355, 0.024, 0.85, 0.006),
    ("star_4point_lavender.png", 0.788, 0.256, 0.022, 0.22, -0.005),
    ("star_4point_lavender.png", 0.240, 0.760, 0.048, 0.55, 0.007),
    ("star_4point_lavender.png", 0.840, 0.700, 0.042, 0.12, -0.006),
    ("star_4point_yellow.png", 0.892, 0.440, 0.064, 0.35, -0.008),
    ("star_4point_yellow.png", 0.145, 0.690, 0.044, 0.80, 0.007),
    ("star_5point_pink.png", 0.514, 0.149, 0.040, 0.18, 0.006),
    ("star_5point_pink.png", 0.659, 0.168, 0.030, 0.64, -0.006),
    ("star_5point_pink.png", 0.610, 0.780, 0.036, 0.40, 0.005),
    ("dot_lavender.png", 0.080, 0.427, 0.035, 0.10, 0.005),
    ("dot_lavender.png", 0.644, 0.123, 0.022, 0.25, -0.004),
    ("dot_lavender.png", 0.338, 0.177, 0.017, 0.42, 0.004),
    ("dot_lavender.png", 0.436, 0.126, 0.014, 0.58, -0.004),
    ("dot_lavender.png", 0.268, 0.460, 0.016, 0.74, 0.004),
    ("dot_lavender.png", 0.242, 0.480, 0.013, 0.88, -0.004),
    ("dot_lavender.png", 0.274, 0.506, 0.020, 0.33, 0.005),
    ("dot_lavender.png", 0.724, 0.548, 0.020, 0.51, -0.005),
    ("dot_lavender.png", 0.778, 0.580, 0.015, 0.67, 0.004),
    ("dot_lavender.png", 0.924, 0.312, 0.013, 0.91, -0.004),
    ("dot_lavender.png", 0.360, 0.830, 0.018, 0.17, 0.005),
    ("dot_lavender.png", 0.690, 0.840, 0.022, 0.79, -0.005),
)


def _file_data_uri(path: Path, mime: str) -> str:
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def build_intro_html(
    *,
    width: int,
    height: int,
    background_path: Path,
    icons_dir: Path,
    title_font_path: Path,
    subtitle_font_path: Path,
    title: str,
    subtitle_line1: str,
    subtitle_line2: str,
    include_stars: bool = True,
    include_cart: bool = True,
) -> str:
    """Build a self-contained HTML scene driven by setAnimationProgress(p)."""
    bg_uri = _file_data_uri(background_path, "image/png")
    bold_font_uri = _file_data_uri(title_font_path, "font/ttf")
    semi_font_uri = _file_data_uri(subtitle_font_path, "font/ttf")

    icon_names = {
        "mwg_logo.png",
        "shopping_cart.png",
        *(item[0] for item in STATIC_ACCENT_ICONS),
        *(item[0] for item in RISING_STAR_SPECS),
    }
    icon_uris = {
        name: _file_data_uri(icons_dir / name, "image/png")
        for name in sorted(icon_names)
    }

    static_elements = []
    if include_stars:
        for icon_name, cx, cy, w_ratio in STATIC_ACCENT_ICONS:
            cls = (
                "accent droplets"
                if icon_name == "yellow_droplets.png"
                else "accent"
            )
            static_elements.append(
                f'<img class="{cls}" src="{icon_uris[icon_name]}" '
                f'style="left:{cx * 100:.3f}%;top:{cy * 100:.3f}%;'
                f'width:{w_ratio * 100:.3f}%;" alt="" />'
            )

    star_items = []
    if include_stars:
        for idx, (name, cx, cy, w_ratio, phase, sway) in enumerate(
            RISING_STAR_SPECS
        ):
            star_items.append({
                "id": f"star-{idx}",
                "src": icon_uris[name],
                "cx": cx,
                "cy": cy,
                "w": w_ratio,
                "phase": phase,
                "sway": sway,
            })

    cart_html = ""
    if include_cart:
        cart_html = (
            '<div class="cart-wrap">'
            '  <div class="cart-shadow"></div>'
            f'  <img class="cart-img" src="{icon_uris["shopping_cart.png"]}" '
            'alt="" />'
            "</div>"
        )

    title_esc = html_lib.escape(title.strip())
    sub1_esc = html_lib.escape(subtitle_line1.strip())
    sub2_esc = html_lib.escape(subtitle_line2.strip())
    title_px = round(width * 0.165)
    sub1_px = round(width * 0.088)
    sub2_px = round(width * 0.104)
    stars_json = json.dumps(star_items)

    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8" />
<style>
  @font-face {{
    font-family: 'DancingScript';
    src: url('{bold_font_uri}') format('truetype');
    font-weight: 700;
    font-style: normal;
  }}
  @font-face {{
    font-family: 'DancingScript';
    src: url('{semi_font_uri}') format('truetype');
    font-weight: 600;
    font-style: normal;
  }}
  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }}
  html, body {{
    width: {width}px;
    height: {height}px;
    overflow: hidden;
    background: #1f0f38;
  }}
  .stage {{
    position: relative;
    width: {width}px;
    height: {height}px;
    overflow: hidden;
    background-image: url('{bg_uri}');
    background-size: 100% 100%;
    background-repeat: no-repeat;
  }}
  .accent {{
    position: absolute;
    transform: translate(-50%, -50%);
    z-index: 2;
    pointer-events: none;
  }}
  .stars-layer {{
    position: absolute;
    inset: 0;
    z-index: 4;
    pointer-events: none;
  }}
  .rising-star {{
    position: absolute;
    transform: translate(-50%, -50%);
    will-change: transform, opacity, top, left;
  }}
  .cart-wrap {{
    position: absolute;
    left: 50.0%;
    top: 66.5%;
    width: 66.0%;
    transform: translate(-50%, -50%);
    z-index: 7;
    pointer-events: none;
  }}
  .cart-img {{
    position: relative;
    display: block;
    width: 100%;
    height: auto;
    z-index: 2;
  }}
  .cart-shadow {{
    position: absolute;
    left: 14%;
    bottom: -2%;
    width: 72%;
    height: 10%;
    border-radius: 50%;
    background: rgba(8, 16, 48, 0.42);
    filter: blur(12px);
    z-index: 1;
  }}
  .mwg-logo {{
    position: absolute;
    left: 50%;
    top: 11.2%;
    width: 26%;
    height: auto;
    transform: translate(-50%, -50%);
    z-index: 10;
    pointer-events: none;
    filter: drop-shadow(0 2px 10px rgba(255, 206, 40, 0.28));
  }}
  .text-block {{
    position: absolute;
    left: 0;
    right: 0;
    top: 0;
    bottom: 0;
    z-index: 10;
    pointer-events: none;
    text-align: center;
    color: #ffffff;
    font-family: 'DancingScript', cursive;
  }}
  .text-line {{
    position: absolute;
    left: 50%;
    transform: translateX(-50%);
    width: max-content;
    white-space: nowrap;
    line-height: 1.15;
    text-shadow:
      0 0 10px rgba(235, 220, 255, 0.85),
      0 0 22px rgba(220, 198, 255, 0.55);
  }}
  .line-title {{
    top: 19.0%;
    font-weight: 700;
    font-size: {title_px}px;
  }}
  .line-sub1 {{
    top: 30.2%;
    font-weight: 600;
    font-size: {sub1_px}px;
  }}
  .line-sub2 {{
    top: 36.2%;
    font-weight: 600;
    font-size: {sub2_px}px;
  }}
</style>
</head>
<body>
  <div class="stage">
    {"".join(static_elements)}
    <div id="stars-layer" class="stars-layer"></div>
    {cart_html}
    <img class="mwg-logo" src="{icon_uris["mwg_logo.png"]}" alt="MWG" />
    <div class="text-block">
      <div class="text-line line-title">{title_esc}</div>
      <div class="text-line line-sub1">{sub1_esc}</div>
      <div class="text-line line-sub2">{sub2_esc}</div>
    </div>
  </div>
<script>
  const STARS = {stars_json};
  const STAGE_W = {width};
  const STAGE_H = {height};
  const Y_MIN = 0.02;
  const Y_MAX = 0.86;
  const SPAN = Y_MAX - Y_MIN;

  const layer = document.getElementById('stars-layer');
  const starNodes = STARS.map((s) => {{
    const img = document.createElement('img');
    img.className = 'rising-star';
    img.src = s.src;
    img.style.width = (s.w * 100).toFixed(3) + '%';
    layer.appendChild(img);
    return {{ spec: s, el: img }};
  }});

  // Auto-fit text lines so custom Vietnamese strings never overflow 84% width
  function fitTextLines() {{
    const maxW = STAGE_W * 0.84;
    document.querySelectorAll('.text-line').forEach((el) => {{
      let size = parseFloat(getComputedStyle(el).fontSize);
      while (el.getBoundingClientRect().width > maxW && size > 14) {{
        size -= 2;
        el.style.fontSize = size + 'px';
      }}
    }});
  }}
  window.fitTextLines = fitTextLines;

  window.setAnimationProgress = function(progress) {{
    const p = ((progress % 1) + 1) % 1;
    const droplets = document.querySelector('.droplets');
    if (droplets) {{
      const wave = Math.sin(p * Math.PI * 3);
      const pulse = 1 + 0.08 * wave;
      const rot = 4.0 * wave;
      const burst = 2.0 * wave;
      droplets.style.transform =
        `translate(calc(-50% + ${{burst.toFixed(2)}}px), ` +
        `calc(-50% - ${{burst.toFixed(2)}}px)) ` +
        `rotate(${{rot.toFixed(2)}}deg) scale(${{pulse.toFixed(4)}})`;
    }}
    for (const {{ spec, el }} of starNodes) {{
      // Seamless upward wrap: at p=0 and p=1, y returns to exact spec.cy
      const rel = (((spec.cy - Y_MIN) - p * SPAN) % SPAN + SPAN) % SPAN;
      const y = Y_MIN + rel;
      const swayX =
        spec.cx + spec.sway * Math.sin((p + spec.phase) * Math.PI * 2);

      // Smooth fade-in from bottom edge and fade-out near top edge
      let edgeAlpha = 1.0;
      if (y > 0.74) {{
        edgeAlpha = Math.max(0, (Y_MAX - y) / (Y_MAX - 0.74));
      }} else if (y < 0.14) {{
        edgeAlpha = Math.max(0, (y - Y_MIN) / (0.14 - Y_MIN));
      }}
      const twinkle = 0.76 + 0.24 * Math.sin((p + spec.phase) * Math.PI * 2);
      const scale = 0.90 + 0.14 * Math.sin((p + spec.phase) * Math.PI * 2);

      el.style.left = (swayX * 100).toFixed(3) + '%';
      el.style.top = (y * 100).toFixed(3) + '%';
      el.style.opacity = (edgeAlpha * twinkle).toFixed(4);
      el.style.transform =
        `translate(-50%, -50%) scale(${{scale.toFixed(4)}})`;
    }}
  }};

  window.setAnimationProgress(0);
</script>
</body>
</html>
"""


def encode_animated_frames(
    frames: list[Image.Image],
    *,
    output_format: OutputFormat = "webp",
    duration_ms: int = 80,
) -> tuple[bytes, str]:
    """Encode PIL frames into a looping animated WebP or GIF."""
    if not frames:
        raise ValueError("Cannot encode animation without frames")
    buffer = io.BytesIO()
    if output_format == "gif":
        palette_frames = [
            frame.convert("RGB").convert(
                "P", palette=Image.Palette.ADAPTIVE, colors=256,
            )
            for frame in frames
        ]
        palette_frames[0].save(
            buffer,
            format="GIF",
            save_all=True,
            append_images=palette_frames[1:],
            duration=duration_ms,
            loop=0,
            optimize=True,
        )
        return buffer.getvalue(), "image/gif"

    rgb_frames = [frame.convert("RGB") for frame in frames]
    rgb_frames[0].save(
        buffer,
        format="WEBP",
        save_all=True,
        append_images=rgb_frames[1:],
        duration=duration_ms,
        loop=0,
        quality=95,
        method=4,
    )
    return buffer.getvalue(), "image/webp"


class PlaywrightIntroRenderer:
    """Keep a warm headless Chromium instance on a dedicated worker thread."""

    def __init__(self) -> None:
        self._executor = ThreadPoolExecutor(
            max_workers=1, thread_name_prefix="playwright-intro",
        )
        self._playwright: Playwright | None = None
        self._browser: Browser | None = None

    def _ensure_browser(self) -> Browser:
        if self._browser is None or not self._browser.is_connected():
            if self._playwright is None:
                self._playwright = sync_playwright().start()
            self._browser = self._playwright.chromium.launch(
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                ],
            )
        return self._browser

    def _render_on_worker(
        self,
        html_content: str,
        *,
        width: int,
        height: int,
        frame_count: int,
        duration_ms: int,
        output_format: OutputFormat,
    ) -> tuple[bytes, str]:
        browser = self._ensure_browser()
        context = browser.new_context(
            viewport={"width": width, "height": height},
            device_scale_factor=1,
        )
        try:
            page = context.new_page()
            page.set_content(html_content, wait_until="load")
            page.evaluate(
                "() => document.fonts.ready.then(() => {"
                "  if (window.fitTextLines) window.fitTextLines();"
                "})"
            )
            frames: list[Image.Image] = []
            for idx in range(frame_count):
                progress = idx / frame_count
                page.evaluate(
                    "(p) => window.setAnimationProgress(p)", progress,
                )
                png_bytes = page.screenshot(type="png")
                with Image.open(io.BytesIO(png_bytes)) as img:
                    frames.append(img.convert("RGB"))
            return encode_animated_frames(
                frames,
                output_format=output_format,
                duration_ms=duration_ms,
            )
        finally:
            context.close()

    def render_animation(
        self,
        html_content: str,
        *,
        width: int,
        height: int,
        frame_count: int = 24,
        duration_ms: int = 80,
        output_format: OutputFormat = "webp",
    ) -> tuple[bytes, str]:
        future = self._executor.submit(
            self._render_on_worker,
            html_content,
            width=width,
            height=height,
            frame_count=frame_count,
            duration_ms=duration_ms,
            output_format=output_format,
        )
        return future.result()

    def close(self) -> None:
        def _shutdown() -> None:
            if self._browser is not None:
                try:
                    self._browser.close()
                finally:
                    self._browser = None
            if self._playwright is not None:
                try:
                    self._playwright.stop()
                finally:
                    self._playwright = None

        try:
            self._executor.submit(_shutdown).result(timeout=10)
        except Exception:
            logger.warning("Failed to cleanly stop Playwright", exc_info=True)
        finally:
            self._executor.shutdown(wait=False)
