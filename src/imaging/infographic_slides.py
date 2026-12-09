# The 5 recap slides as a clean data infographic: a light cool-grey graph
# paper background, white dashboard cards with hairline borders and tiny
# shadows, a crisp blue / teal / amber / coral palette and real charts
# drawn from the customer's numbers. No 3D artwork.
#   image_1  cover: "Cùng MWG nhìn lại", the year in blue, a 12-month
#            timeline card and a "BẮT ĐẦU NÀO" button
#   image_2  KPI card with the order count, savings and total spend tiles
#            and a stacked bar of what was paid vs saved
#   image_3  "n/6 chuỗi MWG" with a 6-segment meter and a tile chart, one
#            tile per chain, visited ones outlined in blue and checked
#   image_4  a podium chart: the #1 column carries the chain's logo, then
#            its name and the order count
#   image_5  the greeting card with chart-shape confetti and a rising bar
#            chart
# Every slide has the MWG logo card, a "Recap <year>" chip and a 5-step
# progress footer. Same data, copy (SlideText) and builder signatures as
# wrapped_slides; recap_slides provides the shared helpers.

from __future__ import annotations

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

BG = "#eef1f6"
GRID = "#e1e6ef"
CARD = "#ffffff"
BORDER = "#dde3ee"
BLUE = "#1d4ed8"
BLUE_TINT = "#eaf0ff"
TEAL = "#14b8a6"
AMBER = "#f59e0b"
CORAL = "#f43f5e"
SLATE = "#0f172a"
MUTED = "#64748b"
TRACK = "#e2e8f0"
WHITE = "#ffffff"

SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
LEFT, RIGHT = 64, 836
INNER_W = RIGHT - LEFT

# image_3 tile chart: 2 columns x 3 rows
TILE_W, TILE_H, TILE_GAP = 330, 226, 32
TILE_X = (104, 104 + 330 + 32)
TILE_Y = (660, 660 + 226 + 26, 660 + 2 * (226 + 26))

# image_1 decorative monthly activity (relative bar heights)
MONTH_SHAPE = (0.42, 0.55, 0.38, 0.62, 0.5, 0.7, 0.58, 0.66, 0.52, 0.74,
               0.8, 1.0)

_EXTRA_CSS = """
  .bottom { transform-box: fill-box; transform-origin: center bottom; }
  @keyframes ig-grow { from { transform: scaleX(0); } to { transform: none; } }
  @keyframes ig-bar { from { transform: scaleY(0); } to { transform: none; } }
  @keyframes ig-nudge {
    0%, 100% { transform: translateX(0); }
    50% { transform: translateX(7px); }
  }
  @keyframes ig-blink {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.35; }
  }
"""

_DEFS = (
    '    <pattern id="grid" width="40" height="40" '
    'patternUnits="userSpaceOnUse" x="4" y="0">'
    f'<path d="M40 0 H0 V40" fill="none" stroke="{GRID}" '
    'stroke-width="1.5" /></pattern>\n'
    '    <filter id="card" x="-10%" y="-10%" width="120%" height="130%">'
    '<feDropShadow dx="0" dy="6" stdDeviation="9" flood-color="#0f172a" '
    'flood-opacity="0.07" /></filter>'
)


# ------------------------------------------------------------------ helpers


def _css(fonts: PosterFonts) -> str:
    return _font_face_css(fonts, (600, 900)) + _EXTRA_CSS


def _card(x: float, y: float, w: float, h: float, rx: float = 28,
          fill: str = CARD, extra: str = "") -> str:
    return (
        f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" '
        f'rx="{rx:g}" fill="{fill}" stroke="{BORDER}" stroke-width="1.5" '
        f'filter="url(#card)"{extra} />'
    )


def _label(x: float, y: float, value: str, color: str = MUTED,
           anchor: str = "start", size: float = 22) -> str:
    """Small uppercase-style dashboard label."""
    return _text(x, y, value, size, color, 600, anchor,
                 ' letter-spacing="2.5"')


