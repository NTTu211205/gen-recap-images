# Build the 4 self-contained animated SVG recap slides with pure CSS (no
# JavaScript, so they also animate inside <img src="...">). Every slide is
# laid out on a fixed 900x1600 design canvas (viewBox) and scaled to the
# requested size:
# - image_1: yellow story cover "Năm nay bạn đã mua gì?"
# - image_2: the full cart with coins, order count and savings cards
# - image_3: spotlight on the customer's most visited chain
# - image_4: Tết outro with the goat, outlined year and wishes

from __future__ import annotations

import base64
import html as html_lib
import io
import random
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageFont

CANVAS_W, CANVAS_H = 900, 1600

NAVY = "#0f1a4a"
YELLOW = "#ffd500"
SUMMARY_BG = ("#2c5df2", "#1b3c9e", "#0c1b4b")  # diagonal, top-left first
SPOTLIGHT_BG = "#050b22"
OUTRO_BG = "#07102e"
ZODIAC_COLOR = "#8b9be6"

# Icons the slides need (icons dir) and chain logo pills (brands dir).
STORY_ICONS = (
    "mwg_logo.png",
    "shopping_cart.png",
    "coin_mwg_logo.png",
    "coin_mwg_text.png",
    "star_4point_yellow.png",
    "tet_goat.png",
)
BRAND_PILLS = (
    "dienmayxanh.png",
    "thegioididong.png",
    "bachhoaxanh.png",
    "topzone.png",
    "avakids.png",
    "ankhang.png",
    "erablue.png",
)

# image_2 coins behind the cart: (icon, cx, cy, width, rotate_deg)
SUMMARY_COINS: tuple[tuple[str, float, float, float, float], ...] = (
    ("coin_mwg_logo.png", 430, 550, 100, 0),
    ("coin_mwg_text.png", 520, 620, 120, 14),
    ("coin_mwg_logo.png", 370, 668, 140, -8),
    ("coin_mwg_text.png", 288, 752, 95, -18),
)

# image_3 order counter: wait, then count 0 -> N within this many seconds.
TOP_BRAND_COUNT_DELAY_S = 1.75
TOP_BRAND_COUNT_DURATION_S = 0.9


@dataclass(frozen=True)
class StoryFonts:
    """One family in four static weights (Be Vietnam Pro by default)."""
    medium: Path  # 500
    semibold: Path  # 600
    bold: Path  # 700
    extrabold: Path  # 800

    def path(self, weight: int) -> Path:
        return {
            500: self.medium, 600: self.semibold,
            700: self.bold, 800: self.extrabold,
        }[weight]


@dataclass(frozen=True)
class SlideText:
    """All slide copy (from .env); "{year}" becomes `year`."""
    year: str = "2026"
    handle: str = "mwg.recap"
    intro_headline: str = "Năm nay bạn đã mua gì?"
    intro_highlight: str = "đã"
    intro_cta: str = "Chạm để xem câu trả lời"
    summary_title_line1: str = "Giỏ hàng {year}"
    summary_title_highlight: str = "đầy ắp"
    summary_title_end: str = "rồi!"
    orders_label: str = "Giao dịch"
    savings_label: str = "Tiết kiệm"
    spend_label: str = "Tổng chi tiêu"
    savings_unit: str = "đ"
    top_kicker: str = "Và ngôi sao năm {year} là…"
    top_caption: str = "Chuỗi cửa hàng được bạn mua nhiều nhất"
    top_unit: str = "đơn hàng"
    outro_title: str = "Chúc mừng năm mới"
    outro_year: str = "2027"
    outro_wish: str = "Cùng MWG đón một năm an khang, thịnh vượng"
    outro_zodiac: str = "Xuân Đinh Mùi"

    def fill(self, value: str) -> str:
        return value.replace("{year}", self.year).strip()


def brand_pill_filename(store_filename: str) -> str:
    """store_dienmayxanh.png (resolve_brand_asset) -> dienmayxanh.png."""
    return store_filename.removeprefix("store_")


# ---------------------------------------------------------------- helpers


@lru_cache(maxsize=64)
def _cached_data_uri(path_str: str, mime: str) -> str:
    raw = Path(path_str).read_bytes()
    return f"data:{mime};base64,{base64.b64encode(raw).decode('ascii')}"


def _png_uri(path: Path) -> str:
    return _cached_data_uri(str(path), "image/png")


@lru_cache(maxsize=16)
def _small_png_uri(path_str: str, max_px: int) -> str:
    """PNG data URI downscaled to max_px wide, for small repeated icons."""
    with Image.open(path_str) as img:
        if img.width <= max_px:
            return _cached_data_uri(path_str, "image/png")
        img = img.convert("RGBA").resize(
            (max_px, round(img.height * max_px / img.width)),
            Image.LANCZOS,
        )
        buffer = io.BytesIO()
        img.save(buffer, format="PNG", optimize=True)
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


@lru_cache(maxsize=64)
def _cached_image_ratio(path_str: str) -> float:
    """Height / width."""
    with Image.open(path_str) as img:
        width, height = img.size
        return height / max(1, width)


@lru_cache(maxsize=512)
def _measure_font(path_str: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path_str, size=size)


def _text_width(
    text: str, font: Path, size: int, tracking_em: float = 0.0,
) -> float:
    width = _measure_font(str(font), size).getlength(text)
    return width + size * tracking_em * max(0, len(text) - 1)


