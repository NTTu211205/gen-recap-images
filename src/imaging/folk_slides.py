# The 5 recap slides in a Vietnamese folk woodblock print style: dó paper
# with sparse fibres, earthy natural pigments (vermilion, turmeric, leaf
# green, indigo, charcoal), flat fills inside bold, slightly uneven black
# woodcut outlines, a meander key border and simple original motifs (lotus,
# bamboo, carp, birds, blossoms, firecrackers). Numbers sit in red caption
# cartouches, logos on paper cartouches. No 3D artwork.
#   image_1  cover: two carp circling in a turmeric medallion, "Cùng MWG
#            nhìn lại", the year in a red cartouche, a start cartouche
#   image_2  the order count in a red cartouche, the total spend on a
#            paper cartouche over a lotus pond
#   image_3  "n/6 chuỗi MWG" in an indigo cartouche, the 6 chain logo
#            cartouches, visited ones sealed in red
#   image_4  the most bought chain in a turmeric medallion with a red "#1"
#            seal, its name, the order count and two carp
#   image_5  firecracker strings, blossoms, "Chúc mừng năm mới", the new
#            year in a red cartouche and the wish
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

PAPER = "#efe2c4"
PAPER_LIGHT = "#f7eed6"
RED = "#c0392b"
YELLOW = "#d4a017"
GREEN = "#4f7942"
INDIGO = "#2c3e66"
INK = "#2b2b2b"
PINK = "#e8a0a0"
FADED = "rgba(43,43,43,0.4)"

SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
# frame: outer line inset, meander band inset/width, inner line inset
OUTER, BAND, BAND_W, INNER = 22, 30, 28, 64
TEXT_W = CANVAS_W - 2 * INNER - 80

# image_3 logo cartouches
SLOT_W, SLOT_H = 340, 156
SLOT_X = (96, 464)
SLOT_Y = (640, 820, 1000)

_EXTRA_CSS = """
  .top { transform-box: fill-box; transform-origin: center top; }
  @keyframes fk-stamp {
    0% { opacity: 0; transform: scale(1.3); }
    70% { opacity: 1; transform: scale(0.97); }
    100% { opacity: 1; transform: scale(1); }
  }
  @keyframes fk-sway {
    0%, 100% { transform: rotate(-4deg); }
    50% { transform: rotate(4deg); }
  }
  @keyframes fk-lotus {
    0%, 100% { transform: rotate(-2.5deg) translateY(0); }
    50% { transform: rotate(2.5deg) translateY(-5px); }
  }
  @keyframes fk-swim {
    0%, 100% { transform: translateX(-12px) rotate(-3deg); }
    50% { transform: translateX(12px) rotate(3deg); }
  }
  @keyframes fk-spin { to { transform: rotate(360deg); } }
  @keyframes fk-spark {
    0%, 100% { opacity: 0.2; transform: scale(0.75); }
    50% { opacity: 1; transform: scale(1.18); }
  }
  @keyframes fk-burst {
    0% { opacity: 0; transform: scale(0.25); }
    35% { opacity: 0.95; transform: scale(1.05); }
    75% { opacity: 0.55; transform: scale(1.22); }
    100% { opacity: 0; transform: scale(1.35); }
  }
  @keyframes fk-step {
    0%, 100% { opacity: 1; }
  }
  /* count-up frames: hidden unless their own animation runs, so a
     finished frame never stays visible in <img> SVGs */
  [style*="fk-step "] { opacity: 0; animation-fill-mode: none !important; }
  [style*="fk-final "] { opacity: 0; }
  @keyframes fk-final {
    0%, 100% { opacity: 1; }
  }
  @keyframes fk-check {
    from { stroke-dashoffset: 44; }
    to { stroke-dashoffset: 0; }
  }
  @keyframes fk-pulse {
    0%, 100% { transform: scale(1); }
    50% { transform: scale(1.06); }
  }
"""


# ------------------------------------------------------------------ helpers


def _css(fonts: PosterFonts, weights: tuple[int, ...]) -> str:
    return _font_face_css(fonts, weights) + _EXTRA_CSS


def _step_anim(dur: float, delay: float) -> str:
    return (f' style="animation:fk-step {dur:.3f}s steps(1, end) '
            f'{delay:.3f}s 1 both;"')


def _final_anim(delay: float) -> str:
    return (f' style="animation:fk-final 0.01s steps(1, end) '
            f'{delay:.3f}s 1 both;"')


