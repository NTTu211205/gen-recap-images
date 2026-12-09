# The 5 recap slides in a flat, minimal style: cream / sky blue / sun yellow
# / ink, plain geometric shapes (circles, half circles, arcs, stripes), no
# 3D artwork. Every slide carries the same chrome: 5 story progress bars and
# the MWG logo pill.
#   image_1  cover: geometric composition, "Cùng MWG nhìn lại", the year and
#            a "BẮT ĐẦU NÀO" button
#   image_2  the order count, then savings and total spend on a white panel
#   image_3  a 6-segment ring "n/6 chuỗi" and the 6 chain logos, the ones the
#            customer bought at checked
#   image_4  the most bought chain: logo card in a spotlight, "#1" badge,
#            name and order count
#   image_5  the Tết greeting with a flat apricot blossom branch and fireworks
# Same data, copy (SlideText) and builder signatures as recap_slides, which
# also provides the shared helpers.

from __future__ import annotations

import math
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

CREAM = "#f7f3ea"
INK = "#101935"
SKY = "#2f5bea"
SUN = "#ffc928"
CORAL = "#ff6b57"
MINT = "#1f9e70"
WHITE = "#ffffff"
BRANCH = "#c98a5e"

# Icons the slides need from background/icons (brand logos come from
# background/brands).
SLIDE_ICONS = ("mwg_logo.png",)

MARGIN = 48
SLIDE_COUNT = 5
# Story progress bars: top y, height, gap
PROGRESS = (52, 6, 10)
# MWG logo pill: x, y, w, h
LOGO_PILL = (48, 86, 176, 64)

# image_3: ring centre / radius / stroke; chain cards grid
RING = (450, 660, 170, 44)
RING_GAP_DEG = 4
CARD_W, CARD_H, CARD_GAP = 392, 150, 20
CARD_TOP = 930

_EXTRA_CSS = """
  @keyframes mn-spin { to { transform: rotate(360deg); } }
  @keyframes mn-nudge {
    0%, 100% { transform: translateX(0); }
    50% { transform: translateX(8px); }
  }
  @keyframes mn-grow { from { transform: scaleX(0); } to { transform: none; } }
  @keyframes mn-burst {
    0% { opacity: 0; transform: scale(0.2); }
    35% { opacity: 1; }
    80% { opacity: 1; transform: scale(1); }
    100% { opacity: 0; transform: scale(1.1); }
  }
  @keyframes mn-sway {
    0%, 100% { transform: rotate(-4deg); }
    50% { transform: rotate(4deg); }
  }
  .spin { transform-box: fill-box; transform-origin: center; }
"""


# ------------------------------------------------------------------ chrome


def _sparkle(cx: float, cy: float, r: float, fill: str, extra: str = ""
             ) -> str:
    """Flat 4-point sparkle."""
    k = r * 0.18
    return (
        f'<path d="M{cx:g} {cy - r:g} Q{cx + k:g} {cy - k:g} {cx + r:g} '
        f'{cy:g} Q{cx + k:g} {cy + k:g} {cx:g} {cy + r:g} Q{cx - k:g} '
        f'{cy + k:g} {cx - r:g} {cy:g} Q{cx - k:g} {cy - k:g} {cx:g} '
        f'{cy - r:g} Z" fill="{fill}"{extra} />'
    )


