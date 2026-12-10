# The 5 recap slides as an original 8-bit game: chunky pixel art drawn from
# small sprite maps, pixel-bordered dialog boxes with stepped corners, hard
# drop shadows on the type, a grass-and-brick ground strip and an "XP" bar
# that fills one segment per slide. No bitmaps besides the MWG and chain
# logos, no 3D.
#   image_1  night level: "Cùng MWG nhìn lại", the year with a double
#            shadow, spinning coins, a blinking "▶ BẮT ĐẦU NÀO" prompt
#   image_2  day level with clouds: the order count, savings and total
#            spend in dialog boxes
#   image_3  inventory: "n/6 chuỗi MWG", a 6-block bar and 6 item slots,
#            unlocked (logo + check) or locked (dark + padlock)
#   image_4  trophy screen: a bobbing pixel trophy, the logo, name, orders
#   image_5  pixel fireworks, the greeting, the new year, the wish in a
#            dialog box with a blinking cursor
# Same data, copy (SlideText) and builder signatures as wrapped_slides;
# recap_slides provides the shared helpers.

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Sequence

from src.imaging.recap_slides import (
    CANVAS_H,
    CANVAS_W,
    CHAINS,
    PosterFonts,
    SlideText,
    SpendingData,
    _anim,
    _fit,
    _font_face_css,
    _image_centered,
    _image_ratio,
    _loop,
    _svg,
    _text,
    _text_width,
    _wrap,
    format_count,
    format_money,
)

__all__ = [
    "CHAINS", "SLIDE_ICONS", "PosterFonts", "SlideText", "SpendingData",
    "build_cover_svg", "build_spending_svg", "build_network_svg",
    "build_top_chain_svg", "build_outro_svg", "format_count",
    "format_money",
]

# 16-colour palette
NIGHT = "#1a1c2c"
PLUM = "#5d275d"
RED = "#b13e53"
ORANGE = "#ef7d57"
GOLD = "#ffcd75"
LIME = "#a7f070"
GREEN = "#38b764"
TEAL = "#257179"
NAVY = "#29366f"
BLUE = "#3b5dc9"
SKY = "#41a6f6"
CYAN = "#73eff7"
WHITE = "#f4f4f4"
SILVER = "#94b0c2"
SLATE = "#566c86"
SHADE = "#333c57"

SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
TEXT_W = 780
CELL = 10  # one "pixel" of the art, in canvas px
GROUND_Y = 1400
SHADOW = 6

# Sprite maps: one character per pixel, "." = transparent.
_COLORS = {
    "K": NIGHT, "Y": GOLD, "O": ORANGE, "W": WHITE, "R": RED, "L": LIME,
    "G": GREEN, "S": SILVER, "D": SLATE, "B": BLUE, "C": CYAN, "P": PLUM,
    "N": NAVY,
}
COIN = (
    "..KKKK..",
    ".KYYYYK.",
    "KYWYYOYK",
    "KYWYYOYK",
    "KYWYYOYK",
    "KYYYYOYK",
    ".KYOOOK.",
    "..KKKK..",
)
HEART = (
    ".KK.KK.",
    "KRWKRRK",
    "KRRRRRK",
    ".KRRRK.",
    "..KRK..",
    "...K...",
)
STAR = (
    "..Y..",
    ".YYY.",
    "YYYYY",
    ".YYY.",
    ".Y.Y.",
)
TROPHY = (
    ".KKKKKKKKKK.",
    "KKYYYYYYYOKK",
    "KYKYWYYYYOKY",
    "KYKYWYYYYOKY",
    ".KKYWYYYOKK.",
    "...KYYYYOK..",
    "....KYYOK...",
    ".....KOK....",
    ".....KYK....",
    "....KYYOK...",
    "...KKKKKKK..",
    "...KOOOOOK..",
    "...KKKKKKK..",
)
PADLOCK = (
    "..KKK..",
    ".KSSSK.",
    ".KS.SK.",
    "KKKKKKK",
    "KDDDDDK",
    "KDDKDDK",
    "KDDKDDK",
    "KDDDDDK",
    "KKKKKKK",
)
CHECK = (
    "......KK",
    ".....KLK",
    "KK..KLK.",
    "KLKKLK..",
    ".KLLK...",
    "..KK....",
)
BAG = (
    "...KKKK...",
    "..K....K..",
    "..K....K..",
    "KKKKKKKKKK",
    "KRRRRRRROK",
    "KRWRRRRROK",
    "KRRRYYRROK",
    "KRRRYYRROK",
    "KRRRRRRROK",
    "KKKKKKKKKK",
)
CLOUD = (
    ".....WWWW.......",
    "...WWWWWWWW.WW..",
    "..WWWWWWWWWWWWW.",
    "WWWWWWWWWWWWWWWW",
    ".SSSSSSSSSSSSSS.",
)
MOON = (
    "..YYYY..",
    ".YYYYYY.",
    "YYYYOYYY",
    "YYYYYYYY",
    "YYOYYYYY",
    "YYYYYYOY",
    ".YYYYYY.",
    "..YYYY..",
)
ARROW = (
    "K....",
    "KK...",
    "KKK..",
    "KKKK.",
    "KKK..",
    "KK...",
    "K....",
)

