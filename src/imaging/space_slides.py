# The 5 recap slides as a flat-illustration space journey: a deep
# navy-violet sky with stars, flat planets with bands and rings, orbit
# ellipses and a small rocket, all drawn in code (no 3D artwork).
#   image_1  launch: "Cùng MWG nhìn lại", the year in yellow, the rocket
#            lifting off and a start pill
#   image_2  mission stats: the order count, savings and total spend on
#            flat mission panels with planet icons
#   image_3  a solar system around the MWG sun: one station per chain on
#            two orbits, the visited ones lit with a check; "n/6 chuỗi MWG"
#   image_4  the biggest ringed planet carrying the top chain's logo, a "#1"
#            flag, its name and the order count
#   image_5  a comet, fireworks and the greeting over a planet horizon
# Every slide has the MWG "Recap <year>" header pill and 5 orbit dots.
# Same data, copy (SlideText) and builder signatures as wrapped_slides;
# recap_slides provides the shared helpers.

from __future__ import annotations

import hashlib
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

SKY_TOP = "#0b1033"
SKY_BOTTOM = "#1b1464"
WHITE = "#ffffff"
CORAL = "#ff7a59"
MINT = "#4ee1a0"
LILAC = "#b69cff"
SUN = "#ffcc4d"
NAVY = "#0b1033"
PANEL = "#232a6b"
SOFT = "rgba(255,255,255,0.65)"

SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
TEXT_W = 780

# Planet colour per chain (station dot on image_3)
CHAIN_COLORS = {
    "dienmayxanh": "#38bdf8", "thegioididong": SUN,
    "bachhoaxanh": MINT, "topzone": LILAC, "avakids": "#ff6fa8",
    "ankhang": "#7ee07a",
}

# image_3: the MWG sun and the 6 stations on two orbits
SYSTEM = (450, 860)
ORBITS = ((150, 180), (250, 300))  # (rx, ry); stations on the outer
STATION_ANGLES = (  # (orbit index, angle in degrees, 0 = right, clockwise)
    (1, -90), (1, -150), (1, -30), (1, 150), (1, 30), (1, 90),
)
BADGE_W, BADGE_H = 240, 84

_EXTRA_CSS = """
  @keyframes sp-twinkle {
    0%, 100% { opacity: 0.3; transform: scale(0.7); }
    50% { opacity: 1; transform: scale(1.15); }
  }
  @keyframes sp-orbit { to { stroke-dashoffset: -240; } }
  @keyframes sp-launch {
    from { transform: translateY(320px); }
    to { transform: none; }
  }
  @keyframes sp-flame {
    0%, 100% { transform: scaleY(1); }
    50% { transform: scaleY(0.72); }
  }
  @keyframes sp-spin { to { transform: rotate(360deg); } }
  @keyframes sp-comet {
    0% { opacity: 0; transform: translate(-260px, -120px); }
    15% { opacity: 1; }
    70% { opacity: 1; transform: translate(60px, 28px); }
    100% { opacity: 0; transform: translate(140px, 64px); }
  }
  @keyframes sp-burst {
    0% { opacity: 0; transform: scale(0.2); }
    35% { opacity: 1; }
    80% { opacity: 1; transform: scale(1); }
    100% { opacity: 0; transform: scale(1.1); }
  }
  .flame { transform-box: fill-box; transform-origin: center top; }
  .spin { transform-box: fill-box; transform-origin: center; }
"""


# ------------------------------------------------------------------ helpers


def _css(fonts: PosterFonts, weights: tuple[int, ...]) -> str:
    return _font_face_css(fonts, weights) + _EXTRA_CSS


def _sky_defs() -> str:
    return (
        '    <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{SKY_TOP}" />'
        f'<stop offset="1" stop-color="{SKY_BOTTOM}" /></linearGradient>'
    )


