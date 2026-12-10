# The 5 recap slides as stained glass: jewel-tone glass pieces (ruby,
# sapphire, emerald, amber, amethyst, aqua) held by dark lead lines, rose
# windows and arches on a night-dark ground, content on pale cream glass
# panels framed in lead. Light shines through each piece (a radial glow per
# colour), pieces light up in sequence, rose windows turn very slowly and a
# soft light sweep crosses every slide. No 3D artwork.
#   image_1  cover: a rose window, "Cùng MWG nhìn lại" and the year in a
#            cream arch, an amber start plaque
#   image_2  the order count in a rose medallion, savings and total spend
#            on lead-framed panels
#   image_3  "n/6" medallion, 6 chain plaques, a 6-piece glass strip
#   image_4  the most bought chain under a fan-glass arch with a "#1" rose
#   image_5  the greeting under a rose window with the MWG logo
# Every slide is framed by a border of glass pieces and has the MWG logo
# plaque plus "RECAP <year> · 0n / 05" at the top. Same data, copy
# (SlideText) and builder signatures as wrapped_slides; recap_slides
# provides the shared helpers.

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

NIGHT = "#17131f"
LEAD = "#1a1a1a"
CREAM = "#f8f1df"
INK = "#22182e"
GLASS = {
    "ruby": "#b3123b",
    "sapphire": "#1d4ed8",
    "emerald": "#0f8b5f",
    "amber": "#f5a524",
    "amethyst": "#7c3aed",
    "aqua": "#22b8cf",
}
LEAD_W = 5
FRAME = 40  # border width

SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
TEXT_W = 760

_EXTRA_CSS = """
  .spin { transform-box: fill-box; transform-origin: center; }
  @keyframes ms-light { from { opacity: 0.15; } to { opacity: 1; } }
  @keyframes ms-turn { to { transform: rotate(360deg); } }
  @keyframes ms-sweep {
    from { transform: translateX(-700px) rotate(18deg); }
    to { transform: translateX(1300px) rotate(18deg); }
  }
  @keyframes ms-twinkle {
    0%, 100% { opacity: 0.55; }
    50% { opacity: 1; }
  }
"""


# ------------------------------------------------------------------ helpers


def _lighten(color: str, amount: float) -> str:
    r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    mix = [round(c + (255 - c) * amount) for c in (r, g, b)]
    return "#" + "".join(f"{c:02x}" for c in mix)


def _defs(extra: str = "") -> str:
    """Glass glows (one radial gradient per colour), the light sweep."""
    glows = "\n".join(
        f'    <radialGradient id="g-{name}" cx="0.5" cy="0.45" r="0.75">'
        f'<stop offset="0" stop-color="{_lighten(color, 0.42)}" />'
        f'<stop offset="1" stop-color="{color}" /></radialGradient>'
        for name, color in GLASS.items()
    )
    sweep = (
        '    <linearGradient id="sweep" gradientUnits="userSpaceOnUse" '
        'x1="-160" y1="0" x2="160" y2="0">'
        '<stop offset="0" stop-color="#ffffff" stop-opacity="0" />'
        '<stop offset="0.5" stop-color="#ffffff" stop-opacity="0.16" />'
        '<stop offset="1" stop-color="#ffffff" stop-opacity="0" />'
        "</linearGradient>"
    )
    return "\n".join(part for part in (glows, sweep, extra) if part)


def _css(fonts: PosterFonts, weights: tuple[int, ...]) -> str:
    return _font_face_css(fonts, weights) + _EXTRA_CSS


def _piece(d: str, color: str, extra: str = "") -> str:
    return (
        f'<path d="{d}" fill="url(#g-{color})" stroke="{LEAD}" '
        f'stroke-width="{LEAD_W}" stroke-linejoin="round"{extra} />'
    )


def _sector(cx: float, cy: float, r0: float, r1: float, a0: float,
            a1: float) -> str:
    """Annular sector between radii r0 < r1, angles in degrees (0 = up)."""
    def pt(r: float, a: float) -> tuple[float, float]:
        rad = math.radians(a - 90)
        return cx + r * math.cos(rad), cy + r * math.sin(rad)
    (x0, y0), (x1, y1) = pt(r1, a0), pt(r1, a1)
    (x2, y2), (x3, y3) = pt(r0, a1), pt(r0, a0)
    large = 1 if a1 - a0 > 180 else 0
    if r0 <= 0:
        return (f"M{cx:.1f} {cy:.1f} L{x0:.1f} {y0:.1f} A{r1} {r1} 0 "
                f"{large} 1 {x1:.1f} {y1:.1f} Z")
    return (
        f"M{x0:.1f} {y0:.1f} A{r1} {r1} 0 {large} 1 {x1:.1f} {y1:.1f} "
        f"L{x2:.1f} {y2:.1f} A{r0} {r0} 0 {large} 0 {x3:.1f} {y3:.1f} Z"
    )


