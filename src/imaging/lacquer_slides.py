# The 5 recap slides in a modern Tết lacquer style: deep vermilion and
# lacquer red (one cream slide), gold as the line and type accent, flat
# Vietnamese Tết motifs drawn in code (auspicious cloud scrolls, hanging
# lanterns, coin lattice, a few apricot blossoms) inside gold double-line
# frames. No 3D artwork.
#   image_1  cover: lanterns, "Cùng MWG nhìn lại", the year between gold
#            dividers, a gold "BẮT ĐẦU NÀO" plaque
#   image_2  the order count in a gold medallion, savings and total spend
#            on cream plaques
#   image_3  cream slide: "n/6" medallion and 6 chain plaques, the visited
#            ones sealed with a red stamp
#   image_4  the most bought chain on a framed cream plaque under a "#1"
#            medallion, its name and order count
#   image_5  the greeting with lanterns, a blossom branch and clouds
# Every slide has the frame, an MWG plaque with "RECAP <year>" and 5
# diamond page marks. Same data, copy (SlideText) and builder signatures as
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

RED = "#b3121f"
LACQUER = "#8e0f1a"
CREAM = "#fbf0dc"
GOLD = "#e9b949"
PALE = "#f7d98a"
DEEP_GOLD = "#c4922a"
LANTERN = "#e23a2a"
JADE = "#1e7a4a"
INK = "#4a0a10"
MUTED = "rgba(74,10,16,0.6)"

SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
TEXT_W = 740
# Frame insets (outer, inner)
FRAME = (26, 40)

# image_3 plaques
PLAQUE_W, PLAQUE_H = 350, 150
PLAQUE_X = (90, 460)
PLAQUE_Y = (790, 960, 1130)

_EXTRA_CSS = """
  .top { transform-box: fill-box; transform-origin: center top; }
  @keyframes lt-sway {
    0%, 100% { transform: rotate(-4deg); }
    50% { transform: rotate(4deg); }
  }
  @keyframes lt-drift {
    0%, 100% { transform: translateX(0); }
    50% { transform: translateX(26px); }
  }
  @keyframes lt-shimmer {
    0%, 100% { opacity: 0.82; }
    50% { opacity: 1; }
  }
  @keyframes lt-seal {
    0% { opacity: 0; transform: scale(1.8) rotate(-20deg); }
    65% { opacity: 1; transform: scale(0.94) rotate(0deg); }
    100% { opacity: 1; transform: scale(1) rotate(0deg); }
  }
"""


# ------------------------------------------------------------------ motifs


def _css(fonts: PosterFonts, weights: tuple[int, ...]) -> str:
    return _font_face_css(fonts, weights) + _EXTRA_CSS


def _coin_pattern(color: str, opacity: float) -> str:
    """Background lattice of coins (id "coins")."""
    return (
        '    <pattern id="coins" width="120" height="120" '
        'patternUnits="userSpaceOnUse">'
        f'<g fill="none" stroke="{color}" stroke-width="2" '
        f'opacity="{opacity:g}">'
        '<circle cx="60" cy="60" r="22" />'
        '<rect x="53" y="53" width="14" height="14" />'
        '<path d="M0 -6 L6 0 L0 6 L-6 0 Z M120 -6 L126 0 L120 6 L114 0 Z '
        'M0 114 L6 120 L0 126 L-6 120 Z M120 114 L126 120 L120 126 '
        'L114 120 Z" /></g></pattern>'
    )


def _background(color: str) -> list[str]:
    return [
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" fill="{color}" />',
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
        f'fill="url(#coins)"{_anim("rc-fade", 0.8, 0.0, "linear")} />',
    ]


