# The 4 recap slides as self-contained, pure-CSS animated SVG:
#   image_1  "Sổ lưu niệm": the 7 MWG chains as taped polaroid tiles
#   image_2  "Bản đồ hành trình": a dotted route through the chain stations
#            with the customer's order count
#   image_3  "Sao kê mua sắm": a receipt printing out with the customer's
#            name, order count, top chain and total spend
#   image_4  "Chuỗi cửa hàng được bạn mua nhiều nhất": a map pin holding the
#            customer's top chain and its visit count
#   image_5  the Tết poster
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

RED = "#d81e2c"
YELLOW = "#ffd500"
NAVY = "#0b1a4a"
CREAM = "#f4f0e8"
BLUE = "#1440b8"
DOT_COLOR = "#e3d6bd"
LOCATION_BLUE = "#1042b5"
PAPER = "#fdf5e9"
TAPE = "#ffe040"
MAP_BG = "#dfe8ff"
JOURNEY_BG = "#1b3fa8"
JOURNEY_GLOW = "#2c57d8"

# MWG chains, keyed like background/icons/store_<key>.png and
# background/brands/<key>.png
CHAINS = (
    "dienmayxanh", "thegioididong", "bachhoaxanh", "topzone", "erablue",
    "avakids", "ankhang",
)
# Icons the slides need from background/icons.
SLIDE_ICONS = (
    "mwg_logo.png", "tet_goat.png", "shopping_cart.png",
    "star_4point_yellow.png", "coin_mwg_logo.png", "coin_mwg_text.png",
) + tuple(f"store_{key}.png" for key in CHAINS)
# Embedded bitmaps are resized to this many px per canvas px (the GIF is
# 1080 wide = 1.2x), which keeps each SVG to a few hundred KB.
IMAGE_SCALE = 1.6

# image_1: dot grid (pitch, first centre, radius) and the store tiles:
# (chain, centre x, centre y, size, rotation, tape (cx, cy, w, h, rot))
DOT_PITCH, DOT_OFFSET, DOT_RADIUS = 48, 3.5, 3
TILES = (
    ("dienmayxanh", 200, 520, 240, -8, (210, 404, 138, 47, -20)),
    ("thegioididong", 480, 540, 200, 6, None),
    ("bachhoaxanh", 720, 480, 200, -4, (730, 384, 138, 47, 15)),
    ("topzone", 220, 820, 200, 5, None),
    ("erablue", 450, 910, 180, 10, None),
    ("avakids", 710, 810, 220, -7, None),
    ("ankhang", 210, 1090, 180, -12, None),
)

# image_2: faint 60px grid and the dotted route from the cart through one
# station per chain the customer visited. One layout per number of chains
# (1-7), so a short journey still fills the map:
#   start  centre of the empty start station; the cart sits in front of it
#          at start + CART_OFFSET
#   slots  per station, in route order: (centre, route corner). The route
#          bends at the corner, which is the centre except in the
#          reference layout (6 chains, traced from the design).
GRID_PITCH = 60
CART_OFFSET = (-22, 64)
_REFERENCE_SLOTS = (
    ((426, 1286), (424.5, 1281.6)),
    ((726, 1186), (719.0, 1179.8)),
    ((606, 966), (599.4, 959.6)),
    ((266, 866), (259.4, 859.3)),
    ((226, 606), (219.3, 599.4)),
    ((566, 506), (549.8, 501.9)),
)


def _centred(*centres: tuple[int, int]):
    return tuple((centre, centre) for centre in centres)


JOURNEY_LAYOUTS = {
    # the cart nearer the middle, one stop up and to the right
    1: ((300, 1180), _centred((600, 700))),
    # right, then back up to the left
    2: ((170, 1330), _centred((600, 1080), (330, 640))),
    3: ((150, 1386), _centred((500, 1200), (700, 880), (330, 620))),
    4: ((150, 1386), _centred((440, 1260), (730, 1060), (330, 860),
                              (620, 580))),
    5: ((150, 1386), _centred((426, 1286), (726, 1186), (560, 940),
                              (240, 800), (520, 560))),
    6: ((150, 1386), _REFERENCE_SLOTS),
    # the reference plus a last stop on the right
    7: ((150, 1386), _REFERENCE_SLOTS + _centred((776, 650))),
}
# layouts whose route reaches the last stop from above: "ĐÍCH" goes under it
GOAL_BELOW = frozenset({7})
# where the reference route starts (under the start station)
_REFERENCE_ROUTE_START = (137.0, 1381.0)
STATION_R = 63
# "ĐÍCH" pill offset from the last station's centre, and its size
GOAL_OFFSET, GOAL_SIZE = (-70, -114), (204, 53)
# seconds the route takes to draw through all six reference stations
ROUTE_SECONDS = 2.6

# image_3: road centrelines (traced from the reference) and their widths
ROAD_VERTICAL = (
    (241.5, -40), (241.5, 0), (246.5, 100), (248.5, 200), (247, 300),
    (244.5, 400), (241.5, 500), (239.5, 600), (239.5, 700), (242, 800),
    (246.5, 900), (253.5, 1000), (264, 1100), (276.5, 1200), (291.5, 1300),
    (308.5, 1400), (328.5, 1500), (350, 1600), (354.5, 1640),
)
ROAD_DIAGONAL = ((-20, 522.7), (920, 654.4))
ROAD_WAVE = (
    (-40, 1031), (0, 1025.5), (50, 1016.5), (100, 1018.5), (150, 1031),
    (200, 1052), (250, 1078), (300, 1103), (350, 1122.5), (400, 1133.5),
    (450, 1134), (500, 1125), (550, 1109), (600, 1090), (650, 1069),
    (700, 1047), (750, 1025.5), (800, 1007.5), (850, 997.5), (900, 1004.5),
    (940, 1013),
)
ROAD_WIDTHS = {"vertical": 35, "diagonal": 27, "wave": 51}
LOCATION = (450, 1120, 140)  # cx, cy, r
PIN = (450, 640, 200, 921)  # circle cx, cy, r, tip y
# Faint stores around the pin: top-left corners, filled with the chains
# other than the top one, in CHAINS order
FAINT_SLOTS = ((660, 500), (80, 660), (720, 1200), (100, 1240), (580, 1400))
FAINT_ORDER = (
    "topzone", "avakids", "bachhoaxanh", "thegioididong", "erablue",
    "ankhang", "dienmayxanh",
)


@dataclass(frozen=True)
class PosterFonts:
    """Be Vietnam Pro in the weights the slides use, plus the script."""
    medium: Path  # 500
    semibold: Path  # 600
    black: Path  # 900
    script: Path  # Dancing Script Bold, the hand-written lines
    mono: Path  # Roboto Mono (variable weight 100-700), the receipt