def _rose(cx: float, cy: float, r: float, rings: Sequence[tuple],
          delay: float, turn: bool = True) -> str:
    """Rose window: concentric rings of glass sectors lighting up ring by
    ring, piece by piece; turns very slowly. `rings` = (inner frac, outer
    frac, pieces, colours) from the centre out."""
    pieces = []
    k = 0
    for inner, outer, count, colors in rings:
        step = 360 / count
        offset = step / 2 if k % 2 else 0
        for i in range(count):
            d = _sector(cx, cy, r * inner, r * outer, offset + i * step,
                        offset + (i + 1) * step)
            pieces.append(
                f'<g{_anim("ms-light", 0.4, delay + 0.03 * len(pieces),
                           "linear")}>'
                + _piece(d, colors[i % len(colors)]) + "</g>"
            )
        k += 1
    spin = _loop("ms-turn", 140, 0, "linear") if turn else ""
    return (
        f'  <g class="spin"{spin}>' + "".join(pieces)
        + f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{LEAD}" '
        f'stroke-width="{LEAD_W + 4}" /></g>'
    )


def _frame(seed: int) -> list[str]:
    """Border of glass pieces around the slide."""
    names = list(GLASS)
    out = []
    k = seed
    for x in range(0, CANVAS_W, 100):
        for y in (0, CANVAS_H - FRAME):
            out.append(_piece(f"M{x} {y} h100 v{FRAME} h-100 Z",
                              names[k % 6]))
            k += 1
    step = (CANVAS_H - 2 * FRAME) / 10
    for i in range(10):
        y = FRAME + i * step
        for x in (0, CANVAS_W - FRAME):
            out.append(_piece(f"M{x} {y:.1f} h{FRAME} v{step:.1f} "
                              f"h-{FRAME} Z", names[(k + 3) % 6]))
            k += 1
    return [f'  <g{_anim("rc-fade", 0.6, 0.0, "linear")}>'
            + "".join(out) + "</g>"]


def _background(seed: int) -> list[str]:
    body = [f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
            f'fill="{NIGHT}" />']
    body += _frame(seed)
    return body


def _sweep() -> str:
    """Soft light band crossing the slide on a loop."""
    return (
        f'  <g{_loop("ms-sweep", 7, 1.2, "ease-in-out")}>'
        '<rect x="-160" y="-400" width="320" height="2400" '
        'fill="url(#sweep)" /></g>'
    )


def _header(icons_dir: Path, text: SlideText, index: int) -> list[str]:
    x, y, w, h = 345, 66, 210, 72
    label = (
        f"RECAP {text.fill(text.year)} · {index + 1:02d} / "
        f"{SLIDE_COUNT:02d}"
    )
    return [
        f'  <g class="in"{_anim("rc-drop", 0.5, 0.1)}>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" '
        f'fill="{CREAM}" stroke="{LEAD}" stroke-width="{LEAD_W}" />'
        + _image_centered(icons_dir / "mwg_logo.png", 450, y + h / 2, 150)
        + "</g>",
        f'  <g{_anim("rc-fade", 0.5, 0.3, "linear")}>'
        + _text(450, 176, label, 22, CREAM, 600, "middle",
                ' letter-spacing="3"')
        + "</g>",
    ]


def _panel(x: float, y: float, w: float, h: float, rx: float = 22,
           fill: str = CREAM) -> str:
    """Pale glass panel in a double lead frame."""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}" stroke="{LEAD}" stroke-width="{LEAD_W + 3}" />'
        f'<rect x="{x + 9}" y="{y + 9}" width="{w - 18}" height="{h - 18}" '
        f'rx="{max(4, rx - 8)}" fill="none" stroke="{LEAD}" '
        'stroke-width="2" stroke-opacity="0.35" />'
    )


