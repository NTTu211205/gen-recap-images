# The 5 recap slides as self-contained, pure-CSS animated SVG, in the bold
# yellow / navy / blue MWG style:
#   image_1  cover: "Cùng MWG nhìn lại", the outlined year, icon tiles and a
#            scrolling "BẮT ĐẦU NÀO" ribbon
#   image_2  the customer's order count, savings and total spend
#   image_3  "Mạng lưới MWG của bạn": the 6 chains around an MWG hub, the
#            ones the customer bought at lit up and checked
#   image_4  the customer's most bought chain (#1): logo, name, orders
#   image_5  the Tết greeting with the goat illustration
# Everything is laid out on a fixed 900x1600 canvas (viewBox) and scaled to
# the output size; every entrance holds its first frame and ends on the
# reference design.

from __future__ import annotations

import base64
import html as html_lib
import io
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Sequence

from PIL import Image, ImageFont

CANVAS_W, CANVAS_H = 900, 1600

YELLOW = "#ffd500"
NAVY = "#0b1a4a"
BLUE = "#1440b8"
RED = "#d81e2c"
GREEN = "#10a35a"
PINK = "#ff9fc4"
GREY = "#a9b0c2"
WHITE = "#ffffff"

# The 6 MWG chains: key -> (brand logo in brands/, store icon in icons/)
CHAINS = (
    "dienmayxanh", "thegioididong", "bachhoaxanh", "topzone", "avakids",
    "ankhang",
)
# Icons the slides need from background/icons.
SLIDE_ICONS = ("mwg_logo.png", "tet_goat.png") + tuple(
    f"store_{key}.png" for key in CHAINS
)
# Embedded bitmaps are resized to this many px per canvas px (the GIF is
# 1080 wide = 1.2x), which keeps each SVG to a few hundred KB.
IMAGE_SCALE = 1.6

# Background dots: every 48px from (23.5, 23.5), navy or white at 10%.
DOT_PITCH, DOT_OFFSET, DOT_RADIUS = 48, 23.5, 4.5
# Logo tile in the top left corner of every slide
LOGO_TILE = (48, 48, 200, 82)  # x, y, w, h
# Icon tiles: white / yellow / blue rounded squares with a navy outline and
# a solid navy shadow (local offset), tilted.
TILE_STROKE = 5
TILE_SHADOW = 12

# image_1 tiles: (icon, face colour, centre x, centre y, rotation)
COVER_TILES = (
    ("receipt", WHITE, 769.5, 433.5, 10),
    ("ticket", WHITE, 165.5, 1029.5, -8),
    ("cart", BLUE, 465.5, 1069.5, 5),
    ("gift", WHITE, 745.5, 1029.5, -4),
)
COVER_TILE_SIZE = (164, 172)
# The ribbon: centre, rotation, height; one "BẮT ĐẦU NÀO ★" period in px.
RIBBON = (449.5, 1365.7, -4, 90)
RIBBON_TEXT_PX = 40

# image_2: navy slope from (0, 847) to (900, 605).
SLOPE = ((0, 847), (900, 605))
# cards: (face, shadow, centre x, centre y, rotation)
SAVINGS_CARD = (WHITE, YELLOW, 449.5, 1021, -2)
SPEND_CARD = (YELLOW, WHITE, 449.5, 1281, 2)
STAT_CARD_SIZE = (780, 155)

# image_3: hub and the 6 chain stations (chain, centre x, centre y): three
# above the hub, one on each side, one below
HUB = (450, 820, 110)  # cx, cy, white disc r
STATIONS = (
    ("thegioididong", 180, 520),
    ("dienmayxanh", 450, 460),
    ("bachhoaxanh", 720, 520),
    ("topzone", 180, 860),
    ("avakids", 720, 860),
    ("ankhang", 450, 1180),
)
STATION_SIZE = 120

# image_4: the outlined "#1" (stroke centre lines of the reference design)
HASH_OUTER = (
    (257.5, 359.5), (240, 452), (161.5, 452.5), (142, 543), (219.5, 544),
    (205.5, 617.5), (126, 618.5), (106.5, 710.5), (186, 710.5),
    (168, 803.5), (258.5, 803.5), (278, 710), (352, 710.5), (334, 803.5),
    (424.5, 803.5), (443.5, 711.5), (520, 710), (539, 618.5),
    (462.5, 618), (477, 544.5), (555.5, 543.5), (575, 452.5), (496, 452),
    (514, 359.5), (423.5, 359.5), (404.5, 452.5), (329.5, 452),
    (348.5, 359.5),
)
HASH_HOLE = ((311.5, 543.5), (386, 544), (370.5, 618.5), (296.5, 618))
ONE = (
    (739.5, 359.5), (708.5, 387.5), (674.5, 409), (604.5, 433),
    (604.5, 503.5), (691.5, 503.5), (691.5, 803), (806.5, 803.5),
    (806.5, 360),
)
LOGO_CARD = (537.5, 929.5, 4, 468, 172)  # cx, cy, rotation, w, h

