# The 5 recap slides in a "dark glass & neon" style: near-black night with a
# faint grid and star dust, neon cyan / magenta / lime line art (orbits,
# equalizer bars, a synthwave horizon) that draws itself, frosted glass
# cards with thin white borders, big white numbers underlined in neon. No
# 3D artwork.
#   image_1  cover: neon orbits around the year, "Cùng MWG nhìn lại", an
#            equalizer and a glass "BẮT ĐẦU NÀO" pill
#   image_2  the order count, savings and total spend on glass cards
#   image_3  "n/6 chuỗi MWG", 6 glass tiles with the chain logos (visited
#            ones lit in cyan and checked) and a neon progress bar
#   image_4  the most bought chain: outlined neon "#1", logo on a glass
#            card, name and order count
#   image_5  the greeting over a neon horizon with fireworks
# Every slide has a glass "MWG Recap <year>" header pill and a "0n / 05"
# footer. Same data, copy (SlideText) and builder signatures as
# wrapped_slides; recap_slides provides the shared helpers.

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

NIGHT = "#0b0d17"
CYAN = "#22e4ff"
MAGENTA = "#ff3df0"
LIME = "#b6ff3b"
WHITE = "#ffffff"
SOFT = "rgba(255,255,255,0.68)"
GLASS = "rgba(255,255,255,0.07)"
GLASS_EDGE = "rgba(255,255,255,0.18)"

SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
TEXT_W = 780

# image_3 tiles: 2 columns x 3 rows
TILE_W, TILE_H = 370, 196
TILE_X = (70, 460)
TILE_Y = (580, 800, 1020)

_EXTRA_CSS = """
  .bar { transform-box: fill-box; transform-origin: center bottom; }
  @keyframes nn-pulse {
    0%, 100% { opacity: 0.55; }
    50% { opacity: 1; }
  }
  @keyframes nn-eq {
    0%, 100% { transform: scaleY(0.35); }
    50% { transform: scaleY(1); }
  }
  @keyframes nn-spin { to { transform: rotate(360deg); } }
  @keyframes nn-burst {
    0% { opacity: 0; transform: scale(0.2); }
    30% { opacity: 1; }
    75% { opacity: 1; transform: scale(1); }
    100% { opacity: 0; transform: scale(1.08); }
  }
  @keyframes nn-twinkle {
    0%, 100% { opacity: 0.25; }
    50% { opacity: 0.9; }
  }
  @keyframes nn-nudge {
    0%, 100% { transform: translateX(0); }
    50% { transform: translateX(7px); }
  }
"""

_GLOW = (
    '    <filter id="glow" x="-50%" y="-50%" width="200%" height="200%">'
    '<feGaussianBlur stdDeviation="7" result="b" />'
    '<feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" />'
    "</feMerge></filter>"
)
# for straight lines: a bounding-box filter region is empty when the
# path has no height, so lines glow in canvas units
_GLOW_LINE = (
    '    <filter id="glowline" filterUnits="userSpaceOnUse" x="0" y="0" '
    f'width="{CANVAS_W}" height="{CANVAS_H}">'
    '<feGaussianBlur stdDeviation="6" result="b" />'
    '<feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" />'
    "</feMerge></filter>"
)
_GRID = (
    '    <pattern id="grid" width="60" height="60" '
    'patternUnits="userSpaceOnUse">'
    '<path d="M60 0 H0 V60" fill="none" stroke="rgba(255,255,255,0.045)" '
    'stroke-width="1.5" /></pattern>'
)
# star dust: (x, y, r)
_STARS = (
    (70, 190, 2), (210, 140, 1.5), (380, 220, 1.5), (620, 170, 2),
    (800, 240, 1.5), (850, 520, 2), (40, 640, 1.5), (120, 940, 2),
    (840, 1040, 1.5), (60, 1320, 2), (780, 1400, 1.5), (300, 1460, 1.5),
)