def _fit_size(
    text: str, font: Path, initial_px: int, max_width: float,
    tracking_em: float = 0.0, min_px: int = 12,
) -> int:
    """Largest size <= initial_px whose width fits max_width."""
    size = initial_px
    while size > min_px and _text_width(
        text, font, size, tracking_em,
    ) > max_width:
        size -= 1
    return size


def _wrap(text: str, font: Path, size: int, max_width: float) -> list[str]:
    lines: list[str] = []
    for word in text.split():
        trial = f"{lines[-1]} {word}" if lines else word
        if lines and _text_width(trial, font, size) <= max_width:
            lines[-1] = trial
        else:
            lines.append(word)
    return lines or [""]


def _font_css_format(path: Path) -> str:
    return "opentype" if path.suffix.lower() == ".otf" else "truetype"


def _font_data_uri(path: Path) -> str:
    mime = "font/otf" if path.suffix.lower() == ".otf" else "font/ttf"
    return _cached_data_uri(str(path), mime)


def _font_face_css(fonts: StoryFonts) -> str:
    return "\n".join(
        "  @font-face {\n"
        "    font-family: 'Story';\n"
        f"    src: url('{_font_data_uri(fonts.path(weight))}') "
        f"format('{_font_css_format(fonts.path(weight))}');\n"
        f"    font-weight: {weight};\n"
        "    font-style: normal;\n"
        "  }"
        for weight in (500, 600, 700, 800)
    )


def _format_grouped(value: int, sep: str) -> str:
    return f"{max(0, value):,}".replace(",", sep)


def _parse_counter(raw: str) -> tuple[int | None, str]:
    """'45.327.150' -> (45327150, '.'); non-numbers give (None, '')."""
    text = raw.strip()
    digits = text.replace(".", "").replace(",", "")
    if not digits.isdigit():
        return None, ""
    return int(digits), "." if "." in text else ("," if "," in text else "")


def _build_countup_steps(
    raw: str,
    *,
    steps: int,
    start_delay: float,
    step_dur: float,
    total_duration: float | None = None,
) -> tuple[list[tuple[str, float, float]], str, float, bool]:
    """Return (intermediate_steps, final_text, final_delay, is_animated);
    each step is (label, delay_s, duration_s) and shows only until the
    next one starts, so two numbers never overlap."""
    target, sep = _parse_counter(raw)
    final_text = raw.strip()
    if target is None or target <= 0:
        return [], final_text, 0.0, False

    frames: list[tuple[str, float, float]] = []
    if total_duration is not None and target <= 30:
        # 1-by-1 (0, 1, ..., target - 1) with a gentle slow-down curve
        times = [
            start_delay + total_duration * ((v / target) ** 1.45)
            for v in range(target + 1)
        ]
        if start_delay > 0:
            frames.append(("0", 0.0, times[1]))
        else:
            frames.append(("0", times[0], max(0.001, times[1] - times[0])))
        for v in range(1, target):
            frames.append((
                _format_grouped(v, sep), times[v],
                max(0.001, times[v + 1] - times[v]),
            ))
        return frames, final_text, times[target], True

    if total_duration is not None:
        step_dur = total_duration / max(1, steps)
    if start_delay > 0:
        frames.append(("0", 0.0, start_delay))
    for k in range(steps):
        eased = 1.0 - ((1.0 - k / steps) ** 2.2)
        val = 0 if k == 0 else min(target - 1, round(target * eased))
        frames.append((
            _format_grouped(max(0, val), sep),
            start_delay + k * step_dur, step_dur,
        ))
    return frames, final_text, start_delay + steps * step_dur, True


def _counter_markup(
    raw: str, *, x: float, y: float, size: int, fill: str,
    anchor: str = "start", start: float, duration: float,
    suffix: str = "", element_id: str = "",
) -> str:
    """Stacked <text> frames: count up once, then the final value lands
    (scale pop) and stays."""
    steps, final, final_delay, animated = _build_countup_steps(
        raw, steps=18, start_delay=start, step_dur=0.05,
        total_duration=duration,
    )
    attrs = (
        f'x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="800" '
        f'fill="{fill}" text-anchor="{anchor}"'
    )
    tail = html_lib.escape(suffix)
    ident = f' id="{element_id}"' if element_id else ""
    if not animated:
        return (
            f'    <text class="t"{ident} {attrs}>'
            f"{html_lib.escape(final)}{tail}</text>"
        )
    lines = [
        f'    <text class="t count-step" {attrs} style="animation: '
        f'st-flash {dur:.3f}s steps(1, end) {delay:.3f}s 1 none;">'
        f"{html_lib.escape(label)}{tail}</text>"
        for label, delay, dur in steps
    ]
    lines.append(
        f'    <text class="t count-final"{ident} {attrs} style="animation: '
        f'st-land 0.38s ease-out {final_delay:.3f}s 1 forwards;">'
        f"{html_lib.escape(final)}{tail}</text>"
    )
    return "\n".join(lines)


def _anim(
    name: str, dur: float, delay: float, ease: str = "ease-out",
    tail: str = "1 both",
) -> str:
    """Inline animation; entrances use fill "both" so an element holds its
    first frame until its delay (frame-exact GIF/MP4 capture)."""
    return (
        f' style="animation: {name} {dur:.2f}s {ease} {delay:.2f}s {tail};"'
    )


def _loop(name: str, dur: float, delay: float) -> str:
    return _anim(name, dur, delay, "ease-in-out", "infinite")


_SNAP = "cubic-bezier(.2,.8,.2,1)"