def _sky(seed: str, count: int = 46, twinkle: int = 7) -> list[str]:
    """The background and a deterministic star field; a few twinkle."""
    body = [f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
            'fill="url(#bg)" />']
    digest = hashlib.sha256(seed.encode("utf-8")).digest() * 8
    stars = []
    for i in range(count):
        x = 20 + digest[2 * i] / 255 * 860
        y = 20 + digest[2 * i + 1] / 255 * 1560
        r = 1.4 + (digest[i + 90] % 4) * 0.6
        opacity = 0.35 + (digest[i + 60] % 6) * 0.1
        star = (f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.1f}" '
                f'fill="{WHITE}" opacity="{opacity:.2f}" />')
        if i < twinkle:
            stars.append(
                '  <g class="in"'
                f'{_loop("sp-twinkle", 2.2 + i % 3 * 0.5, i * 0.35)}>'
                f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r + 1.6:.1f}" '
                f'fill="{WHITE}" /></g>'
            )
        else:
            stars.append("  " + star)
    return body + stars


def _planet(pid: str, cx: float, cy: float, r: float, color: str,
            band: str, ring: str | None = None, tilt: float = -16,
            bands: int = 3) -> str:
    """Flat planet: disc, stripes clipped to it, an optional tilted ring
    (back half behind the disc, front half over it)."""
    step = 2 * r / (bands + 1)
    stripes = "".join(
        f'<rect x="{cx - r}" y="{cy - r + (k + 0.6) * step:.1f}" '
        f'width="{2 * r}" height="{r * 0.22:.1f}" rx="{r * 0.11:.1f}" '
        f'fill="{band}" />'
        for k in range(bands)
    )
    disc = (
        f'<clipPath id="clip-{pid}"><circle cx="{cx}" cy="{cy}" r="{r}" />'
        "</clipPath>"
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}" />'
        f'<g clip-path="url(#clip-{pid})">{stripes}'
        f'<circle cx="{cx + r * 0.35:.1f}" cy="{cy + r * 0.3:.1f}" '
        f'r="{r:.1f}" fill="{NAVY}" opacity="0.14" /></g>'
    )
    if not ring:
        return disc
    rx, ry = r * 1.65, r * 0.38
    back = (f'<path d="M{cx - rx:.1f} {cy} A{rx:.1f} {ry:.1f} 0 0 1 '
            f'{cx + rx:.1f} {cy}" fill="none" stroke="{ring}" '
            f'stroke-width="{r * 0.12:.1f}" stroke-linecap="round" />')
    front = (f'<path d="M{cx - rx:.1f} {cy} A{rx:.1f} {ry:.1f} 0 0 0 '
             f'{cx + rx:.1f} {cy}" fill="none" stroke="{ring}" '
             f'stroke-width="{r * 0.12:.1f}" stroke-linecap="round" />')
    return (f'<g transform="rotate({tilt} {cx} {cy})">{back}</g>{disc}'
            f'<g transform="rotate({tilt} {cx} {cy})">{front}</g>')


def _rocket(x: float, y: float, scale: float = 1.0) -> str:
    """Small flat rocket pointing up, nose at (x, y - 110 * scale)."""
    return (
        f'<g transform="translate({x} {y}) scale({scale})">'
        f'<g class="flame"{_loop("sp-flame", 0.4, 0)}>'
        f'<path d="M-20 62 Q0 150 20 62 Z" fill="{CORAL}" />'
        f'<path d="M-11 62 Q0 118 11 62 Z" fill="{SUN}" /></g>'
        f'<path d="M-30 30 L-58 74 L-26 64 Z" fill="{CORAL}" />'
        f'<path d="M30 30 L58 74 L26 64 Z" fill="{CORAL}" />'
        f'<path d="M0 -110 C38 -78 40 -10 32 66 H-32 C-40 -10 -38 -78 0 -110 '
        f'Z" fill="#f2f0ff" />'
        f'<path d="M0 -110 C22 -92 31 -66 34 -48 H-34 C-31 -66 -22 -92 0 '
        f'-110 Z" fill="{CORAL}" />'
        f'<circle cx="0" cy="-4" r="18" fill="{MINT}" stroke="{NAVY}" '
        'stroke-width="6" />'
        f'<rect x="-6" y="44" width="12" height="26" rx="4" fill="{CORAL}" />'
        "</g>"
    )