@dataclass(frozen=True)
class SlideText:
    """Copy of image_1-3. "{year}" = the recap year, "{orders}" = the
    customer's order count, "{stops}" = chains visited, "{visits}" =
    orders at the top chain."""
    year: str = "2026"
    scrapbook_title: str = "Sổ lưu niệm"
    scrapbook_subtitle: str = "{year} của bạn"
    scrapbook_hint: str = "Lật trang để xem / những kỷ niệm"
    journey_title: str = "Bản đồ hành trình"
    journey_subtitle: str = "{year} của bạn"
    journey_stats: str = "{stops} điểm dừng · {orders} lần ghé"
    journey_goal: str = "ĐÍCH: RECAP"
    statement_title: str = "SAO KÊ MUA SẮM / của bạn"
    statement_hint: str = "Vuốt để xem chi tiết →"
    statement_footer: str = "Cảm ơn bạn đã mua sắm cùng MWG"
    top_chain_title: str = "Chuỗi cửa hàng được bạn mua nhiều nhất"
    top_chain_checkin: str = "{visits} lần check-in"

    def fill(self, value: str, **numbers: int) -> str:
        value = value.replace("{year}", self.year)
        for key, number in numbers.items():
            value = value.replace("{" + key + "}", format_count(number))
        return value.strip()


@dataclass(frozen=True)
class PosterText:
    """Poster copy; "{year}" = the recap year, "{next_year}" = new year."""
    year: str = "2026"
    next_year: str = "2027"
    header: str = "MWG / Tết / {next_year}"
    zodiac: str = "Xuân Đinh Mùi"
    title: str = "Chúc mừng năm mới"
    thanks: str = "Cảm ơn bạn đã đồng hành cùng MWG suốt năm {year}."
    wish: str = "Cùng MWG đón một năm an khang, thịnh vượng"

    def fill(self, value: str) -> str:
        return (
            value.replace("{next_year}", self.next_year)
            .replace("{year}", self.year)
            .strip()
        )


def format_count(value: int) -> str:
    """1234 -> "1.234" (Vietnamese thousands separator)."""
    return f"{int(value):,}".replace(",", ".")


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


def _image(path: Path, x: float, y: float, width: float,
           extra: str = "") -> str:
    """<image> of `width` canvas px with its top-left corner at x, y."""
    height = width * _image_ratio(str(path))
    return (
        f'<image href="{_png_uri(str(path), width)}" x="{x:.1f}" '
        f'y="{y:.1f}" width="{width:.1f}" height="{height:.1f}"{extra} />'
    )


def _image_centered(path: Path, cx: float, cy: float, width: float,
                    extra: str = "") -> str:
    height = width * _image_ratio(str(path))
    return _image(path, cx - width / 2, cy - height / 2, width, extra)


@lru_cache(maxsize=64)
def _font(path_str: str, size: float) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path_str, size)


def _text_width(text: str, font: Path, size: float, tracking: float = 0.0,
                ) -> float:
    """Advance width in px with `tracking` px added after each glyph."""
    measure = _font(str(font), 100)
    advance = sum(measure.getlength(ch) for ch in text) * size / 100
    return advance + tracking * max(0, len(text) - 1)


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


