# The 5 recap slides as "bento grids": every slide is a grid of rounded
# tiles of mixed sizes on warm grey, each tile holding one idea (a big
# number, a label, a small icon drawn in code, a logo, a progress bar).
# White tiles, soft blue / green / peach tints and one black tile.
#   image_1  cover: title tile, black year tile, "6 chuỗi" and "12 tháng"
#            tiles, start tile
#   image_2  order count, total spend (black), savings, average per order
#   image_3  title, "n/6 chuỗi MWG" with a 6-step bar, one tile per chain
#   image_4  title, logo tile with "#1", chain name, orders, trophy
#   image_5  greeting with the new year, wish, blossom, MWG, year -> year
# Same data, copy (SlideText) and builder signatures as wrapped_slides;
# recap_slides provides the shared helpers.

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

BG = "#f2f1ee"
WHITE = "#ffffff"
BLUE = "#dbe7ff"
GREEN = "#dcf5e6"
PEACH = "#ffe6d5"
BLACK = "#111111"
INK = "#111111"
MUTED = "#6b6b6b"
BLUE_D = "#2f5bd3"
GREEN_D = "#1a8a52"
PEACH_D = "#d9622b"
GOLD = "#ffcf5c"

SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
MARGIN = 48
GAP = 16
RADIUS = 36
GRID_TOP, GRID_BOTTOM = 150, 1552
HALF = (CANVAS_W - 2 * MARGIN - GAP) / 2  # 394
FULL = CANVAS_W - 2 * MARGIN  # 804
COL2 = MARGIN + HALF + GAP

_EXTRA_CSS = """
  @keyframes bt-shimmer {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.55; }
  }
  @keyframes bt-nudge {
    0%, 100% { transform: translateX(0); }
    50% { transform: translateX(8px); }
  }
  @keyframes bt-grow { from { transform: scaleX(0); } to { transform: none; } }
"""


# ------------------------------------------------------------------ helpers


def _css(fonts: PosterFonts) -> str:
    return _font_face_css(fonts, (600, 900)) + _EXTRA_CSS


def _rows(weights: Sequence[float]) -> list[tuple[float, float]]:
    """(y, height) of grid rows filling GRID_TOP..GRID_BOTTOM."""
    room = GRID_BOTTOM - GRID_TOP - GAP * (len(weights) - 1)
    total = sum(weights)
    rows, y = [], GRID_TOP
    for w in weights:
        h = room * w / total
        rows.append((y, h))
        y += h + GAP
    return rows


def _tile(x: float, y: float, w: float, h: float, fill: str, delay: float,
          inner: str = "", cls: str = "in", dashed: bool = False) -> str:
    """Rounded tile rising in, with its content."""
    if dashed:
        rect = (
            f'<rect x="{x + 1.5:.1f}" y="{y + 1.5:.1f}" width="{w - 3:.1f}" '
            f'height="{h - 3:.1f}" rx="{RADIUS - 1}" fill="none" '
            'stroke="#c9c6bf" stroke-width="3" stroke-dasharray="10 9" />'
        )
    else:
        rect = (
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" '
            f'height="{h:.1f}" rx="{RADIUS}" fill="{fill}" />'
        )
    return (
        f'  <g class="{cls}"{_anim("rc-rise", 0.55, delay)}>'
        f"{rect}{inner}</g>"
    )


def _label(x: float, y: float, value: str, color: str = MUTED,
           size: float = 26, anchor: str = "start") -> str:
    return _text(x, y, value, size, color, 600, anchor)


def _header(icons_dir: Path, text: SlideText, index: int,
            fonts: PosterFonts) -> str:
    """MWG logo left, "Recap 2026 · 0n/05" chip right."""
    chip = (
        f"Recap {text.fill(text.year)} · {index + 1:02d}/{SLIDE_COUNT:02d}"
    )
    chip_w = _text_width(chip, fonts.semibold, 24) + 44
    return (
        f'  <g{_anim("rc-fade", 0.5, 0.05, "linear")}>'
        + _image_centered(icons_dir / "mwg_logo.png", MARGIN + 70, 92, 140)
        + f'<rect x="{CANVAS_W - MARGIN - chip_w:.1f}" y="68" '
        f'width="{chip_w:.1f}" height="48" rx="24" fill="{WHITE}" />'
        + _text(CANVAS_W - MARGIN - chip_w / 2, 100, chip, 24, INK, 600,
                "middle")
        + "</g>"
    )