def _background(icons_dir: Path, text: SlideText, index: int,
                fonts: PosterFonts) -> list[str]:
    """Graph paper, the MWG logo card, the "Recap <year>" chip and the
    5-step progress footer."""
    chip = f"Recap {text.fill(text.year)}"
    chip_w = _text_width(chip, fonts.semibold, 24) + 74
    chip_h = 56
    cx = RIGHT - chip_w
    seg_gap = 10
    seg_w = (INNER_W - 170 - seg_gap * (SLIDE_COUNT - 1)) / SLIDE_COUNT
    segments = "".join(
        f'<rect x="{LEFT + i * (seg_w + seg_gap):.1f}" y="1514" '
        f'width="{seg_w:.1f}" height="8" rx="4" '
        f'fill="{BLUE if i <= index else TRACK}" />'
        for i in range(SLIDE_COUNT)
    )
    return [
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" fill="{BG}" />',
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" fill="url(#grid)" />',
        f'  <g class="in"{_anim("rc-drop", 0.5, 0.05)}>'
        + _card(LEFT, 60, 196, 76, 20)
        + _image_centered(icons_dir / "mwg_logo.png", LEFT + 98, 98, 132)
        + "</g>",
        f'  <g class="in"{_anim("rc-drop", 0.5, 0.12)}>'
        + _card(cx, 70, chip_w, chip_h, chip_h / 2)
        + f'<circle cx="{cx + 30}" cy="{70 + chip_h / 2}" r="7" '
        f'fill="{TEAL}"{_loop("ig-blink", 1.6, 0.8)} />'
        + _text(cx + 48, 70 + chip_h / 2 + 8, chip, 24, SLATE, 600)
        + "</g>",
        f'  <g{_anim("rc-fade", 0.5, 0.2, "linear")}>{segments}'
        + _text(RIGHT, 1527, f"{index + 1:02d} / {SLIDE_COUNT:02d}", 24,
                MUTED, 600, "end", ' letter-spacing="2"')
        + "</g>",
    ]


def _rise(delay: float, content: str) -> str:
    return f'  <g class="in"{_anim("rc-rise", 0.55, delay)}>{content}</g>'


def _percent(part: int, total: int) -> str:
    """part / total as "25%" (one decimal under 10%, "0%" for no total)."""
    if total <= 0 or part <= 0:
        return "0%"
    value = part * 100 / total
    if value >= 10 or value == int(value):
        return f"{round(value)}%"
    return f"{value:.1f}%".replace(".", ",")


def _check(cx: float, cy: float, r: float = 22) -> str:
    return (
        f'<circle cx="{cx:g}" cy="{cy:g}" r="{r:g}" fill="{BLUE}" />'
        f'<path d="M{cx - r * 0.42:.1f} {cy + r * 0.02:.1f} '
        f'l{r * 0.3:.1f} {r * 0.3:.1f} l{r * 0.56:.1f} {-r * 0.6:.1f}" '
        f'fill="none" stroke="{WHITE}" stroke-width="{r * 0.24:.1f}" '
        'stroke-linecap="round" stroke-linejoin="round" />'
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
    """Slide 1: the title, the year in blue, a 12-month timeline card and
    the start button."""
    body = _background(icons_dir, text, 0, fonts)
    year = text.fill(text.year)

    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.black, 96, INNER_W) for line in lines)
    for i, line in enumerate(lines):
        body.append(_rise(0.25 + i * 0.12, _text(
            LEFT - 4, 350 + i * size * 1.05, line, size, SLATE,
            extra=f' letter-spacing="{-0.025 * size:.2f}"',
        )))
    year_px = _fit(year, fonts.black, 270, INNER_W, -0.05)
    year_base = 350 + (len(lines) - 1) * size * 1.05 + 80 + 0.73 * year_px
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.7, 0.55)}>'
        + _text(LEFT - 10, year_base, year, year_px, BLUE,
                extra=f' letter-spacing="{-0.05 * year_px:.2f}"')
        + "</g>"
    )

    # Timeline card: 12 month bars over the year
    top, h = year_base + 70, 380
    chart_top, chart_bottom = top + 110, top + h - 70
    span = chart_bottom - chart_top
    bar_w, step = 34, (INNER_W - 80) / 12
    parts = [
        _card(LEFT, top, INNER_W, h),
        _label(LEFT + 40, top + 58, f"01.01 — 31.12.{year}"),
        f'<circle cx="{RIGHT - 120}" cy="{top + 50}" r="7" fill="{BLUE}" />',
        f'<circle cx="{RIGHT - 92}" cy="{top + 50}" r="7" fill="{AMBER}" />',
        f'<circle cx="{RIGHT - 64}" cy="{top + 50}" r="7" fill="{TEAL}" />',
    ]
    for k in (0.5, 1.0):
        y = chart_bottom - span * k
        parts.append(
            f'<path d="M{LEFT + 40} {y:.1f} H{RIGHT - 40}" stroke="{TRACK}" '
            'stroke-width="2" stroke-dasharray="6 8" />'
        )
    parts.append(
        f'<path d="M{LEFT + 40} {chart_bottom} H{RIGHT - 40}" '
        f'stroke="{BORDER}" stroke-width="2" />'
    )
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.55, 0.8)}>'
        + "".join(parts) + "</g>"
    )
    for i, k in enumerate(MONTH_SHAPE):
        x = LEFT + 40 + step * i + (step - bar_w) / 2
        bh = span * k
        color = AMBER if i == len(MONTH_SHAPE) - 1 else BLUE
        body.append(
            f'  <rect class="bottom" x="{x:.1f}" y="{chart_bottom - bh:.1f}" '
            f'width="{bar_w}" height="{bh:.1f}" rx="8" fill="{color}"'
            f'{_anim("ig-bar", 0.5, 1.0 + i * 0.06)} />'
        )
        body.append(
            f'  <g{_anim("rc-fade", 0.3, 1.0 + i * 0.06, "linear")}>'
            + _text(x + bar_w / 2, chart_bottom + 38, f"T{i + 1}", 20, MUTED,
                    600, "middle")
            + "</g>"
        )

    # Start button
    label = text.fill(text.cover_ribbon)
    label_w = _text_width(label, fonts.black, 32, 2)
    bh = 96
    bw = 44 + label_w + 30 + 64 + 16
    by = top + h + 70
    ax = LEFT + bw - 16 - 32
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.8)}>'
        f'<rect x="{LEFT}" y="{by:.1f}" width="{bw:.1f}" height="{bh}" '
        f'rx="{bh / 2}" fill="{BLUE}" />'
        + _text(LEFT + 44, by + bh / 2 + 11, label, 32, WHITE,
                extra=' letter-spacing="2"')
        + f'<g{_loop("ig-nudge", 1.4, 2.4)}>'
        f'<circle cx="{ax:.1f}" cy="{by + bh / 2:.1f}" r="32" '
        f'fill="{WHITE}" />'
        f'<path d="M{ax - 12:.1f} {by + bh / 2:.1f} h24 m-10 -10 l10 10 '
        f'l-10 10" fill="none" stroke="{BLUE}" stroke-width="5" '
        'stroke-linecap="round" stroke-linejoin="round" /></g>'
        "</g>"
    )
    return _svg(width, height, body, _DEFS, _css(fonts))