def _image(path: Path, x: float, y: float, w: float) -> str:
    h = w * _cached_image_ratio(str(path))
    return (
        f'<image href="{_png_uri(path)}" x="{x:.1f}" y="{y:.1f}" '
        f'width="{w:.1f}" height="{h:.1f}" />'
    )


def _centered_image(path: Path, cx: float, cy: float, w: float) -> str:
    h = w * _cached_image_ratio(str(path))
    return _image(path, cx - w / 2, cy - h / 2, w)


def _logo_tile(
    icons_dir: Path, x: float, y: float, w: float, h: float, animation: str,
) -> str:
    """MWG logo on a white rounded tile."""
    logo = icons_dir / "mwg_logo.png"
    ratio = _cached_image_ratio(str(logo))
    logo_w = min(w * 0.80, h * 0.68 / ratio)
    logo_h = logo_w * ratio
    return (
        f'  <g class="in"{animation}>\n'
        f'    <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" '
        f'height="{h:.1f}" rx="{h * 0.2:.1f}" fill="#ffffff" />\n'
        "    "
        f"{_image(logo, x + (w - logo_w) / 2, y + (h - logo_h) / 2, logo_w)}"
        "\n  </g>"
    )


def _sparkle(
    icons_dir: Path, cx: float, cy: float, w: float, delay: float,
    period: float,
) -> str:
    star = icons_dir / "star_4point_yellow.png"
    return (
        f'  <g transform="translate({cx} {cy})">\n'
        f'    <g class="in"{_anim("st-pop", 0.4, delay)}>\n'
        f'      <g class="in"{_loop("st-twinkle", period, delay + 0.4)}>\n'
        f"        {_centered_image(star, 0, 0, w)}\n"
        "      </g>\n"
        "    </g>\n"
        "  </g>"
    )


# image_3 rain: (icon, width) for coins and stars falling out of the lamp;
# "star" is a vector 4-point sparkle (no image to decode, nothing to embed).
FALLING_ITEMS: tuple[tuple[str, float], ...] = (
    ("coin_mwg_logo.png", 54),
    ("star", 34),
    ("coin_mwg_text.png", 48),
    ("star", 24),
    ("coin_mwg_logo.png", 40),
    ("star", 40),
    ("coin_mwg_text.png", 58),
    ("star", 28),
)
STAR_COLOR = "#fde295"


def _star_path(width: float) -> str:
    """4-point sparkle centred on (0, 0), `width` across."""
    r = width / 2
    k = r * 0.16
    return (
        f'<path d="M0 {-r:.1f} Q{k:.1f} {-k:.1f} {r:.1f} 0 '
        f'Q{k:.1f} {k:.1f} 0 {r:.1f} Q{-k:.1f} {k:.1f} {-r:.1f} 0 '
        f'Q{-k:.1f} {-k:.1f} 0 {-r:.1f} Z" fill="{STAR_COLOR}" />'
    )


FALLING_COUNT = 24


def _falling_rain(
    icons_dir: Path, *, count: int = FALLING_COUNT, start: float = 1.1,
    seed: int = 7,
) -> tuple[str, str]:
    """Coins and stars dropping from the lamp (top of the beam) and
    fanning out inside the cone, fading on the floor; loops forever.
    Coins are embedded as ~120px copies so many drops stay light.
    Returns (css, markup)."""
    rng = random.Random(seed)
    css: list[str] = []
    markup = ['  <g class="falling-rain">']
    for index in range(count):
        icon, size = FALLING_ITEMS[index % len(FALLING_ITEMS)]
        if icon == "star":
            shape = _star_path(size)
        else:
            path = icons_dir / icon
            height = size * _cached_image_ratio(str(path))
            shape = (
                f'<image href="{_small_png_uri(str(path), 120)}" '
                f'x="{-size / 2:.1f}" y="{-height / 2:.1f}" '
                f'width="{size:.1f}" height="{height:.1f}" />'
            )
        x0 = 450 + rng.uniform(-38, 38)
        y_end = rng.uniform(1060, 1190)
        # stay inside the cone: half width at y is ~48 + 0.2 * y
        x_end = 450 + rng.uniform(-0.8, 0.8) * (48 + 0.2 * y_end)
        spin = rng.choice((-1, 1)) * rng.uniform(140, 420)
        if icon == "star":
            spin *= 0.5
        duration = rng.uniform(2.3, 3.4)
        delay = start + index * (2.9 / count) + rng.uniform(0, 0.1)
        name = f"st-fall-{index}"
        css.append(
            f"  @keyframes {name} {{\n"
            "    0% { opacity: 0; transform: translate(0, 0) "
            "rotate(0deg); }\n"
            "    8% { opacity: 1; }\n"
            "    82% { opacity: 1; }\n"
            f"    100% {{ opacity: 0; transform: translate("
            f"{x_end - x0:.0f}px, {y_end + 60:.0f}px) "
            f"rotate({spin:.0f}deg); }}\n"
            "  }"
        )
        markup.append(
            f'    <g transform="translate({x0:.1f} -60)">\n'
            f'      <g class="in" style="animation: {name} {duration:.2f}s '
            f'cubic-bezier(.35,.05,.7,.85) {delay:.2f}s infinite both;">\n'
            f"        {shape}\n"
            "      </g>\n"
            "    </g>"
        )
    markup.append("  </g>")
    return "\n".join(css), "\n".join(markup)