def _icon_disc(cx: float, cy: float, color: str, body: str,
               r: float = 34) -> str:
    """Small white disc holding a line icon drawn around (0, 0)."""
    return (
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{WHITE}" />'
        f'<g transform="translate({cx:.1f} {cy:.1f})" fill="none" '
        f'stroke="{color}" stroke-width="4" stroke-linecap="round" '
        f'stroke-linejoin="round">{body}</g>'
    )


ICON_BAG = (
    '<path d="M-14 -6 H14 L12 16 H-12 Z" />'
    '<path d="M-7 -6 V-10 a7 7 0 0 1 14 0 V-6" />'
)
ICON_CAL = (
    '<rect x="-15" y="-12" width="30" height="27" rx="5" />'
    '<path d="M-15 -3 H15 M-7 -17 V-8 M7 -17 V-8" />'
)
ICON_PCT = (
    '<path d="M-12 12 L12 -12" /><circle cx="-8" cy="-8" r="4" />'
    '<circle cx="8" cy="8" r="4" />'
)
ICON_WALLET = (
    '<rect x="-16" y="-11" width="32" height="24" rx="5" />'
    '<path d="M6 1 H16" />'
)
ICON_AVG = '<path d="M-14 10 L-5 0 L3 6 L14 -9" /><path d="M7 -9 H14 V-2" />'
ICON_TROPHY = (
    '<path d="M-11 -14 H11 V-2 a11 11 0 0 1 -22 0 Z" />'
    '<path d="M-11 -9 H-17 a6 6 0 0 0 6 9 M11 -9 H17 a6 6 0 0 1 -6 9" />'
    '<path d="M0 9 V15 M-8 16 H8" />'
)


def _check(cx: float, cy: float) -> str:
    return (
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="22" fill="{GREEN_D}" />'
        f'<path d="M{cx - 9:.1f} {cy + 1:.1f} l6 6 l12 -13" fill="none" '
        f'stroke="{WHITE}" stroke-width="4.5" stroke-linecap="round" '
        'stroke-linejoin="round" />'
    )


def _steps(x: float, y: float, w: float, filled: int, total: int,
           on: str, off: str, delay: float) -> str:
    """Segmented progress bar; the filled part shimmers gently."""
    gap = 8
    seg = (w - gap * (total - 1)) / total
    parts = []
    for i in range(total):
        sx = x + i * (seg + gap)
        lit = i < filled
        bar = (
            f'<rect x="{sx:.1f}" y="{y:.1f}" width="{seg:.1f}" height="14" '
            f'rx="7" fill="{on if lit else off}" />'
        )
        if lit:
            bar = (
                f'<g class="left"{_anim("bt-grow", 0.35, delay + i * 0.1)}>'
                f'<g{_loop("bt-shimmer", 2.4, delay + 1 + i * 0.2)}>{bar}'
                "</g></g>"
            )
        parts.append(bar)
    return "".join(parts)


def _value(x: float, y: float, value: str, color: str, fonts: PosterFonts,
           size: float, max_w: float, anchor: str = "start") -> str:
    px = _fit(value, fonts.black, size, max_w, -0.02)
    return _text(x, y, value, px, color, 900, anchor,
                 f' letter-spacing="{-0.02 * px:.2f}"')


# ------------------------------------------------------------- image_1