def _count_up(
    target: int,
    fmt,
    x: float,
    y: float,
    size: float,
    color: str,
    delay: float,
    duration: float = 0.85,
    steps: int = 8,
    weight: int = 900,
    anchor: str = "start",
    extra: str = "",
) -> str:
    """Pure-CSS ease-out count-up using steps(1, end); ends on target."""
    if target <= 0:
        return _text(x, y, fmt(target), size, color, weight, anchor, extra)
    vals: list[int] = []
    for k in range(steps):
        frac = 1.0 - (1.0 - k / steps) ** 2.2
        v = int(round(target * frac))
        if v < target and (not vals or v != vals[-1]):
            vals.append(v)
    if not vals:
        return _text(x, y, fmt(target), size, color, weight, anchor, extra)
    dt = duration / len(vals)
    parts = []
    for idx, v in enumerate(vals):
        t0 = delay + idx * dt
        parts.append(
            f'<g{_step_anim(dt + 0.015, t0)}>'
            + _text(x, y, fmt(v), size, color, weight, anchor, extra)
            + "</g>"
        )
    parts.append(
        f'<g{_final_anim(delay + duration)}>'
        + _text(x, y, fmt(target), size, color, weight, anchor, extra)
        + "</g>"
    )
    return "".join(parts)


def _gold_sparks(points: Sequence[tuple[float, float, float, float]]
                 ) -> list[str]:
    """Twinkling gold woodblock star accents."""
    out = []
    for cx, cy, r, delay in points:
        d = (f"M{cx} {cy - r} L{cx + r * 0.28:.1f} {cy - r * 0.28:.1f} "
             f"L{cx + r} {cy} L{cx + r * 0.28:.1f} {cy + r * 0.28:.1f} "
             f"L{cx} {cy + r} L{cx - r * 0.28:.1f} {cy + r * 0.28:.1f} "
             f"L{cx - r} {cy} L{cx - r * 0.28:.1f} {cy - r * 0.28:.1f} Z")
        out.append(
            f'  <g{_loop("fk-spark", 2.4, delay, "ease-in-out")}>'
            f'<path d="{d}" fill="{YELLOW}" stroke="{INK}" '
            'stroke-width="1.5" /></g>'
        )
    return out


def _firework(cx: float, cy: float, r: float, delay: float) -> str:
    """Festive vermilion-gold woodblock firework starburst."""
    rays = []
    for i in range(12):
        ang = math.radians(i * 30)
        x1, y1 = cx + r * 0.28 * math.cos(ang), cy + r * 0.28 * math.sin(ang)
        x2, y2 = cx + r * math.cos(ang), cy + r * math.sin(ang)
        col = RED if i % 2 == 0 else YELLOW
        rays.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{col}" stroke-width="5" stroke-linecap="round" />'
            f'<circle cx="{x2:.1f}" cy="{y2:.1f}" r="4.5" fill="{col}" />'
        )
    return (
        f'  <g{_loop("fk-burst", 2.8, delay, "ease-out")}>'
        f'<circle cx="{cx}" cy="{cy}" r="{r * 0.16:.1f}" fill="{YELLOW}" />'
        + "".join(rays)
        + "</g>"
    )


def _defs(*extra: str) -> str:
    """Woodcut roughen filter, warm dó paper gradient and meander pattern."""
    return "\n".join((
        '    <radialGradient id="do-paper" cx="50%" cy="42%" r="68%">'
        '<stop offset="0" stop-color="#f7ecd2" />'
        '<stop offset="0.65" stop-color="#efe2c4" />'
        '<stop offset="1" stop-color="#dfc898" />'
        "</radialGradient>",
        '    <radialGradient id="sun-glow">'
        '<stop offset="0" stop-color="#f7d560" stop-opacity="0.55" />'
        '<stop offset="1" stop-color="#d4a017" stop-opacity="0" />'
        "</radialGradient>",
        '    <filter id="wood" x="-5%" y="-5%" width="110%" height="110%">'
        '<feTurbulence type="fractalNoise" baseFrequency="0.05" '
        'numOctaves="1" seed="7" result="n" />'
        '<feDisplacementMap in="SourceGraphic" in2="n" scale="3" '
        'xChannelSelector="R" yChannelSelector="G" /></filter>',
        '    <pattern id="meander" width="28" height="28" '
        f'patternUnits="userSpaceOnUse" x="{BAND}" y="{BAND}">'
        f'<path d="M4 24 V4 H24 V20 H10 V10 H18 V15" fill="none" '
        f'stroke="{RED}" stroke-width="3" stroke-linecap="square" />'
        "</pattern>",
    ) + extra)


def _fibres() -> str:
    """Sparse paper fibres, deterministic."""
    parts = []
    for i in range(46):
        x = (i * 197) % 860 + 20
        y = (i * 331) % 1560 + 20
        dx = 18 + (i * 7) % 30
        dy = ((i * 13) % 17) - 8
        parts.append(
            f'<path d="M{x} {y} q{dx / 2:.0f} {dy} {dx} {dy / 2:.0f}" />'
        )
    return (
        '  <g fill="none" stroke="rgba(120,90,40,0.18)" stroke-width="1.6" '
        f'stroke-linecap="round">{"".join(parts)}</g>'
    )