_EXTRA_CSS = """
  .px { shape-rendering: crispEdges; }
  @keyframes px-blink { 0%, 49% { opacity: 1; } 50%, 100% { opacity: 0; } }
  @keyframes px-bob {
    0%, 100% { transform: translateY(0); }
    50% { transform: translateY(-12px); }
  }
  @keyframes px-spin {
    0%, 100% { transform: scaleX(1); }
    25% { transform: scaleX(0.55); }
    50% { transform: scaleX(0.15); }
    75% { transform: scaleX(0.55); }
  }
  @keyframes px-pop { from { transform: scale(0); } to { transform: none; } }
  @keyframes px-fill { from { transform: scaleX(0); } to { transform: none; } }
  @keyframes px-drift {
    0%, 100% { transform: translateX(0); }
    50% { transform: translateX(40px); }
  }
  @keyframes px-burst {
    0% { opacity: 0; transform: scale(0.2); }
    20% { opacity: 1; }
    70% { opacity: 1; transform: scale(1); }
    100% { opacity: 0; transform: scale(1.1); }
  }
  @keyframes px-step-on {
    0% { opacity: 1; }
    100% { opacity: 0; }
  }
  @keyframes px-step-hold {
    from { opacity: 0; }
    to { opacity: 1; }
  }
"""


# ------------------------------------------------------------------ helpers


def _css(fonts: PosterFonts) -> str:
    return _font_face_css(fonts, (600, 900)) + _EXTRA_CSS


def _sprite(art: Sequence[str], x: float, y: float, cell: float = CELL,
            colors: dict[str, str] | None = None) -> str:
    """Pixel art at (x, y); horizontal runs of a colour become one rect."""
    palette = colors or _COLORS
    rects = []
    for row, line in enumerate(art):
        col = 0
        while col < len(line):
            char = line[col]
            if char == ".":
                col += 1
                continue
            run = col
            while run < len(line) and line[run] == char:
                run += 1
            rects.append(
                f'<rect x="{x + col * cell:g}" y="{y + row * cell:g}" '
                f'width="{(run - col) * cell:g}" height="{cell:g}" '
                f'fill="{palette[char]}" />'
            )
            col = run
    return f'<g class="px">{"".join(rects)}</g>'


def _sprite_size(art: Sequence[str], cell: float = CELL
                 ) -> tuple[float, float]:
    return len(art[0]) * cell, len(art) * cell


def _notched(x: float, y: float, w: float, h: float, n: float) -> str:
    """Rectangle with one-step pixel corners, as polygon points."""
    pts = (
        (x + n, y), (x + w - n, y), (x + w - n, y + n), (x + w, y + n),
        (x + w, y + h - n), (x + w - n, y + h - n), (x + w - n, y + h),
        (x + n, y + h), (x + n, y + h - n), (x, y + h - n), (x, y + n),
        (x + n, y + n),
    )
    return " ".join(f"{px:g} {py:g}" for px, py in pts)


def _box(x: float, y: float, w: float, h: float, fill: str,
         border: str = NIGHT, shadow: str | None = NIGHT,
         thick: float = 8) -> str:
    """Pixel dialog box: stepped corners, solid border and hard shadow."""
    parts = []
    if shadow:
        parts.append(
            f'<polygon points="{_notched(x + 10, y + 10, w, h, thick)}" '
            f'fill="{shadow}" />'
        )
    parts.append(
        f'<polygon points="{_notched(x, y, w, h, thick)}" fill="{border}" />'
    )
    inner = _notched(x + thick, y + thick, w - 2 * thick, h - 2 * thick,
                     thick)
    parts.append(f'<polygon points="{inner}" fill="{fill}" />')
    return f'<g class="px">{"".join(parts)}</g>'


def _stext(x: float, y: float, value: str, size: float, fill: str,
           anchor: str = "middle", weight: int = 900,
           shadow: str = NIGHT, offset: float = SHADOW,
           extra: str = "") -> str:
    """Text with a hard pixel drop shadow (drawn twice)."""
    return (
        _text(x + offset, y + offset, value, size, shadow, weight, anchor,
              extra)
        + _text(x, y, value, size, fill, weight, anchor, extra)
    )