def _chrome(index: int, dark: bool, icons_dir: Path, label: str,
            fonts: PosterFonts) -> list[str]:
    """Progress bars (slide `index` of 5), the MWG logo pill and a small
    label on the right."""
    top, bar_h, gap = PROGRESS
    bar_w = (CANVAS_W - 2 * MARGIN - gap * (SLIDE_COUNT - 1)) / SLIDE_COUNT
    on = WHITE if dark else INK
    off = "rgba(255,255,255,0.28)" if dark else "rgba(16,25,53,0.14)"
    body = []
    for i in range(SLIDE_COUNT):
        x = MARGIN + i * (bar_w + gap)
        body.append(
            f'  <rect x="{x:.1f}" y="{top}" width="{bar_w:.1f}" '
            f'height="{bar_h}" rx="{bar_h / 2}" fill="{off}" />'
        )
        if i <= index:
            grow = (
                _anim("mn-grow", 1.2, 0.1, "linear") if i == index else ""
            )
            body.append(
                f'  <rect class="left" x="{x:.1f}" y="{top}" '
                f'width="{bar_w:.1f}" height="{bar_h}" rx="{bar_h / 2}" '
                f'fill="{on}"{grow} />'
            )
    x, y, w, h = LOGO_PILL
    pill = INK if not dark else "rgba(255,255,255,0.1)"
    body.append(
        f'  <g class="in"{_anim("rc-fade", 0.5, 0.1, "linear")}>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h / 2}" '
        f'fill="{pill}" />'
        + _image_centered(icons_dir / "mwg_logo.png", x + w / 2, y + h / 2,
                          124)
        + _text(CANVAS_W - MARGIN, y + h / 2 + 9, label, 24, on, 600,
                "end", ' letter-spacing="3"')
        + "</g>"
    )
    return body


def _recap_label(text: SlideText) -> str:
    return f"RECAP {text.fill(text.year)}"


def _css(fonts: PosterFonts, weights: tuple[int, ...]) -> str:
    return _font_face_css(fonts, weights) + _EXTRA_CSS


def _check(cx: float, cy: float, r: float = 20) -> str:
    return (
        f'<circle cx="{cx:g}" cy="{cy:g}" r="{r:g}" fill="{MINT}" />'
        f'<path d="M{cx - r * 0.4:.1f} {cy + r * 0.02:.1f} '
        f'l{r * 0.3:.1f} {r * 0.3:.1f} l{r * 0.55:.1f} {-r * 0.6:.1f}" '
        f'fill="none" stroke="{WHITE}" stroke-width="{r * 0.22:.1f}" '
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
    """Slide 1: cream cover, sun / half moon / stripes composition, the
    title, the year and the start button."""
    body = [f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
            f'fill="{CREAM}" />']
    body += _chrome(0, False, icons_dir, _recap_label(text), fonts)

    # Composition
    body += [
        f'  <g class="in"{_anim("rc-pop", 0.8, 0.2)}>'
        f'<circle cx="590" cy="470" r="250" fill="{SUN}" /></g>',
        f'  <g class="in"{_anim("rc-fade", 0.6, 0.6, "linear")}>'
        f'<g class="spin"{_loop("mn-spin", 40, 0, "linear")}>'
        f'<circle cx="590" cy="470" r="292" fill="none" stroke="{INK}" '
        'stroke-width="6" stroke-linecap="round" stroke-dasharray="1 22" />'
        "</g></g>",
        f'  <g class="in"{_anim("rc-rise", 0.7, 0.4)}>'
        f'<path d="M60 760 A190 190 0 0 1 440 760 Z" fill="{SKY}" /></g>',
        f'  <g class="in"{_anim("rc-pop", 0.5, 0.65)}>'
        f'<circle cx="170" cy="330" r="62" fill="{CORAL}" /></g>',
    ]
    for i in range(5):
        y = 772 + i * 20
        body.append(
            f'  <path class="left" d="M690 {y} H{840 - i * 22}" '
            f'stroke="{INK}" stroke-width="9" stroke-linecap="round"'
            f'{_anim("mn-grow", 0.45, 0.8 + i * 0.07)} />'
        )
    body += [
        f'  <g class="in"{_anim("rc-pop", 0.5, 1.0)}>'
        + _sparkle(118, 560, 34, INK) + "</g>",
        f'  <g class="in"{_anim("rc-pop", 0.5, 1.1)}>'
        + _sparkle(812, 214, 26, CORAL) + "</g>",
    ]

    # Title, then the year
    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.black, 92, CANVAS_W - 2 * MARGIN)
               for line in lines)
    for i, line in enumerate(lines):
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.55, 0.9 + i * 0.12)}>'
            + _text(MARGIN, 925 + i * size * 1.06, line, size, INK,
                    extra=f' letter-spacing="{-0.02 * size:.2f}"')
            + "</g>"
        )
    year = text.fill(text.year)
    year_px = _fit(year, fonts.black, 280, CANVAS_W - 2 * MARGIN, -0.04)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.7, 1.2)}>'
        + _text(MARGIN - 6, 1316, year, year_px, SKY,
                extra=f' letter-spacing="{-0.04 * year_px:.2f}"')
        + "</g>"
    )

    # Start button
    label = text.fill(text.cover_ribbon)
    label_px = 34
    tracking = 2.0
    label_w = _text_width(label, fonts.black, label_px, tracking)
    btn_h = 96
    arrow_cx = MARGIN + 44 + label_w + 30 + 34
    btn_w = arrow_cx + 34 + 14 - MARGIN
    by = 1390
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.6)}>'
        f'<rect x="{MARGIN}" y="{by}" width="{btn_w:.1f}" height="{btn_h}" '
        f'rx="{btn_h / 2}" fill="{INK}" />'
        + _text(MARGIN + 44, by + btn_h / 2 + 12, label, label_px, WHITE,
                extra=f' letter-spacing="{tracking:g}"')
        + f'<g{_loop("mn-nudge", 1.4, 2.2)}>'
        f'<circle cx="{arrow_cx:.1f}" cy="{by + btn_h / 2}" '
        f'r="34" fill="{SUN}" />'
        f'<path d="M{arrow_cx - 14:.1f} {by + btn_h / 2} h26 '
        f'm-11 -12 l12 12 l-12 12" fill="none" stroke="{INK}" '
        'stroke-width="6" stroke-linecap="round" stroke-linejoin="round" />'
        "</g></g>"
    )
    return _svg(width, height, body, css=_css(fonts, (600, 900)))