# ------------------------------------------------------------- image_2


def _kpi_tile(y: float, dot: str, label: str, value: str, color: str,
              fonts: PosterFonts, delay: float) -> str:
    h = 190
    value_px = _fit(value, fonts.black, 66, INNER_W - 80, -0.02)
    return _rise(delay, (
        _card(LEFT, y, INNER_W, h, 24)
        + f'<circle cx="{LEFT + 48}" cy="{y + 50}" r="9" fill="{dot}" />'
        + _label(LEFT + 70, y + 58, label)
        + _text(LEFT + 38, y + 146, value, value_px, color,
                extra=f' letter-spacing="{-0.02 * value_px:.2f}"')
    ))


def build_spending_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    data: SpendingData,
    text: SlideText = SlideText(),
) -> str:
    """Slide 2: the order count KPI, savings and total spend tiles and a
    stacked bar of paid vs saved."""
    body = _background(icons_dir, text, 1, fonts)
    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    count = format_count(data.order_count)
    savings_label = text.fill(text.savings_label)
    spend_label = text.fill(text.spend_label)

    body.append(_rise(0.2, _text(
        LEFT, 250, title, _fit(title, fonts.black, 60, INNER_W), SLATE,
        extra=' letter-spacing="-1"',
    )))
    # Order count KPI
    top, h = 290, 360
    count_px = _fit(count, fonts.black, 220, INNER_W - 80, -0.04)
    body.append(_rise(0.35, _card(LEFT, top, INNER_W, h)))
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.6, 0.5)}>'
        + _text(LEFT + 34, top + 40 + 0.74 * count_px, count, count_px,
                BLUE, extra=f' letter-spacing="{-0.04 * count_px:.2f}"')
        + "</g>"
    )
    body.append(_rise(0.7, _text(
        LEFT + 40, top + h - 44, subtitle,
        _fit(subtitle, fonts.semibold, 38, INNER_W - 80), MUTED, 600,
    )))

    body.append(_kpi_tile(top + h + 30, TEAL, savings_label,
                          format_money(data.savings), TEAL, fonts, 0.9))
    body.append(_kpi_tile(top + h + 30 + 190 + 28, BLUE, spend_label,
                          format_money(data.total_spend), SLATE, fonts,
                          1.05))

    # Stacked bar: paid (blue) vs saved (teal) out of the full value
    ctop, ch = top + h + 30 + 2 * (190 + 28), 290
    whole = max(0, data.total_spend) + max(0, data.savings)
    bar_x, bar_w, bar_y, bar_h = LEFT + 40, INNER_W - 80, ctop + 70, 52
    paid_w = bar_w * data.total_spend / whole if whole else 0
    saved_w = bar_w - paid_w if whole else 0
    bar = [
        _card(LEFT, ctop, INNER_W, ch),
        f'<rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" '
        f'rx="{bar_h / 2}" fill="{TRACK}" />',
    ]
    body.append(_rise(1.2, "".join(bar)))
    clip = (
        '  <clipPath id="bar-clip">'
        f'<rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" '
        f'rx="{bar_h / 2}" /></clipPath>'
    )
    fills = []
    if paid_w > 0:
        fills.append(
            f'<rect x="{bar_x}" y="{bar_y}" width="{paid_w:.1f}" '
            f'height="{bar_h}" fill="{BLUE}" />'
        )
    if saved_w > 0:
        fills.append(
            f'<rect x="{bar_x + paid_w:.1f}" y="{bar_y}" '
            f'width="{saved_w:.1f}" height="{bar_h}" fill="{TEAL}" />'
        )
    body += [
        clip,
        '  <g clip-path="url(#bar-clip)">'
        f'<g class="left"{_anim("ig-grow", 0.9, 1.4, "ease-out")}>'
        + "".join(fills) + "</g></g>",
    ]
    # Legend with shares
    legend_y = bar_y + bar_h + 78
    paid_pct = _percent(data.total_spend, whole)
    saved_pct = _percent(data.savings, whole)
    half = bar_x + bar_w / 2 + 10
    body.append(_rise(1.7, (
        f'<rect x="{bar_x}" y="{legend_y - 20}" width="22" height="22" '
        f'rx="6" fill="{BLUE}" />'
        + _label(bar_x + 34, legend_y, spend_label, SLATE, size=20)
        + _text(half - 30, legend_y + 2, paid_pct, 30, BLUE, anchor="end")
        + f'<rect x="{half}" y="{legend_y - 20}" width="22" height="22" '
        f'rx="6" fill="{TEAL}" />'
        + _label(half + 34, legend_y, savings_label, SLATE, size=20)
        + _text(RIGHT - 40, legend_y + 2, saved_pct, 30, TEAL,
                anchor="end")
    )))
    return _svg(width, height, body, _DEFS, _css(fonts))