def build_cover_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 1: title tile, black year tile, two fact tiles, start
    tile."""
    body = [f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" fill="{BG}" />',
            _header(icons_dir, text, 0, fonts)]
    (y1, h1), (y2, h2), (y3, h3), (y4, h4) = _rows((2.6, 4.2, 2.6, 1.5))

    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.black, 88, FULL - 96) for line in lines)
    title = "".join(
        _text(MARGIN + 48, y1 + 60 + size * (0.8 + i * 1.05), line, size,
              INK, extra=f' letter-spacing="{-0.02 * size:.2f}"')
        for i, line in enumerate(lines)
    )
    body.append(_tile(MARGIN, y1, FULL, h1, WHITE, 0.15, title))

    year = text.fill(text.year)
    year_px = _fit(year, fonts.black, 340, FULL - 96, -0.04)
    body.append(_tile(
        MARGIN, y2, FULL, h2, BLACK, 0.3,
        _text(450, y2 + h2 / 2 + 0.36 * year_px, year, year_px, WHITE,
              anchor="middle",
              extra=f' letter-spacing="{-0.04 * year_px:.2f}"')
        + _label(MARGIN + 48, y2 + 70, f"MWG · {year}", "#9a9a9a", 24),
    ))

    unit = " ".join(p for p in (text.fill(text.network_unit),
                                text.fill(text.network_footer)) if p)
    body.append(_tile(
        MARGIN, y3, HALF, h3, BLUE, 0.45,
        _icon_disc(MARGIN + 74, y3 + 74, BLUE_D, ICON_BAG)
        + _text(MARGIN + 40, y3 + h3 - 70, str(len(CHAINS)), 110, BLUE_D)
        + (_label(MARGIN + 124, y3 + h3 - 76, unit, INK, 30)
           if unit else ""),
    ))
    body.append(_tile(
        COL2, y3, HALF, h3, PEACH, 0.55,
        _icon_disc(COL2 + 74, y3 + 74, PEACH_D, ICON_CAL)
        + _text(COL2 + 40, y3 + h3 - 70, "12", 110, PEACH_D)
        + _label(COL2 + 180, y3 + h3 - 76, "tháng", INK, 30),
    ))

    label = text.fill(text.cover_ribbon)
    arrow_cx = MARGIN + FULL - 48 - 40
    body.append(_tile(
        MARGIN, y4, FULL, h4, GREEN, 0.7,
        _text(MARGIN + 48, y4 + h4 / 2 + 12, label,
              _fit(label, fonts.black, 36, FULL - 220), INK,
              extra=' letter-spacing="2"')
        + f'<g{_loop("bt-nudge", 1.6, 1.6)}>'
        f'<circle cx="{arrow_cx}" cy="{y4 + h4 / 2:.1f}" r="40" '
        f'fill="{BLACK}" />'
        f'<path d="M{arrow_cx - 14} {y4 + h4 / 2:.1f} h28 m-12 -12 l12 12 '
        f'l-12 12" fill="none" stroke="{WHITE}" stroke-width="5" '
        'stroke-linecap="round" stroke-linejoin="round" /></g>',
    ))
    return _svg(width, height, body, css=_css(fonts))


# ------------------------------------------------------------- image_2


def build_spending_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    data: SpendingData,
    text: SlideText = SlideText(),
) -> str:
    """Slide 2: order count, total spend (black), savings and average per
    order tiles."""
    body = [f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" fill="{BG}" />',
            _header(icons_dir, text, 1, fonts)]
    (y1, h1), (y2, h2), (y3, h3) = _rows((4.6, 2.6, 3.4))

    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    count = format_count(data.order_count)
    count_px = _fit(count, fonts.black, 340, FULL - 96, -0.04)
    body.append(_tile(
        MARGIN, y1, FULL, h1, WHITE, 0.15,
        _label(MARGIN + 48, y1 + 84, title, MUTED, 38)
        + f'<g class="in"{_anim("rc-rise", 0.5, 0.45)}>'
        + _text(MARGIN + 40, y1 + 110 + 0.74 * count_px, count, count_px,
                BLUE_D, extra=f' letter-spacing="{-0.04 * count_px:.2f}"')
        + "</g>"
        + _text(MARGIN + 48,
                min(y1 + h1 - 56, y1 + 200 + 0.74 * count_px), subtitle,
                _fit(subtitle, fonts.black, 46, FULL - 96), INK),
    ))

    body.append(_tile(
        MARGIN, y2, FULL, h2, BLACK, 0.3,
        _icon_disc(MARGIN + 82, y2 + 82, BLACK, ICON_WALLET)
        + _label(MARGIN + 136, y2 + 92, text.fill(text.spend_label),
                 "#b5b5b5", 26)
        + _value(MARGIN + 48, y2 + h2 - 60, format_money(data.total_spend),
                 WHITE, fonts, 92, FULL - 96),
    ))

    average = (
        round(data.total_spend / data.order_count)
        if data.order_count else 0
    )
    for x, fill, color, icon, label, value, delay in (
        (MARGIN, GREEN, GREEN_D, ICON_PCT, text.fill(text.savings_label),
         format_money(data.savings), 0.45),
        (COL2, BLUE, BLUE_D, ICON_AVG, "TRUNG BÌNH / ĐƠN",
         format_money(average), 0.55),
    ):
        body.append(_tile(
            x, y3, HALF, h3, fill, delay,
            _icon_disc(x + 74, y3 + 74, color, icon)
            + _label(x + 40, y3 + h3 - 120, label, INK, 24)
            + _value(x + 40, y3 + h3 - 52, value, color, fonts, 60,
                     HALF - 80),
        ))
    return _svg(width, height, body, css=_css(fonts))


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
    """Slide 3: title tile, black "n/6" tile with a 6-step bar, one tile
    per chain (visited: white with a check; others dashed and grey)."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    body = [f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" fill="{BG}" />',
            _header(icons_dir, text, 2, fonts)]
    rows = _rows((2.2, 2.0, 2.3, 2.3, 2.3))
    (y1, h1), (y2, h2) = rows[:2]

    lines = text.lines(text.network_title)[:2]
    size = min(_fit(line, fonts.black, 64, FULL - 96) for line in lines)
    body.append(_tile(
        MARGIN, y1, FULL, h1, WHITE, 0.15,
        "".join(
            _text(MARGIN + 48, y1 + h1 / 2 - 6 + (i - 0.5 * (len(lines) - 1))
                  * size * 1.1 + 0.36 * size, line, size, INK,
                  extra=f' letter-spacing="{-0.02 * size:.2f}"')
            for i, line in enumerate(lines)
        ),
    ))

    count = f"{len(visited_set)}/{len(CHAINS)}"
    unit = " ".join(p for p in (text.fill(text.network_unit),
                                text.fill(text.network_footer)) if p)
    count_w = _text_width(count, fonts.black, 112, -3)
    body.append(_tile(
        MARGIN, y2, FULL, h2, BLACK, 0.3,
        _text(MARGIN + 44, y2 + h2 / 2 + 22, count, 112, WHITE,
              extra=' letter-spacing="-3"')
        + (_label(MARGIN + 64 + count_w, y2 + h2 / 2 + 12, unit, "#b5b5b5",
                  32) if unit else "")
        + _steps(MARGIN + FULL - 48 - 260, y2 + h2 / 2 - 7, 260,
                 len(visited_set), len(CHAINS), GOLD, "#333333", 0.8),
    ))

    for i, chain in enumerate(CHAINS):
        lit = chain in visited_set
        x = MARGIN if i % 2 == 0 else COL2
        y, h = rows[2 + i // 2]
        logo = brands_dir / f"{chain}.png"
        ratio = _image_ratio(str(logo))
        logo_w = min(HALF - 110, (h - 90) / ratio)
        state = "lit" if lit else "dim"
        if lit:
            inner = (
                _image_centered(logo, x + HALF / 2, y + h / 2, logo_w)
                + _check(x + HALF - 40, y + 40)
            )
        else:
            inner = _image_centered(
                logo, x + HALF / 2, y + h / 2, logo_w,
                ' filter="url(#grey)" opacity="0.35"',
            )
        body.append(_tile(x, y, HALF, h, WHITE, 0.5 + i * 0.08, inner,
                          cls=f"in station {state}-{chain}",
                          dashed=not lit))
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
    """Slide 4: title, logo tile with a "#1" badge, black name tile,
    orders tile and trophy tile."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    body = [f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" fill="{BG}" />',
            _header(icons_dir, text, 3, fonts)]
    (y1, h1), (y2, h2), (y3, h3), (y4, h4) = _rows((2.2, 4.2, 1.9, 2.6))

    lines = _wrap(text.fill(text.top_chain_title), fonts.black, 52,
                  FULL - 96)[:2]
    body.append(_tile(
        MARGIN, y1, FULL, h1, WHITE, 0.15,
        "".join(
            _text(MARGIN + 48, y1 + h1 / 2 + 18 + (i - 0.5 * (len(lines) - 1))
                  * 62, line, 52, INK, extra=' letter-spacing="-0.8"')
            for i, line in enumerate(lines)
        ),
    ))

    logo = brands_dir / f"{chain}.png"
    ratio = _image_ratio(str(logo))
    logo_w = min(FULL - 220, (h2 - 150) / ratio)
    body.append(_tile(
        MARGIN, y2, FULL, h2, PEACH, 0.3,
        f'<circle cx="{MARGIN + 92}" cy="{y2 + 92}" r="52" fill="{BLACK}" />'
        + _text(MARGIN + 92, y2 + 110, "#1", 50, WHITE, anchor="middle",
                extra=' letter-spacing="-1"')
        + f'<g class="in"{_anim("rc-pop", 0.6, 0.7)}>'
        + _image_centered(logo, 450, y2 + h2 / 2 + 20, logo_w)
        + "</g>",
    ))

    body.append(_tile(
        MARGIN, y3, FULL, h3, BLACK, 0.45,
        _value(450, y3 + h3 / 2 + 26, chain_label, WHITE, fonts, 76,
               FULL - 96, "middle"),
    ))

    label = text.fill(text.top_chain_orders, orders=orders)
    body.append(_tile(
        MARGIN, y4, HALF, h4, BLUE, 0.6,
        _icon_disc(MARGIN + 74, y4 + 74, BLUE_D, ICON_BAG)
        + _value(MARGIN + 40, y4 + h4 - 56, label, BLUE_D, fonts, 54,
                 HALF - 80),
    ))
    body.append(_tile(
        COL2, y4, HALF, h4, GREEN, 0.7,
        _icon_disc(COL2 + 74, y4 + 74, GREEN_D, ICON_TROPHY)
        + _text(COL2 + 40, y4 + h4 - 50, "#1", 120, GREEN_D,
                extra=' letter-spacing="-3"'),
    ))
    return _svg(width, height, body, css=_css(fonts))


# ------------------------------------------------------------- image_5


def _blossom(cx: float, cy: float, scale: float) -> str:
    petals = "".join(
        f'<ellipse cx="0" cy="-22" rx="15" ry="22" fill="{PEACH_D}" '
        f'transform="rotate({k * 72})" />'
        for k in range(5)
    )
    return (
        f'<g transform="translate({cx:.1f} {cy:.1f}) scale({scale})">'
        f'{petals}<circle r="10" fill="{GOLD}" /></g>'
    )


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 5: black greeting tile with the new year, wish tile, blossom
    and MWG tiles, "2026 → 2027" tile."""
    body = [f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" fill="{BG}" />',
            _header(icons_dir, text, 4, fonts)]
    (y1, h1), (y2, h2), (y3, h3), (y4, h4) = _rows((5.0, 1.6, 2.6, 1.6))

    title = text.fill(text.outro_title)
    year = text.fill(text.next_year)
    title_px = _fit(title, fonts.black, 70, FULL - 96, -0.02)
    year_px = _fit(year, fonts.black, 300, FULL - 96, -0.04)
    body.append(_tile(
        MARGIN, y1, FULL, h1, BLACK, 0.15,
        _text(450, y1 + 70 + 0.75 * title_px, title, title_px, WHITE,
              anchor="middle",
              extra=f' letter-spacing="{-0.02 * title_px:.2f}"')
        + f'<g class="in"{_anim("rc-pop", 0.7, 0.5)}>'
        + _text(450, y1 + h1 - 70, year, year_px, GOLD, anchor="middle",
                extra=f' letter-spacing="{-0.04 * year_px:.2f}"')
        + "</g>",
    ))

    wish = text.fill(text.outro_wish)
    body.append(_tile(
        MARGIN, y2, FULL, h2, WHITE, 0.3,
        _text(450, y2 + h2 / 2 + 12,
              wish, _fit(wish, fonts.semibold, 34, FULL - 80, min_size=24),
              INK, 600, "middle"),
    ))

    body.append(_tile(
        MARGIN, y3, HALF, h3, PEACH, 0.45,
        f'<g{_loop("rc-float", 3.2, 1.4)}>'
        + _blossom(MARGIN + HALF / 2 - 50, y3 + h3 / 2 + 20, 1.6)
        + _blossom(MARGIN + HALF / 2 + 70, y3 + h3 / 2 - 40, 1.0)
        + "</g>",
    ))
    body.append(_tile(
        COL2, y3, HALF, h3, WHITE, 0.55,
        _image_centered(icons_dir / "mwg_logo.png", COL2 + HALF / 2,
                        y3 + h3 / 2, HALF - 110),
    ))

    from_year = text.fill(text.year)
    body.append(_tile(
        MARGIN, y4, FULL, h4, GREEN, 0.7,
        _text(450, y4 + h4 / 2 + 22, f"{from_year} → {year}", 64, GREEN_D,
              anchor="middle", extra=' letter-spacing="-1"'),
    ))
    return _svg(width, height, body, css=_css(fonts))