def _smooth_path(points: tuple[tuple[float, float], ...]) -> str:
    """Catmull-Rom spline through `points` as cubic Béziers."""
    pts = list(points)
    parts = [f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"]
    for i in range(len(pts) - 1):
        p0 = pts[i - 1] if i else pts[i]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[i + 2] if i + 2 < len(pts) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        parts.append(
            f"C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} "
            f"{p2[0]:.1f} {p2[1]:.1f}"
        )
    return " ".join(parts)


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


_BASE_CSS = """
  .t { font-family: 'Poster', sans-serif; }
  .s { font-family: 'Script', cursive; }
  .m { font-family: 'Mono', monospace; }
  .in { transform-box: fill-box; transform-origin: center; }
  .left { transform-box: fill-box; transform-origin: left center; }
  @keyframes tt-fade { from { opacity: 0; } to { opacity: 1; } }
  @keyframes tt-rise {
    from { opacity: 0; transform: translateY(36px); }
    to { opacity: 1; transform: translateY(0); }
  }
  @keyframes tt-drop {
    from { opacity: 0; transform: translateY(-30px); }
    to { opacity: 1; transform: translateY(0); }
  }
  @keyframes tt-pop {
    0% { opacity: 0; transform: scale(0.3); }
    70% { opacity: 1; transform: scale(1.06); }
    100% { opacity: 1; transform: scale(1); }
  }
  @keyframes tt-draw { to { stroke-dashoffset: 0; } }
  @keyframes tt-twinkle {
    0%, 100% { transform: scale(1) rotate(0deg); }
    50% { transform: scale(0.75) rotate(18deg); }
  }
  @keyframes tt-wipe { from { transform: scaleX(0); } to { transform: none; } }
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


def _font_face_css(fonts: PosterFonts, weights: tuple[int, ...],
                   script: bool = False, mono: bool = False) -> str:
    """Embed only the weights a slide uses."""
    files = {500: fonts.medium, 600: fonts.semibold, 900: fonts.black}
    faces = [("Poster", weight, files[weight]) for weight in weights]
    if script:
        faces.append(("Script", 700, fonts.script))
    if mono:  # one variable font for every weight
        faces.append(("Mono", "100 700", fonts.mono))
    return "\n".join(
        "  @font-face {\n"
        f"    font-family: '{family}';\n"
        f"    src: url('{_data_uri(str(path), 'font/ttf')}') "
        "format('truetype');\n"
        f"    font-weight: {weight};\n"
        "  }"
        for family, weight, path in faces
    )


def _logo_tile(icons_dir: Path, x: float, y: float, w: float, h: float,
               logo_w: float, stroke: str | None) -> str:
    border = f' stroke="{stroke}" stroke-width="2"' if stroke else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" '
        f'fill="#ffffff"{border} />'
        + _image_centered(icons_dir / "mwg_logo.png", x + w / 2, y + h / 2,
                          logo_w)
    )


# ------------------------------------------------------------- image_1


def _dot_grid(delay: float = 0.0) -> list[str]:
    """Beige dots every 48px; the rows fade in from the top."""
    r = DOT_RADIUS
    xs = [DOT_OFFSET + i * DOT_PITCH
          for i in range(int((CANVAS_W - DOT_OFFSET) // DOT_PITCH) + 1)]
    ys = [DOT_OFFSET + j * DOT_PITCH
          for j in range(int((CANVAS_H - DOT_OFFSET) // DOT_PITCH) + 1)]
    rows = []
    for row, y in enumerate(ys):
        dots = "".join(
            f"M{x - r:.1f} {y:.1f}a{r} {r} 0 1 0 {2 * r} 0"
            f"a{r} {r} 0 1 0 {-2 * r} 0"
            for x in xs
        )
        rows.append(
            f'  <path class="dot-row" d="{dots}" fill="{DOT_COLOR}"'
            f'{_anim("tt-fade", 0.4, delay + row * 0.02, "ease-out")} />'
        )
    return rows


_SCRAPBOOK_CSS = """
  @keyframes sb-tile {
    0% { opacity: 0; transform: translateY(-60px) rotate(-14deg) scale(.7); }
    60% { opacity: 1; transform: translateY(6px) rotate(3deg) scale(1.03); }
    100% { opacity: 1; transform: none; }
  }
  @keyframes sb-cart {
    0% { opacity: 0; transform: translateX(260px) rotate(8deg); }
    75% { opacity: 1; transform: translateX(-10px) rotate(-1deg); }
    100% { opacity: 1; transform: none; }
  }
  @keyframes sb-roll {
    0%, 100% { transform: none; }
    50% { transform: translateY(-6px) rotate(-1.5deg); }
  }
  @keyframes sb-nudge {
    0%, 100% { transform: none; }
    50% { transform: translateX(8px); }
  }
"""


def build_scrapbook_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 1: cream dotted page with a hand-written title, the 7 MWG
    chains as tilted polaroid tiles (two taped), the shopping cart rolling
    in and a hand-written hint to turn the page."""
    esc = html_lib.escape
    css = (_font_face_css(fonts, (900,), script=True) + _SCRAPBOOK_CSS)
    defs = (
        '    <filter id="tile-shadow" x="-30%" y="-30%" width="160%" '
        'height="170%">\n'
        '      <feDropShadow dx="0" dy="10" stdDeviation="13" '
        'flood-color="#000000" flood-opacity="0.17" />\n'
        "    </filter>\n"
        '    <clipPath id="title-wipe">\n'
        '      <rect class="left" x="40" y="80" width="820" height="130" '
        f'{_anim("tt-wipe", 0.9, 0.25, "ease-in-out")[1:]} />\n'
        "    </clipPath>"
    )
    body = [
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" fill="{PAPER}" />',
    ]
    body += _dot_grid()

    # Hand-written title, then the year line
    title = text.fill(text.scrapbook_title)
    title_px = _fit(title, fonts.script, 83.7, 640)
    subtitle = text.fill(text.scrapbook_subtitle)
    sub_px = _fit(subtitle, fonts.black, 67.5, 640)
    body.append(
        '  <g clip-path="url(#title-wipe)">\n'
        f'    <text class="s" x="60" y="168" font-size="{title_px}" '
        f'font-weight="700" fill="{BLUE}">{esc(title)}</text>\n'
        "  </g>\n"
        f'  <g class="in"{_anim("tt-rise", 0.5, 0.55)}>\n'
        f'    <text class="t" x="63" y="260" font-size="{sub_px}" '
        f'font-weight="900" fill="{NAVY}">{esc(subtitle)}</text>\n'
        "  </g>"
    )
    star = icons_dir / "star_4point_yellow.png"
    body.append(
        '  <g transform="translate(780 160) rotate(-1.6)">\n'
        f'    <g class="in"{_anim("tt-pop", 0.45, 0.7)}>\n'
        '      <g class="in"'
        f'{_loop("tt-twinkle", 2.4, 1.3)}>\n'
        f"        {_image_centered(star, 0, 0, 80)}\n"
        "      </g>\n"
        "    </g>\n"
        "  </g>"
    )

    # Store tiles, dropped in one after another; tapes stick on after
    for index, (chain, cx, cy, size, angle, tape) in enumerate(TILES):
        delay = 0.45 + index * 0.12
        half = size / 2
        store = _image_centered(
            icons_dir / f"store_{chain}.png", 0, 0, size * 0.662,
        )
        body.append(
            f'  <g transform="translate({cx} {cy}) rotate({angle})">\n'
            f'    <g class="in tile tile-{chain}"'
            f'{_anim("sb-tile", 0.6, delay)}>\n'
            f'      <rect x="{-half}" y="{-half}" width="{size}" '
            f'height="{size}" rx="{size * 0.14:.1f}" fill="#ffffff" '
            'filter="url(#tile-shadow)" />\n'
            f"      {store}\n"
            "    </g>\n"
            "  </g>"
        )
        if tape:
            tx, ty, tw, th, tangle = tape
            body.append(
                f'  <g transform="translate({tx} {ty}) rotate({tangle})">\n'
                f'    <rect class="left tape" x="{-tw / 2}" y="{-th / 2}" '
                f'width="{tw}" height="{th}" fill="{TAPE}"'
                f'{_anim("tt-wipe", 0.3, delay + 0.55, "ease-out")} />\n'
                "  </g>"
            )

    # Cart rolls in from the right, then rocks gently
    cart = icons_dir / "shopping_cart.png"
    body.append(
        '  <g transform="translate(610 1264) rotate(-6)">\n'
        f'    <g class="in"{_anim("sb-cart", 0.8, 1.15)}>\n'
        f'      <g class="in"{_loop("sb-roll", 2.6, 2.0)}>\n'
        f"        {_image_centered(cart, 0, 0, 460)}\n"
        "      </g>\n"
        "    </g>\n"
        "  </g>"
    )

    # Hand-written hint with an arrow, and the MWG logo tile
    hint_lines = [part.strip() for part in
                  text.fill(text.scrapbook_hint).split("/")][:2]
    hint_px = min(_fit(line, fonts.script, 51, 420) for line in hint_lines)
    hint = "".join(
        f'    <text class="s" x="58" y="{1326.5 + i * 63}" '
        f'font-size="{hint_px}" font-weight="700" fill="{BLUE}">'
        f"{esc(line)}</text>\n"
        for i, line in enumerate(hint_lines)
    )
    last = hint_lines[-1]
    arrow_x = 58 + _text_width(last, fonts.script, hint_px) + 21
    arrow_y = 1326.5 + (len(hint_lines) - 1) * 63 - 19
    body.append(
        f'  <g class="in"{_anim("tt-rise", 0.5, 1.55)}>\n{hint}'
        f'    <g{_loop("sb-nudge", 1.2, 2.1)}>\n'
        f'      <rect x="{arrow_x:.1f}" y="{arrow_y - 2.75:.1f}" width="31" '
        f'height="5.5" fill="{BLUE}" />\n'
        f'      <path d="M{arrow_x + 29:.1f} {arrow_y - 12:.1f} '
        f'L{arrow_x + 42:.1f} {arrow_y:.1f} L{arrow_x + 29:.1f} '
        f'{arrow_y + 12:.1f} Z" fill="{BLUE}" />\n'
        "    </g>\n"
        "  </g>"
    )
    body.append(
        f'  <g class="in"{_anim("tt-pop", 0.5, 1.8)}>\n    '
        + _logo_tile(icons_dir, 61, 1457, 190, 82, 160, "#e6dfd2")
        + "\n  </g>"
    )
    return _svg(width, height, body, defs, css)


# ------------------------------------------------------------- image_2


def _polyline_length(points: tuple[tuple[float, float], ...]) -> float:
    return sum(
        math.dist(p, q) for p, q in zip(points, points[1:])
    )


def _route_progress(point: tuple[float, float],
                    points: tuple[tuple[float, float], ...]) -> float:
    """Fraction (0-1) of the route length where it passes `point`."""
    total = _polyline_length(points)
    best = (math.inf, 0.0)
    walked = 0.0
    for p, q in zip(points, points[1:]):
        seg = math.dist(p, q)
        t = ((point[0] - p[0]) * (q[0] - p[0])
             + (point[1] - p[1]) * (q[1] - p[1])) / (seg * seg)
        t = max(0.0, min(1.0, t))
        foot = (p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1]))
        best = min(best, (math.dist(foot, point), walked + t * seg))
        walked += seg
    return best[1] / total