def _frame() -> list[str]:
    """Outer line, meander band and inner line."""
    w, h = CANVAS_W, CANVAS_H
    band = (
        f'<rect x="{BAND}" y="{BAND}" width="{w - 2 * BAND}" '
        f'height="{BAND_W}" fill="url(#meander)" />'
        f'<rect x="{BAND}" y="{h - BAND - BAND_W}" width="{w - 2 * BAND}" '
        f'height="{BAND_W}" fill="url(#meander)" />'
        f'<rect x="{BAND}" y="{BAND + BAND_W}" width="{BAND_W}" '
        f'height="{h - 2 * BAND - 2 * BAND_W}" fill="url(#meander)" />'
        f'<rect x="{w - BAND - BAND_W}" y="{BAND + BAND_W}" '
        f'width="{BAND_W}" height="{h - 2 * BAND - 2 * BAND_W}" '
        'fill="url(#meander)" />'
    )
    return [
        f'  <g{_anim("rc-fade", 0.6, 0.0, "linear")}>{band}</g>',
        f'  <g filter="url(#wood)" fill="none" stroke="{INK}">'
        f'<rect x="{OUTER}" y="{OUTER}" width="{w - 2 * OUTER}" '
        f'height="{h - 2 * OUTER}" stroke-width="5" />'
        f'<rect x="{INNER}" y="{INNER}" width="{w - 2 * INNER}" '
        f'height="{h - 2 * INNER}" stroke-width="3" /></g>',
    ]


def _header(icons_dir: Path, index: int, text: SlideText) -> str:
    """MWG logo on a paper cartouche (left), "RECAP 2026 · 0n/05"."""
    x, y, w, h = 90, 88, 190, 70
    label = (
        f"RECAP {text.fill(text.year)} · {index + 1:02d}/{SLIDE_COUNT:02d}"
    )
    return (
        f'  <g class="in"{_anim("fk-stamp", 0.5, 0.1)}>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" '
        f'fill="{PAPER_LIGHT}" stroke="{INK}" stroke-width="3" '
        'filter="url(#wood)" />'
        + _image_centered(icons_dir / "mwg_logo.png", x + w / 2, y + h / 2,
                          140)
        + _text(CANVAS_W - 92, y + h / 2 + 9, label, 24, INK, 600, "end",
                ' letter-spacing="3"')
        + "</g>"
    )


def _cartouche(cx: float, cy: float, w: float, h: float, fill: str,
               trim: str = YELLOW) -> str:
    """Caption cartouche: offset ink shadow, filled rect, inner trim."""
    x, y = cx - w / 2, cy - h / 2
    return (
        f'<rect x="{x + 7:.1f}" y="{y + 8:.1f}" width="{w:.1f}" '
        f'height="{h:.1f}" rx="6" fill="rgba(43,43,43,0.16)" />'
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
        f'rx="6" fill="{fill}" stroke="{INK}" stroke-width="5" '
        'filter="url(#wood)" />'
        f'<rect x="{x + 12:.1f}" y="{y + 12:.1f}" width="{w - 24:.1f}" '
        f'height="{h - 24:.1f}" rx="3" fill="none" stroke="{trim}" '
        'stroke-width="2.5" />'
    )


def _o(width: float = 4) -> str:
    """Woodcut outline attributes (one stroke-width per element)."""
    return (
        f'stroke="{INK}" stroke-width="{width:g}" stroke-linejoin="round" '
        'stroke-linecap="round"'
    )


# ------------------------------------------------------------------ motifs
# Flat shapes drawn around (0, 0), about 100 units across.


def _lotus(cx: float, cy: float, s: float = 1.0) -> str:
    return (
        f'<g transform="translate({cx} {cy}) scale({s})" '
        'filter="url(#wood)">'
        f'<ellipse cx="0" cy="34" rx="62" ry="14" fill="{GREEN}" {_o()} />'
        f'<path d="M0 30 C-46 22 -58 -6 -50 -26 C-30 -16 -14 0 0 30 Z" '
        f'fill="{PINK}" {_o()} />'
        f'<path d="M0 30 C46 22 58 -6 50 -26 C30 -16 14 0 0 30 Z" '
        f'fill="{PINK}" {_o()} />'
        f'<path d="M0 30 C-26 6 -22 -30 0 -52 C22 -30 26 6 0 30 Z" '
        f'fill="{RED}" {_o()} />'
        f'<circle cx="0" cy="-6" r="7" fill="{YELLOW}" {_o(3)} />'
        "</g>"
    )