_BASE_CSS = """
  .t { font-family: 'Story', sans-serif; }
  .in { transform-box: fill-box; transform-origin: center; }
  .from-left { transform-origin: left center; }
  @keyframes st-fade { from { opacity: 0; } to { opacity: 1; } }
  @keyframes st-fade-down {
    from { opacity: 0; transform: translateY(-18px); }
    to { opacity: 1; transform: translateY(0); }
  }
  @keyframes st-rise {
    from { opacity: 0; transform: translateY(40px); }
    to { opacity: 1; transform: translateY(0); }
  }
  @keyframes st-slide-left {
    from { opacity: 0; transform: translateX(-70px); }
    to { opacity: 1; transform: translateX(0); }
  }
  @keyframes st-slide-right {
    from { opacity: 0; transform: translateX(90px); }
    to { opacity: 1; transform: translateX(0); }
  }
  @keyframes st-wipe {
    from { transform: scaleX(0); }
    to { transform: scaleX(1); }
  }
  @keyframes st-pop {
    0% { opacity: 0; transform: scale(0.4); }
    65% { opacity: 1; transform: scale(1.08); }
    100% { opacity: 1; transform: scale(1); }
  }
  @keyframes st-drop {
    0% { opacity: 0; transform: translateY(-160px); }
    60% { opacity: 1; transform: translateY(14px); }
    80% { transform: translateY(-5px); }
    100% { opacity: 1; transform: translateY(0); }
  }
  @keyframes st-float {
    0%, 100% { transform: translateY(0); }
    50% { transform: translateY(-10px); }
  }
  @keyframes st-bob {
    0%, 100% { transform: translateY(0) rotate(0deg); }
    50% { transform: translateY(-9px) rotate(5deg); }
  }
  @keyframes st-twinkle {
    0%, 100% { opacity: 1; transform: scale(1) rotate(0deg); }
    50% { opacity: 0.45; transform: scale(0.7) rotate(20deg); }
  }
  @keyframes st-nudge {
    0%, 100% { transform: translateX(0); }
    50% { transform: translateX(9px); }
  }
  @keyframes st-flash { 0%, 100% { opacity: 1; } }
  @keyframes st-land {
    0% { opacity: 1; transform: scale(1.18); }
    100% { opacity: 1; transform: scale(1); }
  }
  .count-step, .count-final { opacity: 0; }
  .count-final { transform-box: fill-box; transform-origin: center; }
"""


def _svg(
    width: int, height: int, fonts: StoryFonts, body: list[str],
    defs: str = "", css: str = "",
) -> str:
    joined = "\n".join(body)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg"
     viewBox="0 0 {CANVAS_W} {CANVAS_H}" width="{width}" height="{height}">
  <defs>
{defs}
  </defs>
  <style><![CDATA[
{_font_face_css(fonts)}
{_BASE_CSS}
{css}
  ]]></style>
{joined}
</svg>
"""


# ------------------------------------------------------------- image_1


def build_intro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: StoryFonts,
    text: SlideText = SlideText(),
    progress_s: float = 3.0,
    include_cart: bool = True,
) -> str:
    """Slide 1: yellow story cover. One word per line in heavy capitals,
    the highlight word revealed by a navy box wiping in, the cart sliding
    in from the right; the first story bar fills over `progress_s`."""
    esc = html_lib.escape
    body = [
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" fill="{YELLOW}" />',
    ]

    # Story progress bars: the first fills while this slide shows.
    for index in range(4):
        body.append(
            f'  <rect x="{28 + index * 213}" y="28" width="204" height="6" '
            f'rx="3" fill="{NAVY}" fill-opacity="0.16" />'
        )
    body.append(
        '  <rect class="in from-left" x="28" y="28" width="204" height="6" '
        f'rx="3" fill="{NAVY}"'
        f'{_anim("st-wipe", progress_s * 0.96, 0, "linear")} />'
    )

    # Avatar, handle and year
    handle = text.handle.strip()
    handle_w = _text_width(handle, fonts.extrabold, 27)
    coin = _centered_image(icons_dir / "coin_mwg_logo.png", 72, 103, 52)
    body.append(
        f'  <g class="in"{_anim("st-fade-down", 0.4, 0.05)}>\n'
        f'    <circle cx="72" cy="104" r="36" fill="{NAVY}" />\n'
        f"    {coin}\n"
        f'    <text class="t" x="129" y="114" font-size="27" '
        f'font-weight="800" fill="{NAVY}">{esc(handle)}</text>\n'
        f'    <text class="t" x="{129 + handle_w + 22:.1f}" y="114" '
        f'font-size="27" font-weight="600" fill="{NAVY}" '
        f'fill-opacity="0.55">{esc(text.year)}</text>\n'
        "  </g>"
    )

    # Headline: one word per line; the highlight word sits in a navy box.
    words = text.fill(text.intro_headline).upper().split() or [""]
    highlight = text.fill(text.intro_highlight).upper()
    tracking = -0.045
    size = min(
        _fit_size(word, fonts.extrabold, 139, 780, tracking)
        for word in words
    )
    size = min(size, int(770 / ((len(words) - 1) * 0.957 + 0.74)))
    step = size * 133 / 139
    first = 274 + 0.74 * size
    spacing = f'letter-spacing="{size * tracking:.2f}"'
    for index, word in enumerate(words):
        baseline = first + index * step
        delay = 0.12 + index * 0.1
        if word == highlight:
            # Yellow text on yellow: invisible until the navy box wipes in.
            pad = size * 0.144
            word_w = _text_width(word, fonts.extrabold, size, tracking)
            body.append(
                f'  <rect class="in from-left" x="52" '
                f'y="{baseline - size:.1f}" width="{word_w + 2 * pad:.1f}" '
                f'height="{size * 1.266:.1f}" fill="{NAVY}"'
                f'{_anim("st-wipe", 0.38, delay + 0.25, _SNAP)} />\n'
                f'  <text class="t" x="{52 + pad:.1f}" y="{baseline:.1f}" '
                f'font-size="{size}" font-weight="800" {spacing} '
                f'fill="{YELLOW}">{esc(word)}</text>'
            )
            continue
        body.append(
            f'  <g class="in"{_anim("st-slide-left", 0.45, delay, _SNAP)}>\n'
            f'    <text class="t" x="56" y="{baseline:.1f}" '
            f'font-size="{size}" font-weight="800" {spacing} '
            f'fill="{NAVY}">{esc(word)}</text>\n'
            "  </g>"
        )

    # The year, outlined and running down the right edge (reads top to
    # bottom), drawing itself in. Glyph tops face right, the baseline sits
    # at x=646; the cap height spans ~200px and the word ~690px of ink.
    year = text.fill(text.year)
    year_track = -0.02
    year_px = min(
        265.0, _fit_size(year, fonts.extrabold, 265, 720, year_track),
    )
    year_w = _text_width(year, fonts.extrabold, year_px, year_track)
    body.append(
        '  <g transform="translate(645 612) rotate(90)">\n'
        f'    <text class="t year-vertical" x="{-year_w / 2:.1f}" y="0" '
        f'font-size="{year_px:.0f}" font-weight="800" '
        f'letter-spacing="{year_px * year_track:.2f}" fill="none" '
        f'stroke="{NAVY}" stroke-width="5.5" stroke-linejoin="round">'
        f"{esc(year)}</text>\n"
        "  </g>"
    )
    css = """
  @keyframes st-draw { to { stroke-dashoffset: 0; } }
  .year-vertical {
    stroke-dasharray: 5200; stroke-dashoffset: 5200;
    animation: st-draw 1.8s ease-out 0.5s 1 forwards;
  }