# image_5 tiles: (icon, face colour, centre x, centre y, rotation)
OUTRO_TILES = (
    ("gift", WHITE, 135.5, 379.5, -8),
    ("heart", WHITE, 435.5, 299.5, 4),
    ("coin", YELLOW, 735.5, 359.5, 8),
    ("star", YELLOW, 115.5, 939.5, 6),
    ("ticket", WHITE, 755.5, 919.5, -6),
)
OUTRO_TILE_SIZE = (144, 152)
GOAT = (460, 626, 561)  # centre x, centre y, width
GREETING_BOX = (56, 1200, 787, 252)  # x, y, w, h


@dataclass(frozen=True)
class PosterFonts:
    """Be Vietnam Pro in the weights the slides use."""
    medium: Path  # 500
    semibold: Path  # 600
    black: Path  # 900


@dataclass(frozen=True)
class SlideText:
    """Copy of the 5 slides. "{year}" = the recap year, "{next_year}" = the
    new year; " / " splits a title into lines."""
    year: str = "2026"
    next_year: str = "2027"
    cover_title: str = "Cùng MWG / nhìn lại"
    cover_ribbon: str = "BẮT ĐẦU NÀO"
    orders_title: str = "Bạn đã chốt"
    orders_subtitle: str = "giao dịch năm {year}"
    savings_label: str = "TIẾT KIỆM"
    spend_label: str = "TỔNG CHI TIÊU"
    network_title: str = "Mạng lưới MWG / của bạn"
    network_unit: str = "chuỗi"
    network_footer: str = "MWG"
    top_chain_title: str = "Chuỗi cửa hàng được bạn mua nhiều nhất"
    top_chain_orders: str = "{orders} đơn hàng"
    outro_title: str = "Chúc mừng năm mới"
    outro_wish: str = "Cùng MWG đón một năm an khang, thịnh vượng"

    def fill(self, value: str, **numbers: int) -> str:
        value = value.replace("{next_year}", self.next_year).replace(
            "{year}", self.year,
        )
        for key, number in numbers.items():
            value = value.replace("{" + key + "}", format_count(number))
        return value.strip()

    def lines(self, value: str, **numbers: int) -> list[str]:
        return [
            line.strip() for line in self.fill(value, **numbers).split(" / ")
            if line.strip()
        ]


@dataclass(frozen=True)
class SpendingData:
    """What image_2 shows."""
    order_count: int
    savings: int  # whole đồng
    total_spend: int  # whole đồng


def format_count(value: int) -> str:
    """1234 -> "1.234" (Vietnamese thousands separator)."""
    return f"{int(value):,}".replace(",", ".")


def format_money(value: int) -> str:
    """1234567 -> "1.234.567đ"."""
    return f"{format_count(value)}đ"


# ------------------------------------------------------------------ helpers


@lru_cache(maxsize=32)
def _data_uri(path_str: str, mime: str) -> str:
    encoded = base64.b64encode(Path(path_str).read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


@lru_cache(maxsize=64)
def _png_uri(path_str: str, width: float) -> str:
    """PNG data URI resized for `width` canvas px (never upscaled)."""
    with Image.open(path_str) as img:
        target = round(width * IMAGE_SCALE)
        if target < img.width:
            img = img.convert("RGBA").resize(
                (target, max(1, round(img.height * target / img.width))),
                Image.LANCZOS,
            )
        buffer = io.BytesIO()
        img.save(buffer, format="PNG", optimize=True)
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


@lru_cache(maxsize=64)
def _image_ratio(path_str: str) -> float:
    """Height / width."""
    with Image.open(path_str) as img:
        return img.height / img.width


def _image_centered(path: Path, cx: float, cy: float, width: float,
                    extra: str = "") -> str:
    height = width * _image_ratio(str(path))
    return (
        f'<image href="{_png_uri(str(path), width)}" '
        f'x="{cx - width / 2:.1f}" y="{cy - height / 2:.1f}" '
        f'width="{width:.1f}" height="{height:.1f}"{extra} />'
    )


@lru_cache(maxsize=64)
def _font(path_str: str, size: float) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path_str, size)


def _text_width(text: str, font: Path, size: float, tracking: float = 0.0,
                ) -> float:
    """Advance width in px with `tracking` px added after each glyph."""
    return (
        _font(str(font), 100).getlength(text) * size / 100
        + tracking * max(0, len(text) - 1)
    )


def _fit(text: str, font: Path, size: float, max_width: float,
         tracking_em: float = 0.0, min_size: float = 12) -> float:
    """Largest size <= `size` (0.5px steps) whose width fits max_width."""
    while size > min_size and _text_width(
        text, font, size, tracking_em * size,
    ) > max_width:
        size -= 0.5
    return size


def _wrap(text: str, font: Path, size: float, max_width: float) -> list[str]:
    lines: list[str] = []
    for word in text.split():
        candidate = f"{lines[-1]} {word}" if lines else word
        if lines and _text_width(candidate, font, size) <= max_width:
            lines[-1] = candidate
        else:
            lines.append(word)
    return lines or [""]


def _anim(name: str, duration: float, delay: float,
          ease: str = "cubic-bezier(.2,.8,.2,1)") -> str:
    """Entrance: holds its first frame before `delay`, its last after."""
    return (
        f' style="animation: {name} {duration:.2f}s {ease} {delay:.2f}s '
        '1 both;"'
    )