def _header(icons_dir: Path, text: SlideText, fonts: PosterFonts) -> str:
    label = f"Recap {text.fill(text.year)}"
    label_w = _text_width(label, fonts.semibold, 26)
    logo_w, h = 120, 68
    w = 28 + logo_w + 16 + label_w + 32
    x, y = 450 - w / 2, 56
    return (
        f'  <g class="in"{_anim("rc-drop", 0.5, 0.1)}>'
        f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" '
        f'rx="{h / 2}" fill="rgba(255,255,255,0.12)" />'
        + _image_centered(icons_dir / "mwg_logo.png", x + 28 + logo_w / 2,
                          y + h / 2, logo_w)
        + _text(x + 28 + logo_w + 16, y + h / 2 + 9, label, 26, WHITE, 600)
        + "</g>"
    )


def _orbit_dots(index: int, y: float = 1516, on: str = SUN,
                off: str = "rgba(255,255,255,0.3)") -> str:
    """5 small planets; the current one is bigger and yellow, ringed."""
    gap = 40
    x0 = 450 - gap * (SLIDE_COUNT - 1) / 2
    parts = []
    for i in range(SLIDE_COUNT):
        x = x0 + i * gap
        if i == index:
            parts.append(
                f'<circle cx="{x:g}" cy="{y}" r="9" fill="{on}" />'
                f'<ellipse cx="{x:g}" cy="{y}" rx="17" ry="5" fill="none" '
                f'stroke="{on}" stroke-width="2.5" '
                f'transform="rotate(-18 {x:g} {y})" />'
            )
        else:
            parts.append(f'<circle cx="{x:g}" cy="{y}" r="6" fill="{off}" />')
    return (f'  <g{_anim("rc-fade", 0.5, 0.3, "linear")}>' + "".join(parts)
            + "</g>")


def _centered(y: float, value: str, size: float, color: str, delay: float,
              weight: int = 900, anim: str = "rc-rise") -> str:
    return (
        f'  <g class="in"{_anim(anim, 0.6, delay)}>'
        + _text(450, y, value, size, color, weight, "middle",
                f' letter-spacing="{-0.015 * size:.2f}"')
        + "</g>"
    )


def _burst(x: float, y: float, r: float, color: str, delay: float) -> str:
    rays = []
    for k in range(12):
        a = math.radians(k * 30)
        rays.append(
            f'<path d="M{math.cos(a) * r * 0.35:.1f} '
            f'{math.sin(a) * r * 0.35:.1f} L{math.cos(a) * r * 0.8:.1f} '
            f'{math.sin(a) * r * 0.8:.1f}" stroke="{color}" stroke-width="6" '
            'stroke-linecap="round" />'
            f'<circle cx="{math.cos(a) * r:.1f}" cy="{math.sin(a) * r:.1f}" '
            f'r="4.5" fill="{color}" />'
        )
    return (f'  <g transform="translate({x} {y})"><g class="in"'
            f'{_loop("sp-burst", 2.8, delay, "ease-out")}>'
            + "".join(rays) + "</g></g>")


# ------------------------------------------------------------- image_1