# ------------------------------------------------------------- image_2


def _stat_row(y: float, color: str, glyph: str, label: str, value: str,
              value_color: str, fonts: PosterFonts, delay: float) -> str:
    """One row of the white panel: coloured disc with a glyph, a small
    label and the amount."""
    x = MARGIN + 40
    value_px = _fit(value, fonts.black, 76, CANVAS_W - 2 * MARGIN - 200,
                    -0.02)
    return (
        f'  <g class="in"{_anim("rc-rise", 0.55, delay)}>'
        f'<circle cx="{x + 44}" cy="{y}" r="44" fill="{color}" />'
        + _text(x + 44, y + 16, glyph, 44, WHITE, anchor="middle")
        + _text(x + 120, y - 30, label, 24, "rgba(16,25,53,0.6)", 600,
                extra=' letter-spacing="3"')
        + _text(x + 116, y + 46, value, value_px, value_color,
                extra=f' letter-spacing="{-0.02 * value_px:.2f}"')
        + "</g>"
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
    """Slide 2: the order count big on blue, savings and total spend on a
    white panel."""
    body = [f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
            f'fill="{SKY}" />']
    # background shapes: sun quarter bottom left, coral dot, rings top right
    body += [
        f'  <g class="in"{_anim("rc-pop", 0.8, 0.3)}>'
        f'<circle cx="790" cy="330" r="150" fill="none" '
        'stroke="rgba(255,255,255,0.16)" stroke-width="36" /></g>',
        f'  <g class="in"{_anim("rc-pop", 0.6, 0.5)}>'
        f'<circle cx="790" cy="330" r="46" fill="{CORAL}" /></g>',
        f'  <g class="in"{_anim("rc-rise", 0.8, 0.9)}>'
        f'<path d="M0 1320 A280 280 0 0 1 280 1600 H0 Z" fill="{SUN}" />'
        "</g>",
    ]
    body += _chrome(1, True, icons_dir, _recap_label(text), fonts)

    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    count = format_count(data.order_count)
    count_px = _fit(count, fonts.black, 290, CANVAS_W - 2 * MARGIN, -0.04)
    body += [
        f'  <g class="in"{_anim("rc-rise", 0.5, 0.25)}>'
        + _text(MARGIN, 300, title, _fit(title, fonts.semibold, 46, 560),
                WHITE, 600)
        + "</g>",
        f'  <g class="in"{_anim("rc-pop", 0.6, 0.45)}>'
        + _text(MARGIN - 8, 300 + 0.86 * count_px, count, count_px, SUN,
                extra=f' letter-spacing="{-0.04 * count_px:.2f}"')
        + "</g>",
        f'  <g class="in"{_anim("rc-rise", 0.5, 0.7)}>'
        + _text(MARGIN, 300 + 0.86 * count_px + 86, subtitle,
                _fit(subtitle, fonts.black, 58, CANVAS_W - 2 * MARGIN),
                WHITE, extra=' letter-spacing="-0.8"')
        + "</g>",
    ]

    # White panel with the two amounts
    px, py, pw, ph = MARGIN, 860, CANVAS_W - 2 * MARGIN, 470
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.6, 1.0)}>'
        f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="40" '
        f'fill="{WHITE}" /></g>'
    )
    body.append(_stat_row(
        py + 125, MINT, "%", text.fill(text.savings_label),
        format_money(data.savings), MINT, fonts, 1.25,
    ))
    body.append(
        f'  <path class="left" d="M{px + 40} {py + ph / 2} H{px + pw - 40}" '
        'stroke="rgba(16,25,53,0.12)" stroke-width="3" '
        'stroke-dasharray="2 12" stroke-linecap="round"'
        f'{_anim("mn-grow", 0.6, 1.4)} />'
    )
    body.append(_stat_row(
        py + ph - 115, CORAL, "đ", text.fill(text.spend_label),
        format_money(data.total_spend), INK, fonts, 1.5,
    ))
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.5, 1.9)}>'
        + _sparkle(800, 1440, 30, WHITE) + "</g>"
    )
    return _svg(width, height, body, css=_css(fonts, (600, 900)))