_JOURNEY_CSS = """
  @keyframes jr-cart {
    0% { opacity: 0; transform: translateX(-200px); }
    80% { opacity: 1; transform: translateX(8px); }
    100% { opacity: 1; transform: none; }
  }
  @keyframes jr-spin {
    0%, 70%, 100% { transform: scaleX(1); }
    80% { transform: scaleX(0.08); }
    90% { transform: scaleX(-1); }
    95% { transform: scaleX(0.08); }
  }
  @keyframes jr-bob {
    0%, 100% { transform: none; }
    50% { transform: translateY(-8px); }
  }
"""


def journey_layout(count: int) -> tuple[
    tuple[float, float],
    tuple[tuple[float, float], ...],
    tuple[tuple[float, float], ...],
]:
    """(start station centre, station centres, route corners from the
    cart) for a journey through `count` chains."""
    start, slots = JOURNEY_LAYOUTS[count]
    route_start = _REFERENCE_ROUTE_START if count >= 6 else start
    return (
        start,
        tuple(centre for centre, _ in slots),
        (route_start,) + tuple(corner for _, corner in slots),
    )


def build_journey_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    order_count: int,
    chains: Sequence[str],
    text: SlideText = SlideText(),
) -> str:
    """Slide 2: a blue map with a dotted yellow route that draws from the
    cart through one station per chain the customer visited (`chains`, in
    visit order), the last one marked "ĐÍCH: RECAP", with the customer's
    order count in the subtitle."""
    chains = list(dict.fromkeys(chains))  # one station per chain
    if not chains:
        raise ValueError("The journey needs at least one chain")
    unknown = [key for key in chains if key not in CHAINS]
    if unknown:
        raise ValueError(f"Unknown chains: {unknown!r}")
    esc = html_lib.escape
    css = _font_face_css(fonts, (600, 900)) + _JOURNEY_CSS
    if len(chains) > len(JOURNEY_LAYOUTS):
        raise ValueError(f"At most {len(JOURNEY_LAYOUTS)} chains")
    start, centres, from_cart = journey_layout(len(chains))
    # the dots are laid out from the destination end (as in the reference)
    # while the reveal mask runs from the cart
    points = " ".join(f"{x:.1f},{y:.1f}" for x, y in from_cart[::-1])
    mask_points = " ".join(f"{x:.1f},{y:.1f}" for x, y in from_cart)
    length = _polyline_length(from_cart) + 20
    route_delay = 0.9
    route_time = max(0.6, ROUTE_SECONDS * _polyline_length(from_cart)
                     / _polyline_length(journey_layout(6)[2]))
    defs = (
        '    <radialGradient id="journey-glow" gradientUnits="userSpaceOnUse" '
        'cx="630" cy="450" r="800">\n'
        f'      <stop offset="0" stop-color="{JOURNEY_GLOW}" />\n'
        '      <stop offset="0.375" stop-color="#2750c9" />\n'
        '      <stop offset="0.525" stop-color="#2249bf" />\n'
        '      <stop offset="0.75" stop-color="#1f44b4" />\n'
        f'      <stop offset="1" stop-color="{JOURNEY_BG}" />\n'
        "    </radialGradient>\n"
        '    <filter id="station-shadow" x="-40%" y="-40%" width="180%" '
        'height="190%">\n'
        '      <feDropShadow dx="0" dy="10" stdDeviation="10" '
        'flood-color="#000000" flood-opacity="0.3" />\n'
        "    </filter>\n"
        '    <mask id="route-reveal" maskUnits="userSpaceOnUse" x="0" y="0" '
        f'width="{CANVAS_W}" height="{CANVAS_H}">\n'
        f'      <polyline class="route-mask" points="{mask_points}" '
        'fill="none" stroke="#ffffff" stroke-width="24" '
        'stroke-linecap="round" stroke-linejoin="round" />\n'
        "    </mask>"
    )
    css += f"""
  .route-mask {{
    stroke-dasharray: {length:.0f}; stroke-dashoffset: {length:.0f};
    animation: tt-draw {route_time:.2f}s linear {route_delay}s 1 forwards;
  }}
"""
    grid = "".join(
        f'<rect x="{x}" y="0" width="1" height="{CANVAS_H}" />'
        for x in range(0, CANVAS_W, GRID_PITCH)
    ) + "".join(
        f'<rect x="0" y="{y}" width="{CANVAS_W}" height="1" />'
        for y in range(0, CANVAS_H, GRID_PITCH)
    )
    body = [
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
        'fill="url(#journey-glow)" />',
        f'  <g fill="#ffffff" fill-opacity="0.07"'
        f'{_anim("tt-fade", 0.6, 0, "ease-out")}>{grid}</g>',
        '  <g mask="url(#route-reveal)">\n'
        f'    <polyline class="route" points="{points}" fill="none" '
        f'stroke="{YELLOW}" stroke-width="6.5" stroke-dasharray="5 23" '
        'stroke-linecap="round" stroke-linejoin="round" />\n'
        "  </g>",
    ]

    # Stations pop as the route reaches them; the start one is behind
    # the cart
    sx, sy = start
    body.append(
        f'  <g class="in"{_anim("tt-pop", 0.45, 0.25)}>\n'
        f'    <circle cx="{sx}" cy="{sy}" r="{STATION_R}" fill="#ffffff" '
        f'stroke="{YELLOW}" stroke-width="6" '
        'filter="url(#station-shadow)" />\n'
        "  </g>"
    )
    for chain, (cx, cy) in zip(chains, centres):
        at = route_delay + route_time * _route_progress((cx, cy), from_cart)
        store = _image_centered(icons_dir / f"store_{chain}.png", cx, cy, 80)
        body.append(
            f'  <g class="in station station-{chain}"'
            f'{_anim("tt-pop", 0.45, at - 0.2)}>\n'
            f'    <circle cx="{cx}" cy="{cy}" r="{STATION_R}" fill="#ffffff" '
            f'stroke="{YELLOW}" stroke-width="6" '
            'filter="url(#station-shadow)" />\n'
            f"    {store}\n"
            "  </g>"
        )
    # "ĐÍCH: RECAP" above the last station
    last_x, last_y = centres[-1]
    goal_w, goal_h = GOAL_SIZE
    goal_x = min(max(20, last_x + GOAL_OFFSET[0]), CANVAS_W - 20 - goal_w)
    goal_y = (last_y + STATION_R + 10 if len(chains) in GOAL_BELOW
              else last_y + GOAL_OFFSET[1])
    goal = text.fill(text.journey_goal)
    goal_px = _fit(goal, fonts.black, 23.5, 164)
    body.append(
        f'  <g class="in goal"'
        f'{_anim("tt-pop", 0.5, route_delay + route_time - 0.05)}>\n'
        f'    <rect x="{goal_x}" y="{goal_y}" width="{goal_w}" '
        f'height="{goal_h}" rx="{goal_h / 2}" fill="{YELLOW}" />\n'
        f'    <text class="t" x="{goal_x + 101.5}" y="{goal_y + 32}" '
        f'font-size="{goal_px}" '
        f'font-weight="900" fill="{NAVY}" text-anchor="middle">'
        f"{esc(goal)}</text>\n"
        "  </g>"
    )

    # Cart at the start, the MWG coin, the logo and the titles
    cart = icons_dir / "shopping_cart.png"
    cart_x, cart_y = sx + CART_OFFSET[0], sy + CART_OFFSET[1]
    coin = icons_dir / "coin_mwg_logo.png"
    body.append(
        f'  <g class="in"{_anim("jr-cart", 0.7, 0.35)}>\n'
        f"    {_image_centered(cart, cart_x, cart_y, 240)}\n"
        "  </g>\n"
        f'  <g class="in"{_anim("tt-pop", 0.5, 1.0)}>\n'
        f'    <g class="in"{_loop("jr-bob", 2.4, 1.5)}>\n'
        f'      <g class="in"{_loop("jr-spin", 3.0, 1.6)}>\n'
        f"        {_image_centered(coin, 784, 1444, 112)}\n"
        "      </g>\n"
        "    </g>\n"
        "  </g>\n"
        f'  <g class="in"{_anim("tt-drop", 0.5, 0.1)}>\n'
        f"    {_image_centered(icons_dir / 'mwg_logo.png', 160, 116, 192)}\n"
        "  </g>"
    )
    title = text.fill(text.journey_title)
    title_px = _fit(title, fonts.black, 63.5, 780)
    year_line = text.journey_subtitle.strip()
    before, sep, after = year_line.partition("{year}")
    spans = [(before, "#ffffff")] + (
        [(text.year, YELLOW), (after, "#ffffff")] if sep else []
    )
    line2 = "".join(
        f'<tspan fill="{colour}">{esc(part)}</tspan>'
        for part, colour in spans if part
    )
    line2_px = _fit(
        "".join(part for part, _ in spans), fonts.black, 63.5, 780,
    )
    stats = text.fill(
        text.journey_stats, orders=order_count, stops=len(chains),
    )
    stats_px = _fit(stats, fonts.semibold, 27.5, 780)
    body.append(
        f'  <g class="in"{_anim("tt-rise", 0.5, 0.2)}>\n'
        f'    <text class="t" x="68" y="248" font-size="{title_px}" '
        f'font-weight="900" fill="#ffffff">{esc(title)}</text>\n'
        f'    <text class="t" x="66" y="318" font-size="{line2_px}" '
        f'font-weight="900" xml:space="preserve">{line2}</text>\n'
        "  </g>\n"
        f'  <g class="in"{_anim("tt-rise", 0.5, 0.4)}>\n'
        f'    <text class="t journey-stats" x="65" y="375" '
        f'font-size="{stats_px}" font-weight="600" fill="#ffffff" '
        f'fill-opacity="0.86">{esc(stats)}</text>\n'
        "  </g>"
    )
    return _svg(width, height, body, defs, css)