# ------------------------------------------------------------- image_3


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
    """Slide 3: "n/6 chuỗi MWG" with a 6-segment meter, then a tile per
    chain: visited ones white, outlined in blue and checked."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    body = _background(icons_dir, text, 2, fonts)
    lines = text.lines(text.network_title)[:2]
    size = min(_fit(line, fonts.black, 64, INNER_W) for line in lines)
    for i, line in enumerate(lines):
        body.append(_rise(0.2 + i * 0.1, _text(
            LEFT, 250 + i * size * 1.1, line, size, SLATE,
            extra=' letter-spacing="-1"',
        )))

    # KPI with meter
    top, h = 370, 220
    count = f"{len(visited_set)}/{len(CHAINS)}"
    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    count_w = _text_width(count, fonts.black, 120, -3)
    meter_x, meter_w = LEFT + 40, INNER_W - 80
    seg_gap = 10
    seg_w = (meter_w - seg_gap * (len(CHAINS) - 1)) / len(CHAINS)
    body.append(_rise(0.4, (
        _card(LEFT, top, INNER_W, h)
        + _text(LEFT + 36, top + 122, count, 120, BLUE,
                extra=' letter-spacing="-3"')
        + (_text(LEFT + 36 + count_w + 20, top + 116, unit,
                 _fit(unit, fonts.semibold, 38, INNER_W - count_w - 120),
                 MUTED, 600) if unit else "")
    )))
    for i in range(len(CHAINS)):
        filled = i < len(visited_set)
        body.append(
            f'  <rect class="left" x="{meter_x + i * (seg_w + seg_gap):.1f}" '
            f'y="{top + 160}" width="{seg_w:.1f}" height="16" rx="8" '
            f'fill="{BLUE if filled else TRACK}"'
            f'{_anim("ig-grow", 0.35, 0.7 + i * 0.1, "ease-out")} />'
        )

    # Tile chart
    body.append(_rise(0.6, _card(LEFT, 630, INNER_W, 790)))
    for i, chain in enumerate(CHAINS):
        lit = chain in visited_set
        x, y = TILE_X[i % 2], TILE_Y[i // 2]
        logo = brands_dir / f"{chain}.png"
        ratio = _image_ratio(str(logo))
        logo_w = min(TILE_W - 80, 76 / ratio)
        state = "lit" if lit else "dim"
        if lit:
            tile = (
                f'<rect x="{x}" y="{y}" width="{TILE_W}" height="{TILE_H}" '
                f'rx="22" fill="{BLUE_TINT}" stroke="{BLUE}" '
                'stroke-width="3" />'
                + _image_centered(logo, x + TILE_W / 2, y + TILE_H / 2 + 6,
                                  logo_w)
                + _check(x + TILE_W - 34, y + 34)
            )
        else:
            tile = (
                f'<rect x="{x + 1.5}" y="{y + 1.5}" width="{TILE_W - 3}" '
                f'height="{TILE_H - 3}" rx="21" fill="#f6f8fb" '
                'stroke="#cbd5e1" stroke-width="3" stroke-dasharray="8 7" />'
                + _image_centered(logo, x + TILE_W / 2, y + TILE_H / 2 + 6,
                                  logo_w,
                                  ' filter="url(#grey)" opacity="0.35"')
                + f'<circle cx="{x + TILE_W - 34}" cy="{y + 34}" r="20" '
                'fill="none" stroke="#cbd5e1" stroke-width="3" />'
            )
        body.append(
            f'  <g class="in station {state}-{chain}"'
            f'{_anim("rc-pop", 0.45, 0.9 + i * 0.12)}>{tile}</g>'
        )
    defs = _DEFS + (
        '\n    <filter id="grey"><feColorMatrix type="matrix" values="'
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
    """Slide 4: a podium chart; the tall #1 column carries the chain's
    logo, then its name and the order count."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    body = _background(icons_dir, text, 3, fonts)
    lines = _wrap(text.fill(text.top_chain_title), fonts.black, 56,
                  INNER_W)[:2]
    for i, line in enumerate(lines):
        body.append(_rise(0.2 + i * 0.1, _text(
            LEFT, 250 + i * 66, line, 56, SLATE,
            extra=' letter-spacing="-0.8"',
        )))

    # Podium card
    top, h = 370, 820
    base = top + h - 80
    body.append(_rise(0.4, (
        _card(LEFT, top, INNER_W, h)
        + f'<path d="M{LEFT + 40} {base} H{RIGHT - 40}" stroke="{BORDER}" '
        'stroke-width="3" />'
    )))
    col_w = 200
    columns = (  # (centre x, height, fill, rank, delay)
        (450, 390, BLUE, "#1", 0.7),
        (230, 250, TRACK, "2", 0.55),
        (670, 170, TRACK, "3", 0.6),
    )
    for cx, ch, fill, rank, delay in columns:
        x = cx - col_w / 2
        rank_color = WHITE if rank == "#1" else MUTED
        body.append(
            f'  <rect class="bottom" x="{x}" y="{base - ch}" width="{col_w}" '
            f'height="{ch}" rx="18" fill="{fill}"'
            f'{_anim("ig-bar", 0.7, delay, "cubic-bezier(.2,.8,.2,1)")} />'
        )
        body.append(
            f'  <g{_anim("rc-fade", 0.3, delay + 0.6, "linear")}>'
            + _text(cx, base - ch + 84, rank, 64 if rank == "#1" else 52,
                    rank_color, anchor="middle")
            + "</g>"
        )
    # Logo card on top of the #1 column
    logo = brands_dir / f"{chain}.png"
    ratio = _image_ratio(str(logo))
    lw, lh = 360, 150
    logo_w = min(lw - 60, (lh - 50) / ratio)
    ly = base - 390 - 30 - lh
    body.append(
        f'  <g class="in"{_anim("rc-drop", 0.6, 1.3)}>'
        f'<g{_loop("rc-float", 3.2, 2.0)}>'
        + _card(450 - lw / 2, ly, lw, lh, 26)
        + _image_centered(logo, 450, ly + lh / 2, logo_w)
        + f'<path d="M440 {ly + lh} l10 14 l10 -14" fill="{CARD}" />'
        + "</g></g>"
    )
    # small markers on the runner-up columns
    body.append(
        f'  <g{_anim("rc-fade", 0.4, 1.5, "linear")}>'
        f'<circle cx="230" cy="{base - 250 - 34}" r="9" fill="{AMBER}" />'
        f'<circle cx="670" cy="{base - 170 - 34}" r="9" fill="{CORAL}" />'
        "</g>"
    )

    name_px = _fit(chain_label, fonts.black, 84, INNER_W, -0.02)
    body.append(_rise(1.6, _text(
        LEFT, top + h + 110, chain_label, name_px, SLATE,
        extra=f' letter-spacing="{-0.02 * name_px:.2f}"',
    )))
    label = text.fill(text.top_chain_orders, orders=orders)
    pill_px = _fit(label, fonts.black, 44, INNER_W - 80)
    pill_w = _text_width(label, fonts.black, pill_px) + 90
    pill_h = 92
    py = top + h + 150
    body.append(_rise(1.8, (
        f'<rect x="{LEFT}" y="{py}" width="{pill_w:.1f}" height="{pill_h}" '
        f'rx="{pill_h / 2}" fill="{BLUE_TINT}" stroke="{BLUE}" '
        'stroke-width="2" />'
        + _text(LEFT + pill_w / 2, py + pill_h / 2 + 15, label, pill_px,
                BLUE, anchor="middle")
    )))
    return _svg(width, height, body, _DEFS, _css(fonts))