# ------------------------------------------------------------- image_3


def _arc(cx: float, cy: float, r: float, start: float, end: float) -> str:
    """Clockwise arc path between two angles (degrees, 0 = up)."""
    def point(deg: float) -> tuple[float, float]:
        rad = math.radians(deg - 90)
        return cx + r * math.cos(rad), cy + r * math.sin(rad)
    (x0, y0), (x1, y1) = point(start), point(end)
    large = 1 if end - start > 180 else 0
    return f"M{x0:.1f} {y0:.1f} A{r} {r} 0 {large} 1 {x1:.1f} {y1:.1f}"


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
    """Slide 3: a 6-segment ring (one segment per chain, the visited ones
    filled) around "n/6", and the 6 chain logo cards."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    body = [f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
            f'fill="{CREAM}" />']
    body += _chrome(2, False, icons_dir, _recap_label(text), fonts)

    for i, line in enumerate(text.lines(text.network_title)[:2]):
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.5, 0.25 + i * 0.1)}>'
            + _text(MARGIN, 262 + i * 76, line,
                    _fit(line, fonts.black, 68, CANVAS_W - 2 * MARGIN), INK,
                    extra=' letter-spacing="-1.2"')
            + "</g>"
        )

    # Ring: visited chains first, so the filled part reads as one sweep
    cx, cy, r, stroke = RING
    ordered = [c for c in CHAINS if c in visited_set] + [
        c for c in CHAINS if c not in visited_set
    ]
    step = 360 / len(CHAINS)
    for i, chain in enumerate(ordered):
        lit = chain in visited_set
        path = _arc(cx, cy, r, i * step + RING_GAP_DEG / 2,
                    (i + 1) * step - RING_GAP_DEG / 2)
        if lit:
            body.append(
                f'  <path d="{path}" fill="none" stroke="{SKY}" '
                f'stroke-width="{stroke}" pathLength="100" '
                'stroke-dasharray="100" stroke-dashoffset="100"'
                f'{_anim("rc-draw", 0.35, 0.7 + i * 0.22, "ease-out")} />'
            )
        else:
            body.append(
                f'  <path d="{path}" fill="none" stroke="rgba(16,25,53,0.1)" '
                f'stroke-width="{stroke}"'
                f'{_anim("rc-fade", 0.4, 0.5, "linear")} />'
            )
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.6, 0.5)}>'
        + _sparkle(cx + r + 30, cy - r + 10, 26, CORAL)
        + "</g>"
    )
    count = f"{len(visited_set)}/{len(CHAINS)}"
    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.6, 0.6)}>'
        + _text(cx, cy + (22 if unit else 38), count, 108, INK,
                anchor="middle", extra=' letter-spacing="-3"')
        + (_text(cx, cy + 72, unit, _fit(unit, fonts.semibold, 32, 2 * r - 80),
                 "rgba(16,25,53,0.6)", 600, "middle") if unit else "")
        + "</g>"
    )

    # Chain cards, 2 columns x 3 rows
    for i, chain in enumerate(CHAINS):
        lit = chain in visited_set
        col, row = i % 2, i // 2
        x = MARGIN + col * (CARD_W + (CANVAS_W - 2 * MARGIN - 2 * CARD_W))
        y = CARD_TOP + row * (CARD_H + CARD_GAP)
        logo = brands_dir / f"{chain}.png"
        ratio = _image_ratio(str(logo))
        logo_w = min(CARD_W - 90, (CARD_H - 54) / ratio)
        state = "lit" if lit else "dim"
        if lit:
            card = (
                f'<rect x="{x}" y="{y}" width="{CARD_W}" height="{CARD_H}" '
                f'rx="28" fill="{WHITE}" />'
                + _image_centered(logo, x + CARD_W / 2, y + CARD_H / 2,
                                  logo_w)
                + _check(x + CARD_W - 22, y + 22, 20)
            )
        else:
            card = (
                f'<rect x="{x + 1.5}" y="{y + 1.5}" width="{CARD_W - 3}" '
                f'height="{CARD_H - 3}" rx="27" fill="none" '
                'stroke="rgba(16,25,53,0.22)" stroke-width="3" '
                'stroke-dasharray="10 9" />'
                + _image_centered(logo, x + CARD_W / 2, y + CARD_H / 2,
                                  logo_w,
                                  ' filter="url(#grey)" opacity="0.35"')
            )
        body.append(
            f'  <g class="in station {state}-{chain}"'
            f'{_anim("rc-rise", 0.5, 1.2 + i * 0.1)}>{card}</g>'
        )
    defs = (
        '    <filter id="grey"><feColorMatrix type="matrix" values="'
        '.2 .5 .1 0 0  .2 .5 .1 0 0  .2 .5 .1 0 0  0 0 0 1 0" />'
        "</filter>"
    )
    return _svg(width, height, body, defs, _css(fonts, (600, 900)))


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
    """Slide 4: on sun yellow, the chain's logo card in a spotlight of
    rings with a "#1" badge, its name and the order count."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    body = [f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
            f'fill="{SUN}" />']
    body += _chrome(3, False, icons_dir, _recap_label(text), fonts)

    title_lines = _wrap(text.fill(text.top_chain_title), fonts.black, 54,
                        CANVAS_W - 2 * MARGIN)[:2]
    for i, line in enumerate(title_lines):
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.5, 0.25 + i * 0.1)}>'
            + _text(MARGIN, 262 + i * 68, line, 54, INK,
                    extra=' letter-spacing="-0.8"')
            + "</g>"
        )

    # Spotlight rings
    cx, cy = 450, 770
    for i, (r, fill) in enumerate((
        (330, "rgba(255,255,255,0.22)"), (250, "rgba(255,255,255,0.3)"),
        (170, "rgba(255,255,255,0.45)"),
    )):
        body.append(
            f'  <g class="in"{_anim("rc-pop", 0.7, 0.35 + i * 0.12)}>'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" /></g>'
        )

    # Logo card, floating
    w, h = 540, 230
    logo = brands_dir / f"{chain}.png"
    ratio = _image_ratio(str(logo))
    logo_w = min(w - 110, (h - 90) / ratio)
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.7, 0.8)}>'
        f'<g{_loop("rc-float", 3.4, 1.6)}>'
        f'<rect x="{cx - w / 2 + 10}" y="{cy - h / 2 + 14}" width="{w}" '
        f'height="{h}" rx="36" fill="{INK}" />'
        f'<rect x="{cx - w / 2}" y="{cy - h / 2}" width="{w}" height="{h}" '
        f'rx="36" fill="{WHITE}" />'
        + _image_centered(logo, cx, cy, logo_w)
        + "</g></g>"
    )
    # "#1" badge on the card corner
    bx, by = cx + w / 2 - 20, cy - h / 2 - 10
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.5, 1.3)}>'
        f'<circle cx="{bx}" cy="{by}" r="66" fill="{CORAL}" />'
        + _text(bx, by + 20, "#1", 58, WHITE, anchor="middle",
                extra=' letter-spacing="-1"')
        + "</g>"
    )
    body += [
        f'  <g class="in"{_anim("rc-pop", 0.5, 1.5)}>'
        + _sparkle(150, 560, 30, INK) + "</g>",
        f'  <g class="in"{_anim("rc-pop", 0.5, 1.6)}>'
        + _sparkle(760, 1000, 22, WHITE) + "</g>",
    ]

    name_px = _fit(chain_label, fonts.black, 92, CANVAS_W - 2 * MARGIN,
                   -0.02)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.55, 1.6)}>'
        + _text(cx, 1170, chain_label, name_px, INK, anchor="middle",
                extra=f' letter-spacing="{-0.02 * name_px:.2f}"')
        + "</g>"
    )
    label = text.fill(text.top_chain_orders, orders=orders)
    pill_px = _fit(label, fonts.black, 44, 680)
    pill_w = _text_width(label, fonts.black, pill_px) + 96
    pill_h = 96
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.85)}>'
        f'<rect x="{cx - pill_w / 2:.1f}" y="1232" width="{pill_w:.1f}" '
        f'height="{pill_h}" rx="{pill_h / 2}" fill="{INK}" />'
        + _text(cx, 1232 + pill_h / 2 + 15, label, pill_px, SUN,
                anchor="middle")
        + "</g>"
    )
    # Zigzag across the bottom
    zig = " ".join(
        f"{x} {1470 if k % 2 == 0 else 1430}"
        for k, x in enumerate(range(-20, CANVAS_W + 60, 40))
    )
    body.append(
        f'  <polyline points="{zig}" fill="none" stroke="{INK}" '
        'stroke-width="8" stroke-linejoin="round" stroke-linecap="round" '
        'pathLength="100" stroke-dasharray="100" stroke-dashoffset="100"'
        f'{_anim("rc-draw", 1.0, 2.0, "ease-in-out")} />'
    )
    return _svg(width, height, body, css=_css(fonts, (600, 900)))