def _loop(name: str, duration: float, delay: float,
          ease: str = "ease-in-out") -> str:
    return (
        f' style="animation: {name} {duration:.2f}s {ease} {delay:.2f}s '
        'infinite both;"'
    )


def _points(points: Sequence[tuple[float, float]]) -> str:
    return " ".join(f"{x:g} {y:g}" for x, y in points)


_BASE_CSS = """
  .t { font-family: 'Poster', sans-serif; }
  .in { transform-box: fill-box; transform-origin: center; }
  .left { transform-box: fill-box; transform-origin: left center; }
  @keyframes rc-fade { from { opacity: 0; } to { opacity: 1; } }
  @keyframes rc-rise {
    from { opacity: 0; transform: translateY(40px); }
    to { opacity: 1; transform: translateY(0); }
  }
  @keyframes rc-drop {
    from { opacity: 0; transform: translateY(-36px); }
    to { opacity: 1; transform: translateY(0); }
  }
  @keyframes rc-left {
    from { opacity: 0; transform: translateX(-120px); }
    to { opacity: 1; transform: translateX(0); }
  }
  @keyframes rc-right {
    from { opacity: 0; transform: translateX(140px); }
    to { opacity: 1; transform: translateX(0); }
  }
  @keyframes rc-pop {
    0% { opacity: 0; transform: scale(0.3); }
    70% { opacity: 1; transform: scale(1.08); }
    100% { opacity: 1; transform: scale(1); }
  }
  @keyframes rc-zoom {
    from { opacity: 0; transform: scale(1.25); }
    to { opacity: 1; transform: scale(1); }
  }
  @keyframes rc-draw { to { stroke-dashoffset: 0; } }
  @keyframes rc-float {
    0%, 100% { transform: translateY(0); }
    50% { transform: translateY(-8px); }
  }
  @keyframes rc-wipe { from { transform: scaleX(0); } to { transform: none; } }
"""


