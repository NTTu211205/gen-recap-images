# The 5 recap slides as a playful flat underwater world: a turquoise to
# deep blue sea, wavy surface bands, light rays, rising bubbles, flat fish
# swimming across, a sandy seabed with coral and swaying seaweed. Content
# sits on white rounded "bubble" cards; numbers float inside big bubbles.
# No 3D artwork.
#   image_1  cover: "Cùng MWG nhìn lại", the year inside a big bubble, a
#            start pill
#   image_2  the order count in a bubble, savings and total spend cards
#   image_3  "n/6 chuỗi MWG" and the 6 chains as bubble badges (visited
#            bright with a check, the rest faint)
#   image_4  the most bought chain: logo card, "#1" pearl, name, order
#            count and a treasure chest on the seabed
#   image_5  fireworks above the surface, the greeting, a school of fish
# Every slide has the white "MWG Recap <year>" pill and 5 pearl page dots.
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

WHITE = "#ffffff"
DEEP = "#0b3c6f"
TURQUOISE = "#3fd0d4"
SAND = "#f4d9a6"
SAND_DARK = "#e6c48a"
CORAL = "#ff7f6a"
YELLOW = "#ffd166"
PURPLE = "#9b5de5"
MINT = "#2ec4a6"
WEED = "#1f9e7a"
MUTED = "rgba(11,60,111,0.6)"

SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
TEXT_W = 780
SEABED_Y = 1430

# image_3 bubble badges: centres (2 columns x 3 rows) and radius
BADGE_X = (250, 650)
BADGE_Y = (735, 1000, 1265)
BADGE_R = 118

_EXTRA_CSS = """
  .sway { transform-box: fill-box; transform-origin: center bottom; }
  @keyframes oc-bubble {
    0% { opacity: 0; transform: translateY(0); }
    12% { opacity: 0.9; }
    85% { opacity: 0.7; }
    100% { opacity: 0; transform: translateY(-820px); }
  }
  @keyframes oc-swim {
    from { transform: translateX(-260px); }
    to { transform: translateX(1160px); }
  }
  @keyframes oc-swim-back {
    from { transform: translateX(1160px) scaleX(-1); }
    to { transform: translateX(-260px) scaleX(-1); }
  }
  @keyframes oc-wave {
    from { transform: translateX(0); }
    to { transform: translateX(-240px); }
  }
  @keyframes oc-sway {
    0%, 100% { transform: rotate(-6deg); }
    50% { transform: rotate(6deg); }
  }
  @keyframes oc-ray {
    0%, 100% { opacity: 0.35; transform: translateX(-14px); }
    50% { opacity: 0.95; transform: translateX(14px); }
  }
  @keyframes oc-bob {
    0%, 100% { transform: translateY(0); }
    50% { transform: translateY(-10px); }
  }
  @keyframes oc-burst {
    0% { opacity: 0; transform: scale(0.2); }
    35% { opacity: 1; }
    80% { opacity: 1; transform: scale(1); }
    100% { opacity: 0; transform: scale(1.12); }
  }
  @keyframes oc-glow {
    0%, 100% { opacity: 0.35; transform: scale(0.92); }
    50% { opacity: 0.95; transform: scale(1.08); }
  }
  @keyframes oc-step {
    0% { opacity: 0; }
    1% { opacity: 1; }
    100% { opacity: 0; }
  }
  @keyframes oc-final {
    0% { opacity: 0; }
    100% { opacity: 1; }
  }
  @keyframes oc-check {
    from { stroke-dashoffset: 46; }
    to { stroke-dashoffset: 0; }
  }
"""

_SOFT_SHADOW = (
    '    <filter id="soft" x="-20%" y="-30%" width="140%" height="170%">'
    '<feDropShadow dx="0" dy="14" stdDeviation="16" flood-color="#06264a" '
    'flood-opacity="0.28" /></filter>'
    '\n    <linearGradient id="ray-g" x1="0" y1="0" x2="0" y2="1">'
    '<stop offset="0" stop-color="#c8ffff" stop-opacity="0.22" />'
    '<stop offset="0.65" stop-color="#7ef2f5" stop-opacity="0.07" />'
    '<stop offset="1" stop-color="#7ef2f5" stop-opacity="0" />'
    "</linearGradient>"
    '\n    <radialGradient id="bio-aura">'
    '<stop offset="0" stop-color="#7ef9ff" stop-opacity="0.42" />'
    '<stop offset="0.6" stop-color="#3fd0d4" stop-opacity="0.14" />'
    '<stop offset="1" stop-color="#3fd0d4" stop-opacity="0" />'
    "</radialGradient>"
)
_GREY = (
    '    <filter id="grey"><feColorMatrix type="matrix" values="'
    '.2 .5 .1 0 0  .2 .5 .1 0 0  .2 .5 .1 0 0  0 0 0 1 0" />'
    "</filter>"
)