# ------------------------------------------------------------- image_3

STATEMENT_BG = "#0b1a4a"
RECEIPT_PAPER = "#fffdf6"
RECEIPT_INK = NAVY
RECEIPT_MUTED = "#4b5a8c"
RECEIPT_DASH = "#7b87af"
# the receipt: centre, size and tilt on the canvas; everything inside it is
# laid out in its own (unrotated) 634x702 frame
RECEIPT = (459.25, 817.5, 634, 702, -1.54)
RECEIPT_ROWS_Y = (208, 260, 312)
RECEIPT_ROW_PX = 25.5
RECEIPT_RIGHT = 589  # right edge of the values
# barcode bars and gaps (px), repeated from x=63 to 571
BARCODE_PATTERN = (4, 4, 6, 4, 2, 6)


@dataclass(frozen=True)
class StatementData:
    """What the receipt shows about the customer."""
    customer_name: str
    order_count: int
    top_chain: str  # display name, e.g. "Thế Giới Di Động"
    savings: int  # VND
    total_spend: int  # VND


def format_money(value: int) -> str:
    """26963000 -> "26.963.000đ"."""
    return f"{format_count(value)}đ"


def _fit_mono(text: str, font: Path, size: float, max_width: float,
              min_size: float = 14) -> tuple[str, float]:
    """Shrink to fit max_width, then cut with "…" below min_size."""
    fitted = _fit(text, font, size, max_width, min_size=min_size)
    if _text_width(text, font, fitted) <= max_width:
        return text, fitted
    while len(text) > 1 and _text_width(
        text + "…", font, min_size,
    ) > max_width:
        text = text[:-1]
    return text.rstrip() + "…", min_size


def _barcode(x0: float, x1: float, y: float, height: float) -> str:
    bars, x, index = [], x0, 0
    while True:
        bar = BARCODE_PATTERN[index % len(BARCODE_PATTERN)]
        gap = BARCODE_PATTERN[(index + 1) % len(BARCODE_PATTERN)]
        if x + bar > x1:
            break
        bars.append(f"M{x} {y}h{bar}v{height}h{-bar}Z")
        x += bar + gap
        index += 2
    return "".join(bars)


_STATEMENT_CSS = """
  @keyframes st-print {
    0% { transform: translateY(-720px); }
    100% { transform: none; }
  }
  @keyframes st-out {
    0%, 70% { opacity: 1; transform: none; }
    100% { opacity: 0; transform: translateY(-14px); }
  }
  @keyframes st-in {
    0% { opacity: 0; transform: translateY(14px) scale(.9); }
    70% { opacity: 1; transform: scale(1.08); }
    100% { opacity: 1; transform: none; }
  }
  @keyframes st-bob {
    0%, 100% { transform: none; }
    50% { transform: translateY(-10px) rotate(4deg); }
  }
"""