def _svg(width: int, height: int, body: list[str], defs: str = "",
         css: str = "") -> str:
    joined = "\n".join(body)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg"
     viewBox="0 0 {CANVAS_W} {CANVAS_H}" width="{width}" height="{height}">
  <defs>
{defs}
  </defs>
  <style><![CDATA[
{_BASE_CSS}
{css}
  ]]></style>
{joined}
</svg>
"""


def _font_face_css(fonts: PosterFonts, weights: tuple[int, ...]) -> str:
    """Embed only the weights a slide uses."""
    files = {500: fonts.medium, 600: fonts.semibold, 900: fonts.black}
    return "\n".join(
        "  @font-face {\n"
        "    font-family: 'Poster';\n"
        f"    src: url('{_data_uri(str(files[weight]), 'font/ttf')}') "
        "format('truetype');\n"
        f"    font-weight: {weight};\n"
        "  }"
        for weight in weights
    )


def _text(x: float, y: float, value: str, size: float, fill: str,
          weight: int = 900, anchor: str = "start", extra: str = "") -> str:
    anchor_attr = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return (
        f'<text class="t" x="{x:g}" y="{y:g}" font-size="{size:g}" '
        f'font-weight="{weight}" fill="{fill}"{anchor_attr}{extra}>'
        f"{html_lib.escape(value)}</text>"
    )


def _background(color: str, dots: str | None) -> list[str]:
    """Flat colour with the 48px dot grid (`dots` = dot colour)."""
    body = [
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" fill="{color}" />',
    ]
    if dots:
        body.append(
            '  <pattern id="dots" width="48" height="48" '
            'patternUnits="userSpaceOnUse" '
            f'x="{DOT_OFFSET - DOT_PITCH / 2}" '
            f'y="{DOT_OFFSET - DOT_PITCH / 2}">'
            f'<circle cx="24" cy="24" r="{DOT_RADIUS}" fill="{dots}" />'
            "</pattern>\n"
            f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
            f'fill="url(#dots)"{_anim("rc-fade", 0.6, 0.0, "linear")} />'
        )
    return body


def _logo_tile(icons_dir: Path, delay: float = 0.1) -> str:
    x, y, w, h = LOGO_TILE
    return (
        f'  <g class="in"{_anim("rc-drop", 0.5, delay)}>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" '
        f'fill="{WHITE}" />'
        + _image_centered(icons_dir / "mwg_logo.png", x + w / 2, y + h / 2,
                          168)
        + "</g>"
    )


def _star_path(cx: float, cy: float, r: float, inner: float = 0.45) -> str:
    """5-point star, point up, as polygon points."""
    pts = []
    for i in range(10):
        radius = r if i % 2 == 0 else r * inner
        angle = math.radians(-90 + i * 36)
        pts.append((cx + radius * math.cos(angle),
                    cy + radius * math.sin(angle)))
    return " ".join(f"{x:.1f} {y:.1f}" for x, y in pts)


# ------------------------------------------------------------------ icons
# Flat navy-outlined icons drawn around (0, 0), about 100 units across.

def _s(width: float = 5) -> str:
    """Navy outline attributes (one stroke-width per element: SVG is XML,
    and a repeated attribute makes <img> reject the whole file)."""
    return (
        f'stroke="{NAVY}" stroke-width="{width:g}" stroke-linejoin="round" '
        'stroke-linecap="round"'
    )


def _icon_receipt() -> str:
    return (
        '<g transform="rotate(8)">'
        f'<path d="M-34 -56 H34 V50 l-11.3 -9 -11.3 9 -11.3 -9 -11.3 9 '
        f'-11.3 -9 -11.3 9 Z" fill="{WHITE}" {_s()} />'
        f'<path d="M-20 -34 H20" stroke="{BLUE}" stroke-width="7" '
        'stroke-linecap="round" />'
        f'<path d="M-20 -16 H14 M-20 2 H10" stroke="{GREY}" '
        'stroke-width="7" stroke-linecap="round" />'
        f'<path d="M-20 22 H20" stroke="{YELLOW}" stroke-width="10" '
        'stroke-linecap="round" />'
        "</g>"
    )


def _icon_ticket() -> str:
    return (
        '<g transform="rotate(-8)">'
        '<path d="M-52 -26 H52 V-9 a9 9 0 0 0 0 18 V26 H-52 V9 '
        f'a9 9 0 0 0 0 -18 Z" fill="{YELLOW}" {_s()} />'
        f'<path d="M22 -18 V18" stroke="{NAVY}" stroke-width="4" '
        'stroke-dasharray="5 6" />'
        + _text(-12, 12, "%", 34, NAVY, anchor="middle")
        + "</g>"
    )


def _icon_cart() -> str:
    return (
        f'<g fill="none" {_s()}>'
        '<path d="M-58 -42 H-40 L-24 22 H34 L48 -18 H-32" />'
        "</g>"
        f'<rect x="-18" y="-18" width="20" height="24" rx="3" '
        f'fill="{YELLOW}" {_s(4)} />'
        f'<rect x="6" y="-24" width="20" height="30" rx="3" '
        f'fill="{BLUE}" {_s(4)} />'
        f'<circle cx="-16" cy="42" r="8" fill="{NAVY}" />'
        f'<circle cx="26" cy="42" r="8" fill="{NAVY}" />'
    )


def _icon_gift() -> str:
    return (
        f'<rect x="-40" y="-14" width="80" height="58" rx="5" '
        f'fill="{BLUE}" {_s()} />'
        f'<rect x="-48" y="-30" width="96" height="20" rx="5" '
        f'fill="{BLUE}" {_s()} />'
        f'<rect x="-6" y="-30" width="12" height="74" fill="{YELLOW}" '
        f'{_s(3)} />'
        f'<path d="M0 -32 C-12 -50 -34 -48 -28 -34 C-24 -30 -10 -30 0 -32 '
        f'C10 -30 24 -30 28 -34 C34 -48 12 -50 0 -32 Z" fill="{YELLOW}" '
        f'{_s(4)} />'
    )


def _icon_heart() -> str:
    return (
        '<path d="M0 40 C-30 20 -52 2 -52 -20 C-52 -38 -38 -48 -24 -48 '
        'C-12 -48 -4 -40 0 -32 C4 -40 12 -48 24 -48 C38 -48 52 -38 52 -20 '
        f'C52 2 30 20 0 40 Z" fill="{RED}" {_s()} />'
    )


def _icon_coin() -> str:
    return (
        f'<circle r="40" fill="{YELLOW}" {_s(6)} />'
        + _text(0, 16, "đ", 46, NAVY, anchor="middle")
    )


def _icon_star() -> str:
    return (
        f'<polygon points="{_star_path(0, 4, 48, 0.45)}" fill="none" '
        f'{_s(6)} />'
    )


def _icon_pig() -> str:
    return (
        f'<circle cx="-4" cy="-30" r="9" fill="{YELLOW}" {_s(4)}'
        ' />'
        f'<path d="M-22 26 V36 M14 26 V36" {_s(9)} />'
        f'<ellipse cx="-4" cy="6" rx="34" ry="26" fill="{PINK}" {_s(4)}'
        ' />'
        f'<path d="M-24 -14 L-20 -26 L-10 -18" fill="{PINK}" {_s(4)}'
        ' />'
        f'<circle cx="32" cy="6" r="9" fill="{PINK}" {_s(4)}'
        ' />'
        f'<circle cx="12" cy="-4" r="3" fill="{NAVY}" />'
    )


def _icon_wallet() -> str:
    return (
        f'<path d="M-28 -18 L18 -32 L24 -18" fill="{WHITE}" {_s(4)}'
        ' />'
        f'<rect x="-36" y="-20" width="72" height="50" rx="7" '
        f'fill="{BLUE}" {_s(4)} />'
        f'<rect x="12" y="-2" width="28" height="18" rx="6" fill="{YELLOW}" '
        f'{_s(4)} />'
        f'<circle cx="22" cy="7" r="3" fill="{NAVY}" />'
    )


ICONS = {
    "receipt": _icon_receipt, "ticket": _icon_ticket, "cart": _icon_cart,
    "gift": _icon_gift, "heart": _icon_heart, "coin": _icon_coin,
    "star": _icon_star, "pig": _icon_pig, "wallet": _icon_wallet,
}


def _tile(icon: str, face: str, cx: float, cy: float, rotation: float,
          size: tuple[int, int], delay: float, float_delay: float) -> str:
    """Tilted rounded tile with a solid navy shadow; pops in, then floats."""
    w, h = size
    scale = w / 164
    return (
        f'  <g transform="translate({cx} {cy}) rotate({rotation})">\n'
        f'    <g class="in"{_anim("rc-pop", 0.55, delay)}>\n'
        f'      <g{_loop("rc-float", 3.2, float_delay)}>\n'
        f'        <rect x="{-w / 2 + TILE_SHADOW}" '
        f'y="{-h / 2 + TILE_SHADOW}" width="{w}" height="{h}" rx="30" '
        f'fill="{NAVY}" />\n'
        f'        <rect x="{-w / 2}" y="{-h / 2}" width="{w}" height="{h}" '
        f'rx="30" fill="{face}" stroke="{NAVY}" '
        f'stroke-width="{TILE_STROKE}" />\n'
        f'        <g transform="scale({scale:.3f})">{ICONS[icon]()}</g>\n'
        "      </g>\n"
        "    </g>\n"
        "  </g>"
    )


# ------------------------------------------------------------- image_1


_COVER_CSS = """
  @keyframes rc-marquee {
    from { transform: translateX(0); }
    to { transform: translateX(var(--period)); }
  }
  .year-line {
    stroke-dasharray: 2400; stroke-dashoffset: 2400;
  }
