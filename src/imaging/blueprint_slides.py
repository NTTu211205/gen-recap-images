# The 5 recap slides as technical blueprint drawings: cyanotype blue paper
# with a fine white grid, white line work, dimension lines with arrowheads,
# construction circles, callout leaders, white "spec cards" pinned to the
# sheet and a title block in the bottom right corner. No 3D artwork.
#   image_1  cover: a line drawing of an MWG store front with dimensions,
#            "Cùng MWG nhìn lại", the year and a "BẮT ĐẦU NÀO →" button
#   image_2  the order count with a dimension line, savings and total spend
#            in a parts table, a line drawing of a shopping cart
#   image_3  "n/6 chuỗi MWG" and the 6 chain logos on spec cards, the visited
#            ones pinned and checked, the rest dashed
#   image_4  the most bought chain: logo card on crosshairs with a "#1"
#            callout, name and order count
#   image_5  a compass-drawn firework, the greeting and the new year
# Same data, copy (SlideText) and builder signatures as wrapped_slides;
# recap_slides provides the shared helpers.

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

BG = "#0b4f8a"
WHITE = "#ffffff"
CYAN = "#9fe3ff"
YELLOW = "#ffd84d"
FAINT = "rgba(255,255,255,0.55)"

SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
MARGIN = 72
# Title block, bottom right: x, y, w, h
TITLE_BLOCK = (556, 1436, 320, 140)

# image_3 spec cards
CARD_W, CARD_H = 360, 150
CARD_X = (72, 468)
CARD_Y = (620, 810, 1000)

_EXTRA_CSS = """
  @keyframes bp-spin { to { transform: rotate(360deg); } }
  @keyframes bp-spin-rev { to { transform: rotate(-360deg); } }
  @keyframes bp-blink {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.35; }
  }
  @keyframes bp-pulse {
    0%, 100% { transform: scale(1); opacity: 0.9; }
    50% { transform: scale(1.06); opacity: 1; }
  }
  @keyframes bp-badge-pop {
    0% { opacity: 0; transform: scale(0); }
    68% { opacity: 1; transform: scale(1.22); }
    100% { opacity: 1; transform: scale(1); }
  }
  @keyframes bp-slot {
    0%, 100% { opacity: 0; }
    0.5%, 99.5% { opacity: 1; }
  }
  @keyframes bp-hold {
    0% { opacity: 0; }
    100% { opacity: 1; }
  }
  .spin { transform-box: fill-box; transform-origin: center; }
"""


# ------------------------------------------------------------------ helpers


def _css(fonts: PosterFonts, weights: tuple[int, ...]) -> str:
    return _font_face_css(fonts, weights) + _EXTRA_CSS


def _defs(extra: str = "") -> str:
    """Grid patterns, luminous cyan glow filter and arrowhead marker."""
    return (
        '    <pattern id="grid-minor" width="20" height="20" '
        'patternUnits="userSpaceOnUse"><path d="M20 0 H0 V20" fill="none" '
        'stroke="rgba(255,255,255,0.08)" stroke-width="1" /></pattern>\n'
        '    <pattern id="grid-major" width="100" height="100" '
        'patternUnits="userSpaceOnUse"><path d="M100 0 H0 V100" '
        'fill="none" stroke="rgba(255,255,255,0.18)" stroke-width="1.5" />'
        "</pattern>\n"
        '    <radialGradient id="bp-vignette" cx="50%" cy="42%" r="72%">'
        '<stop offset="0%" stop-color="#1773bd" stop-opacity="0.35" />'
        '<stop offset="100%" stop-color="#052645" stop-opacity="0.45" />'
        "</radialGradient>\n"
        '    <filter id="bp-glow" x="-30%" y="-30%" width="160%" '
        'height="160%"><feGaussianBlur stdDeviation="4" result="b" />'
        '<feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" />'
        "</feMerge></filter>\n"
        '    <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" '
        'markerWidth="9" markerHeight="9" orient="auto-start-reverse" '
        'markerUnits="userSpaceOnUse">'
        f'<path d="M0 1 L10 5 L0 9 Z" fill="{CYAN}" /></marker>'
        + (("\n" + extra) if extra else "")
    )


def _ease_out_values(target: int, steps: int = 8) -> list[int]:
    if target <= 0:
        return [0]
    vals: list[int] = []
    for i in range(steps):
        p = i / (steps - 1)
        v = target if i == steps - 1 else round(target * (1 - (1 - p) ** 2))
        if not vals or v > vals[-1]:
            vals.append(v)
    if vals[-1] != target:
        vals.append(target)
    return vals


