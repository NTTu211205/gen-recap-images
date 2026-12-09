# The 5 recap slides in a Memphis 80s style: off-white or bold flat
# backgrounds, confetti patterns (squiggles, triangles, circles, zigzags,
# grid dots, terrazzo specks), black-outlined geometric shapes and flat
# cylinders, blocky layouts with type on coloured blocks. No 3D artwork.
#   image_1  cover: shapes composition, "Cùng MWG nhìn lại" on colour
#            blocks, the year with a black offset copy, a start button
#   image_2  the order count, savings and total spend on outlined cards
#   image_3  "n/6 chuỗi MWG" and the 6 chain logo cards, visited ones
#            checked
#   image_4  the most bought chain: logo card on a dotted sun, "#1" badge,
#            name and order count
#   image_5  the greeting with confetti bursts
# Every slide has the MWG logo tag and "RECAP <year> · 0n/05".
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

OFF = "#fdfaf3"
BLACK = "#111111"
TEAL = "#2ec4b6"
PINK = "#ff6fae"
YELLOW = "#ffd23f"
PURPLE = "#7b5cff"
WHITE = "#ffffff"

SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
MARGIN = 60
TEXT_W = CANVAS_W - 2 * MARGIN
OUTLINE = 5

# image_3 chain cards
CARD_W, CARD_H = 375, 165
CARD_X = (MARGIN, CANVAS_W - MARGIN - 375)
CARD_Y = (640, 830, 1020)

_EXTRA_CSS = """
  @keyframes mp-spin-in {
    from { opacity: 0; transform: rotate(-120deg) scale(0.2); }
    to { opacity: 1; transform: none; }
  }
  @keyframes mp-wiggle {
    0%, 100% { transform: translateX(0) rotate(0deg); }
    25% { transform: translateX(6px) rotate(2deg); }
    75% { transform: translateX(-6px) rotate(-2deg); }
  }
  @keyframes mp-slide {
    from { transform: translateX(0); }
    to { transform: translateX(-60px); }
  }
  @keyframes mp-turn { to { transform: rotate(360deg); } }
  @keyframes mp-block {
    from { transform: scaleX(0); }
    to { transform: none; }
  }
"""


# ------------------------------------------------------------------ helpers


def _css(fonts: PosterFonts, weights: tuple[int, ...]) -> str:
    return _font_face_css(fonts, weights) + _EXTRA_CSS


def _patterns() -> str:
    """Grid dots, diagonal stripes and terrazzo specks."""
    specks = (
        (14, 22, PINK), (70, 12, TEAL), (104, 70, YELLOW), (40, 96, PURPLE),
        (88, 112, BLACK), (20, 64, BLACK), (60, 54, PINK),
    )
    terrazzo = "".join(
        f'<rect x="{x}" y="{y}" width="9" height="5" rx="2" fill="{c}" '
        f'transform="rotate({(x * 7) % 180} {x + 4} {y + 2})" />'
        for x, y, c in specks
    )
    return (
        '    <pattern id="mp-dots" width="22" height="22" '
        'patternUnits="userSpaceOnUse">'
        f'<circle cx="11" cy="11" r="3.2" fill="{BLACK}" /></pattern>\n'
        '    <pattern id="mp-stripes" width="18" height="18" '
        'patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
        f'<rect width="7" height="18" fill="{BLACK}" /></pattern>\n'
        '    <pattern id="mp-terrazzo" width="130" height="130" '
        f'patternUnits="userSpaceOnUse">{terrazzo}</pattern>'
    )


def _bg(color: str, terrazzo: bool = True) -> list[str]:
    body = [f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
            f'fill="{color}" />']
    if terrazzo:
        body.append(
            f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
            'fill="url(#mp-terrazzo)" opacity="0.55" />'
        )
    return body


def _o(width: float = OUTLINE) -> str:
    """Black outline attributes (once per element)."""
    return (f'stroke="{BLACK}" stroke-width="{width:g}" '
            'stroke-linejoin="round" stroke-linecap="round"')