# ------------------------------------------------------------------ helpers


def _css(fonts: PosterFonts, weights: tuple[int, ...]) -> str:
    return _font_face_css(fonts, weights) + _EXTRA_CSS


def _defs(*extra: str) -> str:
    return "\n".join((_GLOW, _GLOW_LINE, _GRID) + extra)


def _night(seed: int) -> list[str]:
    """Background, faint grid and twinkling star dust."""
    body = [
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" fill="{NIGHT}" />',
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" fill="url(#grid)" />',
    ]
    for i, (x, y, r) in enumerate(_STARS):
        body.append(
            f'  <circle cx="{x}" cy="{y}" r="{r}" fill="{WHITE}"'
            f'{_loop("nn-twinkle", 2.2 + (i + seed) % 4 * 0.5, i * 0.27)} />'
        )
    return body


def _header(icons_dir: Path, text: SlideText, fonts: PosterFonts) -> str:
    """Glass pill: MWG logo on a white chip + "Recap 2026"."""
    label = f"Recap {text.fill(text.year)}"
    label_w = _text_width(label, fonts.semibold, 26)
    chip_w, h = 140, 68
    w = 10 + chip_w + 20 + label_w + 32
    x, y = 450 - w / 2, 56
    return (
        f'  <g class="in"{_anim("rc-drop", 0.5, 0.1)}>'
        f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" '
        f'rx="{h / 2}" fill="{GLASS}" stroke="{GLASS_EDGE}" '
        'stroke-width="1.5" />'
        f'<rect x="{x + 10:.1f}" y="{y + 10}" width="{chip_w}" '
        f'height="{h - 20}" rx="{(h - 20) / 2}" fill="{WHITE}" />'
        + _image_centered(icons_dir / "mwg_logo.png", x + 10 + chip_w / 2,
                          y + h / 2, 104)
        + _text(x + 10 + chip_w + 20, y + h / 2 + 9, label, 26, WHITE, 600)
        + "</g>"
    )


def _footer(index: int) -> str:
    """"0n / 05" and a neon progress line."""
    w = 300
    x = 450 - w / 2
    done = w * (index + 1) / SLIDE_COUNT
    return (
        f'  <g{_anim("rc-fade", 0.5, 0.3, "linear")}>'
        + _text(450, 1500, f"{index + 1:02d} / {SLIDE_COUNT:02d}", 24, SOFT,
                600, "middle", ' letter-spacing="4"')
        + f'<path d="M{x} 1532 H{x + w}" stroke="rgba(255,255,255,0.15)" '
        'stroke-width="4" stroke-linecap="round" />'
        + f'<path d="M{x} 1532 H{x + done:.1f}" stroke="{CYAN}" '
        'stroke-width="4" stroke-linecap="round" filter="url(#glowline)" />'
        + "</g>"
    )


def _glass(x: float, y: float, w: float, h: float, r: float = 36,
           edge: str = GLASS_EDGE, extra: str = "") -> str:
    return (
        f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r:g}" '
        f'fill="{GLASS}" stroke="{edge}" stroke-width="1.5"{extra} />'
    )


def _centered_lines(lines: Sequence[str], top: float, size: float,
                    color: str, delay: float, step: float = 1.1,
                    weight: int = 900) -> list[str]:
    return [
        f'  <g class="in"{_anim("rc-rise", 0.55, delay + i * 0.12)}>'
        + _text(450, top + i * size * step, line, size, color, weight,
                "middle", f' letter-spacing="{-0.015 * size:.2f}"')
        + "</g>"
        for i, line in enumerate(lines)
    ]