def build_cover_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 1: launch — the title, the year in yellow, the rocket lifting
    off between planets and the start pill."""
    body = _sky("cover")
    body += [
        f'  <g class="in"{_anim("rc-pop", 0.9, 0.3)}>'
        + _planet("lilac", 770, 300, 66, LILAC, "#9d7ff0") + "</g>",
        f'  <g class="in"{_anim("rc-rise", 0.9, 0.2)}>'
        + _planet("big", 40, 1560, 230, CORAL, "#f0663f", MINT, -14)
        + "</g>",
        f'  <g class="in"{_anim("rc-pop", 0.7, 0.5)}>'
        + _planet("moon", 790, 1240, 44, SUN, "#f2b630", bands=2) + "</g>",
        _header(icons_dir, text, fonts),
    ]
    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.black, 90, TEXT_W) for line in lines)
    for i, line in enumerate(lines):
        body.append(_centered(470 + i * size * 1.08, line, size, WHITE,
                              0.3 + i * 0.12))
    year = text.fill(text.year)
    year_px = _fit(year, fonts.black, 300, TEXT_W, -0.04)
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.8, 0.7)}>'
        + _text(450, 470 + size * 1.08 + 70 + 0.74 * year_px, year, year_px,
                SUN, anchor="middle",
                extra=f' letter-spacing="{-0.04 * year_px:.2f}"')
        + "</g>"
    )
    # Rocket lifting off with a dotted exhaust trail
    body.append(
        f'  <g{_anim("sp-launch", 1.6, 0.6, "cubic-bezier(.2,.8,.2,1)")}>'
        f'<g{_loop("rc-float", 2.6, 2.4)}>'
        '<path d="M450 1300 V1370" stroke="rgba(255,255,255,0.35)" '
        'stroke-width="6" stroke-dasharray="2 16" stroke-linecap="round" />'
        + _rocket(450, 1110, 1.3) + "</g></g>"
    )
    # Start pill
    label = text.fill(text.cover_ribbon)
    label_w = _text_width(label, fonts.semibold, 32, 3)
    h = 96
    w = 46 + label_w + 26 + 2 * 34 + 14
    x, y = 450 - w / 2, 1376
    bx = x + w - 14 - 34
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.6, 1.6)}>'
        f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" '
        f'rx="{h / 2}" fill="{WHITE}" />'
        + _text(x + 46, y + h / 2 + 11, label, 32, NAVY, 600,
                extra=' letter-spacing="3"')
        + f'<circle cx="{bx:.1f}" cy="{y + h / 2}" r="34" fill="{CORAL}" />'
        f'<path d="M{bx:.1f} {y + h / 2 + 13} v-26 m-11 11 l11 -11 l11 11" '
        f'fill="none" stroke="{WHITE}" stroke-width="5.5" '
        'stroke-linecap="round" stroke-linejoin="round" />'
        "</g>"
    )
    body.append(_orbit_dots(0))
    return _svg(width, height, body, _sky_defs(), _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_2


def _mission_panel(y: float, planet: str, label: str, value: str,
                   color: str, fonts: PosterFonts, delay: float,
                   pid: str, band: str) -> str:
    x, w, h = 70, 760, 200
    value_px = _fit(value, fonts.black, 74, w - 230, -0.02)
    return (
        f'  <g class="in"{_anim("rc-rise", 0.6, delay)}>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="40" '
        f'fill="{PANEL}" />'
        + _planet(pid, x + 98, y + h / 2, 46, planet, band, WHITE, -18, 2)
        + _text(x + 196, y + 78, label, 26, LILAC, 600,
                extra=' letter-spacing="3"')
        + _text(x + 192, y + 154, value, value_px, color,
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
    """Slide 2: mission stats — the order count huge in yellow, savings and
    total spend on flat mission panels."""
    body = _sky("spending")
    body += [
        f'  <g class="in"{_anim("rc-pop", 0.8, 0.3)}>'
        + _planet("ring", 790, 210, 46, SUN, "#f2b630", CORAL, -20)
        + "</g>",
        f'  <g class="in"{_anim("rc-pop", 0.8, 0.5)}>'
        + _planet("dot", 96, 640, 30, LILAC, "#9d7ff0", bands=2) + "</g>",
        _header(icons_dir, text, fonts),
    ]
    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    count = format_count(data.order_count)
    count_px = _fit(count, fonts.black, 290, TEXT_W, -0.04)
    count_base = 350 + 0.74 * count_px
    body.append(_centered(300, title, _fit(title, fonts.semibold, 44,
                                           TEXT_W), SOFT, 0.25, 600))
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.7, 0.45)}>'
        + _text(450, count_base, count, count_px, SUN, anchor="middle",
                extra=f' letter-spacing="{-0.04 * count_px:.2f}"')
        + "</g>"
    )
    body.append(_centered(count_base + 84, subtitle,
                          _fit(subtitle, fonts.black, 54, TEXT_W), WHITE,
                          0.7))
    # orbit line linking the two panels
    body.append(
        '  <path d="M140 1020 C40 1100 40 1200 140 1280" fill="none" '
        'stroke="rgba(255,255,255,0.25)" stroke-width="3" '
        'stroke-dasharray="2 12" stroke-linecap="round"'
        f'{_loop("sp-orbit", 6, 0, "linear")} />'
    )
    body.append(_mission_panel(
        880, MINT, text.fill(text.savings_label), format_money(data.savings),
        MINT, fonts, 1.0, "save", "#33c98a",
    ))
    body.append(_mission_panel(
        1120, CORAL, text.fill(text.spend_label),
        format_money(data.total_spend), WHITE, fonts, 1.25, "spend",
        "#f0663f",
    ))
    body.append(_orbit_dots(1))
    return _svg(width, height, body, _sky_defs(), _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_3


def _station_point(orbit: int, angle: float) -> tuple[float, float]:
    rx, ry = ORBITS[orbit]
    a = math.radians(angle)
    return SYSTEM[0] + rx * math.cos(a), SYSTEM[1] + ry * math.sin(a)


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
    """Slide 3: a solar system around the MWG sun; one station per chain on
    two orbits, the visited ones lit with their logo and a check."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    body = _sky("network")
    body.append(_header(icons_dir, text, fonts))
    lines = text.lines(text.network_title)[:2]
    size = min(_fit(line, fonts.black, 64, TEXT_W) for line in lines)
    for i, line in enumerate(lines):
        body.append(_centered(240 + i * size * 1.12, line, size, WHITE,
                              0.25 + i * 0.1))

    sx, sy = SYSTEM
    for i, (rx, ry) in enumerate(ORBITS):
        body.append(
            f'  <g{_anim("rc-fade", 0.6, 0.4 + i * 0.15, "linear")}>'
            f'<ellipse cx="{sx}" cy="{sy}" rx="{rx}" ry="{ry}" fill="none" '
            'stroke="rgba(255,255,255,0.22)" stroke-width="3" '
            'stroke-dasharray="2 14" stroke-linecap="round"'
            f'{_loop("sp-orbit", 10 + i * 4, 0, "linear")} /></g>'
        )
    # The MWG sun
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.7, 0.5)}>'
        f'<circle cx="{sx}" cy="{sy}" r="112" fill="{SUN}" opacity="0.16" />'
        f'<circle cx="{sx}" cy="{sy}" r="96" fill="{SUN}" opacity="0.3" />'
        f'<circle cx="{sx}" cy="{sy}" r="80" fill="{WHITE}" />'
        + _image_centered(icons_dir / "mwg_logo.png", sx, sy, 126)
        + "</g>"
    )
    for i, (chain, (orbit, angle)) in enumerate(zip(CHAINS, STATION_ANGLES)):
        lit = chain in visited_set
        px, py = _station_point(orbit, angle)
        x, y = px - BADGE_W / 2, py - BADGE_H / 2
        logo = brands_dir / f"{chain}.png"
        ratio = _image_ratio(str(logo))
        logo_w = min(BADGE_W - 44, (BADGE_H - 18) / ratio)
        color = CHAIN_COLORS[chain]
        state = "lit" if lit else "dim"
        if lit:
            station = (
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{BADGE_W}" '
                f'height="{BADGE_H}" rx="{BADGE_H / 2}" fill="{WHITE}" />'
                f'<circle cx="{x + 4:.1f}" cy="{py:.1f}" r="18" '
                f'fill="{color}" stroke="{NAVY}" stroke-width="4" />'
                + _image_centered(logo, px + 8, py, logo_w)
                + f'<circle cx="{x + BADGE_W - 6:.1f}" cy="{y + 4:.1f}" '
                f'r="17" fill="{MINT}" stroke="{NAVY}" stroke-width="3" />'
                f'<path d="M{x + BADGE_W - 13:.1f} {y + 4:.1f} l5 5 l9 -10" '
                f'fill="none" stroke="{NAVY}" stroke-width="3.5" '
                'stroke-linecap="round" stroke-linejoin="round" />'
            )
        else:
            station = (
                f'<rect x="{x + 1.5:.1f}" y="{y + 1.5:.1f}" '
                f'width="{BADGE_W - 3}" height="{BADGE_H - 3}" '
                f'rx="{(BADGE_H - 3) / 2}" fill="rgba(11,16,51,0.6)" '
                'stroke="rgba(255,255,255,0.3)" stroke-width="3" '
                'stroke-dasharray="8 8" />'
                f'<circle cx="{x + 4:.1f}" cy="{py:.1f}" r="14" fill="none" '
                'stroke="rgba(255,255,255,0.35)" stroke-width="3" />'
                + _image_centered(logo, px + 8, py, logo_w,
                                  ' filter="url(#grey)" opacity="0.35"')
            )
        body.append(
            f'  <g class="in station {state}-{chain}"'
            f'{_anim("rc-pop", 0.5, 0.9 + i * 0.12)}>{station}</g>'
        )

    count = f"{len(visited_set)}/{len(CHAINS)}"
    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    count_px, unit_px = 120, 44
    count_w = _text_width(count, fonts.black, count_px, -3)
    unit_w = _text_width(unit, fonts.semibold, unit_px) if unit else 0
    left = 450 - (count_w + (22 + unit_w if unit else 0)) / 2
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.6, 1.8)}>'
        + _text(left, 1340, count, count_px, SUN,
                extra=' letter-spacing="-3"')
        + (_text(left + count_w + 22, 1332, unit, unit_px, WHITE, 600)
           if unit else "")
        + "</g>"
    )
    body.append(_orbit_dots(2))
    defs = "\n".join((_sky_defs(), (
        '    <filter id="grey"><feColorMatrix type="matrix" values="'
        '.2 .5 .1 0 0  .2 .5 .1 0 0  .2 .5 .1 0 0  0 0 0 1 0" />'
        "</filter>"
    )))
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
    """Slide 4: the biggest ringed planet carries the chain's logo card and
    a "#1" flag; its name and the order count below."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    body = _sky("top")
    body += [
        f'  <g class="in"{_anim("rc-pop", 0.7, 0.4)}>'
        + _planet("small", 130, 560, 40, CORAL, "#f0663f", bands=2) + "</g>",
        _header(icons_dir, text, fonts),
    ]
    lines = _wrap(text.fill(text.top_chain_title), fonts.black, 56,
                  TEXT_W)[:2]
    for i, line in enumerate(lines):
        body.append(_centered(240 + i * 66, line, 56, WHITE, 0.25 + i * 0.1))

    cx, cy, r = 450, 870, 240
    # flag planted on top of the planet
    fx, ftop = 610, 520
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.6, 1.1)}>'
        f'<path d="M{fx} {cy - r + 50} V{ftop}" stroke="{WHITE}" '
        'stroke-width="7" stroke-linecap="round" />'
        f'<path d="M{fx} {ftop} H{fx + 170} L{fx + 140} {ftop + 48} '
        f'L{fx + 170} {ftop + 96} H{fx} Z" fill="{CORAL}" />'
        + _text(fx + 72, ftop + 68, "#1", 58, WHITE, anchor="middle",
                extra=' letter-spacing="-1"')
        + "</g>"
    )
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.9, 0.5)}>'
        + _planet("hero", cx, cy, r, MINT, "#3cc98c", LILAC, -14, 4)
        + "</g>"
    )
    w, h = 440, 170
    logo = brands_dir / f"{chain}.png"
    ratio = _image_ratio(str(logo))
    logo_w = min(w - 80, (h - 60) / ratio)
    body.append(
        f'  <g transform="translate({cx} {cy}) rotate(-4)">'
        f'<g class="in"{_anim("rc-pop", 0.6, 0.9)}>'
        f'<g{_loop("rc-float", 3.4, 1.8)}>'
        f'<rect x="{-w / 2 + 10}" y="{-h / 2 + 14}" width="{w}" height="{h}" '
        f'rx="36" fill="{NAVY}" opacity="0.35" />'
        f'<rect x="{-w / 2}" y="{-h / 2}" width="{w}" height="{h}" rx="36" '
        f'fill="{WHITE}" />'
        + _image_centered(logo, 0, 0, logo_w)
        + "</g></g></g>"
    )
    name_px = _fit(chain_label, fonts.black, 88, TEXT_W, -0.02)
    body.append(_centered(1250, chain_label, name_px, WHITE, 1.4))
    label = text.fill(text.top_chain_orders, orders=orders)
    pill_px = _fit(label, fonts.black, 46, 680)
    pill_w = _text_width(label, fonts.black, pill_px) + 100
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.65)}>'
        f'<rect x="{450 - pill_w / 2:.1f}" y="1300" width="{pill_w:.1f}" '
        f'height="100" rx="50" fill="{SUN}" />'
        + _text(450, 1366, label, pill_px, NAVY, anchor="middle")
        + "</g>"
    )
    body.append(_orbit_dots(3))
    return _svg(width, height, body, _sky_defs(), _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_5


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 5: a comet and fireworks, the greeting and the new year over a
    lilac planet horizon carrying the MWG pill."""
    body = _sky("outro")
    defs = "\n".join((_sky_defs(), (
        '    <linearGradient id="tail" gradientUnits="userSpaceOnUse" '
        'x1="560" y1="250" x2="250" y2="110">'
        f'<stop offset="0" stop-color="{WHITE}" stop-opacity="0.9" />'
        f'<stop offset="1" stop-color="{WHITE}" stop-opacity="0" />'
        "</linearGradient>"
    )))
    body.append(
        f'  <g{_loop("sp-comet", 4.5, 0.4, "ease-in")}>'
        '<path d="M250 110 L560 236 L552 262 Z" fill="url(#tail)" />'
        f'<circle cx="560" cy="250" r="16" fill="{WHITE}" />'
        f'<circle cx="560" cy="250" r="28" fill="{WHITE}" opacity="0.2" />'
        "</g>"
    )
    body += [
        _burst(170, 420, 90, CORAL, 0.6),
        _burst(740, 470, 76, SUN, 1.5),
        _burst(700, 230, 52, MINT, 2.2),
        _header(icons_dir, text, fonts),
    ]
    title = text.fill(text.outro_title)
    year = text.fill(text.next_year)
    wish = text.fill(text.outro_wish)
    title_px = _fit(title, fonts.black, 82, TEXT_W, -0.02)
    year_px = _fit(year, fonts.black, 300, TEXT_W, -0.04)
    body.append(_centered(800, title, title_px, WHITE, 0.4))
    year_base = 830 + 0.76 * year_px
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.8, 0.7)}>'
        + _text(450, year_base, year, year_px, SUN, anchor="middle",
                extra=f' letter-spacing="{-0.04 * year_px:.2f}"')
        + "</g>"
    )
    wish_px = _fit(wish, fonts.semibold, 36, TEXT_W, min_size=26)
    body.append(_centered(year_base + 90, wish, wish_px, SOFT, 1.1, 600))
    # planet horizon
    body.append(
        f'  <g{_anim("sp-launch", 1.4, 0.3, "cubic-bezier(.2,.8,.2,1)")}>'
        + _planet("horizon", 450, 1930, 600, LILAC, "#a283f7", bands=6)
        + "</g>"
    )
    pw, ph = 250, 84
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.5)}>'
        f'<rect x="{450 - pw / 2}" y="1400" width="{pw}" height="{ph}" '
        f'rx="{ph / 2}" fill="{WHITE}" />'
        + _image_centered(icons_dir / "mwg_logo.png", 450, 1400 + ph / 2, 168)
        + "</g>"
    )
    body.append(_orbit_dots(4, on=NAVY, off="rgba(11,16,51,0.3)"))
    return _svg(width, height, body, defs, _css(fonts, (600, 900)))