# ------------------------------------------------------------------ helpers


def _css(fonts: PosterFonts, weights: tuple[int, ...]) -> str:
    return _font_face_css(fonts, weights) + _EXTRA_CSS


def _step_anim(dur: float, delay: float) -> str:
    return (f' style="animation:oc-step {dur:.3f}s steps(1, end) '
            f'{delay:.3f}s 1 both;"')


def _final_anim(delay: float) -> str:
    return (f' style="animation:oc-final 0.01s steps(1, end) '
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


def _bio_motes(seed: int, count: int = 10) -> list[str]:
    """Softly pulsing bioluminescent plankton motes (circles only)."""
    colors = ("#9bf6ff", "#a0f0e6", YELLOW, WHITE)
    out = []
    for i in range(count):
        k = (i * 13 + seed * 5) % 17
        x = 65 + (i * 193 + seed * 71) % 770
        y = 220 + (i * 257 + seed * 113) % 1080
        r = 3.5 + (k % 3) * 1.8
        col = colors[i % len(colors)]
        out.append(
            f'  <g{_loop("oc-glow", 2.6 + (k % 4) * 0.5, -(k * 0.3))}>'
            f'<circle cx="{x}" cy="{y}" r="{r * 2.4:.1f}" fill="{col}" '
            'opacity="0.22" />'
            f'<circle cx="{x}" cy="{y}" r="{r:.1f}" fill="{col}" /></g>'
        )
    return out


def _sea_gradient(stops: Sequence[tuple[float, str]]) -> str:
    return (
        '    <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">'
        + "".join(f'<stop offset="{o:g}" stop-color="{c}" />'
                  for o, c in stops)
        + "</linearGradient>"
    )


def _wave_path(y: float, amp: float, bottom: float | None = None,
               top: float | None = None, period: float = 240) -> str:
    """Closed wavy band: a wave line at `y` filled up to `top` or down to
    `bottom`, wide enough to scroll one period."""
    x = -period
    d = [f"M{x:g} {y:g}"]
    half = period / 2
    while x < CANVAS_W + period:
        d.append(f"Q{x + half / 2:g} {y - amp:g} {x + half:g} {y:g}")
        d.append(f"Q{x + 3 * half / 2:g} {y + amp:g} {x + period:g} {y:g}")
        x += period
    edge = bottom if bottom is not None else top
    d.append(f"L{x:g} {edge:g} L{-period:g} {edge:g} Z")
    return " ".join(d)


def _surface(bands: Sequence[tuple[float, float, str, float]]) -> list[str]:
    """Sea surface bands scrolling at different speeds: (y, amplitude,
    fill, seconds per period)."""
    return [
        f'  <g{_loop("oc-wave", period, -i * 1.3, "linear")}>'
        f'<path d="{_wave_path(y, amp, top=0)}" fill="{fill}" /></g>'
        for i, (y, amp, fill, period) in enumerate(bands)
    ]


def _rays() -> list[str]:
    """Shimmering translucent caustic light shafts from the surface."""
    out = []
    for i, (x, w, spread) in enumerate((
        (110, 82, 195), (305, 64, 150), (500, 74, 175),
        (685, 86, 200), (835, 50, 125),
    )):
        out.append(
            f'  <g{_loop("oc-ray", 4.6 + i * 0.9, -i * 1.4, "ease-in-out")}>'
            f'<polygon points="{x - w / 2} 0 {x + w / 2} 0 '
            f'{x + w / 2 + spread} 1340 {x - w / 2 + spread * 0.35} 1340" '
            'fill="url(#ray-g)" /></g>'
        )
    return out


def _bubble(cx: float, cy: float, r: float, stroke: float = 3) -> str:
    """Bubble: faint fill, white rim and a highlight arc."""
    hr = r * 0.62
    return (
        f'<circle cx="{cx:g}" cy="{cy:g}" r="{r:g}" '
        'fill="rgba(255,255,255,0.14)" stroke="rgba(255,255,255,0.75)" '
        f'stroke-width="{stroke:g}" />'
        f'<path d="M{cx - hr:.1f} {cy - r * 0.18:.1f} '
        f'A{hr:.1f} {hr:.1f} 0 0 1 {cx - r * 0.18:.1f} {cy - hr:.1f}" '
        f'fill="none" stroke="rgba(255,255,255,0.85)" '
        f'stroke-width="{max(2.0, stroke * 1.4):.1f}" '
        'stroke-linecap="round" />'
    )


def _rising_bubbles(seed: int, count: int = 15) -> list[str]:
    """Small bubbles rising on a loop from the seabed."""
    out = []
    for i in range(count):
        k = (i * 7 + seed * 3) % 13
        x = 36 + i * 828 / max(1, count - 1) + (k - 6) * 5
        r = 6 + k % 4 * 4
        y0 = SEABED_Y - 15 - (k % 3) * 80
        out.append(
            f'  <g transform="translate({x:.0f} {y0})">'
            f'<g{_loop("oc-bubble", 5.5 + k % 4, -(k * 0.65), "linear")}>'
            + _bubble(0, 0, r, 2) + "</g></g>"
        )
    return out


def _fish(y: float, color: str, scale: float, duration: float,
          delay: float, back: bool = False) -> str:
    """Flat fish swimming across the slide on a loop."""
    anim = "oc-swim-back" if back else "oc-swim"
    return (
        f'  <g{_loop(anim, duration, delay, "linear")}>'
        f'<g transform="translate(0 {y}) scale({scale})">'
        f'<polygon points="-28 0 -58 -20 -58 20" fill="{color}" />'
        f'<ellipse cx="0" cy="0" rx="38" ry="22" fill="{color}" />'
        f'<path d="M6 -21 Q14 0 6 21" fill="none" '
        'stroke="rgba(255,255,255,0.35)" stroke-width="4" />'
        '<circle cx="22" cy="-5" r="6" fill="#ffffff" />'
        f'<circle cx="24" cy="-5" r="3" fill="{DEEP}" />'
        "</g></g>"
    )


def _seaweed(x: float, height: float, delay: float) -> str:
    h = height
    return (
        f'  <g class="sway"{_loop("oc-sway", 4.2, delay)}>'
        f'<path d="M{x} {SEABED_Y + 40} C{x - 22} {SEABED_Y + 40 - h * 0.3} '
        f'{x + 22} {SEABED_Y + 40 - h * 0.6} {x} {SEABED_Y + 40 - h}" '
        f'fill="none" stroke="{WEED}" stroke-width="12" '
        'stroke-linecap="round" /></g>'
    )


def _coral(x: float, scale: float, color: str) -> str:
    return (
        f'  <g transform="translate({x} {SEABED_Y + 36}) scale({scale})">'
        f'<path d="M0 0 V-84 M0 -38 L-34 -70 V-96 M0 -58 L30 -90 V-112 '
        f'M-34 -70 L-52 -84" fill="none" stroke="{color}" '
        'stroke-width="16" stroke-linecap="round" '
        'stroke-linejoin="round" /></g>'
    )


def _seabed(decor: bool = True) -> list[str]:
    back = _wave_path(SEABED_Y, 14, bottom=CANVAS_H, period=300)
    front = _wave_path(SEABED_Y + 30, 10, bottom=CANVAS_H, period=360)
    out = [
        f'  <path d="{back}" fill="{SAND_DARK}" />',
        f'  <path d="{front}" fill="{SAND}" />',
    ]
    if decor:
        out += [
            _seaweed(70, 170, 0),
            _seaweed(105, 120, -1.4),
            _coral(800, 1.0, CORAL),
            _coral(735, 0.7, PURPLE),
            _seaweed(860, 140, -2.2),
        ]
    return out


def _header(icons_dir: Path, text: SlideText, fonts: PosterFonts) -> str:
    """White pill: MWG logo + "Recap 2026"."""
    label = f"Recap {text.fill(text.year)}"
    label_w = _text_width(label, fonts.semibold, 26)
    logo_w, h = 120, 68
    w = 28 + logo_w + 16 + label_w + 32
    x, y = 450 - w / 2, 56
    return (
        f'  <g class="in"{_anim("rc-drop", 0.5, 0.1)}>'
        f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" '
        f'rx="{h / 2}" fill="{WHITE}" />'
        + _image_centered(icons_dir / "mwg_logo.png", x + 28 + logo_w / 2,
                          y + h / 2, logo_w)
        + _text(x + 28 + logo_w + 16, y + h / 2 + 9, label, 26, DEEP, 600)
        + "</g>"
    )


def _pearls(index: int) -> str:
    """Page dots on the sand: the current pearl is coral and bigger."""
    parts = []
    for i in range(SLIDE_COUNT):
        x = 450 + (i - (SLIDE_COUNT - 1) / 2) * 34
        if i == index:
            parts.append(f'<circle cx="{x:g}" cy="1540" r="11" '
                         f'fill="{CORAL}" />')
        else:
            parts.append(f'<circle cx="{x:g}" cy="1540" r="7" '
                         'fill="rgba(11,60,111,0.28)" />')
    return (
        f'  <g{_anim("rc-fade", 0.5, 0.3, "linear")}>' + "".join(parts)
        + "</g>"
    )


def _centered(lines: Sequence[str], top: float, size: float, color: str,
              delay: float, step: float = 1.08, weight: int = 900
              ) -> list[str]:
    return [
        f'  <g class="in"{_anim("rc-rise", 0.55, delay + i * 0.12)}>'
        + _text(450, top + i * size * step, line, size, color, weight,
                "middle", f' letter-spacing="{-0.015 * size:.2f}"')
        + "</g>"
        for i, line in enumerate(lines)
    ]


def _big_bubble(cx: float, cy: float, r: float, delay: float) -> str:
    return (
        f'  <g class="in"{_anim("rc-pop", 0.8, delay)}>'
        f'<g{_loop("oc-bob", 4.0, delay + 0.8)}>'
        + _bubble(cx, cy, r, 6) + "</g></g>"
    )


def _sea(icons_dir: Path, text: SlideText, fonts: PosterFonts, index: int,
         seed: int) -> tuple[list[str], str]:
    """Background sea, rays, surface, seabed, bubbles and the chrome."""
    body = [f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
            'fill="url(#bg)" />']
    body += _rays()
    body += _surface((
        (150, 16, "rgba(255,255,255,0.10)", 9),
        (118, 12, "rgba(255,255,255,0.12)", 7),
        (88, 10, "rgba(255,255,255,0.14)", 5.5),
    ))
    body += _rising_bubbles(seed)
    body += _bio_motes(seed, 8)
    defs = _sea_gradient(((0, TURQUOISE), (0.5, "#1a8fb5"), (1, DEEP)))
    return body, defs


def _chrome(icons_dir: Path, text: SlideText, fonts: PosterFonts,
            index: int, decor: bool = True) -> list[str]:
    return _seabed(decor) + [_header(icons_dir, text, fonts), _pearls(index)]


# ------------------------------------------------------------- image_1


def build_cover_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 1: the title, the year inside a big bubble, fish and the
    start pill."""
    body, bg = _sea(icons_dir, text, fonts, 0, 1)
    body += [
        _fish(1250, CORAL, 1.0, 16, -3),
        _fish(1320, PURPLE, 0.8, 19, -11, back=True),
        _fish(1370, YELLOW, 0.7, 14, -6),
    ]
    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.black, 90, TEXT_W) for line in lines)
    body += _centered(lines, 420, size, WHITE, 0.3)

    cy, r = 420 + size * 1.08 + 300, 230
    body.append(
        f'  <g{_loop("oc-glow", 3.4, 0.2, "ease-in-out")}>'
        f'<circle cx="450" cy="{cy:.1f}" r="{r + 78}" '
        'fill="url(#bio-aura)" /></g>'
    )
    body.append(_big_bubble(450, cy, r, 0.6))
    year = text.fill(text.year)
    year_px = _fit(year, fonts.black, 190, 2 * r - 80, -0.03)
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.7, 0.9)}>'
        f'<g{_loop("oc-bob", 4.0, 1.4)}>'
        + _text(450, cy + 0.36 * year_px, year, year_px, YELLOW,
                anchor="middle",
                extra=f' letter-spacing="{-0.03 * year_px:.2f}"')
        + "</g></g>"
    )

    # Start pill
    label = text.fill(text.cover_ribbon)
    label_w = _text_width(label, fonts.semibold, 34, 3)
    h = 100
    w = 46 + label_w + 26 + 2 * 36 + 14
    x, y = 450 - w / 2, cy + r + 70
    bx = x + w - 14 - 36
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.6, 1.3)}>'
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" '
        f'rx="{h / 2}" fill="{WHITE}" filter="url(#soft)" />'
        + _text(x + 46, y + h / 2 + 12, label, 34, DEEP, 600,
                extra=' letter-spacing="3"')
        + f'<circle cx="{bx:.1f}" cy="{y + h / 2:.1f}" r="36" '
        f'fill="{CORAL}" />'
        f'<path d="M{bx - 12:.1f} {y + h / 2:.1f} h24 m-10 -10 l10 10 '
        f'l-10 10" fill="none" stroke="{WHITE}" stroke-width="6" '
        'stroke-linecap="round" stroke-linejoin="round" />'
        "</g>"
    )
    body += _chrome(icons_dir, text, fonts, 0)
    defs = "\n".join((bg, _SOFT_SHADOW))
    return _svg(width, height, body, defs, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_2


def _stat_card(y: float, tint: str, glyph: str, label: str, amount: int,
               value_color: str, fonts: PosterFonts, delay: float) -> str:
    x, w, h = 70, 760, 170
    value = format_money(amount)
    value_px = _fit(value, fonts.black, 66, w - 230, -0.02)
    extra = f' letter-spacing="{-0.02 * value_px:.2f}"'
    return (
        f'  <g class="in"{_anim("rc-rise", 0.6, delay)}>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="85" '
        f'fill="{WHITE}" filter="url(#soft)" />'
        f'<circle cx="{x + 90}" cy="{y + h / 2}" r="54" fill="{tint}" />'
        + _text(x + 90, y + h / 2 + 17, glyph, 48, WHITE, anchor="middle")
        + _text(x + 175, y + 66, label, 24, MUTED, 600,
                extra=' letter-spacing="2"')
        + _count_up(amount, format_money, x + 172, y + 132, value_px,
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
    """Slide 2: the order count inside a big bubble, savings and total
    spend on white bubble cards with pure-CSS ease-out count-up."""
    body, bg = _sea(icons_dir, text, fonts, 1, 2)
    body += [
        _fish(1335, YELLOW, 0.8, 15, -4, back=True),
        _fish(1385, CORAL, 0.65, 17, -9),
    ]
    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    body += _centered([title], 270, _fit(title, fonts.semibold, 46, TEXT_W),
                      WHITE, 0.25, weight=600)
    cx, cy, r = 450, 520, 200
    body.append(
        f'  <g{_loop("oc-glow", 3.4, 0.3, "ease-in-out")}>'
        f'<circle cx="{cx}" cy="{cy}" r="{r + 75}" fill="url(#bio-aura)" />'
        "</g>"
    )
    body.append(_big_bubble(cx, cy, r, 0.4))
    count = format_count(data.order_count)
    count_px = _fit(count, fonts.black, 210, 2 * r - 60, -0.03)
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.7, 0.6)}>'
        f'<g{_loop("oc-bob", 4.0, 1.2)}>'
        + _count_up(
            data.order_count, format_count, cx, cy + 0.36 * count_px,
            count_px, WHITE, 0.72, 0.88, 9, 900, "middle",
            f' letter-spacing="{-0.03 * count_px:.2f}"',
        )
        + "</g></g>"
    )
    body += _centered([subtitle], cy + r + 80,
                      _fit(subtitle, fonts.black, 52, TEXT_W), WHITE, 0.8)
    body.append(_stat_card(
        900, MINT, "%", text.fill(text.savings_label),
        data.savings, MINT, fonts, 1.0,
    ))
    body.append(_stat_card(
        1100, CORAL, "đ", text.fill(text.spend_label),
        data.total_spend, DEEP, fonts, 1.2,
    ))
    body += _chrome(icons_dir, text, fonts, 1)
    defs = "\n".join((bg, _SOFT_SHADOW))
    return _svg(width, height, body, defs, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_3


def _check(cx: float, cy: float, draw_delay: float = 0.0) -> str:
    extra = ""
    if draw_delay > 0:
        extra = (
            ' stroke-dasharray="46" '
            f'style="animation:oc-check 0.36s ease-out '
            f'{draw_delay:.2f}s 1 both;"'
        )
    return (
        f'<circle cx="{cx:g}" cy="{cy:g}" r="26" fill="{MINT}" '
        f'stroke="{WHITE}" stroke-width="4" />'
        f'<path d="M{cx - 10:g} {cy + 1:g} l7 7 l13 -15" fill="none" '
        f'stroke="{WHITE}" stroke-width="5.5" stroke-linecap="round" '
        f'stroke-linejoin="round"{extra} />'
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
    """Slide 3: "n/6 chuỗi MWG" and one bubble badge per chain; visited
    ones light up sequentially with pearl glow and drawn check."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    body, bg = _sea(icons_dir, text, fonts, 2, 3)
    lines = text.lines(text.network_title)[:2]
    size = min(_fit(line, fonts.black, 62, TEXT_W) for line in lines)
    body += _centered(lines, 238, size, WHITE, 0.25)

    n_lit = len(visited_set)
    total = len(CHAINS)
    count = f"{n_lit}/{total}"
    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    count_px, unit_px = 110, 40
    count_w = _text_width(count, fonts.black, count_px, -3)
    unit_w = _text_width(unit, fonts.semibold, unit_px) if unit else 0
    left = 450 - (count_w + (20 + unit_w if unit else 0)) / 2
    step_t0, step_dt = 0.78, 0.24
    if n_lit == 0:
        counter_svg = _text(left, 500, count, count_px, YELLOW,
                            extra=' letter-spacing="-3"')
    else:
        pieces = []
        for k in range(n_lit):
            t0 = 0.5 if k == 0 else step_t0 + (k - 1) * step_dt
            t1 = step_t0 + k * step_dt
            pieces.append(
                f'<g{_step_anim(t1 - t0 + 0.015, t0)}>'
                + _text(left, 500, f"{k}/{total}", count_px, YELLOW,
                        extra=' letter-spacing="-3"')
                + "</g>"
            )
        pieces.append(
            f'<g{_final_anim(step_t0 + (n_lit - 1) * step_dt)}>'
            + _text(left, 500, count, count_px, YELLOW,
                    extra=' letter-spacing="-3"')
            + "</g>"
        )
        counter_svg = "".join(pieces)
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.6, 0.5)}>'
        + counter_svg
        + (_text(left + count_w + 20, 492, unit, unit_px, WHITE, 600)
           if unit else "")
        + "</g>"
    )

    lit_idx = 0
    for i, chain in enumerate(CHAINS):
        lit = chain in visited_set
        cx, cy = BADGE_X[i % 2], BADGE_Y[i // 2]
        logo = brands_dir / f"{chain}.png"
        ratio = _image_ratio(str(logo))
        logo_w = min(2 * BADGE_R - 50, 74 / ratio)
        state = "lit" if lit else "dim"
        if lit:
            t_in = step_t0 + lit_idx * step_dt
            lit_idx += 1
            badge = (
                f'<g{_loop("oc-glow", 3.0, t_in + 0.4, "ease-in-out")}>'
                f'<circle cx="{cx}" cy="{cy}" r="{BADGE_R + 28}" '
                'fill="url(#bio-aura)" /></g>'
                f'<circle cx="{cx}" cy="{cy}" r="{BADGE_R}" fill="{WHITE}" '
                'filter="url(#soft)" />'
                + _image_centered(logo, cx, cy, logo_w)
                + f'<path d="M{cx - 80} {cy - 30} A86 86 0 0 1 '
                f'{cx - 30} {cy - 80}" fill="none" '
                'stroke="rgba(63,208,212,0.55)" stroke-width="7" '
                'stroke-linecap="round" />'
                + f'<g class="in"{_anim("rc-pop", 0.35, t_in + 0.14)}>'
                + _check(cx + 84, cy - 84, draw_delay=t_in + 0.24)
                + "</g>"
            )
        else:
            t_in = 0.72 + i * 0.1
            badge = (
                f'<circle cx="{cx}" cy="{cy}" r="{BADGE_R}" '
                'fill="rgba(255,255,255,0.1)" '
                'stroke="rgba(255,255,255,0.45)" stroke-width="3" '
                'stroke-dasharray="10 9" />'
                + _image_centered(logo, cx, cy, logo_w,
                                  ' filter="url(#grey)" opacity="0.35"')
            )
        body.append(
            f'  <g class="in station {state}-{chain}"'
            f'{_anim("rc-pop", 0.55, t_in)}>'
            f'<g{_loop("oc-bob", 3.6 + i % 3 * 0.5, 1.6 + i * 0.3)}>'
            f'{badge}</g></g>'
        )
    body += _chrome(icons_dir, text, fonts, 2, decor=False)
    body += [_seaweed(60, 110, 0), _seaweed(845, 120, -1.8)]
    defs = "\n".join((bg, _SOFT_SHADOW, _GREY))
    return _svg(width, height, body, defs, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_4


def _chest(cx: float, base: float) -> str:
    """Flat treasure chest, lid open, gold glow and coins."""
    w, h = 300, 150
    x, y = cx - w / 2, base - h
    return (
        f'<ellipse cx="{cx}" cy="{y + 10}" rx="200" ry="70" '
        'fill="rgba(255,209,102,0.35)" />'
        f'<path d="M{x + 8} {y} L{x + 30} {y - 92} H{x + w - 30} '
        f'L{x + w - 8} {y} Z" fill="#8a4b2a" />'
        f'<path d="M{x + 30} {y - 92} H{x + w - 30}" stroke="{YELLOW}" '
        'stroke-width="10" stroke-linecap="round" />'
        + "".join(
            f'<circle cx="{cx + dx}" cy="{y - 4 - dy}" r="20" fill="{YELLOW}" '
            'stroke="#e0a83a" stroke-width="4" />'
            for dx, dy in ((-80, 0), (-30, 14), (25, 6), (78, 0), (0, 30))
        )
        + f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" '
        'fill="#a0582f" />'
        f'<rect x="{x}" y="{y}" width="{w}" height="26" rx="10" '
        f'fill="{YELLOW}" />'
        f'<rect x="{x + 40}" y="{y}" width="22" height="{h}" '
        f'fill="{YELLOW}" />'
        f'<rect x="{x + w - 62}" y="{y}" width="22" height="{h}" '
        f'fill="{YELLOW}" />'
        f'<rect x="{cx - 22}" y="{y + 40}" width="44" height="54" rx="8" '
        f'fill="{YELLOW}" />'
        f'<circle cx="{cx}" cy="{y + 62}" r="7" fill="#8a4b2a" />'
    )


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
    """Slide 4: the chain's logo card floating up from a treasure chest,
    a "#1" pearl, its name and the order count."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    body, bg = _sea(icons_dir, text, fonts, 3, 4)
    body.append(_fish(1000, PURPLE, 0.7, 18, -7, back=True))
    body += [
        _burst(150, 560, 68, "#8ef9ff", 0.4),
        _burst(755, 590, 74, YELLOW, 1.2),
        _burst(240, 1180, 56, "#a8f0f2", 1.8),
        _burst(670, 1190, 60, CORAL, 0.9),
    ]
    lines = _wrap(text.fill(text.top_chain_title), fonts.black, 54,
                  TEXT_W)[:2]
    body += _centered(lines, 245, 54, WHITE, 0.25, step=1.2)

    w, h = 560, 240
    cy = 610
    logo = brands_dir / f"{chain}.png"
    ratio = _image_ratio(str(logo))
    logo_w = min(w - 120, (h - 100) / ratio)
    body.append(
        f'  <g{_loop("oc-glow", 3.2, 0.2, "ease-in-out")}>'
        f'<circle cx="450" cy="{cy}" r="310" fill="url(#bio-aura)" /></g>'
    )
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.7, 0.6)}>'
        f'<g{_loop("oc-bob", 3.6, 1.4)}>'
        f'<rect x="{450 - w / 2}" y="{cy - h / 2}" width="{w}" '
        f'height="{h}" rx="56" fill="{WHITE}" filter="url(#soft)" />'
        + _image_centered(logo, 450, cy, logo_w)
        + "</g></g>"
    )
    # "#1" pearl
    px, py = 450 + w / 2 - 20, cy - h / 2 - 10
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.55, 1.1)}>'
        f'<g{_loop("oc-glow", 2.4, 1.7, "ease-in-out")}>'
        f'<circle cx="{px}" cy="{py}" r="88" fill="{CORAL}" opacity="0.24" />'
        "</g>"
        f'<circle cx="{px}" cy="{py}" r="72" fill="#fff4f2" '
        f'stroke="{CORAL}" stroke-width="6" />'
        f'<path d="M{px - 44} {py - 14} A46 46 0 0 1 {px - 14} {py - 44}" '
        'fill="none" stroke="#ffffff" stroke-width="9" '
        'stroke-linecap="round" />'
        + _text(px, py + 22, "#1", 62, CORAL, anchor="middle",
                extra=' letter-spacing="-2"')
        + "</g>"
    )
    name_px = _fit(chain_label, fonts.black, 88, TEXT_W, -0.02)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.55, 1.3)}>'
        + _text(450, 870, chain_label, name_px, WHITE, anchor="middle",
                extra=f' letter-spacing="{-0.02 * name_px:.2f}"')
        + "</g>"
    )
    label = text.fill(text.top_chain_orders, orders=orders)
    pill_px = _fit(label, fonts.black, 46, 680)
    pill_w = _text_width(label, fonts.black, pill_px) + 100
    pill_h = 100
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.55)}>'
        f'<rect x="{450 - pill_w / 2:.1f}" y="920" width="{pill_w:.1f}" '
        f'height="{pill_h}" rx="{pill_h / 2}" fill="{YELLOW}" />'
        + _text(450, 920 + pill_h / 2 + 16, label, pill_px, DEEP,
                anchor="middle")
        + "</g>"
    )
    body += _chrome(icons_dir, text, fonts, 3)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.7, 0.9)}>'
        + _chest(450, SEABED_Y + 40) + "</g>"
    )
    defs = "\n".join((bg, _SOFT_SHADOW))
    return _svg(width, height, body, defs, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_5


def _burst(x: float, y: float, r: float, color: str, delay: float) -> str:
    rays = []
    for k in range(12):
        a = math.radians(k * 30)
        x0, y0 = math.cos(a) * r * 0.35, math.sin(a) * r * 0.35
        x1, y1 = math.cos(a) * r * 0.8, math.sin(a) * r * 0.8
        rays.append(
            f'<path d="M{x0:.1f} {y0:.1f} L{x1:.1f} {y1:.1f}" '
            f'stroke="{color}" stroke-width="6" stroke-linecap="round" />'
            f'<circle cx="{math.cos(a) * r:.1f}" cy="{math.sin(a) * r:.1f}" '
            f'r="4.5" fill="{color}" />'
        )
    return (
        f'  <g transform="translate({x} {y})"><g class="in"'
        f'{_loop("oc-burst", 2.6, delay, "ease-out")}>'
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
    """Slide 5: night sky with fireworks above the surface, the greeting
    under water and a school of fish."""
    surface_y = 420
    body = [f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
            'fill="url(#bg)" />']
    # night sky above the wavy surface
    body += [
        f'  <g{_loop("oc-wave", 9, 0, "linear")}>'
        f'<path d="{_wave_path(surface_y + 30, 16, top=0)}" '
        'fill="url(#sky)" /></g>',
        f'  <g{_loop("oc-wave", 6, -2, "linear")}>'
        f'<path d="{_wave_path(surface_y + 58, 10, top=surface_y + 30)}" '
        'fill="rgba(255,255,255,0.16)" /></g>',
    ]
    for i, (x, y) in enumerate(((90, 200), (300, 160), (520, 230),
                                (760, 190), (840, 330), (200, 340))):
        body.append(
            f'  <g class="in"{_loop("oc-ray", 2 + i % 3 * 0.7, -i * 0.4)}>'
            f'<circle cx="{x}" cy="{y}" r="3.5" fill="{WHITE}" /></g>'
        )
    body += [
        _burst(190, 270, 90, CORAL, 0.4),
        _burst(700, 250, 105, YELLOW, 1.2),
        _burst(460, 330, 60, "#a8f0f2", 2.0),
        _burst(135, 760, 64, "#8ef9ff", 0.7),
        _burst(770, 810, 72, "#a8f0f2", 1.5),
    ]
    body += _rising_bubbles(5, 13)
    body += _bio_motes(5, 10)
    body.append(
        f'  <g{_loop("oc-glow", 3.2, 0.2, "ease-in-out")}>'
        '<circle cx="450" cy="790" r="320" fill="url(#bio-aura)" /></g>'
    )

    title = text.fill(text.outro_title)
    year = text.fill(text.next_year)
    wish = text.fill(text.outro_wish)
    title_px = _fit(title, fonts.black, 82, TEXT_W, -0.02)
    year_px = _fit(year, fonts.black, 280, TEXT_W, -0.04)
    body += _centered([title], 620, title_px, WHITE, 0.4)
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.8, 0.7)}>'
        + _text(450, 650 + 0.76 * year_px, year, year_px, YELLOW,
                anchor="middle",
                extra=f' letter-spacing="{-0.04 * year_px:.2f}"')
        + "</g>"
    )
    wish_px = _fit(wish, fonts.semibold, 36, TEXT_W, min_size=26)
    body += _centered([wish], 650 + 0.76 * year_px + 90, wish_px, WHITE,
                      1.1, weight=600)
    # school of fish
    for i, (y, color, s, delay) in enumerate((
        (1150, CORAL, 0.8, -2), (1195, YELLOW, 0.65, -2.6),
        (1240, PURPLE, 0.75, -3.1), (1180, CORAL, 0.6, -3.8),
        (1230, YELLOW, 0.7, -4.4), (1285, PURPLE, 0.6, -1.5),
    )):
        body.append(_fish(y, color, s, 13, delay + i * 0.05))
    body += _seabed(True)
    pw, ph = 250, 84
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.5)}>'
        f'<rect x="{450 - pw / 2}" y="1440" width="{pw}" height="{ph}" '
        f'rx="{ph / 2}" fill="{WHITE}" filter="url(#soft)" />'
        + _image_centered(icons_dir / "mwg_logo.png", 450, 1440 + ph / 2,
                          168)
        + "</g>"
    )
    body += [_header(icons_dir, text, fonts), _pearls(4)]
    defs = "\n".join((
        _sea_gradient(((0, TURQUOISE), (0.5, "#1a8fb5"), (1, DEEP))),
        '    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#0a1640" />'
        '<stop offset="1" stop-color="#1d3f86" /></linearGradient>',
        _SOFT_SHADOW,
    ))
    return _svg(width, height, body, defs, _css(fonts, (600, 900)))