def _frame(color: str) -> list[str]:
    """Gold double-line frame drawing itself, with corner ornaments."""
    outer, inner = FRAME
    body = []
    for inset, stroke in ((outer, 3), (inner, 1.5)):
        body.append(
            f'  <rect x="{inset}" y="{inset}" width="{CANVAS_W - 2 * inset}" '
            f'height="{CANVAS_H - 2 * inset}" rx="10" fill="none" '
            f'stroke="{color}" stroke-width="{stroke}" pathLength="1000" '
            'stroke-dasharray="1000" stroke-dashoffset="1000"'
            f'{_anim("rc-draw", 1.6, 0.1, "ease-in-out")} />'
        )
    corners = []
    for cx, cy, sx, sy in (
        (inner, inner, 1, 1), (CANVAS_W - inner, inner, -1, 1),
        (inner, CANVAS_H - inner, 1, -1),
        (CANVAS_W - inner, CANVAS_H - inner, -1, -1),
    ):
        corners.append(
            f'<g transform="translate({cx} {cy}) scale({sx} {sy})">'
            f'<path d="M0 -8 L8 0 L0 8 L-8 0 Z" fill="{color}" '
            f'transform="translate({outer - inner + 7} {outer - inner + 7})"'
            ' />'
            f'<path d="M14 54 C14 30 30 14 54 14 M24 54 C24 36 36 24 54 24" '
            f'fill="none" stroke="{color}" stroke-width="2.5" '
            'stroke-linecap="round" /></g>'
        )
    body.append(
        f'  <g{_anim("rc-fade", 0.6, 1.2, "linear")}>' + "".join(corners)
        + "</g>"
    )
    return body


def _header(icons_dir: Path, text: SlideText, label_color: str) -> str:
    """Cream plaque with the MWG logo and "RECAP <year>" under it."""
    w, h, y = 220, 76, 66
    x = 450 - w / 2
    return (
        f'  <g class="in"{_anim("rc-drop", 0.5, 0.2)}>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" '
        f'fill="{CREAM}" stroke="{GOLD}" stroke-width="4" />'
        + _image_centered(icons_dir / "mwg_logo.png", 450, y + h / 2, 150)
        + _text(450, y + h + 44, f"RECAP {text.fill(text.year)}", 22,
                label_color, 600, "middle", ' letter-spacing="8"')
        + "</g>"
    )


def _page_marks(index: int, color: str, y: float = 1510) -> str:
    """5 diamonds, the current one filled."""
    parts = []
    for i in range(SLIDE_COUNT):
        x = 450 + (i - 2) * 36
        r = 9 if i == index else 7
        fill = color if i == index else "none"
        parts.append(
            f'<path d="M{x} {y - r} L{x + r} {y} L{x} {y + r} L{x - r} {y} Z" '
            f'fill="{fill}" stroke="{color}" stroke-width="2" />'
        )
    return f'  <g{_anim("rc-fade", 0.5, 0.5, "linear")}>' + "".join(parts) \
        + "</g>"


def _divider(y: float, half: float, color: str, delay: float) -> str:
    """Thin gold rules with a diamond in the middle."""
    return (
        f'  <g{_anim("rc-fade", 0.5, delay, "linear")}>'
        f'<path d="M{450 - half} {y} H{434} M{466} {y} H{450 + half}" '
        f'stroke="{color}" stroke-width="2" />'
        f'<path d="M450 {y - 10} L460 {y} L450 {y + 10} L440 {y} Z" '
        f'fill="{color}" />'
        f'<circle cx="{450 - half - 8}" cy="{y}" r="3.5" fill="{color}" />'
        f'<circle cx="{450 + half + 8}" cy="{y}" r="3.5" fill="{color}" />'
        "</g>"
    )


def _cloud(x: float, y: float, scale: float, fill: str, stroke: str,
           delay: float, flip: bool = False) -> str:
    """Auspicious cloud scroll, drifting slowly."""
    sx = -scale if flip else scale
    return (
        f'  <g transform="translate({x} {y}) scale({sx:g} {scale:g})">'
        f'<g{_anim("rc-fade", 0.8, delay, "linear")}>'
        f'<g{_loop("lt-drift", 7.0, delay)}>'
        '<path d="M-96 24 C-112 24 -112 2 -94 -2 C-98 -26 -66 -36 -52 -20 '
        'C-44 -46 -4 -50 8 -26 C22 -44 58 -40 60 -14 C80 -20 102 -6 96 12 '
        f'C108 16 104 24 96 24 Z" fill="{fill}" stroke="{stroke}" '
        'stroke-width="4" stroke-linejoin="round" />'
        '<path d="M-62 8 c0 -12 18 -12 18 0 c0 8 -12 8 -12 2 '
        'M0 2 c0 -16 24 -16 24 0 c0 10 -16 10 -16 2 '
        'M58 12 c0 -10 15 -10 15 0" '
        f'fill="none" stroke="{stroke}" stroke-width="4" '
        'stroke-linecap="round" />'
        "</g></g></g>"
    )