def _neon_line(d: str, color: str, delay: float, width: float = 4,
               duration: float = 0.9, glow: bool = True) -> str:
    """Neon stroke that draws itself."""
    return (
        f'  <path d="{d}" fill="none" stroke="{color}" '
        f'stroke-width="{width:g}" stroke-linecap="round" '
        'pathLength="100" stroke-dasharray="100" stroke-dashoffset="100"'
        + (' filter="url(#glowline)"' if glow else "")
        + f'{_anim("rc-draw", duration, delay, "ease-out")} />'
    )


def _circle_path(cx: float, cy: float, r: float) -> str:
    return (
        f"M{cx:g} {cy - r:g} A{r:g} {r:g} 0 1 1 {cx - 0.01:g} {cy - r:g}"
    )


def _underline(cx: float, y: float, w: float, color: str,
               delay: float) -> str:
    return _neon_line(f"M{cx - w / 2:.1f} {y:g} H{cx + w / 2:.1f}", color,
                      delay, 8, 0.7)


# ------------------------------------------------------------- image_1


def build_cover_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 1: the title, neon orbits drawing around the year, an
    equalizer and the glass start pill."""
    body = _night(0)
    body.append(_header(icons_dir, text, fonts))
    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.black, 90, TEXT_W) for line in lines)
    body += _centered_lines(lines, 300, size, WHITE, 0.25)

    # Orbits and the year
    cx, cy = 450, 790
    body += [
        _neon_line(_circle_path(cx, cy, 250), CYAN, 0.5, 3, 1.4),
        _neon_line(_circle_path(cx, cy, 320), MAGENTA, 0.7, 2.5, 1.6,
                   glow=False),
        f'  <circle cx="{cx}" cy="{cy}" r="285" fill="none" '
        'stroke="rgba(255,255,255,0.12)" stroke-width="1.5" '
        'stroke-dasharray="2 10" />',
        f'  <g style="transform-origin: {cx}px {cy}px; animation: nn-spin '
        '7s linear 0s infinite both;">'
        f'<circle cx="{cx + 250}" cy="{cy}" r="9" fill="{CYAN}" '
        'filter="url(#glow)" /></g>',
        f'  <g style="transform-origin: {cx}px {cy}px; animation: nn-spin '
        '11s linear 0s infinite reverse both;">'
        f'<circle cx="{cx}" cy="{cy - 320}" r="7" fill="{MAGENTA}" '
        'filter="url(#glow)" /></g>',
    ]
    year = text.fill(text.year)
    year_px = _fit(year, fonts.black, 250, 440, -0.04)
    body.append(
        f'  <g class="in"{_anim("rc-zoom", 0.8, 0.6)}>'
        + _text(cx, cy + 0.36 * year_px, year, year_px, WHITE,
                anchor="middle",
                extra=f' letter-spacing="{-0.04 * year_px:.2f}"')
        + "</g>"
    )
    body.append(_underline(cx, cy + 0.36 * year_px + 40, 300, LIME, 1.3))

    # Equalizer
    heights = (40, 70, 110, 80, 130, 60, 100, 140, 90, 120, 70, 110, 50,
               90, 60, 40)
    bar_w, gap = 16, 14
    total = len(heights) * bar_w + (len(heights) - 1) * gap
    x0, base = 450 - total / 2, 1290
    bars = []
    for i, h in enumerate(heights):
        color = (CYAN, MAGENTA, LIME)[i % 3]
        bars.append(
            f'<rect class="bar" x="{x0 + i * (bar_w + gap):.1f}" '
            f'y="{base - h}" width="{bar_w}" height="{h}" rx="8" '
            f'fill="{color}" opacity="0.85"'
            f'{_loop("nn-eq", 0.9 + i % 4 * 0.2, i * 0.07)} />'
        )
    body.append(
        f'  <g{_anim("rc-fade", 0.5, 1.4, "linear")}>' + "".join(bars)
        + "</g>"
    )

    # Glass start pill
    label = text.fill(text.cover_ribbon)
    label_w = _text_width(label, fonts.semibold, 32, 3)
    h = 100
    w = 46 + label_w + 26 + 2 * 36 + 14
    x, y = 450 - w / 2, 1340
    bx = x + w - 14 - 36
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.6, 1.6)}>'
        + _glass(x, y, w, h, h / 2)
        + _text(x + 46, y + h / 2 + 11, label, 32, WHITE, 600,
                extra=' letter-spacing="3"')
        + f'<g{_loop("nn-nudge", 1.4, 2.2)}>'
        f'<circle cx="{bx:.1f}" cy="{y + h / 2}" r="36" fill="{CYAN}" '
        'filter="url(#glow)" />'
        f'<path d="M{bx - 13:.1f} {y + h / 2} h26 m-11 -11 l11 11 l-11 11" '
        f'fill="none" stroke="{NIGHT}" stroke-width="6" '
        'stroke-linecap="round" stroke-linejoin="round" /></g>'
        "</g>"
    )
    body.append(_footer(0))
    return _svg(width, height, body, _defs(), _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_2


def _stat_card(y: float, color: str, glyph: str, label: str, value: str,
               value_color: str, fonts: PosterFonts, delay: float) -> str:
    x, w, h = 60, 780, 200
    value_px = _fit(value, fonts.black, 74, w - 230, -0.02)
    icx, icy = x + 100, y + h / 2
    return (
        f'  <g class="in"{_anim("rc-rise", 0.6, delay)}>'
        + _glass(x, y, w, h, 40)
        + f'<circle cx="{icx}" cy="{icy}" r="52" fill="none" '
        f'stroke="{color}" stroke-width="4" filter="url(#glow)" />'
        + _text(icx, icy + 17, glyph, 48, color, anchor="middle")
        + _text(x + 190, y + 76, label, 26, SOFT, 600,
                extra=' letter-spacing="3"')
        + _text(x + 186, y + 150, value, value_px, value_color,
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
    """Slide 2: the order count huge in white with a magenta underline,
    savings and total spend on glass cards."""
    body = _night(1)
    body.append(_header(icons_dir, text, fonts))
    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    count = format_count(data.order_count)
    count_px = _fit(count, fonts.black, 280, TEXT_W, -0.04)
    count_base = 330 + 0.74 * count_px
    body += _centered_lines([title], 290,
                            _fit(title, fonts.semibold, 44, TEXT_W), SOFT,
                            0.25, weight=600)
    body.append(
        f'  <g class="in"{_anim("rc-zoom", 0.7, 0.45)}>'
        + _text(450, count_base, count, count_px, WHITE, anchor="middle",
                extra=f' letter-spacing="{-0.04 * count_px:.2f}"')
        + "</g>"
    )
    body.append(_underline(450, count_base + 34, 280, MAGENTA, 0.9))
    body += _centered_lines([subtitle], count_base + 120,
                            _fit(subtitle, fonts.black, 52, TEXT_W), WHITE,
                            0.8)
    # decorative orbit arc behind the cards
    body.append(_neon_line("M-40 970 C200 860 700 860 940 970", CYAN,
                           1.0, 2.5, 1.2, glow=False))
    body.append(_stat_card(
        890, LIME, "%", text.fill(text.savings_label),
        format_money(data.savings), LIME, fonts, 1.1,
    ))
    body.append(_stat_card(
        1120, CYAN, "đ", text.fill(text.spend_label),
        format_money(data.total_spend), WHITE, fonts, 1.3,
    ))
    body.append(_footer(1))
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
    """Slide 3: "n/6 chuỗi MWG", 6 glass tiles with the chain logos (the
    visited ones lit in cyan and checked) and a neon progress bar."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    body = _night(2)
    body.append(_header(icons_dir, text, fonts))
    lines = text.lines(text.network_title)[:2]
    size = min(_fit(line, fonts.black, 64, TEXT_W) for line in lines)
    body += _centered_lines(lines, 250, size, WHITE, 0.25)

    count = f"{len(visited_set)}/{len(CHAINS)}"
    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    count_px, unit_px = 116, 40
    count_w = _text_width(count, fonts.black, count_px, -3)
    unit_w = _text_width(unit, fonts.semibold, unit_px) if unit else 0
    left = 450 - (count_w + (20 + unit_w if unit else 0)) / 2
    body.append(
        f'  <g class="in"{_anim("rc-zoom", 0.6, 0.5)}>'
        + _text(left, 520, count, count_px, CYAN,
                extra=' letter-spacing="-3" filter="url(#glow)"')
        + (_text(left + count_w + 20, 512, unit, unit_px, WHITE, 600)
           if unit else "")
        + "</g>"
    )

    for i, chain in enumerate(CHAINS):
        lit = chain in visited_set
        x, y = TILE_X[i % 2], TILE_Y[i // 2]
        logo = brands_dir / f"{chain}.png"
        ratio = _image_ratio(str(logo))
        chip_w, chip_h = TILE_W - 60, 110
        logo_w = min(chip_w - 40, (chip_h - 30) / ratio)
        chip_x, chip_y = x + 30, y + (TILE_H - chip_h) / 2
        state = "lit" if lit else "dim"
        if lit:
            tile = (
                _glass(x, y, TILE_W, TILE_H, 34, CYAN,
                       ' filter="url(#glow)"')
                + f'<rect x="{chip_x}" y="{chip_y}" width="{chip_w}" '
                f'height="{chip_h}" rx="22" fill="{WHITE}" />'
                + _image_centered(logo, x + TILE_W / 2, y + TILE_H / 2,
                                  logo_w)
                + f'<circle cx="{x + TILE_W - 22}" cy="{y + 22}" r="20" '
                f'fill="{LIME}" />'
                + f'<path d="M{x + TILE_W - 30} {y + 22} l6 6 l11 -12" '
                f'fill="none" stroke="{NIGHT}" stroke-width="4.5" '
                'stroke-linecap="round" stroke-linejoin="round" />'
            )
        else:
            tile = (
                f'<rect x="{x}" y="{y}" width="{TILE_W}" height="{TILE_H}" '
                'rx="34" fill="rgba(255,255,255,0.03)" '
                'stroke="rgba(255,255,255,0.16)" stroke-width="1.5" '
                'stroke-dasharray="8 8" />'
                + f'<rect x="{chip_x}" y="{chip_y}" width="{chip_w}" '
                f'height="{chip_h}" rx="22" fill="rgba(255,255,255,0.12)" />'
                + _image_centered(logo, x + TILE_W / 2, y + TILE_H / 2,
                                  logo_w,
                                  ' filter="url(#grey)" opacity="0.3"')
            )
        body.append(
            f'  <g class="in station {state}-{chain}"'
            f'{_anim("rc-rise", 0.5, 0.8 + i * 0.1)}>{tile}</g>'
        )

    # Progress bar: visited share of the 6 chains
    bx, bw, by = 110, 680, 1300
    share = len(visited_set) / len(CHAINS)
    body.append(
        f'  <g{_anim("rc-fade", 0.4, 1.4, "linear")}>'
        f'<rect x="{bx}" y="{by}" width="{bw}" height="18" rx="9" '
        'fill="rgba(255,255,255,0.08)" stroke="rgba(255,255,255,0.14)" '
        'stroke-width="1.5" /></g>'
    )
    if share:
        body.append(
            f'  <path d="M{bx + 9} {by + 9} '
            f'H{bx + 9 + (bw - 18) * share:.1f}" '
            'stroke="url(#bar)" stroke-width="18" stroke-linecap="round" '
            'pathLength="100" stroke-dasharray="100" '
            'stroke-dashoffset="100" filter="url(#glowline)"'
            f'{_anim("rc-draw", 0.9, 1.5, "ease-out")} />'
        )
    defs = _defs(
        '    <filter id="grey"><feColorMatrix type="matrix" values="'
        '.2 .5 .1 0 0  .2 .5 .1 0 0  .2 .5 .1 0 0  0 0 0 1 0" />'
        "</filter>",
        f'    <linearGradient id="bar" gradientUnits="userSpaceOnUse" '
        f'x1="{bx}" y1="0" x2="{bx + bw}" y2="0">'
        f'<stop offset="0" stop-color="{CYAN}" />'
        f'<stop offset="1" stop-color="{MAGENTA}" /></linearGradient>',
    )
    body.append(_footer(2))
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
    """Slide 4: an outlined neon "#1", the chain's logo on a glass card,
    its name and the order count in a lime pill."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    body = _night(3)
    body.append(_header(icons_dir, text, fonts))
    lines = _wrap(text.fill(text.top_chain_title), fonts.black, 54,
                  TEXT_W)[:2]
    body += _centered_lines(lines, 250, 54, WHITE, 0.25, step=1.22)

    # Outlined "#1" glowing behind the card
    body.append(
        f'  <g class="in"{_anim("rc-zoom", 0.7, 0.5)}>'
        f'<g{_loop("nn-pulse", 2.6, 1.4)}>'
        + _text(450, 640, "#1", 300, "none", anchor="middle",
                extra=f' stroke="{MAGENTA}" stroke-width="5" '
                'filter="url(#glow)" letter-spacing="-8"')
        + "</g></g>"
    )
    # Glass card with the logo on a white chip
    w, h = 660, 300
    x, y = 450 - w / 2, 610
    logo = brands_dir / f"{chain}.png"
    ratio = _image_ratio(str(logo))
    chip_w, chip_h = w - 100, h - 100
    logo_w = min(chip_w - 80, (chip_h - 50) / ratio)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.7, 0.9)}>'
        + _glass(x, y, w, h, 44, "rgba(255,255,255,0.28)")
        + f'<rect x="{x + 50}" y="{y + 50}" width="{chip_w}" '
        f'height="{chip_h}" rx="30" fill="{WHITE}" />'
        + _image_centered(logo, 450, y + h / 2, logo_w)
        + "</g>"
    )
    body += [
        _neon_line(f"M{x - 30} {y + h + 40} H{x + w + 30}", CYAN, 1.2, 3,
                   0.8),
        f'  <g class="in"{_anim("rc-zoom", 0.4, 1.8)}>'
        f'<circle cx="{x - 30}" cy="{y + h + 40}" r="7" fill="{CYAN}" />'
        f'<circle cx="{x + w + 30}" cy="{y + h + 40}" r="7" fill="{CYAN}" />'
        "</g>",
    ]
    name_px = _fit(chain_label, fonts.black, 90, TEXT_W, -0.02)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.55, 1.4)}>'
        + _text(450, 1110, chain_label, name_px, WHITE, anchor="middle",
                extra=f' letter-spacing="{-0.02 * name_px:.2f}"')
        + "</g>"
    )
    label = text.fill(text.top_chain_orders, orders=orders)
    pill_px = _fit(label, fonts.black, 46, 680)
    pill_w = _text_width(label, fonts.black, pill_px) + 100
    pill_h = 100
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.6)}>'
        f'<rect x="{450 - pill_w / 2:.1f}" y="1180" width="{pill_w:.1f}" '
        f'height="{pill_h}" rx="{pill_h / 2}" fill="rgba(182,255,59,0.1)" '
        f'stroke="{LIME}" stroke-width="3" filter="url(#glow)" />'
        + _text(450, 1180 + pill_h / 2 + 16, label, pill_px, LIME,
                anchor="middle")
        + "</g>"
    )
    body.append(_footer(3))
    return _svg(width, height, body, _defs(), _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_5


def _burst(x: float, y: float, r: float, color: str, delay: float) -> str:
    """Neon firework: 12 rays bursting on a loop."""
    rays = []
    for k in range(12):
        a = math.radians(k * 30)
        rays.append(
            f'<path d="M{math.cos(a) * r * 0.3:.1f} '
            f'{math.sin(a) * r * 0.3:.1f} L{math.cos(a) * r:.1f} '
            f'{math.sin(a) * r:.1f}" stroke="{color}" stroke-width="4" '
            'stroke-linecap="round" />'
        )
    return (
        f'  <g transform="translate({x} {y})"><g class="in"'
        f'{_loop("nn-burst", 2.8, delay, "ease-out")}>'
        f'<g filter="url(#glow)">{"".join(rays)}</g></g></g>'
    )


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 5: neon fireworks, the greeting, the new year in a cyan to
    magenta gradient and a synthwave horizon with the MWG pill."""
    body = _night(4)
    body.append(_header(icons_dir, text, fonts))
    body += [
        _burst(180, 330, 90, MAGENTA, 0.3),
        _burst(720, 290, 70, CYAN, 1.2),
        _burst(470, 430, 46, LIME, 2.0),
    ]
    title = text.fill(text.outro_title)
    year = text.fill(text.next_year)
    wish = text.fill(text.outro_wish)
    title_px = _fit(title, fonts.black, 80, TEXT_W, -0.02)
    year_px = _fit(year, fonts.black, 300, TEXT_W, -0.04)
    body += _centered_lines([title], 640, title_px, WHITE, 0.4)
    year_base = 670 + 0.76 * year_px
    body.append(
        f'  <g class="in"{_anim("rc-zoom", 0.8, 0.7)}>'
        + _text(450, year_base, year, year_px, "url(#year)",
                anchor="middle",
                extra=f' letter-spacing="{-0.04 * year_px:.2f}"')
        + "</g>"
    )
    wish_px = _fit(wish, fonts.semibold, 36, TEXT_W, min_size=26)
    wish_lines = _wrap(wish, fonts.semibold, wish_px, TEXT_W)[:2]
    body += _centered_lines(wish_lines, year_base + 90, wish_px, SOFT, 1.1,
                            step=1.35, weight=600)

    # Synthwave horizon: glowing line and a perspective grid below
    hy = 1200
    grid = []
    for k in range(-6, 7):
        grid.append(
            f'<path d="M{450 + k * 30} {hy} L{450 + k * 190} {CANVAS_H}" '
            'stroke="rgba(255,61,240,0.45)" stroke-width="2" />'
        )
    for j, gy in enumerate((1225, 1262, 1312, 1378, 1462, 1570)):
        grid.append(
            f'<path d="M0 {gy} H{CANVAS_W}" stroke="rgba(255,61,240,'
            f'{0.25 + j * 0.06:.2f})" stroke-width="2" />'
        )
    body.append(
        f'  <g{_anim("rc-fade", 0.8, 1.2, "linear")}>' + "".join(grid)
        + "</g>"
    )
    body.append(_neon_line(f"M0 {hy} H{CANVAS_W}", MAGENTA, 1.0, 4, 1.0))
    pw, ph = 260, 88
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.6)}>'
        + _glass(450 - pw / 2, 1290, pw, ph, ph / 2,
                 "rgba(255,255,255,0.35)")
        + f'<rect x="{450 - pw / 2 + 12}" y="1302" width="{pw - 24}" '
        f'height="{ph - 24}" rx="{(ph - 24) / 2}" fill="{WHITE}" />'
        + _image_centered(icons_dir / "mwg_logo.png", 450, 1290 + ph / 2,
                          160)
        + "</g>"
    )
    defs = _defs(
        f'    <linearGradient id="year" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0" stop-color="{CYAN}" />'
        f'<stop offset="1" stop-color="{MAGENTA}" /></linearGradient>'
    )
    body.append(_footer(4))
    return _svg(width, height, body, defs, _css(fonts, (600, 900)))