"""


def build_cover_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 1: yellow cover, the title, the outlined year drawing itself,
    four icon tiles and the scrolling ribbon."""
    css = _font_face_css(fonts, (900,)) + _COVER_CSS
    body = _background(YELLOW, "rgba(11,26,74,0.1)")
    body.append(_logo_tile(icons_dir))

    # Title (two lines)
    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.black, 100, 780) for line in lines)
    for index, line in enumerate(lines):
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.55, 0.3 + index * 0.12)}>'
            + _text(59, 273 + index * 114, line, size, NAVY,
                    extra=f' letter-spacing="{-0.01 * size:.2f}"')
            + "</g>"
        )

    # Outlined year: Be Vietnam Pro Black narrowed to the reference width
    year = text.fill(text.year)
    year_px = 335
    natural = _text_width(year, fonts.black, year_px)
    squeeze = min(1.0, 868 / natural) if natural else 1.0
    body.append(
        f'  <g transform="translate(50 846) scale({squeeze:.4f} 1)">'
        f'<g{_anim("rc-fade", 0.3, 0.55, "linear")}>'
        f'<text class="t year-line" x="0" y="0" font-size="{year_px}" '
        f'font-weight="900" fill="none" stroke="{NAVY}" stroke-width="6" '
        'stroke-linejoin="round" vector-effect="non-scaling-stroke"'
        f'{_anim("rc-draw", 1.8, 0.55, "ease-in-out")}>'
        f"{html_lib.escape(year)}</text></g></g>"
    )

    for index, (icon, face, cx, cy, rot) in enumerate(COVER_TILES):
        body.append(_tile(icon, face, cx, cy, rot, COVER_TILE_SIZE,
                          0.8 + index * 0.15, 1.8 + index * 0.4))

    # Ribbon: navy band, blue fill, the label and a star repeating
    cx, cy, rot, band_h = RIBBON
    label = text.fill(text.cover_ribbon)
    tracking = RIBBON_TEXT_PX * 0.035
    label_w = _text_width(label, fonts.black, RIBBON_TEXT_PX, tracking)
    star_r = 19
    gap = 17
    period = label_w + gap + 2 * star_r + gap
    copies = int(1200 // period) + 2
    start = -600 - period
    items = []
    for i in range(copies):
        x = start + i * period
        items.append(
            _text(x, 15, label, RIBBON_TEXT_PX, WHITE,
                  extra=f' letter-spacing="{tracking:.2f}"')
            + f'<polygon points="'
            f'{_star_path(x + label_w + gap + star_r, 0, star_r, 0.42)}" '
            f'fill="{WHITE}" />'
        )
    body.append(
        f'  <g transform="translate({cx} {cy}) rotate({rot})">\n'
        f'    <g class="left"{_anim("rc-wipe", 0.6, 1.4)}>\n'
        f'      <rect x="-600" y="{-band_h / 2}" width="1200" '
        f'height="{band_h}" fill="{NAVY}" />\n'
        f'      <rect x="-600" y="{-band_h / 2 + 5.5}" width="1200" '
        f'height="{band_h - 11}" fill="{BLUE}" />\n'
        f'      <g style="--period: {period:.1f}px; animation: rc-marquee '
        f'{period / 90:.2f}s linear 0s infinite both;">\n'
        f'        {"".join(items)}\n'
        "      </g>\n"
        "    </g>\n"
        "  </g>"
    )
    return _svg(width, height, body, css=css)


# ------------------------------------------------------------- image_2


def _cart(x: float, y: float, rotation: float) -> str:
    """Big outlined shopping cart (top right of image_2)."""
    return (
        f'<g transform="translate({x} {y}) rotate({rotation}) scale(0.9)">'
        f'<g fill="none" stroke="{NAVY}" stroke-width="16" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M-150 -55 H-115 L-80 90 H120 L150 -15 H-95" />'
        "</g>"
        f'<rect x="-60" y="-10" width="60" height="62" rx="8" '
        f'fill="{WHITE}" stroke="{NAVY}" stroke-width="12" />'
        f'<rect x="12" y="-32" width="56" height="84" rx="8" '
        f'fill="{BLUE}" stroke="{NAVY}" stroke-width="12" />'
        "</g>"
    )


def _stat_card(card: tuple, icon: str, label: str, value: str,
               value_color: str, fonts: PosterFonts, delay: float) -> str:
    face, shadow, cx, cy, rot = card
    w, h = STAT_CARD_SIZE
    value_px = _fit(value, fonts.black, 56, w - 260)
    label_px = _fit(label, fonts.black, 28.5, w - 260)
    return (
        f'  <g transform="translate({cx} {cy}) rotate({rot})">\n'
        f'    <g class="in"{_anim("rc-right", 0.6, delay)}>\n'
        f'      <rect x="{-w / 2 + 16}" y="{-h / 2 + 16}" width="{w}" '
        f'height="{h}" rx="28" fill="{shadow}" />\n'
        f'      <rect x="{-w / 2}" y="{-h / 2}" width="{w}" height="{h}" '
        f'rx="28" fill="{face}" stroke="{NAVY}" stroke-width="5" />\n'
        f'      <g transform="translate({-w / 2 + 92} 0)">{ICONS[icon]()}'
        "</g>\n"
        f'      {_text(-w / 2 + 160, -16, label, label_px, NAVY)}\n'
        f'      {_text(-w / 2 + 160, 40, value, value_px, value_color)}\n'
        "    </g>\n"
        "  </g>"
    )


def build_spending_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    data: SpendingData,
    text: SlideText = SlideText(),
) -> str:
    """Slide 2: the order count on yellow, then savings and total spend
    cards on the navy slope."""
    css = _font_face_css(fonts, (900,))
    body = _background(YELLOW, None)
    body.append(_logo_tile(icons_dir))
    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    count = format_count(data.order_count)
    count_px = _fit(count, fonts.black, 175, 780, -0.02)
    body += [
        f'  <g class="in"{_anim("rc-rise", 0.5, 0.25)}>'
        + _text(59, 241, title, _fit(title, fonts.black, 64.5, 780), NAVY,
                extra=' letter-spacing="-0.6"')
        + "</g>",
        f'  <g class="in"{_anim("rc-pop", 0.6, 0.45)}>'
        + _text(56, 422, count, count_px, BLUE,
                extra=f' letter-spacing="{-0.02 * count_px:.2f}"')
        + "</g>",
        f'  <g class="in"{_anim("rc-rise", 0.5, 0.7)}>'
        + _text(59, 495, subtitle, _fit(subtitle, fonts.black, 58.5, 780),
                NAVY, extra=' letter-spacing="-0.6"')
        + "</g>",
    ]
    # cart rolls up the slope, then the navy ground slides in over its
    # wheels
    (x0, y0), (x1, y1) = SLOPE
    body.append(
        f'  <g{_anim("rc-left", 0.9, 0.9)}>{_cart(728, 604, -15)}</g>'
    )
    body.append(
        f'  <polygon points="{x0} {y0} {x1} {y1} {CANVAS_W} {CANVAS_H} '
        f'0 {CANVAS_H}" fill="{NAVY}" />'
    )
    body.append(_stat_card(
        SAVINGS_CARD, "pig", text.fill(text.savings_label),
        format_money(data.savings), GREEN, fonts, 1.2,
    ))
    body.append(_stat_card(
        SPEND_CARD, "wallet", text.fill(text.spend_label),
        format_money(data.total_spend), RED, fonts, 1.45,
    ))
    return _svg(width, height, body, css=css)