def _step_css(name: str, dur: float, delay: float) -> str:
    return (
        f' style="animation: {name} {dur:.2f}s steps(1, end) '
        f'{delay:.2f}s 1 both;"'
    )


def _count_up(x: float, baseline: float, target: int, fmt, size: float,
              color: str, delay: float, duration: float = 0.85,
              anchor: str = "start", extra: str = "") -> str:
    """Pure-CSS ease-out count-up via steps(1, end)."""
    vals = _ease_out_values(target, 8)
    if len(vals) <= 1:
        return _text(x, baseline, fmt(target), size, color,
                     anchor=anchor, extra=extra)
    parts: list[str] = []
    m = len(vals)
    times = [delay + duration * ((i / (m - 1)) ** 1.35) for i in range(m)]
    for i, val in enumerate(vals):
        node = _text(x, baseline, fmt(val), size, color,
                     anchor=anchor, extra=extra)
        if i < m - 1:
            dur = max(0.04, times[i + 1] - times[i])
            parts.append(
                f'<g{_step_css("bp-slot", dur, times[i])}>{node}</g>'
            )
        else:
            parts.append(
                f'<g{_step_css("bp-hold", 0.01, times[i])}>{node}</g>'
            )
    return "".join(parts)


def _crosshair(cx: float, cy: float, r: float, delay: float) -> str:
    """Drafting crosshair ticks at (cx, cy)."""
    return _fade(
        delay,
        f'<path d="M{cx - r} {cy} H{cx + r} M{cx} {cy - r} V{cy + r}" '
        f'stroke="{CYAN}" stroke-width="1.5" opacity="0.7" />'
        f'<circle cx="{cx}" cy="{cy}" r="{r * 0.45:.1f}" fill="none" '
        f'stroke="{CYAN}" stroke-width="1.2" opacity="0.7" />',
    )


def _draw(delay: float, duration: float = 0.9) -> str:
    """Attributes that make a stroke draw itself."""
    return (
        ' pathLength="100" stroke-dasharray="100" stroke-dashoffset="100"'
        + _anim("rc-draw", duration, delay, "ease-in-out")
    )


def _line(d: str, delay: float, color: str = WHITE, width: float = 2,
          extra: str = "") -> str:
    return (
        f'  <path d="{d}" fill="none" stroke="{color}" '
        f'stroke-width="{width:g}" stroke-linecap="round" '
        f'stroke-linejoin="round"{extra}{_draw(delay)} />'
    )


def _fade(delay: float, content: str) -> str:
    return f'  <g{_anim("rc-fade", 0.4, delay, "linear")}>{content}</g>'


def _sheet(index: int, text: SlideText, icons_dir: Path) -> list[str]:
    """Paper, grid, frame, logo spec card, header note and title block."""
    year = text.fill(text.year)
    x, y, w, h = TITLE_BLOCK
    body = [
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" fill="{BG}" />',
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
        'fill="url(#bp-vignette)" />',
        f'  <g{_anim("rc-fade", 0.8, 0.0, "linear")}>'
        f'<rect width="{CANVAS_W}" height="{CANVAS_H}" '
        'fill="url(#grid-minor)" />'
        f'<rect width="{CANVAS_W}" height="{CANVAS_H}" '
        'fill="url(#grid-major)" /></g>',
        f'  <rect x="24" y="24" width="{CANVAS_W - 48}" '
        f'height="{CANVAS_H - 48}" fill="none" stroke="{WHITE}" '
        'stroke-width="3" />',
        f'  <rect x="34" y="34" width="{CANVAS_W - 68}" '
        f'height="{CANVAS_H - 68}" fill="none" stroke="{FAINT}" '
        'stroke-width="1" />',
        # logo spec card
        f'  <g class="in"{_anim("rc-drop", 0.5, 0.15)}>'
        f'<rect x="{MARGIN}" y="66" width="196" height="74" rx="6" '
        f'fill="{WHITE}" />'
        + _image_centered(icons_dir / "mwg_logo.png", MARGIN + 98, 103,
                          150)
        + f'<circle cx="{MARGIN + 98}" cy="66" r="7" fill="{CYAN}" '
        f'stroke="{BG}" stroke-width="3" /></g>',
        _fade(0.3, _text(CANVAS_W - MARGIN, 96, f"RECAP {year}", 24, WHITE,
                         600, "end", ' letter-spacing="4"')
              + _text(CANVAS_W - MARGIN, 128, "BẢN VẼ KỸ THUẬT",
                      18, CYAN, 600, "end", ' letter-spacing="3"')),
        # title block
        f'  <g{_anim("rc-fade", 0.5, 0.4, "linear")}>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{BG}" '
        f'stroke="{WHITE}" stroke-width="2" />'
        f'<path d="M{x} {y + 50} H{x + w} M{x} {y + 95} H{x + w} '
        f'M{x + 150} {y + 50} V{y + h}" stroke="{WHITE}" '
        'stroke-width="1.5" />'
        + _text(x + 18, y + 34, "MWG RECAP", 24, WHITE,
                extra=' letter-spacing="3"')
        + _text(x + 18, y + 72, "BẢN VẼ SỐ", 14, CYAN, 600,
                extra=' letter-spacing="2"')
        + _text(x + 18, y + 89, year, 16, WHITE, 600)
        + _text(x + 168, y + 72, "TỜ", 14, CYAN, 600,
                extra=' letter-spacing="2"')
        + _text(x + 168, y + 89, f"SHEET {index + 1:02d}/{SLIDE_COUNT:02d}",
                16, WHITE, 600, extra=' letter-spacing="1"')
        + _text(x + 18, y + 125, "MWG", 20, WHITE, 900,
                extra=' letter-spacing="2"')
        + _text(x + 168, y + 125, "RECAP " + year, 16, CYAN, 600,
                extra=' letter-spacing="2"')
        + "</g>",
    ]
    return body