def build_statement_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    data: StatementData,
    text: SlideText = SlideText(),
) -> str:
    """Slide 3: a receipt prints out of a slot with the customer's name,
    order count and most visited chain; the total spend replaces
    "???" last."""
    esc = html_lib.escape
    mono = fonts.mono
    css = _font_face_css(fonts, (600, 900), mono=True) + _STATEMENT_CSS
    cx, cy, rw, rh, tilt = RECEIPT
    defs = (
        '    <clipPath id="receipt-slot">\n'
        f'      <rect x="0" y="455" width="{CANVAS_W}" '
        f'height="{CANVAS_H - 455}" />\n'
        "    </clipPath>\n"
        '    <filter id="receipt-shadow" x="-20%" y="-20%" width="140%" '
        'height="150%">\n'
        '      <feDropShadow dx="0" dy="22" stdDeviation="22" '
        'flood-color="#000000" flood-opacity="0.35" />\n'
        "    </filter>"
    )
    body = [
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
        f'fill="{STATEMENT_BG}" />',
        f'  <g class="in"{_anim("tt-drop", 0.5, 0.1)}>\n'
        f"    {_image_centered(icons_dir / 'mwg_logo.png', 168, 103, 208)}"
        "\n"
        f'    <text class="m" x="830" y="98" font-size="20.2" '
        'font-weight="500" letter-spacing="5.05" fill="#9daede" '
        f'text-anchor="end">RECAP · {esc(text.year)}</text>\n'
        "  </g>",
    ]
    title_lines = [part.strip() for part in
                   text.fill(text.statement_title).split("/")][:2]
    title_px = min(_fit(line, fonts.black, 66.5, 780) for line in title_lines)
    body.append(
        f'  <g class="in"{_anim("tt-rise", 0.5, 0.25)}>\n'
        + "".join(
            f'    <text class="t" x="66" y="{299 + i * 71}" '
            f'font-size="{title_px}" font-weight="900" fill="#ffffff">'
            f"{esc(line)}</text>\n"
            for i, line in enumerate(title_lines)
        )
        + "  </g>"
    )

    # The printer slot, then the receipt sliding out of it
    body.append(
        f'  <g class="in"{_anim("tt-fade", 0.4, 0.45, "ease-out")}>'
        '<rect x="104" y="453" width="692" height="47" rx="23.5" '
        'fill="#192960" /></g>'
    )
    year = esc(text.year)
    rows = (
        ("Khách hàng", data.customer_name),
        ("Số đơn hàng", format_count(data.order_count)),
        ("Chuỗi ghé nhiều", data.top_chain),
    )
    inner = [
        f'<rect width="{rw}" height="{rh}" fill="{RECEIPT_PAPER}" '
        'filter="url(#receipt-shadow)" />',
        f'<text class="m" x="317" y="78.5" font-size="30.8" '
        f'font-weight="700" fill="{RECEIPT_INK}" text-anchor="middle">'
        f"HÓA ĐƠN NĂM {year}</text>",
        f'<text class="m" x="317" y="115" font-size="21.85" '
        f'font-weight="400" fill="{RECEIPT_MUTED}" text-anchor="middle">'
        f"Kỳ: 01/01/{year} — 31/12/{year}</text>",
    ]
    for y in (149, 353):
        inner.append(
            f'<path d="M43 {y}H590" stroke="{RECEIPT_DASH}" '
            'stroke-width="2" stroke-dasharray="7 2" />'
        )
    for index, ((label, value), y) in enumerate(zip(rows, RECEIPT_ROWS_Y)):
        room = (RECEIPT_RIGHT - 45
                - _text_width(label, mono, RECEIPT_ROW_PX) - 24)
        value, value_px = _fit_mono(value, mono, RECEIPT_ROW_PX, room)
        inner.append(
            f'<g class="in receipt-row"'
            f'{_anim("tt-fade", 0.35, 1.75 + index * 0.18, "ease-out")}>'
            f'<text class="m" x="45" y="{y}" '
            f'font-size="{RECEIPT_ROW_PX}" '
            f'font-weight="400" fill="{RECEIPT_INK}">{esc(label)}</text>'
            f'<text class="m receipt-value" x="{RECEIPT_RIGHT}" y="{y}" '
            f'font-size="{value_px}" font-weight="400" '
            f'fill="{RECEIPT_INK}" text-anchor="end">{esc(value)}</text>'
            "</g>"
        )
    total, total_px = _fit_mono(
        format_money(data.total_spend), mono, 30, RECEIPT_RIGHT - 300,
    )
    reveal = 2.75
    inner += [
        f'<text class="m" x="43" y="414.7" font-size="30.2" '
        f'font-weight="700" fill="{RECEIPT_INK}">TỔNG CHI TIÊU</text>',
        f'<text class="m in" x="{RECEIPT_RIGHT}" y="412.5" font-size="30" '
        f'font-weight="700" fill="{RECEIPT_INK}" text-anchor="end"'
        f'{_anim("st-out", 0.5, reveal - 0.35, "ease-in")}>???</text>',
        f'<text class="m in receipt-total" x="{RECEIPT_RIGHT}" y="412.5" '
        f'font-size="{total_px}" font-weight="700" fill="{RECEIPT_INK}" '
        f'text-anchor="end"{_anim("st-in", 0.5, reveal)}>'
        f"{esc(total)}</text>",
        f'<text class="m" x="317" y="481" font-size="21.8" '
        f'font-weight="400" fill="{RECEIPT_MUTED}" text-anchor="middle">'
        f"{esc(text.fill(text.statement_hint))}</text>",
        f'<path d="{_barcode(63, 571, 518, 89)}" fill="{RECEIPT_INK}" />',
        f'<text class="m" x="317" y="640" font-size="20.9" '
        f'font-weight="700" letter-spacing="5.2" fill="{RECEIPT_INK}" '
        f'text-anchor="middle">MWG {year} 0001</text>',
    ]
    body.append(
        '  <g clip-path="url(#receipt-slot)">\n'
        f'    <g{_anim("st-print", 1.3, 0.55, "cubic-bezier(.3,.6,.3,1)")}>'
        "\n"
        f'      <g transform="translate({cx} {cy}) rotate({tilt}) '
        f'translate({-rw / 2} {-rh / 2})">\n        '
        + "\n        ".join(inner)
        + "\n      </g>\n    </g>\n  </g>"
    )

    # Coins and the thank-you line
    for name, (x, y, w, angle), delay in (
        ("coin_mwg_logo.png", (108, 1345, 128, -18), 1.1),
        ("coin_mwg_text.png", (796, 1433, 104, 14), 1.25),
    ):
        body.append(
            f'  <g transform="translate({x} {y}) rotate({angle})">\n'
            f'    <g class="in"{_anim("tt-pop", 0.5, delay)}>\n'
            f'      <g class="in"{_loop("st-bob", 2.8, delay + 0.6)}>\n'
            f"        {_image_centered(icons_dir / name, 0, 0, w)}\n"
            "      </g>\n"
            "    </g>\n"
            "  </g>"
        )
    footer = text.fill(text.statement_footer)
    footer_px = _fit(footer, fonts.semibold, 25.5, 780)
    body.append(
        f'  <g class="in"{_anim("tt-rise", 0.5, 3.1)}>\n'
        f'    <text class="t" x="450" y="1524" font-size="{footer_px}" '
        'font-weight="600" fill="#c8d2f2" text-anchor="middle">'
        f"{esc(footer)}</text>\n"
        "  </g>"
    )
    return _svg(width, height, body, defs, css)


# ------------------------------------------------------------- image_4