# ------------------------------------------------------------- image_5


def _blossom(x: float, y: float, scale: float, delay: float) -> str:
    """Flat 5-petal apricot blossom (hoa mai)."""
    petals = "".join(
        f'<ellipse cx="0" cy="-17" rx="12" ry="17" fill="{SUN}" '
        f'transform="rotate({k * 72})" />'
        for k in range(5)
    )
    return (
        f'  <g transform="translate({x} {y}) scale({scale})">'
        f'<g class="in"{_anim("rc-pop", 0.5, delay)}>'
        f'<g class="spin"{_loop("mn-sway", 4.0, delay + 0.6)}>'
        f'{petals}<circle r="8" fill="{CORAL}" />'
        f'<circle r="3" fill="{SUN}" /></g></g></g>'
    )


def _burst(x: float, y: float, r: float, color: str, delay: float,
           period: float) -> str:
    """Flat firework: 12 rays and dots, bursting on a loop."""
    rays = []
    for k in range(12):
        a = math.radians(k * 30)
        x0, y0 = math.cos(a) * r * 0.35, math.sin(a) * r * 0.35
        x1, y1 = math.cos(a) * r * 0.8, math.sin(a) * r * 0.8
        rays.append(
            f'<path d="M{x0:.1f} {y0:.1f} L{x1:.1f} {y1:.1f}" '
            f'stroke="{color}" stroke-width="7" stroke-linecap="round" />'
            f'<circle cx="{math.cos(a) * r:.1f}" cy="{math.sin(a) * r:.1f}" '
            f'r="5" fill="{color}" />'
        )
    return (
        f'  <g transform="translate({x} {y})"><g class="in"'
        f'{_loop("mn-burst", period, delay, "ease-out")}>'
        + "".join(rays) + "</g></g>"
    )


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 5: ink night, an apricot blossom branch, fireworks and the
    greeting."""
    body = [f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
            f'fill="{INK}" />']
    body += _chrome(4, True, icons_dir, _recap_label(text), fonts)

    # Big soft moon behind the branch
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.9, 0.2)}>'
        f'<circle cx="560" cy="520" r="230" fill="{SKY}" /></g>'
    )
    # Branch from the top right corner
    branch = (
        "M940 190 C820 260 700 330 560 420 C470 478 380 520 260 560",
        "M700 330 C690 260 650 220 600 200",
        "M560 420 C580 500 560 570 520 640",
        "M410 500 C360 450 330 420 300 360",
    )
    for i, d in enumerate(branch):
        body.append(
            f'  <path d="{d}" fill="none" stroke="{BRANCH}" '
            f'stroke-width="{12 if i == 0 else 8}" stroke-linecap="round" '
            'pathLength="100" stroke-dasharray="100" '
            'stroke-dashoffset="100"'
            f'{_anim("rc-draw", 0.9, 0.4 + i * 0.25, "ease-out")} />'
        )
    for i, (x, y, s) in enumerate((
        (820, 262, 1.3), (640, 372, 1.6), (600, 200, 1.1), (470, 468, 1.3),
        (520, 640, 1.4), (300, 360, 1.2), (262, 560, 1.5), (744, 300, 0.8),
        (548, 540, 0.9), (360, 438, 0.8),
    )):
        body.append(_blossom(x, y, s, 0.9 + i * 0.12))
    body += [
        _burst(170, 300, 90, CORAL, 0.6, 2.6),
        _burst(760, 700, 70, SUN, 1.4, 2.6),
        _burst(150, 760, 56, WHITE, 2.0, 2.6),
    ]

    title = text.fill(text.outro_title)
    year = text.fill(text.next_year)
    wish = text.fill(text.outro_wish)
    title_px = _fit(title, fonts.black, 78, CANVAS_W - 2 * MARGIN, -0.02)
    year_px = _fit(year, fonts.black, 270, CANVAS_W - 2 * MARGIN, -0.04)
    wish_px = _fit(wish, fonts.medium, 34, CANVAS_W - 2 * MARGIN, min_size=28)
    wish_lines = _wrap(wish, fonts.medium, wish_px, CANVAS_W - 2 * MARGIN)
    body += [
        f'  <g class="in"{_anim("rc-rise", 0.55, 1.2)}>'
        + _text(450, 980, title, title_px, WHITE, anchor="middle",
                extra=f' letter-spacing="{-0.02 * title_px:.2f}"')
        + "</g>",
        f'  <g class="in"{_anim("rc-pop", 0.7, 1.4)}>'
        + _text(450, 1215, year, year_px, SUN, anchor="middle",
                extra=f' letter-spacing="{-0.04 * year_px:.2f}"')
        + "</g>",
    ]
    for i, line in enumerate(wish_lines[:2]):
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.5, 1.7 + i * 0.1)}>'
            + _text(450, 1300 + i * 48, line, wish_px,
                    "rgba(255,255,255,0.78)", 500, "middle")
            + "</g>"
        )
    # Closing logo pill
    pw, ph = 236, 84
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 2.0)}>'
        f'<rect x="{450 - pw / 2}" y="1420" width="{pw}" height="{ph}" '
        f'rx="{ph / 2}" fill="{WHITE}" />'
        f'<rect x="{450 - pw / 2 + 6}" y="1426" width="{pw - 12}" '
        f'height="{ph - 12}" rx="{(ph - 12) / 2}" fill="{INK}" />'
        + _image_centered(icons_dir / "mwg_logo.png", 450, 1420 + ph / 2,
                          168)
        + "</g>"
    )
    return _svg(width, height, body, css=_css(fonts, (500, 600, 900)))