def _arch_path(x0: float, x1: float, top: float, bottom: float,
               k: float = 0.55) -> str:
    """Pointed arch: apex at `top`, straight sides down to `bottom`."""
    w = x1 - x0
    r = w * k
    h = math.sqrt(r * r - (r - w / 2) ** 2)
    spring = top + h
    cx = (x0 + x1) / 2
    return (
        f"M{x0} {bottom} V{spring:.1f} A{r:.1f} {r:.1f} 0 0 1 {cx} {top} "
        f"A{r:.1f} {r:.1f} 0 0 1 {x1} {spring:.1f} V{bottom} Z"
    )


def _diamond(cx: float, cy: float, s: float, color: str,
             delay: float) -> str:
    return (
        f'  <g{_loop("ms-twinkle", 2.6, delay)}>'
        + _piece(f"M{cx} {cy - s} L{cx + s * 0.7:.1f} {cy} L{cx} {cy + s} "
                 f"L{cx - s * 0.7:.1f} {cy} Z", color)
        + "</g>"
    )


_ROSE_BIG = (
    (0.0, 0.28, 6, ("amber", "ruby")),
    (0.28, 0.58, 12, ("sapphire", "aqua", "amethyst")),
    (0.58, 0.8, 18, ("ruby", "amber", "emerald")),
    (0.8, 1.0, 24, ("amethyst", "sapphire")),
)
_ROSE_RING = (
    (0.62, 0.82, 12, ("sapphire", "aqua", "amethyst")),
    (0.82, 1.0, 18, ("ruby", "amber", "emerald")),
)