def _bamboo(x: float, y_bottom: float, height: float,
            lean: float = 0) -> str:
    """One stalk of segments with two leaves, rooted at (x, y_bottom)."""
    seg = 64
    parts = []
    count = int(height // seg)
    for i in range(count):
        y = y_bottom - (i + 1) * seg
        parts.append(
            f'<rect x="{x - 11}" y="{y + 3}" width="22" height="{seg - 6}" '
            f'rx="6" fill="{GREEN}" {_o(3.5)} />'
        )
    top = y_bottom - count * seg
    parts.append(
        f'<path d="M{x} {top + 30} q34 -26 78 -18 q-40 18 -78 18 Z" '
        f'fill="{GREEN}" {_o(3)} />'
        f'<path d="M{x} {top + 90} q-34 -26 -78 -18 q40 18 78 18 Z" '
        f'fill="{GREEN}" {_o(3)} />'
    )
    return (
        f'<g transform="rotate({lean} {x} {y_bottom})" '
        f'filter="url(#wood)">{"".join(parts)}</g>'
    )


def _carp(cx: float, cy: float, s: float, rot: float, body: str,
          fin: str) -> str:
    """Flat carp facing right, with scale arcs and a split tail."""
    scales = "".join(
        f'<path d="M{x} -10 q8 10 0 20" fill="none" {_o(2.5)} />'
        for x in (-22, -8, 6)
    )
    return (
        f'<g transform="translate({cx} {cy}) rotate({rot}) scale({s})">'
        f'<g filter="url(#wood)">'
        f'<path d="M-42 0 L-74 -24 L-66 0 L-74 24 Z" fill="{fin}" '
        f'{_o()} />'
        f'<path d="M-46 0 C-30 -32 22 -34 48 -6 C52 0 52 4 48 8 '
        f'C22 34 -30 32 -46 0 Z" fill="{body}" {_o()} />'
        f'<path d="M-6 -24 Q6 -44 22 -26" fill="{fin}" {_o(3)} />'
        f'{scales}'
        f'<circle cx="34" cy="-4" r="5" fill="{PAPER_LIGHT}" {_o(2.5)} />'
        f'<circle cx="35" cy="-4" r="2" fill="{INK}" />'
        "</g></g>"
    )


def _bird(cx: float, cy: float, s: float = 1.0) -> str:
    return (
        f'<g transform="translate({cx} {cy}) scale({s})" '
        'filter="url(#wood)">'
        f'<path d="M-40 -4 Q-20 -30 0 -2 Q20 -30 40 -4 Q20 -12 0 8 '
        f'Q-20 -12 -40 -4 Z" fill="{INDIGO}" {_o(3)} /></g>'
    )


def _blossom(cx: float, cy: float, s: float, fill: str = PINK) -> str:
    petals = "".join(
        f'<circle cx="{14 * math.cos(math.radians(a - 90)):.1f}" '
        f'cy="{14 * math.sin(math.radians(a - 90)):.1f}" r="11" '
        f'fill="{fill}" {_o(2.5)} />'
        for a in range(0, 360, 72)
    )
    return (
        f'<g transform="translate({cx} {cy}) scale({s})" '
        f'filter="url(#wood)">{petals}'
        f'<circle r="7" fill="{YELLOW}" {_o(2.5)} /></g>'
    )


def _firecrackers(x: float, top: float, count: int, delay: float) -> str:
    """A string of red firecrackers hanging from (x, top), swaying."""
    parts = [
        f'<path d="M{x} {top} V{top + 60 + count * 56}" stroke="{INK}" '
        'stroke-width="3" />'
    ]
    for i in range(count):
        y = top + 50 + i * 56
        side = -1 if i % 2 else 1
        cx = x + side * 18
        parts.append(
            f'<rect x="{cx - 13}" y="{y}" width="26" height="48" rx="5" '
            f'fill="{RED}" {_o(3)} />'
            f'<rect x="{cx - 13}" y="{y + 18}" width="26" height="9" '
            f'fill="{YELLOW}" {_o(2)} />'
        )
    tail = top + 60 + count * 56
    sparks = "".join(
        f'<path d="M{x} {tail + 10} l{12 * math.cos(math.radians(a)):.1f} '
        f'{12 * math.sin(math.radians(a)):.1f}" stroke="{YELLOW}" '
        'stroke-width="4" stroke-linecap="round" />'
        for a in range(30, 180, 30)
    )
    return (
        f'  <g class="top"{_loop("fk-sway", 3.0, delay)}>'
        f'<g filter="url(#wood)">{"".join(parts)}</g>'
        f'<g{_loop("fk-spark", 0.8, delay, "linear")}>{sparks}</g></g>'
    )


def _seal(cx: float, cy: float, r: float, label: str, size: float,
          rotation: float = -8) -> str:
    """Round red seal with a paper label."""
    return (
        f'<g transform="rotate({rotation} {cx} {cy})">'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{RED}" {_o(4)} '
        'filter="url(#wood)" />'
        f'<circle cx="{cx}" cy="{cy}" r="{r - 9}" fill="none" '
        f'stroke="{PAPER_LIGHT}" stroke-width="2.5" />'
        + _text(cx, cy + size * 0.36, label, size, PAPER_LIGHT,
                anchor="middle")
        + "</g>"
    )


def _check_seal(cx: float, cy: float, draw_delay: float = 0.0) -> str:
    extra = ""
    if draw_delay > 0:
        extra = (
            ' stroke-dasharray="44" '
            f'style="animation:fk-check 0.36s ease-out '
            f'{draw_delay:.2f}s 1 both;"'
        )
    return (
        f'<circle cx="{cx}" cy="{cy}" r="24" fill="{RED}" {_o(3)} />'
        f'<path d="M{cx - 10} {cy + 1} l7 7 l13 -15" fill="none" '
        f'stroke="{PAPER_LIGHT}" stroke-width="5" stroke-linecap="round" '
        f'stroke-linejoin="round"{extra} />'
    )


def _base(icons_dir: Path, index: int, text: SlideText) -> list[str]:
    body = [
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
        'fill="url(#do-paper)" />',
        _fibres(),
    ]
    body += _frame()
    body.append(_header(icons_dir, index, text))
    return body


def _centered(y: float, value: str, size: float, color: str, delay: float,
              weight: int = 900) -> str:
    return (
        f'  <g class="in"{_anim("rc-rise", 0.5, delay)}>'
        + _text(450, y, value, size, color, weight, "middle",
                f' letter-spacing="{-0.012 * size:.2f}"')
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
    """Slide 1: two carp circling in a turmeric medallion, the title, the
    year in a red cartouche and the start cartouche."""
    body = _base(icons_dir, 0, text)
    mx, my, mr = 450, 470, 205
    body += [
        f'  <circle cx="{mx}" cy="{my}" r="{mr + 75}" '
        'fill="url(#sun-glow)" />',
        f'  <g class="in"{_anim("fk-stamp", 0.7, 0.3)}>'
        f'<circle cx="{mx}" cy="{my}" r="{mr}" fill="{YELLOW}" {_o(5)} '
        'filter="url(#wood)" />'
        f'<circle cx="{mx}" cy="{my}" r="{mr - 18}" fill="none" '
        f'stroke="{INK}" stroke-width="2.5" stroke-dasharray="3 9" />'
        "</g>",
        f'  <g class="in"{_anim("rc-fade", 0.6, 0.7, "linear")}>'
        f'<g class="in"{_loop("fk-spin", 24, 0, "linear")}>'
        + _carp(mx, my - 82, 1.25, 0, RED, YELLOW)
        + _carp(mx, my + 82, 1.25, 180, INDIGO, PAPER_LIGHT)
        + f'<circle cx="{mx}" cy="{my}" r="1" fill="none" />'
        + "</g></g>",
        f'  <g{_anim("rc-fade", 0.6, 0.9, "linear")}>'
        f'<g{_loop("fk-lotus", 4.2, 0.2, "ease-in-out")}>'
        + _lotus(mx - 160, my + 190, 0.8) + "</g>"
        f'<g{_loop("fk-lotus", 4.6, 1.0, "ease-in-out")}>'
        + _lotus(mx + 160, my + 190, 0.8) + "</g></g>",
    ]
    body += _gold_sparks((
        (170, 320, 16, 0.2), (735, 310, 18, 0.8),
        (138, 1080, 14, 1.2), (762, 1090, 16, 0.5),
    ))
    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.black, 86, TEXT_W) for line in lines)
    for i, line in enumerate(lines):
        body.append(_centered(800 + i * size * 1.1, line, size, INK,
                              1.0 + i * 0.12))
    year = text.fill(text.year)
    cy = 800 + size * 1.1 + 200
    year_px = _fit(year, fonts.black, 190, 480, -0.03)
    body.append(
        f'  <g class="in"{_anim("fk-stamp", 0.6, 1.4)}>'
        + _cartouche(450, cy, 560, 240, RED)
        + _text(450, cy + 0.36 * year_px, year, year_px, PAPER_LIGHT,
                anchor="middle",
                extra=f' letter-spacing="{-0.03 * year_px:.2f}"')
        + "</g>"
    )
    label = text.fill(text.cover_ribbon)
    label_w = _text_width(label, fonts.black, 34, 3) + 56
    by = cy + 200
    body.append(
        f'  <g class="in"{_anim("fk-stamp", 0.5, 1.8)}>'
        + _cartouche(450, by, label_w + 90, 92, INDIGO, PAPER_LIGHT)
        + _text(450 - label_w / 2 + 2, by + 12, label, 34, PAPER_LIGHT,
                extra=' letter-spacing="3"')
        + f'<path d="M{450 + label_w / 2 - 34:.1f} {by} h30 m-12 -12 '
        f'l12 12 l-12 12" fill="none" stroke="{PAPER_LIGHT}" '
        'stroke-width="5" stroke-linecap="round" '
        'stroke-linejoin="round" />'
        + "</g>"
    )
    body += [
        f'  <g class="top"{_loop("fk-sway", 4.0, 0.5)}>'
        + _bamboo(128, 1520, 330, -4) + "</g>",
        f'  <g class="top"{_loop("fk-sway", 4.4, 1.2)}>'
        + _bamboo(772, 1520, 330, 4) + "</g>",
    ]
    return _svg(width, height, body, _defs(), _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_2


def _amount_row(cy: float, badge: str, badge_fill: str, label: str,
                amount: int, value_color: str, fonts: PosterFonts,
                delay: float, h: float = 160,
                value_max: float = 66) -> str:
    w = 700
    x = 450 - w / 2
    k = h / 160
    value = format_money(amount)
    value_px = _fit(value, fonts.black, value_max, w - 210 * k, -0.02)
    extra = f' letter-spacing="{-0.02 * value_px:.2f}"'
    return (
        f'  <g class="in"{_anim("fk-stamp", 0.5, delay)}>'
        + _cartouche(450, cy, w, h, PAPER_LIGHT, YELLOW)
        + f'<circle cx="{x + 82 * k:.1f}" cy="{cy}" r="{44 * k:.1f}" '
        f'fill="{badge_fill}" {_o(4)} filter="url(#wood)" />'
        + _text(x + 82 * k, cy + 16 * k, badge, 44 * k, PAPER_LIGHT,
                anchor="middle")
        + _text(x + 156 * k, cy - 22 * k, label, 26 * k, INK, 600,
                extra=' letter-spacing="3"')
        + _count_up(amount, format_money, x + 154 * k, cy + 46 * k,
                    value_px,
                    value_color, delay + 0.16, 0.78, 8, 900, "start", extra)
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
    """Slide 2: the order count in a red cartouche, the total spend
    on a paper cartouche, a lotus pond at the bottom."""
    body = _base(icons_dir, 1, text)
    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    count = format_count(data.order_count)
    count_px = _fit(count, fonts.black, 220, 560, -0.03)
    body += _gold_sparks((
        (114, 330, 15, 0.3), (786, 330, 15, 0.9),
        (114, 580, 13, 1.3), (786, 580, 13, 0.6),
    ))
    body += [
        _centered(272, title, _fit(title, fonts.semibold, 46, TEXT_W), INK,
                  0.25, 600),
        f'  <g class="in"{_anim("fk-stamp", 0.6, 0.45)}>'
        + _cartouche(450, 450, 660, 280, RED)
        + _count_up(
            data.order_count, format_count, 450, 450 + 0.36 * count_px,
            count_px, PAPER_LIGHT, 0.62, 0.88, 9, 900, "middle",
            f' letter-spacing="{-0.03 * count_px:.2f}"',
        )
        + "</g>",
        _centered(680, subtitle, _fit(subtitle, fonts.black, 54, TEXT_W),
                  INK, 0.7),
    ]
    # the total spend alone, on a bigger cartouche centred in the space
    # between the subtitle and the lotus pond
    body.append(_amount_row(
        940, "đ", RED, text.fill(text.spend_label),
        data.total_spend, RED, fonts, 1.0, h=220, value_max=92,
    ))
    body += [
        f'  <g class="in"{_anim("rc-rise", 0.6, 1.5)}>'
        '<ellipse cx="450" cy="1445" rx="310" ry="44" fill="none" '
        f'stroke="{INDIGO}" stroke-width="2" stroke-dasharray="14 14" '
        'opacity="0.22" />'
        f'<g{_loop("fk-lotus", 4.4, 0.2, "ease-in-out")}>'
        + _lotus(220, 1330, 1.0) + "</g>"
        f'<g{_loop("fk-lotus", 5.0, 0.8, "ease-in-out")}>'
        + _lotus(450, 1300, 1.25) + "</g>"
        f'<g{_loop("fk-lotus", 4.2, 1.3, "ease-in-out")}>'
        + _lotus(680, 1330, 1.0) + "</g></g>",
        f'  <g class="in"{_loop("fk-swim", 4.0, 1.8)}>'
        + _carp(330, 1450, 0.9, 0, RED, YELLOW)
        + _carp(590, 1440, 0.8, 180, INDIGO, PAPER_LIGHT)
        + "</g>",
    ]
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
    """Slide 3: "n/6 chuỗi MWG" in an indigo cartouche, the 6 chain logo
    cartouches; the visited ones are sealed in red."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    body = _base(icons_dir, 2, text)
    lines = text.lines(text.network_title)[:2]
    size = min(_fit(line, fonts.black, 64, TEXT_W) for line in lines)
    for i, line in enumerate(lines):
        body.append(_centered(262 + i * size * 1.12, line, size, INK,
                              0.25 + i * 0.1))

    n_lit = len(visited_set)
    total = len(CHAINS)
    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    ch = 170 if unit else 130
    cy_num = 480 + (8 if unit else 34)
    step_t0, step_dt = 0.78, 0.24
    if n_lit == 0:
        counter_svg = _text(450, cy_num, f"0/{total}", 96, YELLOW,
                            anchor="middle", extra=' letter-spacing="-2"')
    else:
        pieces = []
        for k in range(n_lit):
            t0 = 0.5 if k == 0 else step_t0 + (k - 1) * step_dt
            t1 = step_t0 + k * step_dt
            pieces.append(
                f'<g{_step_anim(t1 - t0 + 0.015, t0)}>'
                + _text(450, cy_num, f"{k}/{total}", 96, YELLOW,
                        anchor="middle", extra=' letter-spacing="-2"')
                + "</g>"
            )
        pieces.append(
            f'<g{_final_anim(step_t0 + (n_lit - 1) * step_dt)}>'
            + _text(450, cy_num, f"{n_lit}/{total}", 96, YELLOW,
                    anchor="middle", extra=' letter-spacing="-2"')
            + "</g>"
        )
        counter_svg = "".join(pieces)
    body += _gold_sparks((
        (165, 480, 16, 0.3), (735, 480, 16, 1.0),
    ))
    body.append(
        f'  <g class="in"{_anim("fk-stamp", 0.6, 0.5)}>'
        + _cartouche(450, 480, 420, ch, INDIGO, PAPER_LIGHT)
        + counter_svg
        + (_text(450, 480 + 60, unit, _fit(unit, fonts.semibold, 34, 340),
                 PAPER_LIGHT, 600, "middle") if unit else "")
        + "</g>"
    )

    lit_idx = 0
    for i, chain in enumerate(CHAINS):
        lit = chain in visited_set
        x, y = SLOT_X[i % 2], SLOT_Y[i // 2]
        logo = brands_dir / f"{chain}.png"
        ratio = _image_ratio(str(logo))
        logo_w = min(SLOT_W - 80, (SLOT_H - 70) / ratio)
        cx, cy = x + SLOT_W / 2, y + SLOT_H / 2
        state = "lit" if lit else "dim"
        if lit:
            t_seal = step_t0 + lit_idx * step_dt
            lit_idx += 1
            slot = (
                _cartouche(cx, cy, SLOT_W, SLOT_H, PAPER_LIGHT, YELLOW)
                + _image_centered(logo, cx, cy, logo_w)
                + f'<g class="in"{_anim("fk-stamp", 0.4, t_seal)}>'
                + _check_seal(x + SLOT_W - 14, y + 14,
                              draw_delay=t_seal + 0.15)
                + "</g>"
            )
            t_card = max(0.62, t_seal - 0.14)
        else:
            slot = (
                f'<rect x="{x}" y="{y}" width="{SLOT_W}" height="{SLOT_H}" '
                f'rx="6" fill="none" stroke="{FADED}" stroke-width="3" '
                'stroke-dasharray="12 9" />'
                + _image_centered(logo, cx, cy, logo_w,
                                  ' filter="url(#grey)" opacity="0.35"')
            )
            t_card = 0.72 + i * 0.1
        body.append(
            f'  <g class="in station {state}-{chain}"'
            f'{_anim("fk-stamp", 0.45, t_card)}>{slot}</g>'
        )
    body += [
        f'  <g class="in"{_loop("fk-swim", 5.0, 1.0)}>'
        + _bird(330, 1290, 1.1) + _bird(470, 1250, 0.8)
        + _bird(580, 1310, 0.95) + "</g>",
        f'  <g class="top"{_loop("fk-sway", 4.2, 0.4)}>'
        + _bamboo(140, 1520, 260, -3) + "</g>",
        f'  <g class="top"{_loop("fk-sway", 4.6, 1.1)}>'
        + _bamboo(760, 1520, 260, 3) + "</g>",
        f'  <g{_anim("rc-fade", 0.6, 1.6, "linear")}>'
        f'<g{_loop("fk-lotus", 4.5, 0.4, "ease-in-out")}>'
        + _lotus(450, 1440, 0.9) + "</g></g>",
    ]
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
    """Slide 4: the chain's logo on a paper cartouche in a turmeric
    medallion with a red "#1" seal, its name, the order count and two
    carp."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    body = _base(icons_dir, 3, text)
    lines = _wrap(text.fill(text.top_chain_title), fonts.black, 54,
                  TEXT_W)[:2]
    for i, line in enumerate(lines):
        body.append(_centered(262 + i * 66, line, 54, INK, 0.25 + i * 0.1))

    mx, my, mr = 450, 700, 240
    body.append(
        f'  <circle cx="{mx}" cy="{my}" r="{mr + 88}" '
        'fill="url(#sun-glow)" />'
    )
    body += _gold_sparks((
        (140, 480, 18, 0.2), (760, 520, 16, 0.9),
        (148, 920, 16, 1.4), (754, 910, 18, 0.6),
    ))
    body.append(
        f'  <g class="in"{_anim("fk-stamp", 0.7, 0.45)}>'
        f'<circle cx="{mx}" cy="{my}" r="{mr}" fill="{YELLOW}" {_o(5)} '
        'filter="url(#wood)" />'
        f'<g{_loop("fk-spin", 32, 0, "linear")}>'
        f'<circle cx="{mx}" cy="{my}" r="{mr - 20}" fill="none" '
        f'stroke="{INK}" stroke-width="2.5" stroke-dasharray="3 9" />'
        "</g></g>"
    )
    for i, a in enumerate(range(0, 360, 45)):
        bx = mx + (mr - 44) * math.cos(math.radians(a))
        by = my + (mr - 44) * math.sin(math.radians(a))
        if 20 < a < 160 or 200 < a < 340:
            body.append(
                f'  <g{_anim("rc-fade", 0.4, 0.8 + i * 0.05, "linear")}>'
                + _blossom(bx, by, 0.8, PINK if i % 2 else PAPER_LIGHT)
                + "</g>"
            )
    w, h = 440, 180
    logo = brands_dir / f"{chain}.png"
    ratio = _image_ratio(str(logo))
    logo_w = min(w - 90, (h - 70) / ratio)
    body.append(
        f'  <g class="in"{_anim("fk-stamp", 0.6, 0.9)}>'
        + _cartouche(mx, my, w, h, PAPER_LIGHT, RED)
        + _image_centered(logo, mx, my, logo_w)
        + "</g>"
    )
    body.append(
        f'  <g class="in"{_anim("fk-stamp", 0.5, 1.3)}>'
        f'<g{_loop("fk-pulse", 2.2, 1.9, "ease-in-out")}>'
        + _seal(mx + 200, my - 190, 70, "#1", 60)
        + "</g></g>"
    )
    name_px = _fit(chain_label, fonts.black, 88, TEXT_W, -0.02)
    body.append(_centered(1060, chain_label, name_px, INK, 1.5))
    label = text.fill(text.top_chain_orders, orders=orders)
    label_px = _fit(label, fonts.black, 46, 560)
    label_w = _text_width(label, fonts.black, label_px) + 100
    body.append(
        f'  <g class="in"{_anim("fk-stamp", 0.5, 1.75)}>'
        + _cartouche(450, 1170, label_w, 104, RED)
        + _text(450, 1170 + 16, label, label_px, PAPER_LIGHT,
                anchor="middle")
        + "</g>"
    )
    body += [
        f'  <g class="in"{_loop("fk-swim", 4.0, 1.9)}>'
        + _carp(320, 1380, 1.0, -8, RED, YELLOW)
        + _carp(580, 1400, 1.0, 188, INDIGO, PAPER_LIGHT)
        + "</g>",
    ]
    return _svg(width, height, body, _defs(), _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_5


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 5: firecracker strings and blossoms, the greeting, the new
    year in a red cartouche and the wish."""
    body = _base(icons_dir, 4, text)
    body += [
        _firework(295, 250, 78, 0.3),
        _firework(605, 260, 74, 1.1),
        _firework(175, 760, 62, 1.6),
        _firework(725, 760, 62, 0.8),
        _firecrackers(170, 160, 6, 0.4),
        _firecrackers(730, 160, 6, 1.0),
    ]
    body += _gold_sparks((
        (135, 920, 16, 0.3), (765, 920, 16, 1.0),
        (160, 1170, 14, 1.4), (740, 1170, 14, 0.6),
    ))
    for i, (x, y, s, fill) in enumerate((
        (330, 300, 1.2, PINK), (450, 250, 1.5, RED), (570, 300, 1.2, PINK),
        (390, 400, 0.9, PAPER_LIGHT), (510, 400, 0.9, PAPER_LIGHT),
        (450, 470, 1.1, PINK),
    )):
        body.append(
            f'  <g class="in"{_anim("fk-stamp", 0.45, 0.5 + i * 0.12)}>'
            + _blossom(x, y, s, fill) + "</g>"
        )
    body.append(
        f'  <g{_anim("rc-fade", 0.6, 0.4, "linear")}>'
        f'<path d="M300 330 Q380 360 450 330 Q520 300 600 330" '
        f'fill="none" stroke="{INK}" stroke-width="5" '
        'stroke-linecap="round" filter="url(#wood)" /></g>'
    )
    title = text.fill(text.outro_title)
    year = text.fill(text.next_year)
    wish = text.fill(text.outro_wish)
    title_px = _fit(title, fonts.black, 80, TEXT_W, -0.02)
    body.append(_centered(720, title, title_px, RED, 1.2))
    year_px = _fit(year, fonts.black, 220, 500, -0.03)
    body.append(
        f'  <g class="in"{_anim("fk-stamp", 0.7, 1.45)}>'
        + _cartouche(450, 920, 600, 270, RED)
        + _text(450, 920 + 0.36 * year_px, year, year_px, YELLOW,
                anchor="middle",
                extra=f' letter-spacing="{-0.03 * year_px:.2f}"')
        + "</g>"
    )
    wish_px = _fit(wish, fonts.semibold, 36, TEXT_W, min_size=26)
    body.append(_centered(1132, wish, wish_px, INK, 1.8, 600))
    body += [
        f'  <g{_anim("rc-fade", 0.6, 2.0, "linear")}>'
        f'<g{_loop("fk-lotus", 4.4, 0.3, "ease-in-out")}>'
        + _lotus(250, 1320, 1.0) + "</g>"
        f'<g{_loop("fk-lotus", 4.8, 1.1, "ease-in-out")}>'
        + _lotus(650, 1320, 1.0) + "</g></g>",
        f'  <g class="in"{_anim("fk-stamp", 0.5, 2.1)}>'
        + _cartouche(450, 1330, 260, 100, PAPER_LIGHT, RED)
        + _image_centered(icons_dir / "mwg_logo.png", 450, 1330, 170)
        + "</g>",
        f'  <g class="in"{_loop("fk-swim", 5.0, 2.4)}>'
        + _bird(300, 1460, 0.8) + _bird(600, 1450, 0.9) + "</g>",
    ]
    return _svg(width, height, body, _defs(), _css(fonts, (600, 900)))