def _seeded(seed: str, count: int) -> list[int]:
    digest = hashlib.sha256(seed.encode("utf-8")).digest() * 4
    return list(digest[:count])


def _stars(seed: str, top: float, bottom: float, count: int = 34
           ) -> list[str]:
    """Pixel stars: single cells, some twinkling, a few plus shapes."""
    values = _seeded(seed, count * 3)
    still, twinkle = [], []
    for i in range(count):
        x = (values[3 * i] * 7 + i * 53) % (CANVAS_W - 20) + 10
        y = top + (values[3 * i + 1] * 11 + i * 37) % (bottom - top)
        x, y = x - x % CELL, y - y % CELL
        color = (WHITE, CYAN, GOLD, SILVER)[values[3 * i + 2] % 4]
        if values[3 * i + 2] % 5 == 0:
            plus = (
                f'<rect x="{x - CELL:g}" y="{y:g}" width="{3 * CELL}" '
                f'height="{CELL}" fill="{color}" />'
                f'<rect x="{x:g}" y="{y - CELL:g}" width="{CELL}" '
                f'height="{3 * CELL}" fill="{color}" />'
            )
            twinkle.append(
                '  <g class="px"'
                f'{_loop("px-blink", 1.6 + i % 3 * 0.4, -i * 0.3, "linear")}>'
                f"{plus}</g>"
            )
        else:
            still.append(
                f'<rect x="{x:g}" y="{y:g}" width="{CELL}" height="{CELL}" '
                f'fill="{color}" opacity="0.7" />'
            )
    return [f'  <g class="px">{"".join(still)}</g>'] + twinkle


def _night_sky(seed: str) -> list[str]:
    """Flat night with stepped colour bands toward the horizon."""
    body = [f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
            f'fill="{NIGHT}" />']
    bands = ((NAVY, 1060), (BLUE, 1260), (SKY, 1340))
    body.append(
        '  <g class="px">' + "".join(
            f'<rect x="0" y="{y}" width="{CANVAS_W}" '
            f'height="{GROUND_Y - y}" fill="{color}" />'
            for color, y in bands
        ) + "</g>"
    )
    body += _stars(seed, 150, 1040)
    return body


def _day_sky() -> list[str]:
    body = [f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
            f'fill="{SKY}" />']
    for i, (x, y, cell) in enumerate(((40, 200, 12), (600, 680, 10),
                                      (330, 1320, 8))):
        body.append(
            f'  <g{_loop("px-drift", 8 + i * 2, -i * 3, "steps(4, end)")}>'
            + _sprite(CLOUD, x, y, cell) + "</g>"
        )
    return body


def _ground() -> list[str]:
    """Grass rows over a brick wall pattern."""
    return [
        '  <pattern id="bricks" width="80" height="40" '
        f'patternUnits="userSpaceOnUse" y="{GROUND_Y + 30}">'
        f'<rect width="80" height="40" fill="{RED}" />'
        f'<rect y="0" width="80" height="4" fill="{PLUM}" />'
        f'<rect y="20" width="80" height="4" fill="{PLUM}" />'
        f'<rect x="0" y="0" width="4" height="20" fill="{PLUM}" />'
        f'<rect x="40" y="20" width="4" height="20" fill="{PLUM}" />'
        "</pattern>",
        '  <g class="px">'
        f'<rect x="0" y="{GROUND_Y + 30}" width="{CANVAS_W}" '
        f'height="{CANVAS_H - GROUND_Y - 30}" fill="url(#bricks)" />'
        f'<rect x="0" y="{GROUND_Y}" width="{CANVAS_W}" height="20" '
        f'fill="{LIME}" />'
        f'<rect x="0" y="{GROUND_Y + 20}" width="{CANVAS_W}" height="10" '
        f'fill="{GREEN}" />'
        + "".join(
            f'<rect x="{x}" y="{GROUND_Y - 10}" width="10" height="10" '
            f'fill="{LIME}" />'
            for x in range(20, CANVAS_W, 60)
        )
        + "</g>",
    ]


def _hud(icons_dir: Path, index: int, text: SlideText) -> list[str]:
    """MWG logo box (left), "STAGE n/5", 3 hearts and blinking cursor."""
    stage = f"STAGE {index + 1}/{SLIDE_COUNT}"
    hearts = "".join(
        _sprite(HEART, 690 + i * 66, 118, 8) for i in range(3)
    )
    recap = f"RECAP {text.fill(text.year)}"
    return [
        f'  <g{_anim("rc-fade", 0.4, 0.05, "steps(3, end)")}>'
        + _box(40, 40, 230, 96, WHITE)
        + _image_centered(icons_dir / "mwg_logo.png", 155, 88, 160)
        + _stext(CANVAS_W - 44, 94, stage, 34, WHITE, "end",
                 extra=' letter-spacing="2"')
        + hearts
        + "</g>",
        f'  <g{_anim("rc-fade", 0.4, 0.15, "steps(3, end)")}>'
        + _stext(48, 178, recap, 22, GOLD, "start", 600, offset=3,
                 extra=' letter-spacing="3"')
        + f'<g class="px"{_loop("px-blink", 0.9, 0.4, "linear")}>'
        f'<rect x="{48 + len(recap) * 16 + 10}" y="158" width="12" '
        f'height="22" fill="{CYAN}" /></g>'
        + "</g>",
    ]