# ------------------------------------------------------------- image_3


def _check_badge(cx: float, cy: float) -> str:
    return (
        f'<circle cx="{cx}" cy="{cy}" r="18" fill="{GREEN}" '
        f'stroke="{NAVY}" stroke-width="3" />'
        f'<path d="M{cx - 8} {cy} l6 6 l11 -12" fill="none" '
        f'stroke="{WHITE}" stroke-width="4.5" stroke-linecap="round" '
        'stroke-linejoin="round" />'
    )


def build_network_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    visited: Sequence[str],
    text: SlideText = SlideText(),
) -> str:
    """Slide 3: the 6 chains around the MWG hub; the ones in `visited`
    connect with a yellow line and get a check, the rest stay grey."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    css = _font_face_css(fonts, (900,))
    visited_set = set(visited)
    body = _background(NAVY, None)
    body.append(_logo_tile(icons_dir))
    for index, line in enumerate(text.lines(text.network_title)[:2]):
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.5, 0.25 + index * 0.1)}>'
            + _text(450, 217 + index * 74, line,
                    _fit(line, fonts.black, 62.5, 800), WHITE,
                    anchor="middle")
            + "</g>"
        )
    hx, hy, hr = HUB
    ring_r = hr + 10
    half = STATION_SIZE / 2
    lines, stations = [], []
    order = 0
    for chain, sx, sy in STATIONS:
        lit = chain in visited_set
        # from the ring to the tile edge, along the centre line
        dx, dy = sx - hx, sy - hy
        dist = (dx * dx + dy * dy) ** 0.5
        ux, uy = dx / dist, dy / dist
        start = (hx + ux * ring_r, hy + uy * ring_r)
        edge = half / max(abs(ux), abs(uy))
        end = (sx - ux * edge, sy - uy * edge)
        length = dist - ring_r - edge
        delay = 0.9 + order * 0.12
        if lit:
            lines.append(
                f'  <path d="M{start[0]:.1f} {start[1]:.1f} L{end[0]:.1f} '
                f'{end[1]:.1f}" stroke="{YELLOW}" stroke-width="10" '
                f'stroke-dasharray="{length:.1f}" '
                f'stroke-dashoffset="{length:.1f}"'
                f'{_anim("rc-draw", 0.5, delay, "ease-out")} />'
            )
        else:
            lines.append(
                f'  <path d="M{start[0]:.1f} {start[1]:.1f} L{end[0]:.1f} '
                f'{end[1]:.1f}" stroke="rgba(255,255,255,0.25)" '
                'stroke-width="10" stroke-dasharray="16 12" '
                'stroke-linecap="round"'
                f'{_anim("rc-fade", 0.4, delay, "linear")} />'
            )
        icon = icons_dir / f"store_{chain}.png"
        if lit:
            tile = (
                f'<rect x="{sx - half + 3}" y="{sy - half + 3}" '
                f'width="{STATION_SIZE - 6}" height="{STATION_SIZE - 6}" '
                f'rx="24" fill="{WHITE}" stroke="{YELLOW}" '
                'stroke-width="6" />'
                + _image_centered(icon, sx, sy, 84)
            )
        else:
            tile = (
                f'<rect x="{sx - half + 3}" y="{sy - half + 3}" '
                f'width="{STATION_SIZE - 6}" height="{STATION_SIZE - 6}" '
                'rx="24" fill="rgba(255,255,255,0.5)" '
                'stroke="rgba(255,255,255,0.4)" stroke-width="6" />'
                + _image_centered(
                    icon, sx, sy, 84,
                    ' filter="url(#grey)" opacity="0.6"',
                )
            )
        state = "lit" if lit else "dim"
        stations.append(
            f'  <g class="in station {state}-{chain}"'
            f'{_anim("rc-pop", 0.5, delay + 0.35)}>{tile}</g>'
        )
        if lit:
            stations.append(
                f'  <g class="in"{_anim("rc-pop", 0.4, delay + 0.7)}>'
                f"{_check_badge(sx + half - 14, sy - half + 14)}</g>"
            )
        order += 1
    defs = (
        '    <filter id="grey"><feColorMatrix type="matrix" values="'
        '.2 .5 .1 0 0  .2 .5 .1 0 0  .2 .5 .1 0 0  0 0 0 1 0" />'
        "</filter>"
    )
    body += lines
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.6, 0.55)}>'
        f'<circle cx="{hx}" cy="{hy}" r="{ring_r}" '
        'fill="none" stroke="rgba(255,213,0,0.3)" stroke-width="20" />'
        f'<circle cx="{hx}" cy="{hy}" r="{hr}" fill="{WHITE}" />'
        + _image_centered(icons_dir / "mwg_logo.png", hx, hy, 160)
        + "</g>"
    )
    body += stations

    # "3/6 chuỗi" / "MWG"
    count = f"{len(visited_set)}/{len(CHAINS)}"
    unit = text.fill(text.network_unit)
    count_px, unit_px = 80, 44
    count_w = _text_width(count, fonts.black, count_px)
    unit_w = _text_width(unit, fonts.black, unit_px) if unit else 0
    total = count_w + (12 + unit_w if unit else 0)
    left = 450 - total / 2
    row = _text(left, 1447, count, count_px, YELLOW)
    if unit:
        row += _text(left + count_w + 12, 1447, unit, unit_px, YELLOW)
    footer = text.fill(text.network_footer)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 2.0)}>{row}</g>'
    )
    if footer:
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.5, 2.15)}>'
            + _text(450, 1500, footer, 52, YELLOW, anchor="middle")
            + "</g>"
        )
    return _svg(width, height, body, defs, css)


# ------------------------------------------------------------- image_4


def build_top_chain_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    brands_dir: Path,
    fonts: PosterFonts,
    chain: str,
    chain_label: str,
    orders: int,
    text: SlideText = SlideText(),
) -> str:
    """Slide 4: the outlined "#1", the chain's logo on a tilted card, its
    name and the customer's order count there."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    css = _font_face_css(fonts, (900,))
    body = _background(NAVY, "rgba(255,255,255,0.1)")
    body.append(_logo_tile(icons_dir))
    title_lines = _wrap(text.fill(text.top_chain_title), fonts.black, 49.5,
                        790)[:2]
    for index, line in enumerate(title_lines):
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.5, 0.25 + index * 0.1)}>'
            + _text(58, 214 + index * 66, line, 49.5, WHITE,
                    extra=' letter-spacing="-0.5"')
            + "</g>"
        )
    outline = (
        f'M{_points(HASH_OUTER)} Z M{_points(HASH_HOLE)} Z '
        f'M{_points(ONE)} Z'
    )
    body.append(
        f'  <path d="{outline}" fill="none" stroke="{YELLOW}" '
        'stroke-width="5" stroke-linejoin="miter" pathLength="1000" '
        'stroke-dasharray="1000" stroke-dashoffset="1000"'
        f'{_anim("rc-draw", 1.4, 0.5, "ease-in-out")} />'
    )

    # Logo card: yellow shadow, white face, dashed blue inner border
    cx, cy, rot, w, h = LOGO_CARD
    logo = brands_dir / f"{chain}.png"
    logo_w = min(330, (h - 70) / _image_ratio(str(logo)), w - 110)
    logo_h = logo_w * _image_ratio(str(logo))
    body.append(
        f'  <g transform="translate({cx} {cy}) rotate({rot})">\n'
        f'    <g class="in"{_anim("rc-drop", 0.6, 1.4)}>\n'
        f'      <rect x="{-w / 2 + 14}" y="{-h / 2 + 16}" width="{w}" '
        f'height="{h}" rx="26" fill="{YELLOW}" />\n'
        f'      <rect x="{-w / 2}" y="{-h / 2}" width="{w}" height="{h}" '
        f'rx="26" fill="{WHITE}" stroke="{NAVY}" stroke-width="3" />\n'
        f'      <rect x="{-w / 2 + 18}" y="{-h / 2 + 18}" width="{w - 36}" '
        f'height="{h - 36}" rx="18" fill="none" stroke="{BLUE}" '
        'stroke-width="4" stroke-dasharray="12 7" />\n'
        '      <clipPath id="logo-clip">'
        f'<rect x="{-logo_w / 2}" y="{-logo_h / 2}" width="{logo_w:.1f}" '
        f'height="{logo_h:.1f}" rx="14" /></clipPath>\n'
        '      <g clip-path="url(#logo-clip)">'
        + _image_centered(logo, 0, 0, logo_w)
        + "</g>\n"
        "    </g>\n"
        "  </g>"
    )

    # Chain name
    name_px = _fit(chain_label, fonts.black, 80, 780, -0.01)
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.55, 1.8)}>'
        + _text(450, 1148, chain_label, name_px, YELLOW, anchor="middle",
                extra=f' letter-spacing="{-0.01 * name_px:.2f}"')
        + "</g>"
    )

    # Orders pill
    label = text.fill(text.top_chain_orders, orders=orders)
    pill_px = _fit(label, fonts.black, 46, 700)
    pill_w = _text_width(label, fonts.black, pill_px) + 80
    pill_h = 92
    body.append(
        f'  <g transform="translate({63 + pill_w / 2:.1f} 1291.5) '
        'rotate(-3)">'
        f'<g class="in"{_anim("rc-left", 0.55, 2.1)}>'
        f'<rect x="{-pill_w / 2:.1f}" y="{-pill_h / 2}" '
        f'width="{pill_w:.1f}" height="{pill_h}" rx="{pill_h / 2}" '
        f'fill="{YELLOW}" />'
        + _text(0, 16, label, pill_px, NAVY, anchor="middle")
        + "</g></g>"
    )
    return _svg(width, height, body, css=css)