def _dim_h(x0: float, x1: float, y: float, label: str, delay: float,
           ext_from: float | None = None) -> str:
    """Horizontal dimension line with arrows, extension lines and label."""
    ext = ""
    if ext_from is not None:
        ext = (
            f'<path d="M{x0:.1f} {ext_from:.1f} V{y + 10:.1f} M{x1:.1f} '
            f'{ext_from:.1f} V{y + 10:.1f}" stroke="{CYAN}" '
            'stroke-width="1.5" stroke-dasharray="4 5" />'
        )
    mid = (x0 + x1) / 2
    label_w = len(label) * 11 + 24
    return (
        _fade(delay, ext)
        + "\n"
        + f'  <path d="M{x0:.1f} {y:.1f} H{x1:.1f}" stroke="{CYAN}" '
        'stroke-width="2" marker-start="url(#arrow)" '
        f'marker-end="url(#arrow)"{_draw(delay, 0.6)} />\n'
        + _fade(delay + 0.4,
                f'<rect x="{mid - label_w / 2:.1f}" y="{y - 14:.1f}" '
                f'width="{label_w}" height="28" fill="{BG}" />'
                + _text(mid, y + 7, label, 18, CYAN, 600, "middle",
                        ' letter-spacing="2"'))
    )


def _dim_v(x: float, y0: float, y1: float, label: str, delay: float) -> str:
    mid = (y0 + y1) / 2
    return (
        f'  <path d="M{x:.1f} {y0:.1f} V{y1:.1f}" stroke="{CYAN}" '
        'stroke-width="2" marker-start="url(#arrow)" '
        f'marker-end="url(#arrow)"{_draw(delay, 0.6)} />\n'
        + _fade(delay + 0.4,
                f'<g transform="rotate(-90 {x} {mid})">'
                f'<rect x="{x - 40}" y="{mid - 14}" width="80" height="28" '
                f'fill="{BG}" />'
                + _text(x, mid + 7, label, 18, CYAN, 600, "middle",
                        ' letter-spacing="2"')
                + "</g>")
    )


def _callout(x0: float, y0: float, x1: float, y1: float, label: str,
             delay: float, anchor: str = "start") -> str:
    """Leader from a dot at (x0, y0) to a shoulder ending at (x1, y1)."""
    shoulder = 60 if anchor == "start" else -60
    tx = x1 + shoulder + (10 if anchor == "start" else -10)
    return (
        _fade(delay, f'<circle cx="{x0}" cy="{y0}" r="5" fill="{CYAN}" />')
        + "\n"
        + _line(f"M{x0} {y0} L{x1} {y1} H{x1 + shoulder}", delay, CYAN, 1.5)
        + "\n"
        + _fade(delay + 0.5, _text(tx, y1 + 6, label, 18, CYAN, 600, anchor,
                                   ' letter-spacing="2"'))
    )


def _check(cx: float, cy: float, delay: float) -> str:
    return (
        f'<g class="in"{_anim("bp-badge-pop", 0.42, delay)}>'
        f'<circle cx="{cx}" cy="{cy}" r="18" fill="{CYAN}" />'
        f'<path d="M{cx - 8} {cy} l6 6 l11 -12" fill="none" stroke="{BG}" '
        'stroke-width="4" stroke-linecap="round" stroke-linejoin="round"'
        f'{_draw(delay + 0.1, 0.35)} /></g>'
    )


# ------------------------------------------------------------- image_1