def _squiggle(x: float, y: float, length: float, color: str,
              amp: float = 18, step: float = 44, width: float = 10,
              delay: float = 0.0) -> str:
    n = max(2, int(length // step))
    d = f"M{x:g} {y:g}"
    for i in range(n):
        sign = -1 if i % 2 == 0 else 1
        d += f" q{step / 2:g} {sign * amp * 2:g} {step:g} 0"
    return (
        f'  <g class="in"{_loop("mp-wiggle", 2.6, delay)}>'
        f'<path d="{d}" fill="none" stroke="{color}" '
        f'stroke-width="{width:g}" stroke-linecap="round" /></g>'
    )


def _zigzag(x: float, y: float, length: float, color: str,
            h: float = 18, step: float = 26, width: float = 8) -> str:
    pts = []
    for i in range(int(length // step) + 1):
        pts.append(f"{x + i * step:g} {y + (h if i % 2 else 0):g}")
    return (
        f'<polyline points="{" ".join(pts)}" fill="none" stroke="{color}" '
        f'stroke-width="{width:g}" stroke-linejoin="round" '
        'stroke-linecap="round" />'
    )


def _triangle(cx: float, cy: float, size: float, rotation: float,
              fill: str, outline: bool = True) -> str:
    pts = []
    for k in range(3):
        a = math.radians(-90 + k * 120)
        pts.append(f"{cx + size * math.cos(a):.1f} "
                   f"{cy + size * math.sin(a):.1f}")
    stroke = f" {_o(4)}" if outline else ""
    return (
        f'<polygon points="{" ".join(pts)}" fill="{fill}"{stroke} '
        f'transform="rotate({rotation} {cx} {cy})" />'
    )


def _cylinder(cx: float, top: float, w: float, h: float, fill: str) -> str:
    """Flat cylinder: body and a lighter top ellipse, outlined."""
    ry = w * 0.18
    return (
        f'<path d="M{cx - w / 2:g} {top:g} V{top + h:g} '
        f'A{w / 2:g} {ry:g} 0 0 0 {cx + w / 2:g} {top + h:g} '
        f'V{top:g} Z" fill="{fill}" {_o(4)} />'
        f'<ellipse cx="{cx:g}" cy="{top:g}" rx="{w / 2:g}" ry="{ry:g}" '
        f'fill="{WHITE}" {_o(4)} />'
    )


def _pop(content: str, delay: float, spin: bool = False) -> str:
    name = "mp-spin-in" if spin else "rc-pop"
    return f'  <g class="in"{_anim(name, 0.6, delay)}>{content}</g>'


def _confetti(items: Sequence[tuple], delay: float = 0.6) -> list[str]:
    """(kind, x, y, size, colour, rotation) small shapes, spinning in."""
    out = []
    for i, (kind, x, y, s, c, r) in enumerate(items):
        if kind == "tri":
            shape = _triangle(x, y, s, r, c, outline=False)
        elif kind == "ring":
            shape = (f'<circle cx="{x}" cy="{y}" r="{s}" fill="none" '
                     f'stroke="{c}" stroke-width="6" />')
        elif kind == "dot":
            shape = f'<circle cx="{x}" cy="{y}" r="{s}" fill="{c}" />'
        else:  # bar
            shape = (f'<rect x="{x - s}" y="{y - 5}" width="{2 * s}" '
                     f'height="10" rx="5" fill="{c}" '
                     f'transform="rotate({r} {x} {y})" />')
        out.append(_pop(shape, delay + i * 0.05, spin=True))
    return out


def _header(icons_dir: Path, text: SlideText, index: int,
            fonts: PosterFonts) -> list[str]:
    x, y, w, h = MARGIN, 52, 200, 76
    label = f"RECAP {text.fill(text.year)} · {index + 1:02d}/{SLIDE_COUNT:02d}"
    lw = _text_width(label, fonts.semibold, 24, 2) + 40
    lx = CANVAS_W - MARGIN - lw
    return [
        f'  <g class="in"{_anim("rc-drop", 0.5, 0.05)}>'
        f'<rect x="{x + 8}" y="{y + 8}" width="{w}" height="{h}" rx="14" '
        f'fill="{BLACK}" />'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" '
        f'fill="{WHITE}" {_o(4)} />'
        + _image_centered(icons_dir / "mwg_logo.png", x + w / 2, y + h / 2,
                          150)
        + "</g>",
        f'  <g class="in"{_anim("rc-drop", 0.5, 0.15)}>'
        f'<rect x="{lx:.1f}" y="{y + 14}" width="{lw:.1f}" height="48" '
        f'fill="{BLACK}" />'
        + _text(lx + 20, y + 46, label, 24, WHITE, 600,
                extra=' letter-spacing="2"')
        + "</g>",
    ]


def _block_line(x: float, baseline: float, value: str, size: float,
                block: str, fonts: PosterFonts, delay: float,
                color: str = BLACK, anchor: str = "start") -> str:
    """Text on a coloured block that wipes in behind it."""
    w = _text_width(value, fonts.black, size, -0.015 * size) + 36
    left = x - 18 if anchor == "start" else x - w / 2
    top = baseline - size * 0.86
    h = size * 1.12
    return (
        f'  <g class="left"{_anim("mp-block", 0.45, delay)}>'
        f'<rect x="{left:.1f}" y="{top:.1f}" width="{w:.1f}" '
        f'height="{h:.1f}" fill="{block}" /></g>\n'
        f'  <g class="in"{_anim("rc-rise", 0.5, delay + 0.15)}>'
        + _text(x, baseline, value, size, color, anchor=anchor,
                extra=f' letter-spacing="{-0.015 * size:.2f}"')
        + "</g>"
    )


def _shadow_text(x: float, baseline: float, value: str, size: float,
                 fill: str, delay: float, anchor: str = "start",
                 offset: float = 9, tracking: float = -0.04) -> str:
    """Big text with a black offset copy behind it."""
    extra = f' letter-spacing="{tracking * size:.2f}"'
    return (
        f'  <g class="in"{_anim("rc-pop", 0.7, delay)}>'
        + _text(x + offset, baseline + offset, value, size, BLACK,
                anchor=anchor, extra=extra)
        + _text(x, baseline, value, size, fill, anchor=anchor, extra=extra)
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
    """Slide 1: off-white terrazzo, the shapes composition, the title on
    colour blocks, the year and the start button."""
    body = _bg(OFF)
    body += [
        _pop(f'<circle cx="680" cy="390" r="175" fill="{PINK}" {_o()} />'
             '<circle cx="680" cy="390" r="175" fill="url(#mp-dots)" '
             'opacity="0.35" />', 0.2),
        _pop(_triangle(220, 360, 120, 12, TEAL), 0.35, spin=True),
        _pop(f'<rect x="380" y="170" width="120" height="120" '
             f'fill="url(#mp-stripes)" {_o(4)} />', 0.5),
        _pop(_cylinder(810, 560, 90, 130, YELLOW), 0.55),
        _squiggle(70, 610, 520, PURPLE, delay=0.4),
        f'  <g{_anim("rc-fade", 0.4, 0.7, "linear")}>'
        + _zigzag(540, 640, 220, BLACK) + "</g>",
    ]
    body += _header(icons_dir, text, 0, fonts)
    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.black, 96, TEXT_W - 40) for line in lines)
    for i, line in enumerate(lines):
        body.append(_block_line(MARGIN + 18, 780 + i * size * 1.22, line,
                                size, (YELLOW, TEAL)[i % 2], fonts,
                                0.6 + i * 0.15))
    year = text.fill(text.year)
    year_px = _fit(year, fonts.black, 300, TEXT_W - 20, -0.04)
    year_base = 780 + size * 1.22 + 90 + 0.74 * year_px
    body.append(_shadow_text(MARGIN, year_base, year, year_px, PURPLE, 1.0))

    # start button: black block, yellow label, triangle arrow, stripes
    label = text.fill(text.cover_ribbon)
    lw = _text_width(label, fonts.black, 38, 2)
    bw, bh = lw + 140, 104
    bx, by = MARGIN, year_base + 90
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.4)}>'
        f'<rect x="{bx + 14}" y="{by + 14}" width="{bw:.1f}" '
        f'height="{bh}" fill="url(#mp-stripes)" />'
        f'<rect x="{bx}" y="{by}" width="{bw:.1f}" height="{bh}" '
        f'fill="{BLACK}" />'
        + _text(bx + 36, by + bh / 2 + 14, label, 38, YELLOW,
                extra=' letter-spacing="2"')
        + f'<g class="in"{_loop("mp-wiggle", 1.6, 2.0)}>'
        + _triangle(bx + bw - 50, by + bh / 2, 24, 90, PINK, outline=False)
        + "</g></g>"
    )
    body += _confetti((
        ("ring", 820, 210, 22, TEAL, 0), ("dot", 120, 200, 12, PINK, 0),
        ("bar", 560, 300, 26, BLACK, 30), ("tri", 790, 1180, 26, PINK, 20),
        ("bar", 800, 1460, 30, TEAL, -30), ("dot", 700, 1300, 10, PURPLE, 0),
        ("ring", 860, 900, 18, PINK, 0),
    ), 0.9)
    return _svg(width, height, body, _patterns(), _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_2


def _stat_card(cx: float, cy: float, rotation: float, band: str,
               glyph: str, label: str, value: str, value_color: str,
               fonts: PosterFonts, delay: float) -> str:
    w, h = 780, 200
    value_px = _fit(value, fonts.black, 70, w - 230, -0.02)
    return (
        f'  <g transform="translate({cx} {cy}) rotate({rotation})">'
        f'<g class="in"{_anim("rc-pop", 0.6, delay)}>'
        f'<rect x="{-w / 2 + 16}" y="{-h / 2 + 16}" width="{w}" '
        f'height="{h}" fill="url(#mp-stripes)" />'
        f'<rect x="{-w / 2}" y="{-h / 2}" width="{w}" height="{h}" '
        f'fill="{WHITE}" {_o()} />'
        f'<rect x="{-w / 2}" y="{-h / 2}" width="150" height="{h}" '
        f'fill="{band}" {_o()} />'
        + _text(-w / 2 + 75, 26, glyph, 76, BLACK, anchor="middle")
        + _text(-w / 2 + 190, -30, label, 26, BLACK, 600,
                extra=' letter-spacing="3"')
        + _text(-w / 2 + 186, 54, value, value_px, value_color,
                extra=f' letter-spacing="{-0.02 * value_px:.2f}"')
        + "</g></g>"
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
    """Slide 2: yellow with grid dots, the order count big with a black
    copy, savings and total spend on outlined cards."""
    body = _bg(YELLOW, terrazzo=False)
    body.append(
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
        'fill="url(#mp-dots)" opacity="0.12" />'
    )
    body += [
        _pop(f'<circle cx="760" cy="740" r="100" fill="{TEAL}" {_o()} />',
             0.3),
        _pop(_triangle(760, 1480, 90, -14, PINK), 0.4, spin=True),
        _squiggle(60, 1500, 420, BLACK, amp=14, step=40, width=8,
                  delay=0.5),
    ]
    body += _header(icons_dir, text, 1, fonts)
    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    body.append(_block_line(MARGIN + 18, 290,
                            title, _fit(title, fonts.black, 52, 520),
                            WHITE, fonts, 0.25))
    count = format_count(data.order_count)
    count_px = _fit(count, fonts.black, 300, TEXT_W - 20, -0.04)
    count_base = 330 + 0.76 * count_px
    body.append(_shadow_text(MARGIN, count_base, count, count_px, PURPLE,
                             0.45))
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 0.7)}>'
        + _text(MARGIN, count_base + 92, subtitle,
                _fit(subtitle, fonts.black, 56, TEXT_W), BLACK,
                extra=' letter-spacing="-0.8"')
        + "</g>"
    )
    body.append(_stat_card(
        450, 1030, -2, TEAL, "%", text.fill(text.savings_label),
        format_money(data.savings), BLACK, fonts, 1.0,
    ))
    body.append(_stat_card(
        450, 1280, 2, PINK, "đ", text.fill(text.spend_label),
        format_money(data.total_spend), PURPLE, fonts, 1.25,
    ))
    body += _confetti((
        ("ring", 120, 860, 20, PURPLE, 0), ("bar", 820, 1130, 26, BLACK, 40),
        ("dot", 640, 300, 12, PINK, 0),
    ), 1.5)
    return _svg(width, height, body, _patterns(), _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_3


def _check_badge(cx: float, cy: float) -> str:
    return (
        f'<circle cx="{cx}" cy="{cy}" r="26" fill="{BLACK}" />'
        f'<path d="M{cx - 11} {cy + 1} l7 8 l15 -17" fill="none" '
        f'stroke="{YELLOW}" stroke-width="6" stroke-linecap="round" '
        'stroke-linejoin="round" />'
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
    """Slide 3: teal, "n/6 chuỗi MWG" and the 6 chain cards; visited ones
    white with a check, the rest dashed and grey."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    body = _bg(TEAL, terrazzo=False)
    body += [
        _pop(f'<circle cx="800" cy="300" r="90" fill="{YELLOW}" {_o()} />'
             '<circle cx="800" cy="300" r="90" fill="url(#mp-dots)" '
             'opacity="0.3" />', 0.3),
        f'  <g{_anim("rc-fade", 0.4, 0.6, "linear")}>'
        + _zigzag(MARGIN, 1290, 300, BLACK) + "</g>",
        _pop(_cylinder(760, 1300, 100, 140, PINK), 0.7),
        _pop(_triangle(560, 1400, 70, 8, PURPLE), 0.8, spin=True),
        _squiggle(MARGIN, 1440, 340, WHITE, amp=14, step=40, width=9,
                  delay=0.6),
    ]
    body += _header(icons_dir, text, 2, fonts)
    lines = text.lines(text.network_title)[:2]
    size = min(_fit(line, fonts.black, 64, 600) for line in lines)
    for i, line in enumerate(lines):
        body.append(_block_line(MARGIN + 18, 250 + i * size * 1.25, line,
                                size, WHITE, fonts, 0.25 + i * 0.12))

    count = f"{len(visited_set)}/{len(CHAINS)}"
    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    count_px = 140
    count_w = _text_width(count, fonts.black, count_px, -0.04 * count_px)
    count_base = 560
    body.append(_shadow_text(MARGIN, count_base, count, count_px, YELLOW,
                             0.5, offset=7))
    if unit:
        body.append(_block_line(
            MARGIN + count_w + 48, count_base - 14, unit,
            _fit(unit, fonts.black, 44, TEXT_W - count_w - 60), WHITE,
            fonts, 0.7,
        ))

    for i, chain in enumerate(CHAINS):
        lit = chain in visited_set
        x, y = CARD_X[i % 2], CARD_Y[i // 2]
        logo = brands_dir / f"{chain}.png"
        ratio = _image_ratio(str(logo))
        logo_w = min(CARD_W - 90, (CARD_H - 70) / ratio)
        state = "lit" if lit else "dim"
        if lit:
            card = (
                f'<rect x="{x + 10}" y="{y + 10}" width="{CARD_W}" '
                f'height="{CARD_H}" fill="{BLACK}" />'
                f'<rect x="{x}" y="{y}" width="{CARD_W}" height="{CARD_H}" '
                f'fill="{WHITE}" {_o(4)} />'
                + _image_centered(logo, x + CARD_W / 2, y + CARD_H / 2,
                                  logo_w)
                + _check_badge(x + CARD_W - 6, y + 6)
            )
        else:
            card = (
                f'<rect x="{x}" y="{y}" width="{CARD_W}" height="{CARD_H}" '
                'fill="rgba(255,255,255,0.18)" stroke="#111111" '
                'stroke-width="4" stroke-dasharray="14 10" />'
                + _image_centered(logo, x + CARD_W / 2, y + CARD_H / 2,
                                  logo_w,
                                  ' filter="url(#grey)" opacity="0.4"')
            )
        body.append(
            f'  <g class="in station {state}-{chain}"'
            f'{_anim("rc-pop", 0.5, 0.9 + i * 0.1)}>{card}</g>'
        )
    defs = _patterns() + (
        '\n    <filter id="grey"><feColorMatrix type="matrix" values="'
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
    """Slide 4: purple, the logo card on a dotted yellow sun, a "#1"
    badge, the chain name and the order count."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    body = _bg(PURPLE, terrazzo=False)
    body += [
        _pop(f'<circle cx="450" cy="780" r="290" fill="{YELLOW}" {_o()} />'
             '<circle cx="450" cy="780" r="290" fill="url(#mp-dots)" '
             'opacity="0.18" />', 0.3),
        f'  <g class="in"{_loop("mp-turn", 30, 0, "linear")}>'
        '<circle cx="450" cy="780" r="350" fill="none" stroke="#111111" '
        'stroke-width="6" stroke-dasharray="4 26" stroke-linecap="round" />'
        "</g>",
        _pop(_triangle(120, 990, 70, -10, TEAL), 0.5, spin=True),
        _pop(f'<rect x="700" y="1000" width="110" height="110" '
             f'fill="url(#mp-stripes)" {_o(4)} />', 0.55),
        _squiggle(MARGIN, 1470, 780, YELLOW, delay=0.5),
    ]
    body += _header(icons_dir, text, 3, fonts)
    lines = _wrap(text.fill(text.top_chain_title), fonts.black, 54,
                  TEXT_W)[:2]
    for i, line in enumerate(lines):
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.5, 0.25 + i * 0.1)}>'
            + _text(MARGIN, 250 + i * 68, line, 54, WHITE,
                    extra=' letter-spacing="-0.8"')
            + "</g>"
        )

    w, h = 580, 250
    logo = brands_dir / f"{chain}.png"
    ratio = _image_ratio(str(logo))
    logo_w = min(w - 120, (h - 100) / ratio)
    body.append(
        '  <g transform="translate(450 780) rotate(-4)">'
        f'<g class="in"{_anim("rc-pop", 0.7, 0.7)}>'
        f'<g{_loop("rc-float", 3.2, 1.6)}>'
        f'<rect x="{-w / 2 + 14}" y="{-h / 2 + 14}" width="{w}" '
        f'height="{h}" fill="{BLACK}" />'
        f'<rect x="{-w / 2}" y="{-h / 2}" width="{w}" height="{h}" '
        f'fill="{WHITE}" {_o()} />'
        + _image_centered(logo, 0, 0, logo_w)
        + "</g></g></g>"
    )
    body.append(
        '  <g transform="translate(720 600) rotate(10)">'
        f'<g class="in"{_anim("mp-spin-in", 0.6, 1.1)}>'
        f'<circle r="82" fill="{PINK}" {_o()} />'
        + _text(0, 24, "#1", 72, BLACK, anchor="middle",
                extra=' letter-spacing="-2"')
        + "</g></g>"
    )
    name_px = _fit(chain_label, fonts.black, 90, TEXT_W - 20, -0.02)
    body.append(_shadow_text(450, 1200, chain_label, name_px, WHITE, 1.35,
                             anchor="middle", offset=6, tracking=-0.02))
    label = text.fill(text.top_chain_orders, orders=orders)
    pill_px = _fit(label, fonts.black, 46, 680)
    pw = _text_width(label, fonts.black, pill_px) + 90
    ph = 96
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.6)}>'
        f'<rect x="{450 - pw / 2 + 10:.1f}" y="1270" width="{pw:.1f}" '
        f'height="{ph}" fill="{BLACK}" />'
        f'<rect x="{450 - pw / 2:.1f}" y="1260" width="{pw:.1f}" '
        f'height="{ph}" fill="{YELLOW}" {_o(4)} />'
        + _text(450, 1260 + ph / 2 + 16, label, pill_px, BLACK,
                anchor="middle")
        + "</g>"
    )
    body += _confetti((
        ("ring", 110, 520, 22, YELLOW, 0), ("bar", 800, 420, 28, TEAL, -30),
        ("dot", 160, 1340, 12, PINK, 0), ("tri", 820, 1380, 24, TEAL, 10),
    ), 1.8)
    return _svg(width, height, body, _patterns(), _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_5


def _burst(cx: float, cy: float, r: float, colors: Sequence[str],
           delay: float) -> str:
    """Confetti burst: triangles and bars radiating out."""
    parts = []
    for k in range(10):
        a = math.radians(k * 36)
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        c = colors[k % len(colors)]
        if k % 2:
            parts.append(_triangle(x, y, 16, k * 36 + 90, c, outline=False))
        else:
            parts.append(
                f'<rect x="{x - 18:.1f}" y="{y - 5:.1f}" width="36" '
                f'height="10" rx="5" fill="{c}" '
                f'transform="rotate({k * 36} {x:.1f} {y:.1f})" />'
            )
    return (
        f'  <g class="in"{_anim("mp-spin-in", 0.8, delay)}>'
        f'<g class="in"{_loop("mp-turn", 24, delay + 1, "linear")}>'
        + "".join(parts) + "</g></g>"
    )


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 5: pink terrazzo, confetti bursts, the greeting on a white
    block, the new year with a black copy, the wish on black."""
    body = _bg(PINK)
    body += [
        _burst(190, 360, 110, (YELLOW, BLACK, TEAL), 0.3),
        _burst(730, 420, 90, (PURPLE, YELLOW, WHITE), 0.6),
        _pop(f'<circle cx="190" cy="360" r="40" fill="{YELLOW}" {_o()} />',
             0.4),
        _pop(f'<circle cx="730" cy="420" r="32" fill="{TEAL}" {_o()} />',
             0.7),
        _pop(_cylinder(140, 1300, 110, 150, TEAL), 0.8),
        _pop(_triangle(780, 1340, 90, 14, YELLOW), 0.9, spin=True),
        _squiggle(300, 1480, 360, BLACK, amp=14, step=40, width=8,
                  delay=0.5),
    ]
    body += _header(icons_dir, text, 4, fonts)
    title = text.fill(text.outro_title)
    year = text.fill(text.next_year)
    wish = text.fill(text.outro_wish)
    title_px = _fit(title, fonts.black, 76, TEXT_W - 40, -0.015)
    body.append(_block_line(450, 720, title, title_px, WHITE, fonts, 1.0,
                            anchor="middle"))
    year_px = _fit(year, fonts.black, 300, TEXT_W - 20, -0.04)
    year_base = 780 + 0.74 * year_px
    body.append(_shadow_text(450, year_base, year, year_px, YELLOW, 1.2,
                             anchor="middle"))
    wish_px = _fit(wish, fonts.semibold, 34, TEXT_W - 60, min_size=26)
    ww = _text_width(wish, fonts.semibold, wish_px) + 60
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.5)}>'
        f'<rect x="{450 - ww / 2:.1f}" y="{year_base + 50:.1f}" '
        f'width="{ww:.1f}" height="{wish_px + 46:.1f}" fill="{BLACK}" />'
        + _text(450, year_base + 50 + (wish_px + 46) / 2 + wish_px * 0.36,
                wish, wish_px, WHITE, 600, "middle")
        + "</g>"
    )
    body += _confetti((
        ("ring", 450, 260, 24, BLACK, 0), ("dot", 860, 640, 12, YELLOW, 0),
        ("bar", 80, 620, 26, PURPLE, 30), ("tri", 560, 1300, 22, PURPLE, 0),
        ("dot", 420, 1380, 10, WHITE, 0),
    ), 1.6)
    return _svg(width, height, body, _patterns(), _css(fonts, (600, 900)))