# ------------------------------------------------------------- image_5

_GOAT_SHADOW = (
    '    <filter id="goat-shadow" x="-20%" y="-20%" width="140%" '
    'height="150%"><feDropShadow dx="0" dy="22" stdDeviation="20" '
    'flood-color="#0b1a4a" flood-opacity="0.35" /></filter>'
)


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 5: the goat on blue, festive icon tiles around it and the
    greeting box."""
    css = _font_face_css(fonts, (900,))
    body = _background(BLUE, "rgba(255,255,255,0.1)")
    body.append(_logo_tile(icons_dir))
    gx, gy, gw = GOAT
    goat = icons_dir / "tet_goat.png"
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.8, 0.3)}>'
        f'<g{_loop("rc-float", 3.6, 1.2)}>'
        + _image_centered(goat, gx, gy, gw, ' filter="url(#goat-shadow)"')
        + "</g></g>"
    )
    for index, (icon, face, cx, cy, rot) in enumerate(OUTRO_TILES):
        body.append(_tile(icon, face, cx, cy, rot, OUTRO_TILE_SIZE,
                          0.7 + index * 0.12, 1.6 + index * 0.35))

    x, y, w, h = GREETING_BOX
    title = text.fill(text.outro_title)
    year = text.fill(text.next_year)
    wish = text.fill(text.outro_wish)
    title_px = min(_fit(title, fonts.black, 58.5, w - 80),
                   _fit(year, fonts.black, 58.5, w - 80))
    wish_px = _fit(wish, fonts.black, 27.5, w - 60)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.6, 1.4)}>'
        f'<rect x="{x + 12}" y="{y + 12}" width="{w}" height="{h}" '
        f'rx="36" fill="{YELLOW}" />'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="36" '
        f'fill="{NAVY}" />'
        + _text(450, 1289, title, title_px, YELLOW, anchor="middle")
        + _text(450, 1344, year, title_px, YELLOW, anchor="middle")
        + _text(450, 1408, wish, wish_px, YELLOW, anchor="middle")
        + "</g>"
    )
    return _svg(width, height, body, _GOAT_SHADOW, css)