def _store_front(delay: float) -> list[str]:
    """Line drawing of a store front with an awning and sign."""
    parts = [
        # ground
        _line("M120 770 H780", delay, WHITE, 3),
        # body
        _line("M180 770 V450 H720 V770", delay + 0.1),
        # sign board
        _line("M250 300 H650 V390 H250 Z", delay + 0.2),
        _line("M300 390 V450 M600 390 V450", delay + 0.3, FAINT, 1.5),
        # awning, scalloped
        _line(
            "M160 450 H740 L720 500 " + " ".join(
                f"Q{720 - i * 58 - 29:.0f} 530 {720 - (i + 1) * 58:.0f} 500"
                for i in range(10)
            ) + " Z",
            delay + 0.35,
        ),
        # windows with mullions
        _line("M215 540 H375 V700 H215 Z M295 540 V700 M215 620 H375",
              delay + 0.5),
        _line("M525 540 H685 V700 H525 Z M605 540 V700 M525 620 H685",
              delay + 0.55),
        # door
        _line("M405 580 H495 V770 H405 Z M480 680 V690", delay + 0.6),
    ]
    parts.append(_fade(delay + 0.8, _text(450, 362, "MWG", 52, WHITE,
                                          anchor="middle",
                                          extra=' letter-spacing="8"')))
    parts.append(
        f'  <g{_anim("rc-fade", 0.5, delay + 0.6, "linear")}>'
        f'<circle class="spin" cx="450" cy="345" r="235" fill="none" '
        f'stroke="{FAINT}" stroke-width="1.5" stroke-dasharray="6 10"'
        f'{_loop("bp-spin", 60, 0, "linear")} />'
        f'<circle class="spin" cx="450" cy="345" r="262" fill="none" '
        f'stroke="{CYAN}" stroke-width="1.5" stroke-dasharray="2 16" '
        f'opacity="0.65"{_loop("bp-spin-rev", 80, 0, "linear")} /></g>'
    )
    parts.append(_crosshair(180, 450, 18, delay + 0.65))
    parts.append(_crosshair(720, 450, 18, delay + 0.7))
    parts.append(_dim_h(180, 720, 815, "540", delay + 0.9, 775))
    parts.append(_dim_v(790, 300, 770, "470", delay + 1.0))
    return parts