def _medallion(cx: float, cy: float, r: float, inner: float,
               delay: float) -> str:
    """Rose ring around a cream centre disc (numbers go on top)."""
    return (
        _rose(cx, cy, r, _ROSE_RING, delay)
        + f'\n  <g class="in"{_anim("rc-pop", 0.6, delay)}>'
        f'<circle cx="{cx}" cy="{cy}" r="{r * inner:.1f}" fill="{CREAM}" '
        f'stroke="{LEAD}" stroke-width="{LEAD_W + 3}" /></g>'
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
    """Slide 1: rose window, the title and year in a cream arch, start
    plaque."""
    body = _background(0)
    body.append(_rose(450, 480, 280, _ROSE_BIG, 0.3))
    body += _header(icons_dir, text, 0)
    body += [_diamond(110, 470, 28, "aqua", 0.5),
             _diamond(790, 470, 28, "amber", 1.4)]

    arch = _arch_path(110, 790, 790, 1412)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.7, 0.6)}>'
        f'<path d="{arch}" fill="{CREAM}" stroke="{LEAD}" '
        f'stroke-width="{LEAD_W + 3}" stroke-linejoin="round" />'
        f'<path d="{_arch_path(124, 776, 808, 1398)}" fill="none" '
        f'stroke="{LEAD}" stroke-width="2" stroke-opacity="0.35" />'
        "</g>"
    )
    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.black, 78, 540) for line in lines)
    for i, line in enumerate(lines):
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.5, 0.9 + i * 0.12)}>'
            + _text(450, 1010 + i * size * 1.08, line, size, INK,
                    anchor="middle", extra=' letter-spacing="-1"')
            + "</g>"
        )
    year = text.fill(text.year)
    year_px = _fit(year, fonts.black, 220, 580, -0.03)
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.7, 1.2)}>'
        + _text(450, 1010 + size * 1.08 + 30 + 0.72 * year_px, year,
                year_px, GLASS["ruby"], anchor="middle",
                extra=f' letter-spacing="{-0.03 * year_px:.2f}"')
        + "</g>"
    )

    label = text.fill(text.cover_ribbon)
    label_px = 32
    label_w = _text_width(label, fonts.black, label_px, 3)
    w = label_w + 50 + 44 + 46
    h = 84
    x, y = 450 - w / 2, 1446
    ax = x + 50 + label_w + 22
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.6)}>'
        f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" '
        f'rx="{h / 2}" fill="url(#g-amber)" stroke="{LEAD}" '
        f'stroke-width="{LEAD_W + 1}" />'
        + _text(x + 50, y + h / 2 + 11, label, label_px, INK,
                extra=' letter-spacing="3"')
        + f'<path d="M{ax:.1f} {y + h / 2} h30 m-11 -11 l11 11 l-11 11" '
        f'fill="none" stroke="{INK}" stroke-width="5" '
        'stroke-linecap="round" stroke-linejoin="round" />'
        "</g>"
    )
    body.append(_sweep())
    return _svg(width, height, body, _defs(), _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_2


def _stat_panel(y: float, color: str, glyph: str, label: str, value: str,
                value_color: str, fonts: PosterFonts, delay: float) -> str:
    x, w, h = 80, 740, 200
    value_px = _fit(value, fonts.black, 70, w - 250, -0.02)
    jewel = _piece(f"M{x + 28} {y + 28} h140 v{h - 56} h-140 Z", color)
    return (
        f'  <g class="in"{_anim("rc-rise", 0.6, delay)}>'
        + _panel(x, y, w, h) + jewel
        + _text(x + 98, y + h / 2 + 34, glyph, 60, CREAM, anchor="middle")
        + _text(x + 196, y + 78, label, 24, "rgba(34,24,46,0.6)", 600,
                extra=' letter-spacing="3"')
        + _text(x + 192, y + 150, value, value_px, value_color,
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
    """Slide 2: the order count in a rose medallion, savings and total
    spend on lead-framed cream panels."""
    body = _background(1)
    body += _header(icons_dir, text, 1)
    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 0.25)}>'
        + _text(450, 262, title, _fit(title, fonts.semibold, 44, TEXT_W),
                CREAM, 600, "middle")
        + "</g>"
    )
    cx, cy, r = 450, 530, 236
    body.append(_medallion(cx, cy, r, 0.62, 0.4))
    count = format_count(data.order_count)
    inner_w = 2 * r * 0.62 - 50
    count_px = _fit(count, fonts.black, 170, inner_w, -0.03)
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.6, 0.8)}>'
        + _text(cx, cy + 0.36 * count_px, count, count_px,
                GLASS["sapphire"], anchor="middle",
                extra=f' letter-spacing="{-0.03 * count_px:.2f}"')
        + "</g>"
    )
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.0)}>'
        + _text(450, 852, subtitle, _fit(subtitle, fonts.black, 54, TEXT_W),
                CREAM, anchor="middle", extra=' letter-spacing="-0.6"')
        + "</g>"
    )
    body.append(_stat_panel(
        910, "emerald", "%", text.fill(text.savings_label),
        format_money(data.savings), GLASS["emerald"], fonts, 1.2,
    ))
    body.append(_stat_panel(
        1150, "ruby", "đ", text.fill(text.spend_label),
        format_money(data.total_spend), INK, fonts, 1.4,
    ))
    names = list(GLASS)
    for i in range(7):
        body.append(_diamond(180 + i * 90, 1452, 30, names[i % 6],
                             1.6 + i * 0.25))
    body.append(_sweep())
    return _svg(width, height, body, _defs(), _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_3


def _check_jewel(cx: float, cy: float) -> str:
    return (
        f'<circle cx="{cx}" cy="{cy}" r="26" fill="url(#g-emerald)" '
        f'stroke="{LEAD}" stroke-width="{LEAD_W}" />'
        f'<path d="M{cx - 11} {cy + 1} l7 7 l15 -16" fill="none" '
        f'stroke="{CREAM}" stroke-width="6" stroke-linecap="round" '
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
    """Slide 3: "n/6" in a rose medallion, a plaque per chain (visited ones
    cream with an emerald check jewel), and a 6-piece glass strip lit for
    the visited chains."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    body = _background(2)
    body += _header(icons_dir, text, 2)
    lines = text.lines(text.network_title)[:2]
    size = min(_fit(line, fonts.black, 60, TEXT_W) for line in lines)
    for i, line in enumerate(lines):
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.5, 0.25 + i * 0.1)}>'
            + _text(450, 256 + i * size * 1.1, line, size, CREAM,
                    anchor="middle", extra=' letter-spacing="-0.8"')
            + "</g>"
        )

    cx, cy, r = 450, 520, 150
    body.append(_medallion(cx, cy, r, 0.62, 0.4))
    count = f"{len(visited_set)}/{len(CHAINS)}"
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.6, 0.7)}>'
        + _text(cx, cy + 26, count, 72, INK, anchor="middle",
                extra=' letter-spacing="-2"')
        + "</g>"
    )
    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    if unit:
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.5, 0.85)}>'
            + _text(450, 730, unit, _fit(unit, fonts.semibold, 38, TEXT_W),
                    CREAM, 600, "middle", ' letter-spacing="1"')
            + "</g>"
        )

    pw, ph, gap = 360, 168, 30
    xs = (450 - gap / 2 - pw, 450 + gap / 2)
    for i, chain in enumerate(CHAINS):
        lit = chain in visited_set
        x, y = xs[i % 2], 780 + (i // 2) * (ph + 22)
        logo = brands_dir / f"{chain}.png"
        logo_w = min(pw - 90, (ph - 70) / _image_ratio(str(logo)))
        state = "lit" if lit else "dim"
        if lit:
            plaque = (
                _panel(x, y, pw, ph, 20)
                + _image_centered(logo, x + pw / 2, y + ph / 2, logo_w)
                + _check_jewel(x + pw - 14, y + 14)
            )
        else:
            plaque = (
                f'<rect x="{x}" y="{y}" width="{pw}" height="{ph}" rx="20" '
                'fill="rgba(248,241,223,0.06)" '
                'stroke="rgba(248,241,223,0.35)" '
                'stroke-width="3" stroke-dasharray="10 9" />'
                + _image_centered(logo, x + pw / 2, y + ph / 2, logo_w,
                                  ' filter="url(#grey)" opacity="0.35"')
            )
        body.append(
            f'  <g class="in station {state}-{chain}"'
            f'{_anim("rc-rise", 0.5, 1.0 + i * 0.1)}>{plaque}</g>'
        )

    # glass strip: one piece per chain, lit pieces first
    sx, sy, sw, sh = 80, 1404, 740, 64
    step = sw / len(CHAINS)
    names = list(GLASS)
    strip = []
    for i in range(len(CHAINS)):
        d = f"M{sx + i * step:.1f} {sy} h{step:.1f} v{sh} h{-step:.1f} Z"
        if i < len(visited_set):
            strip.append(
                f'<g{_anim("ms-light", 0.4, 1.7 + i * 0.15, "linear")}>'
                + _piece(d, names[i]) + "</g>"
            )
        else:
            strip.append(
                f'<path d="{d}" fill="rgba(248,241,223,0.08)" '
                f'stroke="{LEAD}" stroke-width="{LEAD_W}" />'
            )
    body.append(
        f'  <g>{"".join(strip)}<rect x="{sx}" y="{sy}" width="{sw}" '
        f'height="{sh}" rx="6" fill="none" stroke="{LEAD}" '
        f'stroke-width="{LEAD_W + 3}" /></g>'
    )
    body.append(_sweep())
    defs = _defs(
        '    <filter id="grey"><feColorMatrix type="matrix" values="'
        '.2 .5 .1 0 0  .2 .5 .1 0 0  .2 .5 .1 0 0  0 0 0 1 0" />'
        "</filter>"
    )
    return _svg(width, height, body, defs, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_4


def _fan_arch(x0: float, x1: float, top: float, bottom: float,
              delay: float) -> str:
    """Arch filled with glass rays fanning from the bottom centre."""
    cx = (x0 + x1) / 2
    outline = _arch_path(x0, x1, top, bottom)
    names = ("sapphire", "aqua", "amethyst", "sapphire", "emerald",
             "amethyst", "aqua", "sapphire", "amethyst", "aqua")
    rays = []
    n = len(names)
    reach = 900
    for i in range(n):
        a0 = math.radians(180 + i * 180 / n)
        a1 = math.radians(180 + (i + 1) * 180 / n)
        d = (
            f"M{cx} {bottom} L{cx + reach * math.cos(a0):.1f} "
            f"{bottom + reach * math.sin(a0):.1f} "
            f"L{cx + reach * math.cos(a1):.1f} "
            f"{bottom + reach * math.sin(a1):.1f} Z"
        )
        rays.append(
            f'<g{_anim("ms-light", 0.4, delay + i * 0.06, "linear")}>'
            + _piece(d, names[i]) + "</g>"
        )
    return (
        f'  <clipPath id="arch-clip"><path d="{outline}" /></clipPath>\n'
        f'  <g clip-path="url(#arch-clip)">{"".join(rays)}</g>\n'
        f'  <path d="{outline}" fill="none" stroke="{LEAD}" '
        f'stroke-width="{LEAD_W + 5}" stroke-linejoin="round" />'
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
    """Slide 4: the chain's logo on a cream plaque under a fan-glass arch,
    a "#1" rose at the apex, its name and an amber order plaque."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    body = _background(3)
    body += _header(icons_dir, text, 3)
    lines = _wrap(text.fill(text.top_chain_title), fonts.black, 52,
                  TEXT_W)[:2]
    for i, line in enumerate(lines):
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.5, 0.25 + i * 0.1)}>'
            + _text(450, 258 + i * 62, line, 52, CREAM, anchor="middle",
                    extra=' letter-spacing="-0.6"')
            + "</g>"
        )
    body.append(_fan_arch(110, 790, 400, 1130, 0.4))

    rx, ry = 450, 470
    body.append(_medallion(rx, ry, 100, 0.62, 0.7))
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.5, 1.0)}>'
        + _text(rx, ry + 21, "#1", 58, GLASS["ruby"], anchor="middle",
                extra=' letter-spacing="-2"')
        + "</g>"
    )

    w, h = 560, 240
    logo = brands_dir / f"{chain}.png"
    logo_w = min(w - 120, (h - 100) / _image_ratio(str(logo)))
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.7, 1.1)}>'
        + _panel(450 - w / 2, 860 - h / 2, w, h, 26)
        + _image_centered(logo, 450, 860, logo_w)
        + "</g>"
    )
    name_px = _fit(chain_label, fonts.black, 84, TEXT_W, -0.02)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.55, 1.4)}>'
        + _text(450, 1240, chain_label, name_px, CREAM, anchor="middle",
                extra=f' letter-spacing="{-0.02 * name_px:.2f}"')
        + "</g>"
    )
    label = text.fill(text.top_chain_orders, orders=orders)
    pill_px = _fit(label, fonts.black, 44, 640)
    pw = _text_width(label, fonts.black, pill_px) + 100
    ph = 92
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.6)}>'
        f'<rect x="{450 - pw / 2:.1f}" y="1300" width="{pw:.1f}" '
        f'height="{ph}" rx="{ph / 2}" fill="url(#g-amber)" stroke="{LEAD}" '
        f'stroke-width="{LEAD_W + 1}" />'
        + _text(450, 1300 + ph / 2 + 15, label, pill_px, INK,
                anchor="middle")
        + "</g>"
    )
    body += [_diamond(160, 1460, 30, "ruby", 1.8),
             _diamond(740, 1460, 30, "emerald", 2.3)]
    body.append(_sweep())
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
    """Slide 5: a rose window with the MWG logo at its heart, the greeting,
    the new year in amber and the wish."""
    body = _background(4)
    body += _header(icons_dir, text, 4)
    cx, cy, r = 450, 530, 300
    body.append(_rose(cx, cy, r, _ROSE_BIG[1:], 0.3))
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.6, 0.6)}>'
        f'<circle cx="{cx}" cy="{cy}" r="{r * 0.28 + 6:.1f}" '
        f'fill="{CREAM}" stroke="{LEAD}" stroke-width="{LEAD_W + 3}" />'
        + _image_centered(icons_dir / "mwg_logo.png", cx, cy, 132)
        + "</g>"
    )
    body += [_diamond(110, 300, 26, "amber", 0.9),
             _diamond(790, 300, 26, "aqua", 1.5),
             _diamond(110, 760, 22, "ruby", 2.0),
             _diamond(790, 760, 22, "amethyst", 1.2)]

    title = text.fill(text.outro_title)
    year = text.fill(text.next_year)
    wish = text.fill(text.outro_wish)
    title_px = _fit(title, fonts.black, 80, TEXT_W, -0.02)
    year_px = _fit(year, fonts.black, 280, TEXT_W, -0.03)
    wish_px = _fit(wish, fonts.semibold, 34, TEXT_W, min_size=26)
    base = 960
    year_base = base + 40 + 0.74 * year_px
    body += [
        f'  <g class="in"{_anim("rc-rise", 0.55, 1.0)}>'
        + _text(450, base, title, title_px, CREAM, anchor="middle",
                extra=f' letter-spacing="{-0.02 * title_px:.2f}"')
        + "</g>",
        f'  <g class="in"{_anim("rc-pop", 0.7, 1.25)}>'
        + _text(450, year_base, year, year_px, GLASS["amber"],
                anchor="middle",
                extra=f' letter-spacing="{-0.03 * year_px:.2f}"')
        + "</g>",
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.5)}>'
        + _text(450, year_base + 90, wish, wish_px, CREAM, 600, "middle")
        + "</g>",
    ]
    names = list(GLASS)
    sx, sy, sw, sh = 120, 1440, 660, 48
    step = sw / 6
    strip = "".join(
        f'<g{_anim("ms-light", 0.4, 1.7 + i * 0.12, "linear")}>'
        + _piece(f"M{sx + i * step:.1f} {sy} h{step:.1f} v{sh} "
                 f"h{-step:.1f} Z", names[i]) + "</g>"
        for i in range(6)
    )
    body.append(f"  <g>{strip}</g>")
    body.append(_sweep())
    return _svg(width, height, body, _defs(), _css(fonts, (600, 900)))