"""

    # Call to action with a nudging arrow
    cta = text.fill(text.intro_cta)
    ax = 53 + _text_width(cta, fonts.bold, 31) + 10
    body.append(
        f'  <g class="in"{_anim("st-rise", 0.45, 1.0, _SNAP)}>\n'
        f'    <text class="t" x="53" y="1233" font-size="31" '
        f'font-weight="700" fill="{NAVY}">{esc(cta)}</text>\n'
        f'    <g{_loop("st-nudge", 1.3, 1.5)}>\n'
        f'      <path d="M{ax:.1f} 1222 H{ax + 28:.1f} '
        f'M{ax + 22:.1f} 1216.5 L{ax + 28:.1f} 1222 L{ax + 22:.1f} 1227.5" '
        f'fill="none" stroke="{NAVY}" stroke-width="3.2" '
        'stroke-linecap="round" stroke-linejoin="round" />\n'
        "    </g>\n"
        "  </g>"
    )

    if include_cart:
        cart = _image(icons_dir / "shopping_cart.png", 452, 1027, 445)
        body.append(
            f'  <g class="in"{_anim("st-slide-right", 0.6, 0.45, _SNAP)}>\n'
            f'    <g{_loop("st-float", 2.8, 1.1)}>\n'
            f"      {cart}\n"
            "    </g>\n"
            "  </g>"
        )
    faint_logo = _image(icons_dir / "mwg_logo.png", 53, 1467, 178)
    body.append(
        f'  <g><g class="in"{_anim("st-fade", 0.5, 0.9)}>'
        f"{faint_logo}</g></g>"
    )
    return _svg(width, height, fonts, body, css=css)


# ------------------------------------------------------------- image_2


def build_summary_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: StoryFonts,
    text: SlideText = SlideText(),
    order_count: str,
    total_savings: str,
    total_spend: str = "",
    include_cart: bool = True,
    include_decor: bool = True,
) -> str:
    """Slide 2: "Giỏ hàng 2026 đầy ắp rồi!" over the cart; coins burst out
    of it, a tilted navy card shows the total spend, then the order count
    and savings cards slide in. Every number counts up."""
    esc = html_lib.escape
    top, mid, bottom = SUMMARY_BG
    defs = (
        '    <linearGradient id="sum-bg" x1="0" y1="0" x2="0.35" y2="1">\n'
        f'      <stop offset="0" stop-color="{top}" />\n'
        f'      <stop offset="0.5" stop-color="{mid}" />\n'
        f'      <stop offset="1" stop-color="{bottom}" />\n'
        "    </linearGradient>\n"
        '    <filter id="card-shadow" x="-20%" y="-20%" width="140%" '
        'height="150%">\n'
        '      <feDropShadow dx="0" dy="10" stdDeviation="14" '
        'flood-color="#020a2a" flood-opacity="0.35" />\n'
        "    </filter>"
    )
    body = [
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
        'fill="url(#sum-bg)" />',
        _logo_tile(icons_dir, 48, 48, 188, 80,
                   _anim("st-fade-down", 0.4, 0.05)),
    ]

    line1 = text.fill(text.summary_title_line1)
    hl = text.fill(text.summary_title_highlight)
    end = text.fill(text.summary_title_end)
    gap = " " if hl and end else ""
    title_px = min(
        _fit_size(line1, fonts.extrabold, 67, 780),
        _fit_size(f"{hl}{gap}{end}", fonts.extrabold, 67, 780),
    )
    body.append(
        f'  <g class="in"{_anim("st-rise", 0.5, 0.15, _SNAP)}>\n'
        f'    <text class="t" x="58" y="255" font-size="{title_px}" '
        f'font-weight="800" fill="#ffffff">{esc(line1)}</text>\n'
        "  </g>\n"
        f'  <g class="in"{_anim("st-rise", 0.5, 0.3, _SNAP)}>\n'
        f'    <text class="t" x="58" y="330" font-size="{title_px}" '
        f'font-weight="800" fill="#ffffff"><tspan fill="{YELLOW}">'
        f"{esc(hl)}</tspan>{gap}{esc(end)}</text>\n"
        "  </g>"
    )

    if include_decor:
        for index, (icon, cx, cy, w, rot) in enumerate(SUMMARY_COINS):
            pop = _anim("st-pop", 0.5, 0.8 + index * 0.1)
            bob = _loop("st-bob", 2.4 + index * 0.3, 1.5 + index * 0.2)
            body.append(
                f'  <g transform="translate({cx} {cy}) rotate({rot})">\n'
                f'    <g class="in"{pop}>\n'
                f'      <g class="in"{bob}>\n'
                f"        {_centered_image(icons_dir / icon, 0, 0, w)}\n"
                "      </g>\n"
                "    </g>\n"
                "  </g>"
            )
        body.append(_sparkle(icons_dir, 620, 700, 70, 1.2, 1.8))
    if include_cart:
        cart = _image(icons_dir / "shopping_cart.png", 140, 660, 618)
        body.append(
            f'  <g class="in"{_anim("st-drop", 0.7, 0.35)}>\n'
            f"    {cart}\n"
            "  </g>"
        )

    # Total spend: navy card with a yellow rim, tilted 5.2deg, above the
    # cart (right edge near x=854, centre y=471). Omitted when empty.
    spend = total_spend.strip()
    if spend:
        unit = text.savings_unit.strip()
        label = text.fill(text.spend_label)
        spend_px = _fit_size(spend + unit, fonts.extrabold, 48, 600)
        card_w = max(
            300.0,
            _text_width(spend + unit, fonts.extrabold, spend_px) + 64,
            _text_width(label, fonts.medium, 26) + 64,
        )
        card_h = 148.0
        left, top_y = -card_w / 2, -card_h / 2
        body.append(
            f'  <g transform="translate({846 - card_w / 2:.1f} 471) '
            'rotate(5.2)">\n'
            f'    <g class="in"{_anim("st-pop", 0.55, 1.1)}>\n'
            f'      <rect x="{left:.1f}" y="{top_y:.1f}" '
            f'width="{card_w:.1f}" height="{card_h:.0f}" rx="24" '
            f'fill="{NAVY}" stroke="{YELLOW}" stroke-width="4" '
            'filter="url(#card-shadow)" />\n'
            f'      <text class="t" x="{left + 32:.1f}" '
            f'y="{top_y + 52:.1f}" font-size="26" font-weight="500" '
            f'fill="{YELLOW}">{esc(label)}</text>\n'
            + _counter_markup(
                spend, x=left + 32, y=top_y + 120, size=spend_px,
                fill="#ffffff", start=1.4, duration=1.3, suffix=unit,
                element_id="spend-val",
            )
            + "\n    </g>\n  </g>"
        )

    # Order count card (white, left)
    orders = order_count.strip()
    orders_px = _fit_size(orders, fonts.extrabold, 64, 300)
    card1_w = max(205.0, _text_width(orders, fonts.extrabold, orders_px) + 58)
    body.append(
        f'  <g class="in"{_anim("st-slide-left", 0.5, 1.3, _SNAP)}>\n'
        f'    <rect x="48" y="1200" width="{card1_w:.1f}" height="205" '
        'rx="24" fill="#ffffff" filter="url(#card-shadow)" />\n'
        '    <text class="t" x="77" y="1246" font-size="26" '
        f'font-weight="500" fill="{NAVY}">'
        f"{esc(text.fill(text.orders_label))}</text>\n"
        + _counter_markup(
            orders, x=77, y=1352, size=orders_px, fill=NAVY,
            start=1.6, duration=1.0, element_id="orders-val",
        )
        + "\n  </g>"
    )

    # Savings card (yellow, right edge at x=851)
    savings = total_savings.strip()
    unit = text.savings_unit.strip()
    label = text.fill(text.savings_label)
    savings_px = _fit_size(savings + unit, fonts.extrabold, 46, 560)
    card2_w = max(
        220.0,
        _text_width(savings + unit, fonts.extrabold, savings_px) + 60,
        _text_width(label, fonts.medium, 26) + 60,
    )
    card2_x = 851 - card2_w
    body.append(
        f'  <g class="in"{_anim("st-slide-right", 0.5, 1.45, _SNAP)}>\n'
        f'    <rect x="{card2_x:.1f}" y="1280" width="{card2_w:.1f}" '
        f'height="133" rx="24" fill="{YELLOW}" '
        'filter="url(#card-shadow)" />\n'
        f'    <text class="t" x="{card2_x + 30:.1f}" y="1325" '
        f'font-size="26" font-weight="500" fill="{NAVY}">{esc(label)}'
        "</text>\n"
        + _counter_markup(
            savings, x=card2_x + 30, y=1385, size=savings_px, fill=NAVY,
            start=1.75, duration=1.3, suffix=unit,
            element_id="savings-val",
        )
        + "\n  </g>"
    )
    return _svg(width, height, fonts, body, defs)


# ------------------------------------------------------------- image_3


def build_top_brand_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    brands_dir: Path,
    fonts: StoryFonts,
    text: SlideText = SlideText(),
    brand_filename: str,
    brand_label: str,
    visit_count: int,
    include_decor: bool = True,
) -> str:
    """Slide 3: a spotlight switches on and rains coins and stars, the
    chain's logo card drops into it, then "N đơn hàng" counts up."""
    esc = html_lib.escape
    defs = (
        '    <linearGradient id="beam" x1="0" y1="0" x2="0" y2="1">\n'
        '      <stop offset="0" stop-color="#8a8a7a" stop-opacity="0.04" />\n'
        '      <stop offset="0.5" stop-color="#c8b450" '
        'stop-opacity="0.16" />\n'
        f'      <stop offset="1" stop-color="{YELLOW}" '
        'stop-opacity="0.3" />\n'
        "    </linearGradient>\n"
        '    <radialGradient id="floor" cx="50%" cy="50%" r="50%">\n'
        f'      <stop offset="0" stop-color="{YELLOW}" '
        'stop-opacity="0.62" />\n'
        f'      <stop offset="0.55" stop-color="{YELLOW}" '
        'stop-opacity="0.22" />\n'
        f'      <stop offset="1" stop-color="{YELLOW}" stop-opacity="0" />\n'
        "    </radialGradient>\n"
        '    <filter id="beam-soft" x="-10%" y="-5%" width="120%" '
        'height="110%">\n'
        '      <feGaussianBlur stdDeviation="2" />\n'
        "    </filter>\n"
        '    <filter id="card-shadow" x="-20%" y="-20%" width="140%" '
        'height="160%">\n'
        '      <feDropShadow dx="0" dy="18" stdDeviation="24" '
        'flood-color="#000000" flood-opacity="0.55" />\n'
        "    </filter>"
    )
    css = """
  @keyframes st-beam-on {
    0% { opacity: 0; }
    30% { opacity: 0.7; }
    45% { opacity: 0.15; }
    70% { opacity: 1; }
    82% { opacity: 0.6; }
    100% { opacity: 1; }
  }
"""
    kicker = text.fill(text.top_kicker).upper()
    tracking = 0.38
    kicker_px = _fit_size(kicker, fonts.bold, 26, 800, tracking)
    # letter-spacing also follows the last glyph: shift to stay centred
    kicker_ls = kicker_px * tracking
    body = [
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
        f'fill="{SPOTLIGHT_BG}" />',
        f'  <g{_anim("st-beam-on", 0.9, 0.45, "linear")}>\n'
        '    <polygon points="402,0 498,0 750,1240 150,1240" '
        'fill="url(#beam)" filter="url(#beam-soft)" />\n'
        '    <ellipse cx="450" cy="1200" rx="320" ry="72" '
        'fill="url(#floor)" />\n'
        "  </g>",
        f'  <g class="in"{_anim("st-fade-down", 0.6, 0.05)}>\n'
        f'    <text class="t" x="{450 + kicker_ls / 2:.1f}" y="145" '
        f'font-size="{kicker_px}" font-weight="700" '
        f'letter-spacing="{kicker_ls:.2f}" text-anchor="middle" '
        f'fill="{YELLOW}">{esc(kicker)}</text>\n'
        "  </g>",
        _logo_tile(icons_dir, 48, 220, 168, 72, _anim("st-fade", 0.5, 0.2)),
    ]

    pill = brands_dir / brand_pill_filename(brand_filename)
    if not pill.is_file():  # unknown chain: the 3D storefront instead
        pill = icons_dir / brand_filename
    pill_w = min(380.0, 200 / _cached_image_ratio(str(pill)))
    body.append(
        f'  <g class="in"{_anim("st-drop", 0.75, 1.0)}>\n'
        f'    <g{_loop("st-float", 3.2, 1.9)}>\n'
        '      <rect x="210" y="800" width="480" height="280" rx="40" '
        'fill="#ffffff" filter="url(#card-shadow)" />\n'
        f'      <g data-brand="{esc(brand_label)}">'
        f"{_centered_image(pill, 450, 940, pill_w)}</g>\n"
        "    </g>\n"
        "  </g>"
    )
    if include_decor:
        body.append(_sparkle(icons_dir, 155, 795, 58, 1.4, 1.7))
        body.append(_sparkle(icons_dir, 753, 745, 40, 1.55, 2.1))
        # the lamp rains coins and stars once it is on; they pass behind
        # the text and the card and fade on the lit floor
        rain_css, rain = _falling_rain(icons_dir)
        css += rain_css + "\n"
        body.insert(1, rain)  # under the beam glow and the text

    caption = text.fill(text.top_caption)
    caption_px = _fit_size(caption, fonts.bold, 36, 820)
    unit = text.fill(text.top_unit)
    count = str(max(0, int(visit_count)))
    count_px = _fit_size(f"{count} {unit}", fonts.extrabold, 60, 800)
    body.append(
        f'  <g class="in"{_anim("st-rise", 0.5, 1.5, _SNAP)}>\n'
        f'    <text class="t" x="450" y="1356" font-size="{caption_px}" '
        'font-weight="700" fill="#ffffff" text-anchor="middle">'
        f"{esc(caption)}</text>\n"
        "  </g>\n"
        f'  <g class="in"{_anim("st-fade", 0.3, 1.65)}>\n'
        + _counter_markup(
            count, x=450, y=1435, size=count_px, fill=YELLOW,
            anchor="middle", start=TOP_BRAND_COUNT_DELAY_S,
            duration=TOP_BRAND_COUNT_DURATION_S, suffix=f" {unit}",
            element_id="visits-val",
        )
        + "\n  </g>"
    )
    return _svg(width, height, fonts, body, defs, css)