def build_cover_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 1: a store front drawn with dimensions, the title, the year and
    the start button."""
    body = _sheet(0, text, icons_dir)
    body += _store_front(0.3)

    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.black, 86, CANVAS_W - 2 * MARGIN)
               for line in lines)
    for i, line in enumerate(lines):
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.55, 1.2 + i * 0.12)}>'
            + _text(MARGIN, 950 + i * size * 1.06, line, size, WHITE,
                    extra=f' letter-spacing="{-0.015 * size:.2f}"')
            + "</g>"
        )
    year = text.fill(text.year)
    year_px = _fit(year, fonts.black, 240, 520, -0.03)
    year_y = 950 + size * 1.06 + 40 + 0.72 * year_px
    year_w = _text_width(year, fonts.black, year_px, -0.03 * year_px)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.6, 1.5)}>'
        + _text(MARGIN - 4, year_y, year, year_px, YELLOW,
                extra=f' letter-spacing="{-0.03 * year_px:.2f}"')
        + "</g>"
    )
    body.append(_callout(MARGIN + year_w + 10, year_y - 0.4 * year_px,
                         MARGIN + year_w + 60, year_y - 0.62 * year_px,
                         "NĂM", 1.9))

    label = text.fill(text.cover_ribbon)
    label_w = _text_width(label, fonts.black, 30, 3)
    arrow_x = MARGIN + 32 + label_w + 24
    bw, bh, by = arrow_x + 36 + 30 - MARGIN, 84, year_y + 50
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 2.1)}>'
        f'<rect x="{MARGIN}" y="{by:.1f}" width="{bw:.1f}" height="{bh}" '
        f'fill="{WHITE}" />'
        + _text(MARGIN + 32, by + bh / 2 + 11, label, 30, BG,
                extra=' letter-spacing="3"')
        + f'<path d="M{arrow_x:.1f} {by + bh / 2:.1f} h36 '
        f'm-12 -12 l12 12 l-12 12" fill="none" stroke="{BG}" '
        'stroke-width="5" stroke-linecap="round" stroke-linejoin="round" />'
        "</g>"
    )
    return _svg(width, height, body, _defs(), _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_2


def _cart_drawing(x: float, y: float, delay: float) -> list[str]:
    """Line drawing of a shopping cart, top left at (x, y)."""
    return [
        _line(f"M{x} {y} H{x + 40} L{x + 80} {y + 130} H{x + 250} "
              f"L{x + 280} {y + 40} H{x + 58}", delay, WHITE, 3),
        _line(f"M{x + 70} {y + 85} H{x + 265} M{x + 120} {y + 40} "
              f"V{y + 130} M{x + 180} {y + 40} V{y + 130}", delay + 0.2,
              FAINT, 1.5),
        _line(f"M{x + 80} {y + 130} L{x + 70} {y + 165} H{x + 260}",
              delay + 0.3, WHITE, 3),
        _fade(delay + 0.6,
              f'<circle cx="{x + 95}" cy="{y + 188}" r="18" fill="none" '
              f'stroke="{WHITE}" stroke-width="3" />'
              f'<circle cx="{x + 235}" cy="{y + 188}" r="18" fill="none" '
              f'stroke="{WHITE}" stroke-width="3" />'),
    ]


def build_spending_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    data: SpendingData,
    text: SlideText = SlideText(),
) -> str:
    """Slide 2: the order count with a dimension line, savings and total
    spend in a parts table, a cart drawing."""
    body = _sheet(1, text, icons_dir)
    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    count = format_count(data.order_count)
    count_px = _fit(count, fonts.black, 250, CANVAS_W - 2 * MARGIN, -0.03)
    count_w = _text_width(count, fonts.black, count_px, -0.03 * count_px)
    count_base = 330 + 0.74 * count_px
    body += [
        f'  <g class="in"{_anim("rc-rise", 0.5, 0.3)}>'
        + _text(MARGIN, 250, title, _fit(title, fonts.semibold, 44, 600),
                WHITE, 600)
        + "</g>",
        _dim_h(MARGIN, MARGIN + count_w, 296, "SỐ ĐƠN", 0.5),
        f'  <g class="in"{_anim("rc-pop", 0.6, 0.7)}>'
        + _count_up(MARGIN - 6, count_base, data.order_count, format_count,
                    count_px, YELLOW, 0.7, 0.85,
                    extra=f' letter-spacing="{-0.03 * count_px:.2f}"')
        + "</g>",
        f'  <g class="in"{_anim("rc-rise", 0.5, 0.95)}>'
        + _text(MARGIN, count_base + 80, subtitle,
                _fit(subtitle, fonts.black, 52, CANVAS_W - 2 * MARGIN),
                WHITE, extra=' letter-spacing="-0.6"')
        + "</g>",
    ]

    # Parts table
    tx, ty, tw = MARGIN, count_base + 150, CANVAS_W - 2 * MARGIN
    head_h, row_h = 52, 140
    th = head_h + 2 * row_h
    body.append(
        f'  <g{_anim("rc-fade", 0.4, 1.1, "linear")}>'
        f'<rect x="{tx}" y="{ty:.1f}" width="{tw}" height="{th}" fill="{BG}" '
        f'stroke="{WHITE}" stroke-width="2" />'
        f'<path d="M{tx} {ty + head_h:.1f} H{tx + tw} M{tx} '
        f'{ty + head_h + row_h:.1f} H{tx + tw} M{tx + 90} {ty:.1f} '
        f'V{ty + th:.1f}" stroke="{WHITE}" stroke-width="1.5" />'
        + _text(tx + 45, ty + 33, "STT", 18, CYAN, 600, "middle",
                ' letter-spacing="2"')
        + _text(tx + 116, ty + 33, "HẠNG MỤC · GIÁ TRỊ", 18, CYAN, 600,
                extra=' letter-spacing="2"')
        + "</g>"
    )
    body.append(_crosshair(tx, ty, 14, 1.15))
    body.append(_crosshair(tx + tw, ty + th, 14, 1.2))
    rows = (
        (text.fill(text.savings_label), data.savings, CYAN),
        (text.fill(text.spend_label), data.total_spend, YELLOW),
    )
    for i, (label, raw_val, color) in enumerate(rows):
        ry = ty + head_h + i * row_h
        value = format_money(raw_val)
        value_px = _fit(value, fonts.black, 64, tw - 150, -0.02)
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.5, 1.25 + i * 0.22)}>'
            + _text(tx + 45, ry + 84, f"{i + 1:02d}", 30, WHITE,
                    anchor="middle")
            + _text(tx + 116, ry + 44, label, 22, WHITE, 600,
                    extra=' letter-spacing="3"')
            + _count_up(tx + 112, ry + 114, raw_val, format_money, value_px,
                        color, 1.3 + i * 0.22, 0.75,
                        extra=f' letter-spacing="{-0.02 * value_px:.2f}"')
            + "</g>"
        )
    cart_y = max(ty + th + 60, 1200)
    if cart_y + 210 < TITLE_BLOCK[1] + TITLE_BLOCK[3]:
        body += _cart_drawing(MARGIN + 10, cart_y, 1.7)
    return _svg(width, height, body, _defs(), _css(fonts, (600, 900)))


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
    """Slide 3: "n/6 chuỗi MWG" and the 6 chains on spec cards; visited
    chains are pinned white cards with a check, the rest dashed."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    body = _sheet(2, text, icons_dir)

    for i, line in enumerate(text.lines(text.network_title)[:2]):
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.5, 0.25 + i * 0.1)}>'
            + _text(MARGIN, 262 + i * 74, line,
                    _fit(line, fonts.black, 64, CANVAS_W - 2 * MARGIN),
                    WHITE, extra=' letter-spacing="-1"')
            + "</g>"
        )
    count = f"{len(visited_set)}/{len(CHAINS)}"
    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    count_w = _text_width(count, fonts.black, 120, -3)
    hit_times = [
        1.0 + i * 0.14 for i, c in enumerate(CHAINS) if c in visited_set
    ]
    if not hit_times:
        ratio_svg = _text(MARGIN, 520, f"0/{len(CHAINS)}", 120, YELLOW,
                          extra=' letter-spacing="-3"')
    else:
        times = [0.55] + hit_times
        rparts: list[str] = []
        for k in range(len(hit_times) + 1):
            node = _text(MARGIN, 520, f"{k}/{len(CHAINS)}", 120, YELLOW,
                         extra=' letter-spacing="-3"')
            if k < len(hit_times):
                dur = max(0.05, times[k + 1] - times[k])
                rparts.append(
                    f'<g{_step_css("bp-slot", dur, times[k])}>{node}</g>'
                )
            else:
                rparts.append(
                    f'<g{_step_css("bp-hold", 0.01, times[k])}>{node}</g>'
                )
        ratio_svg = "".join(rparts)
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.6, 0.55)}>'
        + ratio_svg
        + (_text(MARGIN + count_w + 24, 510, unit, 40, WHITE, 600)
           if unit else "")
        + "</g>"
    )

    for i, chain in enumerate(CHAINS):
        lit = chain in visited_set
        x, y = CARD_X[i % 2], CARD_Y[i // 2]
        logo = brands_dir / f"{chain}.png"
        ratio = _image_ratio(str(logo))
        logo_w = min(CARD_W - 80, (CARD_H - 64) / ratio)
        state = "lit" if lit else "dim"
        card_delay = 0.9 + i * 0.14
        if lit:
            card = (
                f'<rect x="{x - 3}" y="{y - 3}" width="{CARD_W + 6}" '
                f'height="{CARD_H + 6}" rx="9" fill="none" stroke="{CYAN}" '
                'stroke-width="2" opacity="0.6" filter="url(#bp-glow)" />'
                f'<rect x="{x}" y="{y}" width="{CARD_W}" height="{CARD_H}" '
                f'rx="6" fill="{WHITE}" />'
                + _image_centered(logo, x + CARD_W / 2, y + CARD_H / 2 + 4,
                                  logo_w)
                + f'<circle cx="{x + CARD_W / 2}" cy="{y}" r="8" '
                f'fill="{CYAN}" stroke="{BG}" stroke-width="3" />'
                + _check(x + CARD_W - 26, y + 26, card_delay + 0.16)
            )
        else:
            card = (
                f'<rect x="{x + 1}" y="{y + 1}" width="{CARD_W - 2}" '
                f'height="{CARD_H - 2}" rx="6" fill="none" stroke="{FAINT}" '
                'stroke-width="2" stroke-dasharray="10 8" />'
                + _image_centered(logo, x + CARD_W / 2, y + CARD_H / 2,
                                  logo_w,
                                  ' filter="url(#grey)" opacity="0.35"')
            )
        body.append(
            f'  <g class="in station {state}-{chain}"'
            f'{_anim("rc-rise", 0.5, card_delay)}>{card}</g>'
        )
    body.append(_dim_h(CARD_X[0], CARD_X[1] + CARD_W, CARD_Y[-1] + CARD_H
                       + 50, f"{len(CHAINS)} CHUỖI", 1.8))
    defs = _defs(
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
    """Slide 4: the chain's logo card on crosshairs inside a construction
    circle, a "#1" callout, the name and the order count."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    body = _sheet(3, text, icons_dir)
    for i, line in enumerate(_wrap(text.fill(text.top_chain_title),
                                   fonts.black, 54,
                                   CANVAS_W - 2 * MARGIN)[:2]):
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.5, 0.25 + i * 0.1)}>'
            + _text(MARGIN, 250 + i * 66, line, 54, WHITE,
                    extra=' letter-spacing="-0.6"')
            + "</g>"
        )

    cx, cy = 450, 700
    body += [
        _fade(0.4, f'<path d="M{MARGIN} {cy} H{CANVAS_W - MARGIN}" '
                   f'stroke="{FAINT}" stroke-width="1.5" '
                   'stroke-dasharray="14 6 3 6" />'),
        _line(f"M{cx} 400 V1000", 0.45, FAINT, 1.5),
        f'  <g{_anim("rc-fade", 0.6, 0.5, "linear")}>'
        f'<circle class="spin" cx="{cx}" cy="{cy}" r="300" fill="none" '
        f'stroke="{FAINT}" stroke-width="1.5" stroke-dasharray="6 10"'
        f'{_loop("bp-spin", 70, 0, "linear")} />'
        f'<circle class="spin" cx="{cx}" cy="{cy}" r="256" fill="none" '
        f'stroke="{CYAN}" stroke-width="2" stroke-dasharray="18 28" '
        f'opacity="0.7" filter="url(#bp-glow)"'
        f'{_loop("bp-spin-rev", 52, 0, "linear")} />'
        f'<circle cx="{cx}" cy="{cy}" r="220" fill="none" stroke="{CYAN}" '
        'stroke-width="2" filter="url(#bp-glow)" /></g>',
    ]
    w, h = 540, 250
    logo = brands_dir / f"{chain}.png"
    ratio = _image_ratio(str(logo))
    logo_w = min(w - 110, (h - 100) / ratio)
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.6, 0.8)}>'
        f'<g{_loop("rc-float", 3.4, 1.5)}>'
        f'<rect x="{cx - w / 2 - 4}" y="{cy - h / 2 - 4}" width="{w + 8}" '
        f'height="{h + 8}" rx="11" fill="none" stroke="{CYAN}" '
        'stroke-width="2" opacity="0.65" filter="url(#bp-glow)" />'
        f'<rect x="{cx - w / 2}" y="{cy - h / 2}" width="{w}" height="{h}" '
        f'rx="8" fill="{WHITE}" />'
        f'<rect x="{cx - w / 2 + 12}" y="{cy - h / 2 + 12}" '
        f'width="{w - 24}" height="{h - 24}" rx="4" fill="none" '
        f'stroke="{BG}" stroke-width="1.5" stroke-dasharray="6 6" />'
        + _image_centered(logo, cx, cy, logo_w)
        + f'<circle cx="{cx}" cy="{cy - h / 2}" r="9" fill="{CYAN}" '
        f'stroke="{BG}" stroke-width="3" />'
        "</g></g>"
    )
    # "#1" badge with a leader to the card corner
    bx, by = 720, 470
    body += [
        _line(f"M{cx + w / 2 - 20} {cy - h / 2 + 10} L{bx - 50} {by + 50}",
              1.1, CYAN, 1.5),
        f'  <g class="in"{_anim("rc-pop", 0.5, 1.3)}>'
        f'<g class="in"{_loop("bp-pulse", 2.4, 1.9)}>'
        f'<circle cx="{bx}" cy="{by}" r="72" fill="{BG}" stroke="{WHITE}" '
        'stroke-width="3" filter="url(#bp-glow)" />'
        f'<circle class="spin" cx="{bx}" cy="{by}" r="60" fill="none" '
        f'stroke="{CYAN}" stroke-width="1.8" stroke-dasharray="10 8"'
        f'{_loop("bp-spin", 28, 0, "linear")} />'
        + _text(bx, by + 22, "#1", 62, YELLOW, anchor="middle",
                extra=' letter-spacing="-2"')
        + "</g></g>",
        _dim_h(cx - w / 2, cx + w / 2, cy + h / 2 + 60, "HẠNG NHẤT", 1.4),
    ]
    name_px = _fit(chain_label, fonts.black, 88, CANVAS_W - 2 * MARGIN,
                   -0.02)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.55, 1.6)}>'
        + _text(cx, 1110, chain_label, name_px, WHITE, anchor="middle",
                extra=f' letter-spacing="{-0.02 * name_px:.2f}"')
        + "</g>"
    )
    label = text.fill(text.top_chain_orders, orders=orders)
    label_px = _fit(label, fonts.black, 48, 640)
    lw = _text_width(label, fonts.black, label_px) + 90
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.85)}>'
        f'<rect x="{cx - lw / 2:.1f}" y="1160" width="{lw:.1f}" '
        f'height="96" fill="{BG}" stroke="{YELLOW}" stroke-width="3" />'
        f'<rect x="{cx - lw / 2 + 8:.1f}" y="1168" width="{lw - 16:.1f}" '
        f'height="80" fill="none" stroke="{YELLOW}" stroke-width="1" />'
        + _text(cx, 1225, label, label_px, YELLOW, anchor="middle")
        + "</g>"
    )
    return _svg(width, height, body, _defs(), _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_5


def _compass_burst(cx: float, cy: float, delay: float) -> list[str]:
    """Firework drawn with a compass: concentric circles and 12 rays."""
    parts = []
    for i, r in enumerate((60, 120, 180)):
        glow = ' filter="url(#bp-glow)"' if i == 1 else ""
        parts.append(
            f'  <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" '
            f'stroke="{CYAN if i == 1 else WHITE}" stroke-width="2" '
            f'stroke-dasharray="{"6 8" if i == 2 else "none"}"{glow}'
            f'{_anim("rc-fade", 0.5, delay + i * 0.15, "linear")} />'
        )
    parts.append(
        f'  <g{_anim("rc-fade", 0.6, delay + 0.3, "linear")}>'
        f'<circle class="spin" cx="{cx}" cy="{cy}" r="248" fill="none" '
        f'stroke="{CYAN}" stroke-width="1.8" stroke-dasharray="14 22" '
        f'opacity="0.7" filter="url(#bp-glow)"'
        f'{_loop("bp-spin-rev", 56, 0, "linear")} /></g>'
    )
    rays = []
    for k in range(12):
        a = math.radians(k * 30)
        x0, y0 = cx + math.cos(a) * 75, cy + math.sin(a) * 75
        x1, y1 = cx + math.cos(a) * 230, cy + math.sin(a) * 230
        rays.append(f"M{x0:.1f} {y0:.1f} L{x1:.1f} {y1:.1f}")
    parts.append(_line(" ".join(rays), delay + 0.4, WHITE, 3))
    dots = "".join(
        f'<circle cx="{cx + math.cos(math.radians(k * 30 + 15)) * 200:.1f}" '
        f'cy="{cy + math.sin(math.radians(k * 30 + 15)) * 200:.1f}" r="6" '
        f'fill="{YELLOW}" filter="url(#bp-glow)" />'
        for k in range(12)
    )
    parts.append(
        f'  <g{_anim("rc-fade", 0.4, delay + 1.0, "linear")}>'
        f'<g{_loop("bp-blink", 1.6, delay + 1.4)}>{dots}</g></g>'
    )
    parts.append(_fade(delay + 0.2,
                       f'<path d="M{cx - 250} {cy} H{cx + 250} M{cx} '
                       f'{cy - 250} V{cy + 250}" stroke="{FAINT}" '
                       'stroke-width="1" stroke-dasharray="14 6 3 6" />'))
    parts.append(_crosshair(130, 260, 16, delay + 0.5))
    parts.append(_crosshair(770, 620, 16, delay + 0.6))
    return parts


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 5: a compass-drawn firework, the greeting, the new year with a
    dimension line, the wish and the MWG spec card."""
    body = _sheet(4, text, icons_dir)
    body += _compass_burst(450, 450, 0.3)

    title = text.fill(text.outro_title)
    year = text.fill(text.next_year)
    wish = text.fill(text.outro_wish)
    title_px = _fit(title, fonts.black, 80, CANVAS_W - 2 * MARGIN, -0.02)
    year_px = _fit(year, fonts.black, 280, CANVAS_W - 2 * MARGIN, -0.04)
    year_w = _text_width(year, fonts.black, year_px, -0.04 * year_px)
    year_base = 800 + 0.74 * year_px
    body += [
        f'  <g class="in"{_anim("rc-rise", 0.55, 1.2)}>'
        + _text(450, 770, title, title_px, WHITE, anchor="middle",
                extra=f' letter-spacing="{-0.02 * title_px:.2f}"')
        + "</g>",
        f'  <g class="in"{_anim("rc-pop", 0.7, 1.4)}>'
        + _text(450, year_base, year, year_px, YELLOW, anchor="middle",
                extra=f' letter-spacing="{-0.04 * year_px:.2f}"')
        + "</g>",
        _dim_h(450 - year_w / 2, 450 + year_w / 2, year_base + 50,
               "365 NGÀY MỚI", 1.8),
    ]
    wish_px = _fit(wish, fonts.semibold, 34, CANVAS_W - 2 * MARGIN,
                   min_size=26)
    for i, line in enumerate(_wrap(wish, fonts.semibold, wish_px,
                                   CANVAS_W - 2 * MARGIN)[:2]):
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.5, 2.0 + i * 0.1)}>'
            + _text(450, year_base + 130 + i * 46, line, wish_px, WHITE, 600,
                    "middle")
            + "</g>"
        )
    return _svg(width, height, body, _defs(), _css(fonts, (600, 900)))