def _countup_values(target: int, steps: int = 8) -> list[int]:
    """Ease-out integer progression ending at target."""
    if target <= 0:
        return [0]
    vals: list[int] = [0]
    for i in range(1, steps):
        frac = 1 - (1 - i / steps) ** 2
        v = int(round(target * frac))
        if v > vals[-1] and v < target:
            vals.append(v)
    vals.append(target)
    return vals


def _stepped_frames(
    frames: Sequence[str], start: float, dur: float,
) -> str:
    """Pure-CSS steps(1, end) sequence holding the final frame."""
    if len(frames) <= 1:
        return frames[0] if frames else ""
    slot = dur / (len(frames) - 1)
    parts = []
    for i, content in enumerate(frames[:-1]):
        t = start + i * slot
        style = (
            f' style="opacity:0;animation:px-step-on {slot:.3f}s '
            f'steps(1, end) {t:.3f}s 1;"'
        )
        parts.append(f"<g{style}>{content}</g>")
    t_end = start + (len(frames) - 1) * slot
    end_style = (
        f' style="opacity:0;animation:px-step-hold 0.01s '
        f'steps(1, end) {t_end:.3f}s 1 forwards;"'
    )
    parts.append(f"<g{end_style}>{frames[-1]}</g>")
    return "".join(parts)


def _xp_bar(index: int) -> str:
    """Bottom HUD: "XP" and a 5-segment bar, filled up to this slide."""
    x, y, w, h = 150, 1478, 690, 64
    seg_gap = 8
    inner_x, inner_w = x + 16, w - 32
    seg_w = (inner_w - seg_gap * (SLIDE_COUNT - 1)) / SLIDE_COUNT
    segs = []
    for i in range(SLIDE_COUNT):
        sx = inner_x + i * (seg_w + seg_gap)
        lit = i <= index
        anim = (
            _anim("px-fill", 0.8, 0.6, "steps(5, end)")
            if i == index else ""
        )
        segs.append(
            f'<rect class="left" x="{sx:.1f}" y="{y + 16}" '
            f'width="{seg_w:.1f}" height="{h - 32}" '
            f'fill="{LIME if lit else SHADE}"{anim} />'
        )
    return (
        f'  <g{_anim("rc-fade", 0.3, 0.3, "steps(3, end)")}>'
        + _stext(64, y + 46, "XP", 40, GOLD, "start")
        + _box(x, y, w, h, NIGHT, WHITE, NIGHT, 6)
        + '<g class="px">' + "".join(segs) + "</g>"
        + "</g>"
    )


def _coin(x: float, y: float, cell: float, delay: float) -> str:
    return (
        f'  <g class="in"{_anim("px-pop", 0.4, delay, "steps(4, end)")}>'
        f'<g class="in"{_loop("px-spin", 1.2, delay, "steps(1, end)")}>'
        + _sprite(COIN, x, y, cell) + "</g></g>"
    )


def _star_sprite(x: float, y: float, cell: float, delay: float) -> str:
    return (
        f'  <g{_loop("px-blink", 1.4, delay, "linear")}>'
        + _sprite(STAR, x, y, cell) + "</g>"
    )


# ------------------------------------------------------------- image_1