# ------------------------------------------------------------- image_4


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: StoryFonts,
    text: SlideText = SlideText(),
    include_decor: bool = True,
) -> str:
    """Slide 4: a gold frame and the outlined new year draw themselves,
    the goat pops in, then the glowing wish and the zodiac year."""
    esc = html_lib.escape
    defs = (
        '    <filter id="title-glow" x="-20%" y="-40%" width="140%" '
        'height="180%">\n'
        '      <feGaussianBlur in="SourceGraphic" stdDeviation="6" '
        'result="blur" />\n'
        '      <feComponentTransfer in="blur" result="blur">\n'
        '        <feFuncA type="linear" slope="0.75" />\n'
        '      </feComponentTransfer>\n'
        "      <feMerge>\n"
        '        <feMergeNode in="blur" />\n'
        '        <feMergeNode in="SourceGraphic" />\n'
        "      </feMerge>\n"
        "    </filter>"
    )
    frame_len = 2 * (740 + 1440)
    css = f"""
  @keyframes st-draw {{ to {{ stroke-dashoffset: 0; }} }}
  .frame {{
    stroke-dasharray: {frame_len}; stroke-dashoffset: {frame_len};
    animation: st-draw 1.4s ease-in-out 0s 1 forwards;
  }}
  .year-outline {{
    stroke-dasharray: 1400; stroke-dashoffset: 1400;
    animation: st-draw 1.8s ease-out 0.25s 1 forwards;
  }}
  @keyframes st-glow {{
    0%, 100% {{ opacity: 1; }}
    50% {{ opacity: 0.84; }}
  }}
"""
    year = text.fill(text.outro_year)
    year_px = _fit_size(year, fonts.medium, 225, 690)
    title = text.fill(text.outro_title)
    title_px = _fit_size(title, fonts.extrabold, 75, 790)
    wish_lines = _wrap(text.fill(text.outro_wish), fonts.bold, 30, 620)
    zodiac = text.fill(text.outro_zodiac).upper()
    z_track = 0.3
    zodiac_px = _fit_size(zodiac, fonts.semibold, 26, 700, z_track)
    z_ls = zodiac_px * z_track
    goat = _centered_image(icons_dir / "tet_goat.png", 0, 0, 420)

    body = [
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
        f'fill="{OUTRO_BG}" />',
        '  <rect class="frame" x="80" y="80" width="740" height="1440" '
        f'fill="none" stroke="{YELLOW}" stroke-opacity="0.36" '
        'stroke-width="2" />',
        _logo_tile(icons_dir, 360, 140, 180, 77,
                   _anim("st-fade-down", 0.5, 0.1)),
        f'  <text class="t year-outline" x="457" y="578" '
        f'font-size="{year_px}" font-weight="500" text-anchor="middle" '
        f'fill="none" stroke="{YELLOW}" stroke-opacity="0.38" '
        f'stroke-width="2.6">{esc(year)}</text>',
        '  <g transform="translate(450 582)">\n'
        f'    <g class="in"{_anim("st-pop", 0.65, 0.55)}>\n'
        f'      <g{_loop("st-float", 3.4, 1.3)}>\n'
        f"        {goat}\n"
        "      </g>\n"
        "    </g>\n"
        "  </g>",
    ]
    if include_decor:
        body.append(
            '  <g opacity="0.55">\n'
            + _sparkle(icons_dir, 660, 744, 22, 1.0, 2.0)
            + "\n  </g>"
        )
    body.append(
        f'  <rect class="in" x="390" y="920" width="120" height="4" rx="2" '
        f'fill="{YELLOW}"{_anim("st-wipe", 0.4, 1.1, _SNAP)} />'
    )
    body.append(
        f'  <g class="in"{_anim("st-rise", 0.55, 1.2, _SNAP)}>\n'
        f'    <g{_loop("st-glow", 2.6, 1.8)} filter="url(#title-glow)">\n'
        f'      <text class="t" x="450" y="1035" font-size="{title_px}" '
        f'font-weight="800" fill="{YELLOW}" text-anchor="middle">'
        f"{esc(title)}</text>\n"
        f'      <text class="t" x="450" y="1120" font-size="{title_px}" '
        f'font-weight="800" fill="{YELLOW}" text-anchor="middle">'
        f"{esc(year)}</text>\n"
        "    </g>\n"
        "  </g>"
    )
    wish = "\n".join(
        f'    <text class="t" x="450" y="{1272 + i * 38}" font-size="30" '
        f'font-weight="700" fill="{YELLOW}" text-anchor="middle">'
        f"{esc(line)}</text>"
        for i, line in enumerate(wish_lines)
    )
    wish_anim = _anim("st-fade", 0.6, 1.6)
    body.append(f'  <g class="in"{wish_anim}>\n{wish}\n  </g>')
    body.append(
        f'  <g class="in"{_anim("st-rise", 0.6, 1.9, _SNAP)}>\n'
        f'    <text class="t" x="{450 + z_ls / 2:.1f}" y="1473" '
        f'font-size="{zodiac_px}" font-weight="600" '
        f'letter-spacing="{z_ls:.2f}" text-anchor="middle" '
        f'fill="{ZODIAC_COLOR}">{esc(zodiac)}</text>\n'
        "  </g>"
    )
    return _svg(width, height, fonts, body, defs, css)