_TOP_CHAIN_CSS = """
  @keyframes tc-pin {
    0% { opacity: 0; transform: translateY(-320px); }
    55% { opacity: 1; transform: translateY(14px); }
    75% { transform: translateY(-10px); }
    100% { opacity: 1; transform: none; }
  }
  @keyframes tc-pulse {
    0% { opacity: 0; transform: scale(0.35); }
    10% { opacity: 0.55; transform: scale(0.45); }
    100% { opacity: 0; transform: scale(1.25); }
  }
  @keyframes tc-float {
    0%, 100% { transform: none; }
    50% { transform: translateY(-6px); }
  }
"""


def _map_pin_icon(x: float, y: float) -> str:
    """Small red push pin (the 📍 in the check-in pill) with its head
    centred at x, y."""
    return (
        f'<path d="M{x - 1.4:.1f} {y + 7:.1f} L{x - 0.6:.1f} {y + 27:.1f} '
        f'L{x + 0.6:.1f} {y + 27:.1f} L{x + 1.4:.1f} {y + 7:.1f} Z" '
        'fill="#9aa1ad" />'
        f'<circle cx="{x}" cy="{y}" r="10" fill="#e0262f" />'
        f'<circle cx="{x - 3.4:.1f}" cy="{y - 3.6:.1f}" r="3.2" '
        'fill="#ffffff" fill-opacity="0.55" />'
    )