def _lantern(x: float, top: float, length: float, scale: float,
             delay: float) -> str:
    """Flat hanging lantern swaying from its string."""
    cy = top + length + 12 + 62 * scale
    rx, ry = 58 * scale, 62 * scale
    cap_w = 46 * scale
    bottom = cy + ry
    tassel = "".join(
        f'<path d="M{x + dx:.1f} {bottom + 12 * scale:.1f} '
        f'V{bottom + 58 * scale:.1f}" stroke="{GOLD}" stroke-width="3" '
        'stroke-linecap="round" />'
        for dx in (-8 * scale, 0, 8 * scale)
    )
    return (
        f'  <g class="top"{_loop("lt-sway", 3.4, delay)}>'
        f'<path d="M{x} {top} V{top + length}" stroke="{GOLD}" '
        'stroke-width="2.5" />'
        f'<rect x="{x - cap_w / 2:.1f}" y="{top + length:.1f}" '
        f'width="{cap_w:.1f}" height="{14 * scale:.1f}" rx="3" '
        f'fill="{GOLD}" />'
        f'<ellipse cx="{x}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" '
        f'fill="{LANTERN}" stroke="{GOLD}" stroke-width="3" />'
        f'<ellipse cx="{x}" cy="{cy:.1f}" rx="{rx * 0.5:.1f}" '
        f'ry="{ry:.1f}" fill="none" stroke="{GOLD}" stroke-width="2" />'
        f'<path d="M{x} {cy - ry:.1f} V{cy + ry:.1f}" stroke="{GOLD}" '
        'stroke-width="2" />'
        f'<path d="M{x} {cy - 14 * scale:.1f} l{14 * scale:.1f} '
        f'{14 * scale:.1f} l{-14 * scale:.1f} {14 * scale:.1f} '
        f'l{-14 * scale:.1f} {-14 * scale:.1f} Z" fill="{PALE}" />'
        f'<rect x="{x - cap_w / 2:.1f}" y="{bottom - 2:.1f}" '
        f'width="{cap_w:.1f}" height="{14 * scale:.1f}" rx="3" '
        f'fill="{GOLD}" />'
        + tassel
        + f'<circle cx="{x}" cy="{bottom + 14 * scale:.1f}" '
        f'r="{5 * scale:.1f}" fill="{GOLD}" />'
        "</g>"
    )


def _blossom(x: float, y: float, scale: float, delay: float) -> str:
    petals = "".join(
        f'<circle cx="0" cy="-13" r="11" fill="{PALE}" '
        f'transform="rotate({k * 72})" />'
        for k in range(5)
    )
    return (
        f'  <g transform="translate({x} {y}) scale({scale})">'
        f'<g class="in"{_anim("rc-pop", 0.5, delay)}>{petals}'
        f'<circle r="6" fill="{RED}" />'
        f'<circle r="2.5" fill="{GOLD}" /></g></g>'
    )


def _medallion(cx: float, cy: float, r: float, fill: str, ring: str,
               delay: float) -> str:
    """Round medallion with a double ring and a dotted outer ring."""
    return (
        f'  <g class="in"{_anim("rc-pop", 0.7, delay)}>'
        f'<circle cx="{cx}" cy="{cy}" r="{r + 18}" fill="none" '
        f'stroke="{ring}" stroke-width="5" stroke-linecap="round" '
        'stroke-dasharray="0.1 16" />'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" '
        f'stroke="{ring}" stroke-width="6" />'
        f'<circle cx="{cx}" cy="{cy}" r="{r - 13}" fill="none" '
        f'stroke="{ring}" stroke-width="2" /></g>'
    )