def build_cover_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 1: night level, the title, the year with a double shadow,
    spinning coins and the blinking start prompt."""
    body = _night_sky("cover")
    body.append(
        f'  <g{_loop("px-bob", 3.0, 0, "steps(1, end)")}>'
        + _sprite(MOON, 700, 250, 14) + "</g>"
    )
    body += _ground()
    body += _hud(icons_dir, 0, text)

    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.black, 92, TEXT_W) for line in lines)
    for i, line in enumerate(lines):
        body.append(
            f'  <g class="in"'
            f'{_anim("px-pop", 0.4, 0.3 + i * 0.15, "steps(4, end)")}>'
            + _stext(450, 470 + i * size * 1.1, line, size, WHITE)
            + "</g>"
        )
    year = text.fill(text.year)
    year_px = _fit(year, fonts.black, 290, TEXT_W - 40, -0.02)
    year_y = 470 + size * 1.1 + 70 + 0.72 * year_px
    spacing = f' letter-spacing="{-0.02 * year_px:.2f}"'
    body.append(
        f'  <g class="in"{_anim("px-pop", 0.5, 0.7, "steps(5, end)")}>'
        + _text(450 + 16, year_y + 16, year, year_px, NIGHT, anchor="middle",
                extra=spacing)
        + _text(450 + 8, year_y + 8, year, year_px, ORANGE, anchor="middle",
                extra=spacing)
        + _text(450, year_y, year, year_px, GOLD, anchor="middle",
                extra=spacing)
        + "</g>"
    )
    coin_w, _ = _sprite_size(COIN, 10)
    for i in range(5):
        body.append(_coin(450 - 2.5 * 120 + i * 120 + (120 - coin_w) / 2,
                          year_y + 70, 10, 1.0 + i * 0.1))
    body += [
        _star_sprite(110, 420, 8, 0.2),
        _star_sprite(760, 480, 9, 0.7),
        _star_sprite(90, 980, 7, 1.1),
        _star_sprite(775, 960, 8, 1.4),
    ]

    # Start prompt: blinking arrow + label in a dialog box
    label = text.fill(text.cover_ribbon)
    label_px = _fit(label, fonts.black, 40, 520)
    label_w = _text_width(label, fonts.black, label_px, 3)
    aw, ah = _sprite_size(ARROW, 8)
    bw = label_w + aw + 30 + 100
    bx, by, bh = 450 - bw / 2, 1220, 110
    body.append(
        f'  <g class="in"{_anim("px-pop", 0.4, 1.5, "steps(4, end)")}>'
        + _box(bx, by, bw, bh, WHITE)
        + f'<g{_loop("px-blink", 1.0, 2.0, "linear")}>'
        + _sprite(ARROW, bx + 50, by + (bh - ah) / 2, 8) + "</g>"
        + _text(bx + 50 + aw + 30, by + bh / 2 + 15, label, label_px, NIGHT,
                extra=' letter-spacing="3"')
        + "</g>"
    )
    body.append(_xp_bar(0))
    return _svg(width, height, body, css=_css(fonts))


# ------------------------------------------------------------- image_2


def _stat_box(y: float, sprite: Sequence[str], label: str, amount: int,
              color: str, bar_color: str, fill_pct: float,
              fonts: PosterFonts, delay: float) -> str:
    x, w, h = 70, 760, 198
    sw, sh = _sprite_size(sprite, 9)
    final = format_money(amount)
    value_px = _fit(final, fonts.black, 70, w - 230, -0.01)
    vals = _countup_values(max(0, int(amount)), steps=6)
    frames = [
        _text(x + 178, y + 136, format_money(v), value_px, color,
              extra=f' letter-spacing="{-0.01 * value_px:.2f}"')
        for v in vals
    ]
    bar_x, bar_y, bar_w, bar_h = x + 178, y + 154, w - 216, 18
    fill_w = max(24.0, (bar_w - 8) * fill_pct)
    return (
        f'  <g class="in"{_anim("px-pop", 0.45, delay, "steps(5, end)")}>'
        + _box(x, y, w, h, WHITE)
        + _sprite(sprite, x + 50 + (100 - sw) / 2, y + (h - sh) / 2, 9)
        + _text(x + 180, y + 62, label, 26, SLATE, extra=' letter-spacing="3"')
        + _stepped_frames(frames, delay + 0.25, 0.7)
        + f'<g class="px">'
        f'<rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" '
        f'fill="{NIGHT}" />'
        f'<rect class="left" x="{bar_x + 4}" y="{bar_y + 4}" '
        f'width="{fill_w:.1f}" height="{bar_h - 8}" fill="{bar_color}"'
        f'{_anim("px-fill", 0.75, delay + 0.2, "steps(6, end)")} />'
        "</g></g>"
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
    """Slide 2: day level with clouds, the order count huge with a hard
    shadow, savings and total spend in dialog boxes with HP/XP bars."""
    body = _day_sky()
    body += _ground()
    body += _hud(icons_dir, 1, text)

    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    count = format_count(data.order_count)
    count_px = _fit(count, fonts.black, 270, TEXT_W, -0.03)
    count_y = 370 + 0.74 * count_px
    count_vals = _countup_values(max(0, int(data.order_count)), steps=8)
    count_frames = [
        _stext(450, count_y, format_count(v), count_px, GOLD, offset=12,
               extra=f' letter-spacing="{-0.03 * count_px:.2f}"')
        for v in count_vals
    ]
    body += [
        f'  <g class="in"{_anim("px-pop", 0.4, 0.25, "steps(4, end)")}>'
        + _stext(450, 300, title, _fit(title, fonts.black, 52, TEXT_W),
                 WHITE)
        + "</g>",
        f'  <g class="in"{_anim("px-pop", 0.5, 0.5, "steps(5, end)")}>'
        + _stepped_frames(count_frames, 0.65, 0.85)
        + "</g>",
        f'  <g class="in"{_anim("px-pop", 0.4, 0.8, "steps(4, end)")}>'
        + _stext(450, count_y + 86, subtitle,
                 _fit(subtitle, fonts.black, 54, TEXT_W), WHITE)
        + "</g>",
        _star_sprite(110, 460, 8, 0.4),
        _star_sprite(760, 440, 8, 0.9),
    ]
    body.append(_stat_box(
        850, COIN, text.fill(text.savings_label), data.savings,
        GREEN, LIME, 0.72, fonts, 1.1,
    ))
    body.append(_stat_box(
        1090, BAG, text.fill(text.spend_label), data.total_spend,
        RED, ORANGE, 0.94, fonts, 1.35,
    ))
    body.append(_xp_bar(1))
    return _svg(width, height, body, css=_css(fonts))


# ------------------------------------------------------------- image_3

SLOT_W, SLOT_H = 370, 170
SLOT_X = (55, 475)
SLOT_Y = (700, 900, 1100)


def build_network_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    brands_dir: Path,
    fonts: PosterFonts,
    visited: Sequence[str],
    text: SlideText = SlideText(),
) -> str:
    """Slide 3: the inventory: "n/6", a 6-block bar and the item slots,
    unlocked chains with their logo and a check, locked ones dark with a
    padlock."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    body = [f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
            f'fill="{SHADE}" />']
    body += _stars("network", 1290, 1390, 10)
    body += _ground()
    body += _hud(icons_dir, 2, text)

    lines = text.lines(text.network_title)[:2]
    size = min(_fit(line, fonts.black, 64, TEXT_W) for line in lines)
    for i, line in enumerate(lines):
        body.append(
            f'  <g class="in"'
            f'{_anim("px-pop", 0.4, 0.25 + i * 0.12, "steps(4, end)")}>'
            + _stext(450, 290 + i * size * 1.12, line, size, WHITE)
            + "</g>"
        )
    lit_count = len(visited_set)
    count = f"{lit_count}/{len(CHAINS)}"
    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    count_px, unit_px = 104, 42
    count_w = _text_width(count, fonts.black, count_px)
    unit_w = _text_width(unit, fonts.black, unit_px) if unit else 0
    left = 450 - (count_w + (24 + unit_w if unit else 0)) / 2
    count_frames = [
        _stext(left, 520, f"{k}/{len(CHAINS)}", count_px, GOLD, "start",
               offset=8)
        for k in range(lit_count + 1)
    ]
    count_svg = (
        _stepped_frames(count_frames, 0.85, max(0.35, lit_count * 0.22))
        if lit_count > 0 else count_frames[0]
    )
    body.append(
        f'  <g class="in"{_anim("px-pop", 0.45, 0.5, "steps(5, end)")}>'
        + count_svg
        + (_stext(left + count_w + 24, 512, unit, unit_px, WHITE, "start")
           if unit else "")
        + "</g>"
    )
    # 6-block bar: each unlocked block pops in with its stage-clear slot
    bx, bw = 150, 600
    block_w = (bw - 32 - 5 * 10) / 6
    blocks = []
    for i in range(len(CHAINS)):
        lit_blk = i < lit_count
        anim = (
            _anim("px-fill", 0.28, 0.85 + i * 0.22, "steps(4, end)")
            if lit_blk else ""
        )
        cls = ' class="left"' if lit_blk else ""
        blocks.append(
            f'<rect{cls} x="{bx + 16 + i * (block_w + 10):.1f}" y="586" '
            f'width="{block_w:.1f}" height="28" '
            f'fill="{LIME if lit_blk else NIGHT}"{anim} />'
        )
    body.append(
        f'  <g{_anim("rc-fade", 0.35, 0.65, "steps(3, end)")}>'
        + _box(bx, 570, bw, 60, NIGHT, WHITE, None, 6)
        + f'<g class="px">{"".join(blocks)}</g></g>'
    )

    ordered = [c for c in CHAINS if c in visited_set] + [
        c for c in CHAINS if c not in visited_set
    ]
    cw, ch = _sprite_size(CHECK, 7)
    lw, lh = _sprite_size(PADLOCK, 7)
    for i, chain in enumerate(ordered):
        lit = chain in visited_set
        x, y = SLOT_X[i % 2], SLOT_Y[i // 2]
        logo = brands_dir / f"{chain}.png"
        ratio = _image_ratio(str(logo))
        logo_w = min(SLOT_W - 110, (SLOT_H - 70) / ratio)
        state = "lit" if lit else "dim"
        if lit:
            delay = 0.85 + i * 0.22
            check_pop = (
                f'<g class="in"'
                f'{_anim("px-pop", 0.3, delay + 0.14, "steps(3, end)")}>'
                + _sprite(CHECK, x + SLOT_W - cw - 18, y + 18, 7) + "</g>"
            )
            slot = (
                _box(x, y, SLOT_W, SLOT_H, WHITE, NIGHT, NIGHT)
                + _image_centered(logo, x + SLOT_W / 2 - 16, y + SLOT_H / 2,
                                  logo_w)
                + check_pop
            )
        else:
            delay = 0.72 + i * 0.08
            slot = (
                _box(x, y, SLOT_W, SLOT_H, NIGHT, SLATE, None)
                + _image_centered(logo, x + SLOT_W / 2 - 16, y + SLOT_H / 2,
                                  logo_w,
                                  ' filter="url(#grey)" opacity="0.25"')
                + _sprite(PADLOCK, x + SLOT_W - lw - 22,
                          y + (SLOT_H - lh) / 2, 7)
            )
        body.append(
            f'  <g class="in station {state}-{chain}"'
            f'{_anim("px-pop", 0.35, delay, "steps(4, end)")}>'
            f"{slot}</g>"
        )
    body.append(_xp_bar(2))
    defs = (
        '    <filter id="grey"><feColorMatrix type="matrix" values="'
        '.2 .5 .1 0 0  .2 .5 .1 0 0  .2 .5 .1 0 0  0 0 0 1 0" />'
        "</filter>"
    )
    return _svg(width, height, body, defs, _css(fonts))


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
    """Slide 4: trophy screen: a bobbing pixel trophy with "#1", the
    chain's logo in a dialog box, its name and the order count."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    body = [f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
            f'fill="{PLUM}" />']
    # stepped spotlight behind the trophy
    body.append(
        '  <g class="px" opacity="0.35">' + "".join(
            f'<rect x="{450 - w / 2}" y="{y}" width="{w}" height="60" '
            f'fill="{color}" />'
            for (w, y, color) in (
                (160, 380, GOLD), (260, 440, ORANGE), (360, 500, RED),
                (460, 560, RED), (560, 620, PLUM),
            )
        ) + "</g>"
    )
    body += _stars("top", 1290, 1390, 10)
    body += _ground()
    body += _hud(icons_dir, 3, text)

    lines = _wrap(text.fill(text.top_chain_title), fonts.black, 54,
                  TEXT_W)[:2]
    for i, line in enumerate(lines):
        body.append(
            f'  <g class="in"'
            f'{_anim("px-pop", 0.4, 0.25 + i * 0.12, "steps(4, end)")}>'
            + _stext(450, 280 + i * 66, line, 54, WHITE)
            + "</g>"
        )
    tw, th = _sprite_size(TROPHY, 16)
    body.append(
        f'  <g class="in"{_anim("px-pop", 0.5, 0.5, "steps(5, end)")}>'
        f'<g{_loop("px-bob", 1.2, 1.2, "steps(1, end)")}>'
        + _sprite(TROPHY, 450 - tw / 2, 390, 16)
        + "</g></g>"
    )
    body += [
        _star_sprite(200, 470, 12, 0.3),
        _star_sprite(650, 430, 10, 0.9),
        _star_sprite(720, 600, 8, 0.6),
        _star_sprite(150, 640, 8, 1.1),
    ]
    # "#1" ribbon over the trophy base
    body.append(
        f'  <g class="in"{_anim("px-pop", 0.4, 0.9, "steps(4, end)")}>'
        + _box(450 - 90, 600, 180, 90, GOLD)
        + _text(450, 664, "#1", 56, NIGHT, anchor="middle")
        + "</g>"
    )

    w, h = 640, 250
    x, y = 450 - w / 2, 740
    logo = brands_dir / f"{chain}.png"
    ratio = _image_ratio(str(logo))
    logo_w = min(w - 140, (h - 90) / ratio)
    body.append(
        f'  <g class="in"{_anim("px-pop", 0.45, 1.1, "steps(5, end)")}>'
        + _box(x, y, w, h, WHITE)
        + _image_centered(logo, 450, y + h / 2, logo_w)
        + "</g>"
    )
    name_px = _fit(chain_label, fonts.black, 84, TEXT_W, -0.01)
    body.append(
        f'  <g class="in"{_anim("px-pop", 0.4, 1.35, "steps(4, end)")}>'
        + _stext(450, 1110, chain_label, name_px, GOLD, offset=8,
                 extra=f' letter-spacing="{-0.01 * name_px:.2f}"')
        + "</g>"
    )
    label = text.fill(text.top_chain_orders, orders=orders)
    label_px = _fit(label, fonts.black, 46, 600)
    lw = _text_width(label, fonts.black, label_px) + 150
    body.append(
        f'  <g class="in"{_anim("px-pop", 0.4, 1.6, "steps(4, end)")}>'
        + _box(450 - lw / 2, 1170, lw, 100, LIME)
        + _sprite(COIN, 450 - lw / 2 + 30, 1170 + 26, 6)
        + _text(450 + 24, 1236, label, label_px, NIGHT, anchor="middle")
        + "</g>"
    )
    body.append(_xp_bar(3))
    return _svg(width, height, body, css=_css(fonts))


# ------------------------------------------------------------- image_5


def _burst(cx: float, cy: float, color: str, tip: str, delay: float,
           period: float = 2.4) -> str:
    """Pixel firework: 8 dotted rays of squares around a core."""
    cells = [f'<rect x="{cx - 10}" y="{cy - 10}" width="20" height="20" '
             f'fill="{WHITE}" />']
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1),
                   (-1, 1), (-1, -1)):
        for step in (2, 3, 4, 6):
            fill = tip if step == 6 else color
            size = 16 if step < 6 else 20
            px = cx + dx * step * 18 - size / 2
            py = cy + dy * step * 18 - size / 2
            cells.append(
                f'<rect x="{px:g}" y="{py:g}" width="{size}" '
                f'height="{size}" fill="{fill}" />'
            )
    return (
        f'  <g class="in"{_loop("px-burst", period, delay, "steps(6, end)")}>'
        f'<g class="px">{"".join(cells)}</g></g>'
    )


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 5: pixel fireworks over the night level, the greeting, the
    new year and the wish in a dialog box with a blinking cursor."""
    body = _night_sky("outro")
    body += [
        _burst(170, 380, RED, GOLD, 0.2),
        _burst(730, 370, CYAN, WHITE, 1.0),
        _burst(450, 320, LIME, GOLD, 1.7),
        _burst(140, 880, ORANGE, GOLD, 0.65, 2.8),
        _burst(760, 860, CYAN, LIME, 1.35, 2.8),
    ]
    body += _ground()
    body += _hud(icons_dir, 4, text)

    title = text.fill(text.outro_title)
    year = text.fill(text.next_year)
    wish = text.fill(text.outro_wish)
    title_px = _fit(title, fonts.black, 82, TEXT_W, -0.01)
    body.append(
        f'  <g class="in"{_anim("px-pop", 0.45, 0.4, "steps(5, end)")}>'
        + _stext(450, 560, title, title_px, WHITE, offset=7,
                 extra=f' letter-spacing="{-0.01 * title_px:.2f}"')
        + "</g>"
    )
    year_px = _fit(year, fonts.black, 290, TEXT_W - 40, -0.02)
    year_y = 600 + 0.74 * year_px
    spacing = f' letter-spacing="{-0.02 * year_px:.2f}"'
    body.append(
        f'  <g class="in"{_anim("px-pop", 0.5, 0.7, "steps(5, end)")}>'
        + _text(450 + 16, year_y + 16, year, year_px, NIGHT, anchor="middle",
                extra=spacing)
        + _text(450 + 8, year_y + 8, year, year_px, RED, anchor="middle",
                extra=spacing)
        + _text(450, year_y, year, year_px, GOLD, anchor="middle",
                extra=spacing)
        + "</g>"
    )

    # Wish in a dialog box, one line, with the "continue" cursor
    bx, by, bw, bh = 50, 1040, 800, 150
    wish_px = _fit(wish, fonts.black, 36, bw - 100, min_size=24)
    body.append(
        f'  <g class="in"{_anim("px-pop", 0.45, 1.1, "steps(5, end)")}>'
        + _box(bx, by, bw, bh, WHITE)
        + _text(450, by + 72, wish, wish_px, NIGHT, anchor="middle")
        + f'<g{_loop("px-blink", 0.9, 1.6, "linear")}>'
        f'<polygon class="px" points="{bx + bw - 70} {by + bh - 46} '
        f'{bx + bw - 40} {by + bh - 46} {bx + bw - 55} {by + bh - 28}" '
        f'fill="{RED}" /></g>'
        + "</g>"
    )
    # Hearts and coins on the ground line
    body += [
        _coin(160, 1250, 9, 1.5),
        _coin(668, 1250, 9, 1.7),
        f'  <g class="in"{_anim("px-pop", 0.4, 1.6, "steps(4, end)")}>'
        f'<g{_loop("px-bob", 1.0, 2.0, "steps(1, end)")}>'
        + _sprite(HEART, 410, 1250, 12) + "</g></g>",
    ]
    body.append(_xp_bar(4))
    return _svg(width, height, body, css=_css(fonts))