def build_top_chain_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    brands_dir: Path,
    fonts: PosterFonts,
    chain: str,
    visits: int,
    text: SlideText = SlideText(),
) -> str:
    """Slide 4: light map whose roads draw in, a big blue pin dropping onto
    the customer's top chain (its logo inside), the other chains faint
    around it and the visit count in a navy pill."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    esc = html_lib.escape
    css = _font_face_css(fonts, (900,)) + _TOP_CHAIN_CSS
    cx, cy, r, tip_y = PIN
    reach = math.acos(r / (tip_y - cy))  # tangent point angle from the tip
    side_x, side_y = r * math.sin(reach), cy + r * math.cos(reach)
    defs = (
        '    <filter id="pin-shadow" x="-40%" y="-30%" width="190%" '
        'height="170%">\n'
        '      <feDropShadow dx="18" dy="26" stdDeviation="22" '
        f'flood-color="{NAVY}" flood-opacity="0.34" />\n'
        "    </filter>"
    )
    roads = (
        ("vertical", _smooth_path(ROAD_VERTICAL), 0.1),
        ("diagonal", "M{:.1f} {:.1f} L{:.1f} {:.1f}".format(
            *ROAD_DIAGONAL[0], *ROAD_DIAGONAL[1]), 0.35),
        ("wave", _smooth_path(ROAD_WAVE), 0.6),
    )
    body = [
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" fill="{MAP_BG}" />',
    ]
    for name, d, delay in roads:
        body.append(
            f'  <path class="road road-{name}" d="{d}" pathLength="1" '
            f'fill="none" stroke="#ffffff" '
            f'stroke-width="{ROAD_WIDTHS[name]}" stroke-dasharray="1 1" '
            'stroke-dashoffset="1" style="animation: tt-draw 1.1s '
            f'cubic-bezier(.45,.05,.55,.95) {delay:.2f}s 1 forwards;" />'
        )
    lx, ly, lr = LOCATION
    body.append(
        f'  <g class="in"{_anim("tt-pop", 0.6, 1.5)}>\n'
        f'    <circle class="location" cx="{lx}" cy="{ly}" r="{lr}" '
        f'fill="{LOCATION_BLUE}" fill-opacity="0.1216" />\n'
        "  </g>\n"
        f'  <circle class="in" cx="{lx}" cy="{ly}" r="{lr}" fill="none" '
        f'stroke="{LOCATION_BLUE}" stroke-opacity="0.35" stroke-width="4"'
        f'{_loop("tc-pulse", 2.2, 2.1, "ease-out")} />'
    )

    # Other chains, faint, floating around the pin
    others = [key for key in FAINT_ORDER if key != chain]
    for index, ((x, y), key) in enumerate(zip(FAINT_SLOTS, others)):
        body.append(
            f'  <g opacity="0.44">\n'
            f'    <g class="in faint faint-{key}"'
            f'{_anim("tt-fade", 0.6, 1.6 + index * 0.1, "ease-out")}>\n'
            f'      <g class="in"{_loop("tc-float", 3.0, 2.3 + index * 0.4)}>'
            f'\n        {_image(icons_dir / f"store_{key}.png", x, y, 68)}\n'
            "      </g>\n"
            "    </g>\n"
            "  </g>"
        )

    # Title and logo tile
    title_lines = _wrap(text.fill(text.top_chain_title), fonts.black, 55.5,
                        770)[:2]
    title_px = min(_fit(line, fonts.black, 55.5, 780) for line in title_lines)
    title = "".join(
        f'    <text class="t" x="62" y="{172 + i * 64}" '
        f'font-size="{title_px}" font-weight="900" fill="{NAVY}">'
        f"{esc(line)}</text>\n"
        for i, line in enumerate(title_lines)
    )
    body.append(
        f'  <g class="in"{_anim("tt-rise", 0.5, 0.2)}>\n{title}  </g>\n'
        f'  <g class="in"{_anim("tt-pop", 0.5, 0.45)}>\n    '
        + _logo_tile(icons_dir, 684, 300, 168, 72, 140, None)
        + "\n  </g>"
    )

    # The pin, with the top chain's logo in its white circle
    brand = brands_dir / f"{chain}.png"
    brand_w = min(256.0, 79 / _image_ratio(str(brand)))
    body.append(
        f'  <g class="in pin"{_anim("tc-pin", 0.9, 0.6)}>\n'
        f'    <path d="M{cx - side_x:.1f} {side_y:.1f} A{r} {r} 0 1 1 '
        f'{cx + side_x:.1f} {side_y:.1f} L{cx} {tip_y} Z" fill="{BLUE}" '
        'filter="url(#pin-shadow)" />\n'
        f'    <circle cx="{cx}" cy="{cy}" r="150" fill="#ffffff" />\n'
        f'    <g class="in"{_anim("tt-pop", 0.5, 1.3)}>\n'
        f"      {_image_centered(brand, cx, cy, brand_w)}\n"
        "    </g>\n"
        "  </g>"
    )

    # Check-in pill
    checkin = text.fill(text.top_chain_checkin, visits=visits)
    checkin_px = _fit(checkin, fonts.black, 39.5, 500)
    group_w = 20 + 21 + _text_width(checkin, fonts.black, checkin_px)
    start = 453.5 - group_w / 2
    body.append(
        f'  <g class="in"{_anim("tt-rise", 0.55, 1.9)}>\n'
        '    <rect x="139" y="1276" width="622" height="99" rx="49.5" '
        f'fill="{NAVY}" />\n'
        f"    {_map_pin_icon(start + 10, 1315.5)}\n"
        f'    <text class="t checkin" x="{start + 41:.1f}" y="1341" '
        f'font-size="{checkin_px}" font-weight="900" fill="{YELLOW}">'
        f"{esc(checkin)}</text>\n"
        "  </g>"
    )
    return _svg(width, height, body, defs, css)


# ------------------------------------------------------------- image_5


def _sparkle_path(cx: float, cy: float, w: float) -> str:
    r, k = w / 2, w / 2 * 0.2
    return (
        f'<path d="M{cx} {cy - r} Q{cx + k} {cy - k} {cx + r} {cy} '
        f'Q{cx + k} {cy + k} {cx} {cy + r} Q{cx - k} {cy + k} {cx - r} {cy} '
        f'Q{cx - k} {cy - k} {cx} {cy - r} Z" fill="#808080" '
        'stroke="#5c5c5c" stroke-width="1.2" stroke-linejoin="round" />'
    )


def build_poster_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: PosterText = PosterText(),
) -> str:
    """Slide 5: Tết poster. Red top with the goat illustration, then a
    yellow block with the year split in two lines, a navy column with the
    wish and a cream block with the thanks and the MWG logo."""
    esc = html_lib.escape
    css = _font_face_css(fonts, (500, 600, 900))
    defs = (
        '    <clipPath id="red-block">\n'
        f'      <rect x="0" y="0" width="{CANVAS_W}" height="800" />\n'
        "    </clipPath>"
    )
    body = [
        # colour blocks
        f'  <g class="in"{_anim("tt-fade", 0.4, 0, "linear")}>'
        f'<rect x="0" y="0" width="{CANVAS_W}" height="800" fill="{RED}" />'
        "</g>",
        f'  <g{_anim("tt-fade", 0.45, 0.25, "linear")}>\n'
        f'    <rect x="0" y="800" width="450" height="400" fill="{YELLOW}" />'
        f'\n    <rect x="0" y="1200" width="450" height="400" '
        f'fill="{CREAM}" />\n'
        f'    <rect x="450" y="800" width="450" height="800" fill="{NAVY}" />'
        "\n  </g>",
    ]

    # Header and zodiac (two lines, right aligned)
    header = text.fill(text.header).upper()
    header_px = _fit(header, fonts.black, 26.5, 560, 0.185)
    zodiac_words = text.fill(text.zodiac).split()
    zodiac_lines = [zodiac_words[0], " ".join(zodiac_words[1:])] \
        if len(zodiac_words) > 1 else zodiac_words
    zodiac = "".join(
        f'    <text class="t" x="851" y="{73 + i * 34}" font-size="23.5" '
        'font-weight="600" fill="#ffffff" text-anchor="end">'
        f"{esc(line)}</text>\n"
        for i, line in enumerate(zodiac_lines)
    )
    body.append(
        f'  <g class="in"{_anim("tt-drop", 0.5, 0.35)}>\n'
        f'    <text class="t" x="48" y="76" font-size="{header_px}" '
        f'font-weight="900" letter-spacing="{header_px * 0.185:.2f}" '
        f'fill="#ffffff">{esc(header)}</text>\n'
        f"{zodiac}"
        "  </g>"
    )

    # Goat illustration, clipped to the red block
    goat = icons_dir / "tet_goat.png"
    goat_w = 820
    body.append(
        '  <g clip-path="url(#red-block)">\n'
        f'    <g class="in"{_anim("tt-pop", 0.75, 0.5)}>\n'
        f'      <image href="{_data_uri(str(goat), "image/png")}" x="40" '
        f'y="140" width="{goat_w}" '
        f'height="{goat_w * _image_ratio(str(goat)):.1f}" />\n'
        "    </g>\n"
        "  </g>"
    )
    body.append(
        '  <g transform="translate(840 779.5)">\n'
        f'    <g class="in"{_anim("tt-pop", 0.4, 1.2)}>\n'
        '      <g class="in" style="animation: tt-twinkle 2.2s ease-in-out '
        '1.6s infinite both;">\n'
        f"        {_sparkle_path(0, 0, 38)}\n"
        "      </g>\n"
        "    </g>\n"
        "  </g>"
    )

    # Big year in two halves on the yellow block
    year = text.fill(text.next_year)
    half = (len(year) + 1) // 2
    halves = [year[:half], year[half:]] if len(year) > 2 else [year]
    big_px = min(
        _fit(part, fonts.black, 187, 380, -0.065) for part in halves
    )
    for index, part in enumerate(halves):
        body.append(
            f'  <g class="in"{_anim("tt-rise", 0.55, 0.7 + index * 0.12)}>\n'
            f'    <text class="t big-year" x="39" y="{986 + index * 155}" '
            f'font-size="{big_px}" font-weight="900" '
            f'letter-spacing="{big_px * -0.065:.2f}" fill="{RED}">'
            f"{esc(part)}</text>\n"
            "  </g>"
        )

    # Title, one word per line, then the new year, on the navy column
    title_lines = text.fill(text.title).split() + [year]
    title_px = min(
        _fit(line, fonts.black, 59.5, 370) for line in title_lines
    )
    for index, line in enumerate(title_lines):
        body.append(
            f'  <g class="in"{_anim("tt-rise", 0.5, 0.95 + index * 0.08)}>\n'
            f'    <text class="t" x="490" y="{904 + index * 64.75:.1f}" '
            f'font-size="{title_px}" font-weight="900" fill="{YELLOW}">'
            f"{esc(line)}</text>\n"
            "  </g>"
        )

    # Thanks (cream block) and wish (navy column)
    thanks = _wrap(text.fill(text.thanks), fonts.medium, 25.8, 370)
    wish = _wrap(text.fill(text.wish), fonts.semibold, 23.6, 370)
    thanks_lines = "".join(
        f'    <text class="t" x="40" y="{1269 + i * 39}" font-size="25.8" '
        f'font-weight="500" fill="{NAVY}">{esc(line)}</text>\n'
        for i, line in enumerate(thanks)
    )
    wish_lines = "".join(
        f'    <text class="t" x="490" y="{1364 + i * 34}" font-size="23.6" '
        f'font-weight="600" fill="{YELLOW}">{esc(line)}</text>\n'
        for i, line in enumerate(wish)
    )
    body.append(
        f'  <g class="in"{_anim("tt-rise", 0.5, 1.45)}>\n{thanks_lines}'
        "  </g>\n"
        f'  <g class="in"{_anim("tt-rise", 0.5, 1.6)}>\n{wish_lines}  </g>'
    )

    # MWG logo tile
    logo = icons_dir / "mwg_logo.png"
    body.append(
        f'  <g class="in"{_anim("tt-pop", 0.5, 1.8)}>\n'
        '    <rect x="41" y="1464" width="189" height="82" rx="14" '
        'fill="#ffffff" stroke="#dddddd" stroke-width="2" />\n'
        f'    <image href="{_data_uri(str(logo), "image/png")}" x="55.9" '
        f'y="1475.9" width="159.3" '
        f'height="{159.3 * _image_ratio(str(logo)):.1f}" />\n'
        "  </g>"
    )
    return _svg(width, height, body, defs, css)