def _plaque(x: float, y: float, w: float, h: float, fill: str,
            border: str, extra: str = "") -> str:
    """Rounded plaque with a double border."""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="22" '
        f'fill="{fill}" stroke="{border}" stroke-width="4"{extra} />'
        f'<rect x="{x + 9}" y="{y + 9}" width="{w - 18}" height="{h - 18}" '
        f'rx="15" fill="none" stroke="{border}" stroke-width="1.5" />'
    )


def _centered(y: float, value: str, size: float, color: str, delay: float,
              weight: int = 900, anim: str = "rc-rise") -> str:
    return (
        f'  <g class="in"{_anim(anim, 0.55, delay)}>'
        + _text(450, y, value, size, color, weight, "middle",
                f' letter-spacing="{-0.01 * size:.2f}"')
        + "</g>"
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
    """Slide 1: vermilion, two lanterns, the title, the gold year between
    dividers and the start plaque."""
    defs = _coin_pattern(GOLD, 0.09)
    body = _background(RED) + _frame(GOLD)
    body += [
        _lantern(150, 40, 120, 1.15, 0.0),
        _lantern(750, 40, 180, 1.0, 0.8),
        _header(icons_dir, text, PALE),
    ]
    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.black, 88, TEXT_W) for line in lines)
    for i, line in enumerate(lines):
        body.append(_centered(600 + i * size * 1.1, line, size, PALE,
                              0.4 + i * 0.12))
    top = 600 + (len(lines) - 1) * size * 1.1
    body.append(_divider(top + 74, 200, GOLD, 0.8))
    year = text.fill(text.year)
    year_px = _fit(year, fonts.black, 280, TEXT_W, -0.03)
    year_y = top + 110 + 0.73 * year_px
    body.append(
        f'  <g class="in"{_anim("rc-zoom", 0.8, 0.9)}>'
        f'<g{_loop("lt-shimmer", 2.6, 2.0)}>'
        + _text(450, year_y, year, year_px, GOLD, anchor="middle",
                extra=f' letter-spacing="{-0.03 * year_px:.2f}"')
        + "</g></g>"
    )
    body.append(_divider(year_y + 60, 200, GOLD, 1.1))

    # Start plaque
    label = text.fill(text.cover_ribbon)
    label_px = _fit(label, fonts.black, 36, 520)
    w = _text_width(label, fonts.black, label_px, 4) + 140
    h = 96
    y = 1170
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.6, 1.4)}>'
        f'<rect x="{450 - w / 2:.1f}" y="{y}" width="{w:.1f}" height="{h}" '
        f'rx="{h / 2}" fill="{GOLD}" />'
        f'<rect x="{450 - w / 2 + 8:.1f}" y="{y + 8}" width="{w - 16:.1f}" '
        f'height="{h - 16}" rx="{h / 2 - 8}" fill="none" stroke="{LACQUER}" '
        'stroke-width="2" />'
        + _text(450, y + h / 2 + 13, label, label_px, LACQUER,
                anchor="middle", extra=' letter-spacing="4"')
        + "</g>"
    )
    body += [
        _cloud(150, 1420, 0.9, LACQUER, GOLD, 1.6),
        _cloud(760, 1405, 0.8, LACQUER, GOLD, 1.8, flip=True),
        _page_marks(0, GOLD),
    ]
    return _svg(width, height, body, defs, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_2


def _amount_plaque(y: float, glyph: str, glyph_color: str, label: str,
                   value: str, value_color: str, fonts: PosterFonts,
                   delay: float) -> str:
    x, w, h = 90, 720, 170
    value_px = _fit(value, fonts.black, 66, w - 230, -0.02)
    return (
        f'  <g class="in"{_anim("rc-rise", 0.6, delay)}>'
        + _plaque(x, y, w, h, CREAM, GOLD)
        + f'<circle cx="{x + 92}" cy="{y + h / 2}" r="50" fill="{RED}" '
        f'stroke="{GOLD}" stroke-width="4" />'
        + _text(x + 92, y + h / 2 + 17, glyph, 48, GOLD, anchor="middle")
        + _text(x + 176, y + 66, label, 25, MUTED, 600,
                extra=' letter-spacing="3"')
        + _text(x + 172, y + 132, value, value_px, value_color,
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
    """Slide 2: lacquer red, the order count in a gold medallion, savings
    and total spend on cream plaques."""
    defs = _coin_pattern(GOLD, 0.07)
    body = _background(LACQUER) + _frame(GOLD)
    body.append(_header(icons_dir, text, PALE))
    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    count = format_count(data.order_count)
    body.append(_centered(300, title, _fit(title, fonts.semibold, 44,
                                           TEXT_W), PALE, 0.3, 600))
    mx, my, mr = 450, 520, 170
    body.append(_medallion(mx, my, mr, RED, GOLD, 0.45))
    count_px = _fit(count, fonts.black, 190, 2 * mr - 70, -0.03)
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.6, 0.7)}>'
        + _text(mx, my + 0.36 * count_px, count, count_px, GOLD,
                anchor="middle",
                extra=f' letter-spacing="{-0.03 * count_px:.2f}"')
        + "</g>"
    )
    body.append(_centered(800, subtitle,
                          _fit(subtitle, fonts.black, 50, TEXT_W), PALE,
                          0.9))
    body.append(_divider(860, 160, GOLD, 1.0))
    body.append(_amount_plaque(
        920, "%", GOLD, text.fill(text.savings_label),
        format_money(data.savings), JADE, fonts, 1.15,
    ))
    body.append(_amount_plaque(
        1120, "đ", GOLD, text.fill(text.spend_label),
        format_money(data.total_spend), RED, fonts, 1.35,
    ))
    body += [
        _blossom(740, 300, 1.1, 1.6),
        _blossom(790, 350, 0.8, 1.7),
        _blossom(160, 380, 0.9, 1.8),
        _cloud(170, 1420, 0.8, RED, GOLD, 1.8),
        _cloud(740, 1430, 0.7, RED, GOLD, 2.0, flip=True),
        _page_marks(1, GOLD),
    ]
    return _svg(width, height, body, defs, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_3


def _seal(cx: float, cy: float, delay: float) -> str:
    """Red square seal with a gold check (marks a visited chain)."""
    return (
        f'  <g transform="translate({cx} {cy}) rotate(-8)">'
        f'<g class="in"{_anim("lt-seal", 0.45, delay)}>'
        f'<rect x="-26" y="-26" width="52" height="52" rx="8" fill="{RED}" '
        f'stroke="{GOLD}" stroke-width="3" />'
        '<path d="M-12 1 l8 8 l16 -17" fill="none" '
        f'stroke="{PALE}" stroke-width="5.5" stroke-linecap="round" '
        'stroke-linejoin="round" /></g></g>'
    )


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
    """Slide 3: cream, "n/6" in a red medallion and the 6 chain plaques;
    visited ones bright and sealed, the others faded."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    defs = "\n".join((
        _coin_pattern(RED, 0.06),
        '    <filter id="grey"><feColorMatrix type="matrix" values="'
        '.2 .5 .1 0 0  .2 .5 .1 0 0  .2 .5 .1 0 0  0 0 0 1 0" />'
        "</filter>",
    ))
    body = _background(CREAM) + _frame(DEEP_GOLD)
    body.append(_header(icons_dir, text, DEEP_GOLD))
    lines = text.lines(text.network_title)[:2]
    size = min(_fit(line, fonts.black, 62, TEXT_W) for line in lines)
    for i, line in enumerate(lines):
        body.append(_centered(290 + i * size * 1.12, line, size, RED,
                              0.3 + i * 0.1))

    mx, my, mr = 450, 520, 92
    body.append(_medallion(mx, my, mr, RED, GOLD, 0.5))
    count = f"{len(visited_set)}/{len(CHAINS)}"
    count_px = _fit(count, fonts.black, 86, 2 * mr - 36, -0.02)
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.6, 0.7)}>'
        + _text(mx, my + 0.36 * count_px, count, count_px, GOLD,
                anchor="middle", extra=' letter-spacing="-2"')
        + "</g>"
    )
    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    if unit:
        body.append(_centered(my + mr + 76, unit,
                              _fit(unit, fonts.black, 40, TEXT_W), RED,
                              0.85))

    for i, chain in enumerate(CHAINS):
        lit = chain in visited_set
        x, y = PLAQUE_X[i % 2], PLAQUE_Y[i // 2]
        logo = brands_dir / f"{chain}.png"
        ratio = _image_ratio(str(logo))
        logo_w = min(PLAQUE_W - 90, (PLAQUE_H - 64) / ratio)
        state = "lit" if lit else "dim"
        if lit:
            plaque = (
                _plaque(x, y, PLAQUE_W, PLAQUE_H, "#fffaf0", GOLD)
                + _image_centered(logo, x + PLAQUE_W / 2, y + PLAQUE_H / 2,
                                  logo_w)
            )
        else:
            plaque = (
                f'<rect x="{x + 2}" y="{y + 2}" width="{PLAQUE_W - 4}" '
                f'height="{PLAQUE_H - 4}" rx="22" fill="none" '
                'stroke="rgba(196,146,42,0.55)" stroke-width="3" '
                'stroke-dasharray="10 9" />'
                + _image_centered(logo, x + PLAQUE_W / 2, y + PLAQUE_H / 2,
                                  logo_w,
                                  ' filter="url(#grey)" opacity="0.3"')
            )
        body.append(
            f'  <g class="in station {state}-{chain}"'
            f'{_anim("rc-rise", 0.5, 1.0 + i * 0.1)}>{plaque}</g>'
        )
        if lit:
            body.append(_seal(x + PLAQUE_W - 18, y + 16, 1.7 + i * 0.12))
    body += [
        _cloud(170, 1400, 0.75, CREAM, RED, 2.0),
        _cloud(740, 1410, 0.7, CREAM, RED, 2.2, flip=True),
        _page_marks(2, RED),
    ]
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
    """Slide 4: vermilion, lanterns, the chain's logo on a framed cream
    plaque under the "#1" medallion, its name and order count."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    defs = _coin_pattern(GOLD, 0.09)
    body = _background(RED) + _frame(GOLD)
    body += [
        _lantern(130, 40, 40, 0.85, 0.3),
        _lantern(770, 40, 40, 0.85, 1.1),
        _header(icons_dir, text, PALE),
    ]
    lines = _wrap(text.fill(text.top_chain_title), fonts.black, 52,
                  TEXT_W - 140)[:3]
    for i, line in enumerate(lines):
        body.append(_centered(300 + i * 64, line, 52, PALE, 0.3 + i * 0.1))

    # Framed plaque with the logo
    w, h, cy = 620, 300, 790
    logo = brands_dir / f"{chain}.png"
    ratio = _image_ratio(str(logo))
    logo_w = min(w - 140, (h - 130) / ratio)
    body.append(
        f'  <g class="in"{_anim("rc-zoom", 0.7, 0.7)}>'
        + _plaque(450 - w / 2, cy - h / 2, w, h, CREAM, GOLD)
        + "".join(
            f'<path d="M{450 + sx * (w / 2 - 30)} {cy + sy * (h / 2 - 54)} '
            f'V{cy + sy * (h / 2 - 30)} H{450 + sx * (w / 2 - 54)}" '
            f'fill="none" stroke="{RED}" stroke-width="3" />'
            for sx in (-1, 1) for sy in (-1, 1)
        )
        + _image_centered(logo, 450, cy + 16, logo_w)
        + "</g>"
    )
    body.append(_medallion(450, cy - h / 2, 62, GOLD, PALE, 1.1))
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.5, 1.3)}>'
        + _text(450, cy - h / 2 + 22, "#1", 60, LACQUER, anchor="middle",
                extra=' letter-spacing="-2"')
        + "</g>"
    )
    name_px = _fit(chain_label, fonts.black, 84, TEXT_W, -0.02)
    body.append(_centered(1060, chain_label, name_px, PALE, 1.4))
    label = text.fill(text.top_chain_orders, orders=orders)
    pill_px = _fit(label, fonts.black, 44, 620)
    pill_w = _text_width(label, fonts.black, pill_px) + 110
    pill_h = 96
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.6)}>'
        f'<rect x="{450 - pill_w / 2:.1f}" y="1110" width="{pill_w:.1f}" '
        f'height="{pill_h}" rx="{pill_h / 2}" fill="{GOLD}" />'
        + _text(450, 1110 + pill_h / 2 + 15, label, pill_px, LACQUER,
                anchor="middle")
        + "</g>"
    )
    body += [
        _cloud(170, 1400, 0.85, LACQUER, GOLD, 1.8),
        _cloud(740, 1390, 0.75, LACQUER, GOLD, 2.0, flip=True),
        _page_marks(3, GOLD),
    ]
    return _svg(width, height, body, defs, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_5


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 5: vermilion, three lanterns, a blossom branch, the greeting,
    the new year in gold, the wish and the MWG plaque."""
    defs = _coin_pattern(GOLD, 0.09)
    body = _background(RED) + _frame(GOLD)
    body += [
        _lantern(140, 40, 150, 1.0, 0.0),
        _lantern(450, 40, 300, 1.25, 0.6),
        _lantern(760, 40, 190, 1.0, 1.2),
    ]
    # blossom branch, lower right corner
    body.append(
        '  <path d="M860 1320 C800 1290 760 1250 720 1180 '
        'M780 1270 C800 1230 800 1200 790 1170 M745 1225 C700 1220 670 1200 '
        f'650 1170" fill="none" stroke="{DEEP_GOLD}" stroke-width="7" '
        'stroke-linecap="round" pathLength="100" stroke-dasharray="100" '
        f'stroke-dashoffset="100"{_anim("rc-draw", 1.0, 1.5, "ease-out")} />'
    )
    for i, (x, y, s) in enumerate((
        (720, 1180, 1.2), (790, 1170, 1.0), (650, 1170, 1.05),
        (770, 1245, 0.8), (830, 1300, 0.9),
    )):
        body.append(_blossom(x, y, s, 2.0 + i * 0.1))

    title = text.fill(text.outro_title)
    year = text.fill(text.next_year)
    wish = text.fill(text.outro_wish)
    title_px = _fit(title, fonts.black, 78, TEXT_W, -0.01)
    body.append(_centered(700, title, title_px, PALE, 0.8))
    body.append(_divider(748, 180, GOLD, 1.0))
    year_px = _fit(year, fonts.black, 250, TEXT_W, -0.03)
    year_y = 790 + 0.73 * year_px
    body.append(
        f'  <g class="in"{_anim("rc-zoom", 0.8, 1.1)}>'
        f'<g{_loop("lt-shimmer", 2.6, 2.2)}>'
        + _text(450, year_y, year, year_px, GOLD, anchor="middle",
                extra=f' letter-spacing="{-0.03 * year_px:.2f}"')
        + "</g></g>"
    )
    wish_px = _fit(wish, fonts.semibold, 34, TEXT_W, min_size=26)
    for i, line in enumerate(_wrap(wish, fonts.semibold, wish_px,
                                   TEXT_W)[:2]):
        body.append(_centered(year_y + 90 + i * 48, line, wish_px, PALE,
                              1.4 + i * 0.1, 600))
    pw, ph = 240, 84
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.8)}>'
        f'<rect x="{450 - pw / 2}" y="1250" width="{pw}" height="{ph}" '
        f'rx="18" fill="{CREAM}" stroke="{GOLD}" stroke-width="4" />'
        + _image_centered(icons_dir / "mwg_logo.png", 450, 1250 + ph / 2,
                          170)
        + "</g>"
    )
    body += [
        _cloud(160, 1440, 0.85, LACQUER, GOLD, 2.0),
        _page_marks(4, GOLD),
    ]
    return _svg(width, height, body, defs, _css(fonts, (600, 900)))