# ------------------------------------------------------------- image_5


_CONFETTI = (  # (kind, x, y, size, colour, rotation)
    ("bar", 150, 380, 54, BLUE, -18), ("dot", 260, 340, 12, AMBER, 0),
    ("ring", 360, 400, 20, TEAL, 0), ("bar", 520, 350, 40, CORAL, 24),
    ("dot", 620, 410, 10, BLUE, 0), ("ring", 720, 360, 16, AMBER, 0),
    ("bar", 790, 450, 46, TEAL, -30), ("dot", 120, 500, 9, CORAL, 0),
    ("bar", 300, 480, 30, AMBER, 40), ("dot", 700, 500, 12, TEAL, 0),
)


def _confetti_piece(kind: str, x: float, y: float, size: float, color: str,
                    rotation: float) -> str:
    if kind == "bar":
        return (
            f'<rect x="{x - 8}" y="{y - size / 2}" width="16" '
            f'height="{size}" rx="8" fill="{color}" '
            f'transform="rotate({rotation} {x} {y})" />'
        )
    if kind == "ring":
        return (
            f'<circle cx="{x}" cy="{y}" r="{size}" fill="none" '
            f'stroke="{color}" stroke-width="7" />'
        )
    return f'<circle cx="{x}" cy="{y}" r="{size}" fill="{color}" />'


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 5: the greeting card with chart-shape confetti, the new year
    in blue and a rising bar chart."""
    body = _background(icons_dir, text, 4, fonts)
    top, h = 250, 1150
    body.append(_rise(0.15, _card(LEFT, top, INNER_W, h, 36)))
    for i, piece in enumerate(_CONFETTI):
        body.append(
            f'  <g class="in"{_anim("rc-pop", 0.45, 0.4 + i * 0.07)}>'
            f'<g{_loop("rc-float", 2.6 + (i % 3) * 0.5, 1.4 + i * 0.2)}>'
            + _confetti_piece(*piece) + "</g></g>"
        )

    title = text.fill(text.outro_title)
    year = text.fill(text.next_year)
    wish = text.fill(text.outro_wish)
    title_px = _fit(title, fonts.black, 76, INNER_W - 100, -0.02)
    year_px = _fit(year, fonts.black, 280, INNER_W - 100, -0.05)
    wish_px = _fit(wish, fonts.semibold, 34, INNER_W - 100, min_size=24)
    body.append(_rise(0.7, _text(
        450, 650, title, title_px, SLATE, anchor="middle",
        extra=f' letter-spacing="{-0.02 * title_px:.2f}"',
    )))
    year_base = 680 + 0.74 * year_px
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.7, 0.9)}>'
        + _text(450, year_base, year, year_px, BLUE, anchor="middle",
                extra=f' letter-spacing="{-0.05 * year_px:.2f}"')
        + "</g>"
    )
    body.append(_rise(1.2, _text(450, year_base + 80, wish, wish_px, MUTED,
                                 600, "middle")))

    # Rising bar chart with a trend line
    chart_bottom = top + h - 70
    chart_left, n, bw = LEFT + 90, 7, 56
    step = (INNER_W - 180 - bw) / (n - 1)
    heights = [60 + k * 34 for k in range(n)]
    points = []
    body.append(
        f'  <g{_anim("rc-fade", 0.4, 1.3, "linear")}>'
        f'<path d="M{LEFT + 60} {chart_bottom} H{RIGHT - 60}" '
        f'stroke="{BORDER}" stroke-width="3" /></g>'
    )
    for k, bh in enumerate(heights):
        x = chart_left + k * step
        color = BLUE if k < n - 1 else AMBER
        body.append(
            f'  <rect class="bottom" x="{x:.1f}" y="{chart_bottom - bh}" '
            f'width="{bw}" height="{bh}" rx="12" fill="{color}" '
            f'opacity="{0.35 + 0.65 * k / (n - 1):.2f}"'
            f'{_anim("ig-bar", 0.5, 1.4 + k * 0.08)} />'
        )
        points.append((x + bw / 2, chart_bottom - bh - 26))
    path = " ".join(f"{x:.1f} {y:.1f}" for x, y in points)
    tx, ty = points[-1]
    body.append(
        f'  <polyline points="{path}" fill="none" stroke="{CORAL}" '
        'stroke-width="6" stroke-linecap="round" stroke-linejoin="round" '
        'pathLength="100" stroke-dasharray="100" stroke-dashoffset="100"'
        f'{_anim("rc-draw", 0.9, 2.0, "ease-out")} />'
    )
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.4, 2.8)}>'
        f'<circle cx="{tx:.1f}" cy="{ty:.1f}" r="13" fill="{CORAL}" />'
        f'<circle cx="{tx:.1f}" cy="{ty:.1f}" r="22" fill="none" '
        f'stroke="{CORAL}" stroke-width="3" opacity="0.4" /></g>'
    )
    # Closing logo card
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 2.2)}>'
        + _card(450 - 120, top + h + 26, 240, 76, 38)
        + _image_centered(icons_dir / "mwg_logo.png", 450, top + h + 64,
                          150)
        + "</g>"
    )
    return _svg(width, height, body, _DEFS, _css(fonts))
