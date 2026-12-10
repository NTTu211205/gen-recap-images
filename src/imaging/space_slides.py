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
  @keyframes sp-blast-zoom {
    0% { opacity: 1; transform: translate(0px, 0px) rotate(0deg) scale(1); }
    6% { opacity: 1; transform: translate(-4px, 12px) rotate(-2.2deg)
      scale(0.99); }
    12% { opacity: 1; transform: translate(4px, 24px) rotate(2.3deg)
      scale(0.98); }
    18% { opacity: 1; transform: translate(-3px, 32px) rotate(-1.9deg)
      scale(1.02); }
    24% { opacity: 1; transform: translate(3px, 36px) rotate(1.6deg)
      scale(1.06); }
    32% { opacity: 1; transform: translate(-2px, -34px) rotate(-1.2deg)
      scale(1.26); }
    46% { opacity: 1; transform: translate(10px, -220px) rotate(1.9deg)
      scale(1.78); }
    62% { opacity: 1; transform: translate(14px, -550px) rotate(2.4deg)
      scale(2.68); }
    78% { opacity: 1; transform: translate(8px, -1080px) rotate(1.2deg)
      scale(3.85); }
    93% { opacity: 1; transform: translate(0px, -1960px) rotate(0deg)
      scale(4.85); }
    100% { opacity: 0; transform: translate(0px, -2680px) rotate(0deg)
      scale(5.2); }
  }
  @keyframes sp-afterburner {
    0% { opacity: 0; transform: scaleY(0.2) scaleX(0.6); }
    16% { opacity: 0.92; transform: scaleY(0.95) scaleX(1.1); }
    32% { opacity: 1; transform: scaleY(1.55) scaleX(1.22); }
    82% { opacity: 1; transform: scaleY(2.25) scaleX(1.36); }
    100% { opacity: 0; transform: scaleY(2.5) scaleX(1.42); }
  }
  @keyframes sp-roar {
    0%, 100% { transform: scaleY(1) scaleX(1); }
    50% { transform: scaleY(0.84) scaleX(1.09); }
  }
  @keyframes sp-mach {
    0%, 24% { opacity: 0; transform: translateY(18px) scale(0.86); }
    42% { opacity: 0.78; transform: translateY(0px) scale(1); }
    84% { opacity: 0.62; transform: translateY(-6px) scale(1.06); }
    100% { opacity: 0; transform: translateY(-14px) scale(1.12); }
  }
  @keyframes sp-ignite {
    0% { opacity: 0; transform: scale(0.2); }
    24% { opacity: 0.95; transform: scale(1.15); }
    55% { opacity: 0.55; transform: scale(1.65); }
    100% { opacity: 0; transform: scale(2.15); }
  }
  @keyframes sp-sky-flare {
    0% { opacity: 0; transform: translateY(420px) scale(0.75); }
    38% { opacity: 0.34; transform: translateY(-40px) scale(1.2); }
    78% { opacity: 0.2; transform: translateY(-560px) scale(1.35); }
    100% { opacity: 0; transform: translateY(-980px) scale(1.4); }
  }
  @keyframes sp-shock {
    0% { opacity: 0; transform: scale(0.28); }
    14% { opacity: 0.95; transform: scale(0.75); }
    100% { opacity: 0; transform: scale(4.9); }
  }
  @keyframes sp-puff-l {
    0% { opacity: 0; transform: translate(0px, 0px) scale(0.25); }
    22% { opacity: 0.88; transform: translate(-58px, 16px) scale(0.98); }
    100% { opacity: 0; transform: translate(-255px, 68px) scale(1.95); }
  }
  @keyframes sp-puff-r {
    0% { opacity: 0; transform: translate(0px, 0px) scale(0.25); }
    22% { opacity: 0.88; transform: translate(58px, 16px) scale(0.98); }
    100% { opacity: 0; transform: translate(255px, 68px) scale(1.95); }
  }
  @keyframes sp-puff-c {
    0% { opacity: 0; transform: translateY(-8px) scale(0.3); }
    24% { opacity: 0.92; transform: translateY(22px) scale(1.12); }
    100% { opacity: 0; transform: translateY(96px) scale(2.05); }
  }
  @keyframes sp-warp {
    0% { opacity: 0; transform: translateY(-380px) scaleY(0.5); }
    22% { opacity: 0.62; transform: translateY(120px) scaleY(1.15); }
    82% { opacity: 0.45; }
    100% { opacity: 0; transform: translateY(1960px) scaleY(1.35); }
  }
  @keyframes sp-spark {
    0% { opacity: 0; transform: translateY(0px) scaleY(0.4); }
    16% { opacity: 1; transform: translateY(48px) scaleY(1.2); }
    100% { opacity: 0; transform: translateY(330px) scaleY(0.5); }
  }
  @keyframes sp-fade-out {
    from { opacity: 1; }
    to { opacity: 0; }
  }
  @keyframes sp-step-end {
    0% { opacity: 0; }
    100% { opacity: 1; }
  }
  @keyframes sp-illuminate {
    0% { opacity: 0; transform: scale(0.94); }
    65% { opacity: 1; transform: scale(1.03); }
    100% { opacity: 1; transform: scale(1); }
  }
  @keyframes sp-glow-wave {
    0% { opacity: 0; transform: scale(0.95); }
    35% { opacity: 0.85; transform: scale(1.06); }
    100% { opacity: 0; transform: scale(1.24); }
  }
  @keyframes sp-aura {
    from { opacity: 0; }
    to { opacity: 0.42; }
  }
  @keyframes sp-sheen {
    0%, 100% { transform: translateX(-460px) skewX(-20deg); opacity: 0; }
    14% { opacity: 0.9; }
    46% { transform: translateX(980px) skewX(-20deg); opacity: 0.9; }
    52% { opacity: 0; }
  }
  @keyframes sp-pulse-sun {
    0%, 100% { transform: scale(1); opacity: 0.24; }
    50% { transform: scale(1.1); opacity: 0.42; }
  }
  @keyframes sp-bar-fill {
    from { transform: scaleX(0); }
    to { transform: scaleX(1); }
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


def _css(fonts: PosterFonts, weights: tuple[int, ...],
         extra: Sequence[str] = ()) -> str:
    parts = [_font_face_css(fonts, weights), _EXTRA_CSS, *extra]
    return "\n".join(parts)


def _count_values(target: int, max_steps: int, money: bool) -> list[int]:
    """Ascending ease-out integers ending strictly at `target`."""
    target = max(0, int(target))
    if target == 0:
        return [0]
    if target <= max_steps:
        return list(range(target + 1))
    round_unit = (
        1000 if (money and target >= 100_000 and target % 1000 == 0) else 1
    )
    values = [0]
    for step in range(1, max_steps):
        eased = 1.0 - (1.0 - step / max_steps) ** 2.3
        raw = round(target * eased / round_unit) * round_unit
        if values[-1] < raw < target:
            values.append(raw)
    values.append(target)
    return values


def _stepped_text(
    prefix_id: str,
    labels: Sequence[str],
    switch_times: Sequence[float],
    x: float,
    y: float,
    size: float,
    fill: str,
    weight: int = 900,
    anchor: str = "start",
    extra: str = "",
) -> tuple[list[str], str]:
    """Render `labels` switching crisply via CSS `steps(1, end)`."""
    if len(labels) <= 1:
        return [], _text(x, y, labels[0], size, fill, weight, anchor, extra)
    total = switch_times[-1]
    css: list[str] = []
    nodes: list[str] = []
    last = len(labels) - 1
    for i, value in enumerate(labels):
        if i == last:
            anim = "sp-step-end"
        else:
            anim = f"{prefix_id}-{i}"
            p_end = switch_times[i] / total * 100.0
            if i == 0:
                css.append(
                    f"  @keyframes {anim} {{ 0% {{ opacity: 1; }} "
                    f"{p_end:.3f}% {{ opacity: 0; }} 100% {{ opacity: 0; }} }}"
                )
            else:
                p_start = switch_times[i - 1] / total * 100.0
                css.append(
                    f"  @keyframes {anim} {{ 0% {{ opacity: 0; }} "
                    f"{p_start:.3f}% {{ opacity: 1; }} "
                    f"{p_end:.3f}% {{ opacity: 0; }} 100% {{ opacity: 0; }} }}"
                )
        style = (
            f' style="animation: {anim} {total:.3f}s '
            'steps(1, end) 0s 1 both;"'
        )
        nodes.append(
            _text(x, y, value, size, fill, weight, anchor, extra + style)
        )
    return css, "".join(nodes)


def _counter_text(
    prefix_id: str,
    target: int,
    *,
    money: bool,
    start: float,
    duration: float,
    max_steps: int,
    x: float,
    y: float,
    size: float,
    fill: str,
    anchor: str = "start",
    extra: str = "",
) -> tuple[list[str], str]:
    fmt = format_money if money else format_count
    labels = [fmt(v) for v in _count_values(target, max_steps, money)]
    steps = len(labels) - 1
    times = [
        start + duration * (i + 1) / steps for i in range(steps)
    ] if steps else []
    return _stepped_text(
        prefix_id, labels, times, x, y, size, fill, 900, anchor, extra,
    )


def _sky_defs() -> str:
    return "\n".join((
        '    <linearGradient id="bg" x1="0" y1="0" x2="0.2" y2="1">'
        '<stop offset="0%" stop-color="#060921" />'
        '<stop offset="38%" stop-color="#110e42" />'
        '<stop offset="72%" stop-color="#221364" />'
        '<stop offset="100%" stop-color="#100a36" /></linearGradient>',
        '    <radialGradient id="neb-a" cx="50%" cy="50%" r="50%">'
        '<stop offset="0%" stop-color="#7c3aed" stop-opacity="0.34" />'
        '<stop offset="55%" stop-color="#4338ca" stop-opacity="0.12" />'
        '<stop offset="100%" stop-color="#060921" stop-opacity="0" />'
        "</radialGradient>",
        '    <radialGradient id="neb-b" cx="50%" cy="50%" r="50%">'
        '<stop offset="0%" stop-color="#06b6d4" stop-opacity="0.22" />'
        '<stop offset="60%" stop-color="#1d4ed8" stop-opacity="0.08" />'
        '<stop offset="100%" stop-color="#060921" stop-opacity="0" />'
        "</radialGradient>",
        '    <radialGradient id="neb-c" cx="50%" cy="50%" r="50%">'
        '<stop offset="0%" stop-color="#ec4899" stop-opacity="0.22" />'
        '<stop offset="100%" stop-color="#060921" stop-opacity="0" />'
        "</radialGradient>",
        '    <linearGradient id="gold-foil" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0%" stop-color="#fff9cf" />'
        '<stop offset="46%" stop-color="#ffd54f" />'
        '<stop offset="100%" stop-color="#ff9924" /></linearGradient>',
        '    <linearGradient id="glass-card" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0%" stop-color="#2f3586" stop-opacity="0.82" />'
        '<stop offset="100%" stop-color="#151952" stop-opacity="0.94" />'
        "</linearGradient>",
        '    <linearGradient id="sheen-grad" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0%" stop-color="#ffffff" stop-opacity="0" />'
        '<stop offset="50%" stop-color="#ffffff" stop-opacity="0.28" />'
        '<stop offset="100%" stop-color="#ffffff" stop-opacity="0" />'
        "</linearGradient>",
        '    <filter id="glow" x="-30%" y="-30%" width="160%" height="160%">'
        '<feGaussianBlur stdDeviation="7" result="b" />'
        '<feMerge><feMergeNode in="b" />'
        '<feMergeNode in="SourceGraphic" /></feMerge></filter>',
    ))


def _sky(seed: str, count: int = 52, twinkle: int = 9) -> list[str]:
    """Deep cosmos sky with soft nebula clouds, constellations and stars."""
    body = [
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" fill="url(#bg)" />',
        '  <circle cx="140" cy="340" r="420" fill="url(#neb-a)" />',
        '  <circle cx="810" cy="760" r="390" fill="url(#neb-b)" />',
        '  <circle cx="220" cy="1320" r="380" fill="url(#neb-c)" />',
    ]
    digest = hashlib.sha256(seed.encode("utf-8")).digest() * 8
    coords: list[tuple[float, float]] = []
    stars: list[str] = []
    for i in range(count):
        x = 20 + digest[2 * i] / 255 * 860
        y = 20 + digest[2 * i + 1] / 255 * 1560
        coords.append((x, y))
        r = 1.3 + (digest[i + 90] % 4) * 0.55
        opacity = 0.32 + (digest[i + 60] % 6) * 0.1
        if i < twinkle:
            d = (
                f"M{x:.0f} {y - r * 3.2:.1f} L{x + r * 0.8:.1f} "
                f"{y - r * 0.8:.1f} L{x + r * 3.2:.1f} {y:.0f} "
                f"L{x + r * 0.8:.1f} {y + r * 0.8:.1f} L{x:.0f} "
                f"{y + r * 3.2:.1f} L{x - r * 0.8:.1f} {y + r * 0.8:.1f} "
                f"L{x - r * 3.2:.1f} {y:.0f} L{x - r * 0.8:.1f} "
                f"{y - r * 0.8:.1f} Z"
            )
            stars.append(
                '  <g class="in"'
                f'{_loop("sp-twinkle", 2.4 + i % 3 * 0.5, i * 0.35)}>'
                f'<path d="{d}" fill="{WHITE}" opacity="0.9" /></g>'
            )
        else:
            stars.append(
                f'  <circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.1f}" '
                f'fill="{WHITE}" opacity="{opacity:.2f}" />'
            )
    # faint constellation hairlines linking 4 nearby background stars
    const = "".join(
        f'<line x1="{coords[i][0]:.0f}" y1="{coords[i][1]:.0f}" '
        f'x2="{coords[i + 1][0]:.0f}" y2="{coords[i + 1][1]:.0f}" '
        'stroke="rgba(255,255,255,0.08)" stroke-width="1.2" />'
        for i in range(10, 14)
    )
    body.append(f'  <g class="constellation">{const}</g>')
    return body + stars


def _sunburst(cx: float, cy: float, r_in: float, r_out: float,
              rays: int = 18, color: str = SUN, opacity: float = 0.12) -> str:
    """Subtle rotating Art Deco sunray halo behind hero elements."""
    spokes = "".join(
        f'<line x1="{math.cos(a) * r_in:.1f}" y1="{math.sin(a) * r_in:.1f}" '
        f'x2="{math.cos(a) * r_out:.1f}" y2="{math.sin(a) * r_out:.1f}" '
        f'stroke="{color}" stroke-width="{2.5 if i % 2 == 0 else 1.2}" '
        'stroke-linecap="round" />'
        for i in range(rays)
        for a in (2 * math.pi * i / rays,)
    )
    return (
        f'  <g transform="translate({cx:g} {cy:g})" opacity="{opacity}">'
        '<g style="transform-origin: 0px 0px; '
        f'animation: sp-spin 42s linear 0s infinite both;">{spokes}</g></g>'
    )


def _sheen_clip(cid: str, x: float, y: float, w: float, h: float,
                rx: float, delay: float) -> str:
    return (
        f'<clipPath id="{cid}"><rect x="{x:.1f}" y="{y:.1f}" '
        f'width="{w:.1f}" height="{h:.1f}" rx="{rx:.1f}" /></clipPath>'
        f'<g clip-path="url(#{cid})">'
        f'<rect x="{x:.1f}" y="{y - 20:.1f}" width="180" '
        f'height="{h + 40:.1f}" fill="url(#sheen-grad)" '
        f'style="animation: sp-sheen 4.4s ease-in-out {delay:.2f}s '
        'infinite both;" /></g>'
    )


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


def _rocket(x: float, y: float, scale: float = 1.0,
            boost_delay: float | None = None) -> str:
    """Small flat rocket pointing up, nose at (x, y - 110 * scale)."""
    boost = ""
    mach = ""
    if boost_delay is not None:
        boost = (
            '<g style="transform-origin: 0px 64px; '
            f'animation: sp-afterburner 1.76s ease-out {boost_delay:.2f}s '
            '1 both;">'
            '<g style="transform-origin: 0px 64px; '
            f'animation: sp-roar 0.11s ease-in-out {boost_delay:.2f}s '
            'infinite both;">'
            '<path d="M-26 64 C-52 132 -32 252 0 348 '
            'C32 252 52 132 26 64 Z" fill="url(#boost-aura)" />'
            '<path d="M-23 64 C-32 138 -18 220 0 282 '
            'C18 220 32 138 23 64 Z" fill="url(#boost-plume)" />'
            '<path d="M-13 64 C-17 118 -9 162 0 198 '
            f'C9 162 17 118 13 64 Z" fill="{WHITE}" opacity="0.96" />'
            '<ellipse cx="0" cy="68" rx="28" ry="11" fill="#fff7cc" '
            'opacity="0.9" /></g></g>'
        )
        mach = (
            f'<g style="transform-origin: 0px -60px; '
            f'animation: sp-mach 1.76s ease-out {boost_delay:.2f}s 1 both;">'
            '<path d="M-76 -18 Q0 -150 76 -18" fill="none" '
            'stroke="url(#mach-grad)" stroke-width="8" '
            'stroke-linecap="round" />'
            '<path d="M-54 -40 Q0 -132 54 -40" fill="none" '
            f'stroke="{WHITE}" stroke-width="3.5" opacity="0.55" '
            'stroke-linecap="round" /></g>'
        )
    return (
        f'<g transform="translate({x} {y}) scale({scale})">'
        + boost
        + f'<g class="flame"{_loop("sp-flame", 0.4, 0)}>'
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
        + mach
        + "</g>"
    )


def _cover_launch_defs() -> str:
    return "\n".join((
        _sky_defs(),
        '    <linearGradient id="boost-plume" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="{WHITE}" />'
        f'<stop offset="28%" stop-color="{SUN}" />'
        f'<stop offset="72%" stop-color="{CORAL}" stop-opacity="0.92" />'
        f'<stop offset="100%" stop-color="{CORAL}" stop-opacity="0" />'
        "</linearGradient>",
        '    <linearGradient id="boost-aura" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="{SUN}" stop-opacity="0.58" />'
        f'<stop offset="55%" stop-color="{CORAL}" stop-opacity="0.34" />'
        f'<stop offset="100%" stop-color="{CORAL}" stop-opacity="0" />'
        "</linearGradient>",
        '    <linearGradient id="mach-grad" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="{WHITE}" stop-opacity="0.95" />'
        f'<stop offset="55%" stop-color="{MINT}" stop-opacity="0.55" />'
        f'<stop offset="100%" stop-color="{WHITE}" stop-opacity="0" />'
        "</linearGradient>",
        '    <radialGradient id="ignition-glow">'
        f'<stop offset="0%" stop-color="{WHITE}" />'
        f'<stop offset="35%" stop-color="{SUN}" stop-opacity="0.9" />'
        f'<stop offset="72%" stop-color="{CORAL}" stop-opacity="0.4" />'
        f'<stop offset="100%" stop-color="{CORAL}" stop-opacity="0" />'
        "</radialGradient>",
    ))


def _cover_launch_fx() -> list[str]:
    """Warp streaks, bounce light, shockwave rings, smoke and sparks."""
    streaks = "".join(
        f'<rect x="{sx}" y="0" width="{sw}" height="{sh}" rx="{sw / 2:.1f}" '
        f'fill="{col}" style="animation: sp-warp {dur:.2f}s linear '
        f'{dly:.2f}s 1 both;" />'
        for sx, sw, sh, col, dur, dly in (
            (58, 4, 210, WHITE, 0.64, 2.52),
            (132, 6, 310, LILAC, 0.56, 2.66),
            (218, 4, 240, SUN, 0.6, 2.82),
            (302, 5, 290, WHITE, 0.52, 2.6),
            (388, 3.5, 190, WHITE, 0.58, 2.95),
            (516, 4, 220, SUN, 0.54, 2.88),
            (598, 5, 300, WHITE, 0.52, 2.58),
            (684, 4, 250, MINT, 0.62, 2.74),
            (768, 6, 320, LILAC, 0.56, 2.68),
            (842, 4, 210, WHITE, 0.64, 2.55),
        )
    )
    flare = (
        '<g transform="translate(450 900)">'
        '<circle cx="0" cy="0" r="420" fill="url(#ignition-glow)" '
        'style="transform-origin: 0px 0px; '
        'animation: sp-sky-flare 1.45s ease-in 2.38s 1 both;" /></g>'
    )
    glow = (
        '<circle cx="0" cy="0" r="145" fill="url(#ignition-glow)" '
        'style="transform-origin: 0px 0px; '
        'animation: sp-ignite 1.1s ease-out 2.18s 1 both;" />'
    )
    shocks = "".join(
        f'<ellipse cx="0" cy="18" rx="74" ry="18" fill="none" stroke="{col}" '
        f'stroke-width="{sw}" style="transform-origin: 0px 18px; '
        f'animation: sp-shock {dur:.2f}s cubic-bezier(.1,.75,.25,1) '
        f'{dly:.2f}s 1 both;" />'
        for col, sw, dur, dly in (
            (SUN, 7, 0.88, 2.52),
            (MINT, 5, 0.96, 2.64),
        )
    )
    puffs = "".join(
        f'<g transform="translate({px} {py})">'
        f'<circle cx="0" cy="0" r="{pr}" fill="{col}" '
        f'style="transform-origin: 0px 0px; '
        f'animation: {kf} {dur:.2f}s ease-out {dly:.2f}s 1 both;" /></g>'
        for px, py, pr, col, kf, dur, dly in (
            (-36, 36, 56, "#d9d1ff", "sp-puff-l", 1.18, 2.36),
            (36, 36, 56, "#d9d1ff", "sp-puff-r", 1.18, 2.36),
            (-70, 52, 46, "#f2f0ff", "sp-puff-l", 1.12, 2.48),
            (70, 52, 46, "#f2f0ff", "sp-puff-r", 1.12, 2.48),
            (0, 44, 66, "#f2f0ff", "sp-puff-c", 1.16, 2.34),
            (0, 26, 48, "#ffe394", "sp-puff-c", 0.86, 2.42),
            (-18, 48, 42, "#ffe394", "sp-puff-l", 0.92, 2.54),
            (18, 48, 42, "#ffe394", "sp-puff-r", 0.92, 2.54),
        )
    )
    sparks = "".join(
        f'<g transform="rotate({ang})">'
        f'<rect x="{ox}" y="12" width="7" height="32" rx="3.5" fill="{col}" '
        f'style="transform-origin: 0px 12px; '
        f'animation: sp-spark {dur:.2f}s ease-out {dly:.2f}s 1 both;" /></g>'
        for ang, ox, col, dur, dly in (
            (-42, -8, SUN, 0.72, 2.48),
            (-26, -4, WHITE, 0.66, 2.54),
            (-14, -2, CORAL, 0.78, 2.6),
            (-4, 0, SUN, 0.68, 2.5),
            (6, 0, WHITE, 0.7, 2.56),
            (16, 2, CORAL, 0.76, 2.62),
            (28, 4, SUN, 0.66, 2.52),
            (44, 8, MINT, 0.74, 2.58),
        )
    )
    return [
        f'  <g class="warp-lines">{streaks}</g>',
        f'  {flare}',
        f'  <g class="launch-pad" transform="translate(450 1236)">'
        f"{glow}{puffs}{shocks}{sparks}</g>",
    ]


def _header(icons_dir: Path, text: SlideText, fonts: PosterFonts) -> str:
    label = f"Recap {text.fill(text.year)}"
    label_w = _text_width(label, fonts.semibold, 26)
    logo_w, h = 120, 68
    w = 28 + logo_w + 16 + label_w + 32
    x, y = 450 - w / 2, 56
    return (
        f'  <g class="in"{_anim("rc-drop", 0.5, 0.1)}>'
        f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" '
        f'rx="{h / 2}" fill="rgba(255,255,255,0.1)" '
        'stroke="rgba(255,255,255,0.24)" stroke-width="2" />'
        + _sheen_clip("hdr-sheen", x, y, w, h, h / 2, 1.2)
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
        a2 = math.radians(k * 30 + 15)
        rays.append(
            f'<path d="M{math.cos(a) * r * 0.3:.1f} '
            f'{math.sin(a) * r * 0.3:.1f} L{math.cos(a) * r * 0.84:.1f} '
            f'{math.sin(a) * r * 0.84:.1f}" stroke="{color}" stroke-width="6" '
            'stroke-linecap="round" />'
            f'<path d="M{math.cos(a2) * r * 0.22:.1f} '
            f'{math.sin(a2) * r * 0.22:.1f} L{math.cos(a2) * r * 0.52:.1f} '
            f'{math.sin(a2) * r * 0.52:.1f}" stroke="{WHITE}" '
            'stroke-width="3.2" stroke-linecap="round" opacity="0.85" />'
            f'<circle cx="{math.cos(a) * r:.1f}" cy="{math.sin(a) * r:.1f}" '
            f'r="4.5" fill="{color}" />'
        )
    return (
        f'  <g transform="translate({x} {y})"><g class="in"'
        f'{_loop("sp-burst", 2.8, delay, "ease-out")}>'
        f'<g filter="url(#glow)">{"".join(rays)}</g></g></g>'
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
    year_y = 470 + size * 1.08 + 70 + 0.74 * year_px
    body.append(_sunburst(450, year_y - year_px * 0.35, 180, 390, 20, SUN,
                          0.12))
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.8, 0.7)}>'
        + _text(450, year_y + 10, year, year_px, NAVY, anchor="middle",
                extra=' opacity="0.45"'
                f' letter-spacing="{-0.04 * year_px:.2f}"')
        + _text(450, year_y, year, year_px, "url(#gold-foil)", anchor="middle",
                extra=' filter="url(#glow)"'
                f' letter-spacing="{-0.04 * year_px:.2f}"')
        + "</g>"
    )
    # Start pill (placed behind the zooming rocket for depth at the end)
    label = text.fill(text.cover_ribbon)
    label_w = _text_width(label, fonts.semibold, 32, 3)
    h = 96
    w = 46 + label_w + 26 + 2 * 34 + 14
    x, y = 450 - w / 2, 1376
    bx = x + w - 14 - 34
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.55, 1.35)}>'
        f'<rect x="{x:.1f}" y="{y + 10}" width="{w:.1f}" height="{h}" '
        f'rx="{h / 2}" fill="{NAVY}" opacity="0.45" />'
        f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" '
        f'rx="{h / 2}" fill="{WHITE}" />'
        + _sheen_clip("start-sheen", x, y, w, h, h / 2, 1.8)
        + _text(x + 46, y + h / 2 + 11, label, 32, NAVY, 600,
                extra=' letter-spacing="3"')
        + f'<circle cx="{bx:.1f}" cy="{y + h / 2}" r="34" fill="{CORAL}" />'
        f'<path d="M{bx:.1f} {y + h / 2 + 13} v-26 m-11 11 l11 -11 l11 11" '
        f'fill="none" stroke="{WHITE}" stroke-width="5.5" '
        'stroke-linecap="round" stroke-linejoin="round" />'
        "</g>"
    )
    body.append(_orbit_dots(0))
    body.extend(_cover_launch_fx())
    # Rocket glides in, rumbles at ignition, then blasts upward zooming huge
    body.append(
        '  <g transform="translate(450 1110)">'
        f'<g{_anim("sp-launch", 1.1, 0.45, "cubic-bezier(.2,.8,.2,1)")}>'
        '<g style="transform-origin: 0px 0px; '
        'animation: sp-blast-zoom 1.79s linear 2.15s 1 both;">'
        f'<g{_loop("rc-float", 2.0, 1.55)}>'
        '<path d="M0 190 V260" stroke="rgba(255,255,255,0.35)" '
        'stroke-width="6" stroke-dasharray="2 16" stroke-linecap="round"'
        f'{_anim("sp-fade-out", 0.18, 2.14, "linear")} />'
        + _rocket(0, 0, 1.3, boost_delay=2.15)
        + "</g></g></g></g>"
    )
    return _svg(width, height, body, _cover_launch_defs(),
                _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_2


def _mission_panel(y: float, planet: str, label: str, amount: int,
                   color: str, fonts: PosterFonts, delay: float,
                   pid: str, band: str, count_start: float,
                   count_dur: float, max_steps: int) -> tuple[list[str], str]:
    x, w, h = 70, 760, 200
    value = format_money(amount)
    value_px = _fit(value, fonts.black, 74, w - 230, -0.02)
    css, val_svg = _counter_text(
        f"cnt-{pid}", amount, money=True, start=count_start,
        duration=count_dur, max_steps=max_steps, x=x + 192, y=y + 154,
        size=value_px, fill=color,
        extra=f' letter-spacing="{-0.02 * value_px:.2f}"',
    )
    bar_w = 500
    node = (
        f'  <g class="in"{_anim("rc-rise", 0.6, delay)}>'
        f'<rect x="{x}" y="{y + 12}" width="{w}" height="{h}" rx="40" '
        f'fill="#030514" opacity="0.48" />'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="40" '
        'fill="url(#glass-card)" stroke="rgba(255,255,255,0.22)" '
        'stroke-width="2" />'
        f'<rect x="{x + 18}" y="{y + 42}" width="7" height="{h - 84}" '
        f'rx="3.5" fill="{planet}" filter="url(#glow)" />'
        + _sheen_clip(f"sh-{pid}", x, y, w, h, 40, delay + 0.9)
        + _planet(pid, x + 104, y + h / 2, 46, planet, band, WHITE, -18, 2)
        + _text(x + 196, y + 72, label, 26, LILAC, 600,
                extra=' letter-spacing="3"')
        + val_svg
        + f'<rect x="{x + 194}" y="{y + h - 26}" width="{bar_w}" height="6" '
        'rx="3" fill="rgba(255,255,255,0.1)" />'
        f'<rect x="{x + 194}" y="{y + h - 26}" width="{bar_w}" height="6" '
        f'rx="3" fill="{planet}" style="transform-origin: {x + 194}px '
        f'{y + h - 23}px; animation: sp-bar-fill {count_dur:.2f}s ease-out '
        f'{count_start:.2f}s 1 both;" />'
        + "</g>"
    )
    return css, node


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
    ord_css, ord_svg = _counter_text(
        "cnt-orders", data.order_count, money=False, start=0.65,
        duration=1.15, max_steps=18, x=450, y=count_base, size=count_px,
        fill=SUN, anchor="middle",
        extra=f' letter-spacing="{-0.04 * count_px:.2f}"',
    )
    body.append(_sunburst(450, count_base - count_px * 0.34, 130, 310, 16,
                          SUN, 0.1))
    body.append(_centered(300, title, _fit(title, fonts.semibold, 44,
                                           TEXT_W), SOFT, 0.25, 600))
    body.append(
        f'  <g class="in" filter="url(#glow)"{_anim("rc-pop", 0.7, 0.45)}>'
        + ord_svg + "</g>"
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
    save_css, save_node = _mission_panel(
        880, MINT, text.fill(text.savings_label), data.savings,
        MINT, fonts, 1.0, "save", "#33c98a", 1.25, 1.45, 22,
    )
    spend_css, spend_node = _mission_panel(
        1120, CORAL, text.fill(text.spend_label), data.total_spend,
        WHITE, fonts, 1.25, "spend", "#f0663f", 1.6, 1.8, 26,
    )
    body.extend((save_node, spend_node, _orbit_dots(1)))
    extra_css = [*ord_css, *save_css, *spend_css]
    return _svg(width, height, body, _sky_defs(),
                _css(fonts, (600, 900), extra_css))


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
    # The MWG sun with pulsing golden corona & rotating compass ticks
    body.append(_sunburst(sx, sy, 92, 146, 24, SUN, 0.28))
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.7, 0.5)}>'
        f'<g class="in"{_loop("sp-pulse-sun", 2.8, 0.8)}>'
        f'<circle cx="{sx}" cy="{sy}" r="126" fill="{SUN}" '
        'filter="url(#glow)" /></g>'
        f'<circle cx="{sx}" cy="{sy}" r="102" fill="{SUN}" opacity="0.32" />'
        f'<circle cx="{sx}" cy="{sy}" r="82" fill="{WHITE}" '
        f'stroke="{SUN}" stroke-width="4" />'
        + _image_centered(icons_dir / "mwg_logo.png", sx, sy, 126)
        + "</g>"
    )
    extra_css: list[str] = []
    lit_start = 2.1
    lit_step = min(0.56, 2.55 / max(1, len(visited_set)))
    lit_index = 0
    tick_times: list[float] = []
    beams: list[str] = []
    stations_svg: list[str] = []
    for i, (chain, (orbit, angle)) in enumerate(zip(CHAINS, STATION_ANGLES)):
        lit = chain in visited_set
        px, py = _station_point(orbit, angle)
        rad = math.radians(angle)
        dx = round(math.cos(rad) * 620)
        dy = round(math.sin(rad) * 760)
        extra_css.append(
            f"  @keyframes sp-fly-{i} {{"
            f" 0% {{ opacity: 0; transform: translate({dx}px, {dy}px) "
            "scale(0.72); }"
            " 18% { opacity: 1; }"
            f" 82% {{ opacity: 1; transform: translate({-dx * 0.03:.0f}px, "
            f"{-dy * 0.03:.0f}px) scale(1.02); }}"
            " 100% { opacity: 1; transform: none; } }"
        )
        x, y = px - BADGE_W / 2, py - BADGE_H / 2
        logo = brands_dir / f"{chain}.png"
        ratio = _image_ratio(str(logo))
        logo_w = min(BADGE_W - 44, (BADGE_H - 18) / ratio)
        color = CHAIN_COLORS[chain]
        state = "lit" if lit else "dim"
        dash = "8 7" if lit else "8 8"
        dim_badge = (
            f'<rect x="{x + 1.5:.1f}" y="{y + 1.5:.1f}" '
            f'width="{BADGE_W - 3}" height="{BADGE_H - 3}" '
            f'rx="{(BADGE_H - 3) / 2}" fill="rgba(11,16,51,0.6)" '
            f'stroke="rgba(255,255,255,0.3)" stroke-width="3" '
            f'stroke-dasharray="{dash}" />'
            f'<circle cx="{x + 4:.1f}" cy="{py:.1f}" r="14" fill="none" '
            'stroke="rgba(255,255,255,0.35)" stroke-width="3" />'
            + _image_centered(logo, px + 8, py, logo_w,
                              ' filter="url(#grey)" opacity="0.35"')
        )
        if lit:
            t_lit = lit_start + lit_index * lit_step
            lit_index += 1
            tick_times.append(t_lit + 0.32)
            dist = math.hypot(px - sx, py - sy)
            ux, uy = (px - sx) / dist, (py - sy) / dist
            bx1, by1 = sx + ux * 86, sy + uy * 86
            bx2, by2 = px - ux * 54, py - uy * 54
            blen = max(10.0, math.hypot(bx2 - bx1, by2 - by1))
            beams.append(
                f'  <path d="M{bx1:.1f} {by1:.1f} L{bx2:.1f} {by2:.1f}" '
                f'stroke="{color}" stroke-width="4" stroke-linecap="round" '
                f'opacity="0.72" stroke-dasharray="{blen:.1f}" '
                f'stroke-dashoffset="{blen:.1f}"'
                f'{_anim("rc-draw", 0.42, t_lit - 0.12, "ease-out")} />'
            )
            glow_wave = (
                f'<rect class="in" x="{x - 2:.1f}" y="{y - 2:.1f}" '
                f'width="{BADGE_W + 4}" height="{BADGE_H + 4}" '
                f'rx="{(BADGE_H + 4) / 2}" fill="none" stroke="{color}" '
                'stroke-width="8"'
                f'{_anim("sp-glow-wave", 0.85, t_lit + 0.04, "ease-out")} />'
            )
            aura = (
                f'<rect x="{x - 5:.1f}" y="{y - 5:.1f}" '
                f'width="{BADGE_W + 10}" height="{BADGE_H + 10}" '
                f'rx="{(BADGE_H + 10) / 2}" fill="none" stroke="{color}" '
                'stroke-width="10" filter="url(#glow)"'
                f'{_anim("sp-aura", 0.65, t_lit, "ease-in-out")} />'
            )
            lit_face = (
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{BADGE_W}" '
                f'height="{BADGE_H}" rx="{BADGE_H / 2}" fill="{WHITE}" />'
                f'<circle cx="{x + 4:.1f}" cy="{py:.1f}" r="18" '
                f'fill="{color}" stroke="{NAVY}" stroke-width="4" />'
                + _image_centered(logo, px + 8, py, logo_w)
            )
            check = (
                f'<g class="in"{_anim("rc-pop", 0.34, t_lit + 0.3)}>'
                f'<circle cx="{x + BADGE_W - 6:.1f}" cy="{y + 4:.1f}" '
                f'r="17" fill="{MINT}" stroke="{NAVY}" stroke-width="3" />'
                f'<path d="M{x + BADGE_W - 13:.1f} {y + 4:.1f} l5 5 l9 -10" '
                f'fill="none" stroke="{NAVY}" stroke-width="3.5" '
                'stroke-linecap="round" stroke-linejoin="round" '
                'stroke-dasharray="24" stroke-dashoffset="24"'
                f'{_anim("rc-draw", 0.26, t_lit + 0.42, "ease-out")} /></g>'
            )
            station = (
                f'<g{_anim("sp-fade-out", 0.48, t_lit, "ease-in-out")}>'
                f"{dim_badge}</g>"
                + aura + glow_wave
                + f'<g class="in"{_anim("sp-illuminate", 0.62, t_lit)}>'
                f"{lit_face}</g>"
                + check
            )
        else:
            station = dim_badge
        fly_delay = 0.58 + i * 0.11
        fly_anim = _anim(
            f"sp-fly-{i}", 0.72, fly_delay, "cubic-bezier(.18,.82,.25,1)",
        )
        stations_svg.append(
            f'  <g class="in station {state}-{chain}"{fly_anim}>'
            f"{station}</g>"
        )
    body.extend(beams)
    body.extend(stations_svg)

    count = f"{len(visited_set)}/{len(CHAINS)}"
    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    count_px, unit_px = 120, 44
    count_w = _text_width(count, fonts.black, count_px, -3)
    unit_w = _text_width(unit, fonts.semibold, unit_px) if unit else 0
    left = 450 - (count_w + (22 + unit_w if unit else 0)) / 2
    labels = [f"{n}/{len(CHAINS)}" for n in range(len(tick_times) + 1)]
    cnt_css, cnt_svg = _stepped_text(
        "cnt-net", labels, tick_times, left, 1340, count_px, SUN,
        extra=' letter-spacing="-3"',
    )
    extra_css.extend(cnt_css)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.6, 1.55)}>'
        + cnt_svg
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
    return _svg(width, height, body, defs, _css(fonts, (600, 900), extra_css))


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
    body.append(_sunburst(cx, cy, r + 26, r + 155, 22, MINT, 0.14))
    # flag planted on top of the planet
    fx, ftop = 610, 520
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.6, 1.1)}>'
        f'<path d="M{fx} {cy - r + 50} V{ftop}" stroke="{WHITE}" '
        'stroke-width="7" stroke-linecap="round" />'
        f'<path d="M{fx} {ftop} H{fx + 170} L{fx + 140} {ftop + 48} '
        f'L{fx + 170} {ftop + 96} H{fx} Z" fill="{CORAL}" '
        'filter="url(#glow)" />'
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
        f'rx="36" fill="{NAVY}" opacity="0.45" />'
        f'<rect x="{-w / 2}" y="{-h / 2}" width="{w}" height="{h}" rx="36" '
        f'fill="{WHITE}" stroke="rgba(255,255,255,0.75)" stroke-width="3" />'
        + _image_centered(logo, 0, 0, logo_w)
        + _sheen_clip("brand-sheen", -w / 2, -h / 2, w, h, 36, 1.5)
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
        'height="100" rx="50" fill="url(#gold-foil)" filter="url(#glow)" />'
        + _sheen_clip("top-pill-sheen", 450 - pill_w / 2, 1300, pill_w, 100,
                      50, 2.2)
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
        _burst(155, 410, 96, CORAL, 0.35),
        _burst(755, 455, 86, SUN, 1.05),
        _burst(700, 215, 62, MINT, 1.65),
        _burst(220, 220, 56, "#38bdf8", 2.15),
        _burst(450, 520, 74, LILAC, 0.8),
        _header(icons_dir, text, fonts),
    ]
    title = text.fill(text.outro_title)
    year = text.fill(text.next_year)
    wish = text.fill(text.outro_wish)
    title_px = _fit(title, fonts.black, 82, TEXT_W, -0.02)
    year_px = _fit(year, fonts.black, 300, TEXT_W, -0.04)
    body.append(_centered(800, title, title_px, WHITE, 0.4))
    year_base = 830 + 0.76 * year_px
    body.append(_sunburst(450, year_base - year_px * 0.35, 150, 360, 20, SUN,
                          0.1))
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.8, 0.7)}>'
        + _text(450, year_base + 10, year, year_px, NAVY, anchor="middle",
                extra=' opacity="0.45"'
                f' letter-spacing="{-0.04 * year_px:.2f}"')
        + _text(450, year_base, year, year_px, "url(#gold-foil)",
                anchor="middle",
                extra=' filter="url(#glow)"'
                f' letter-spacing="{-0.04 * year_px:.2f}"')
        + "</g>"
    )
    wish_px = _fit(wish, fonts.semibold, 36, TEXT_W, min_size=26)
    body.append(_centered(year_base + 90, wish, wish_px, SOFT, 1.1, 600))
    # rotating planet horizon (4-fold symmetry loops seamlessly every 5s)
    quadrant = (
        '<path d="M-210 -475 A520 520 0 0 1 110 -508" fill="none" '
        'stroke="#9f80f5" stroke-width="58" stroke-linecap="round" />'
        '<path d="M40 -408 A410 410 0 0 1 265 -312" fill="none" '
        'stroke="#a587f7" stroke-width="44" stroke-linecap="round" />'
        '<path d="M-125 -548 A562 562 0 0 1 42 -560" fill="none" '
        'stroke="#cbb6ff" stroke-width="22" stroke-linecap="round" '
        'opacity="0.72" />'
        '<ellipse cx="-140" cy="-468" rx="54" ry="30" '
        'transform="rotate(-16 -140 -468)" fill="#8e6de8" />'
        '<ellipse cx="-146" cy="-473" rx="38" ry="18" '
        'transform="rotate(-16 -146 -473)" fill="#9c7df2" opacity="0.7" />'
        '<ellipse cx="148" cy="-494" rx="34" ry="19" '
        'transform="rotate(17 148 -494)" fill="#8e6de8" />'
        '<circle cx="28" cy="-452" r="22" fill="#8f6ee9" opacity="0.85" />'
        '<circle cx="242" cy="-418" r="28" fill="#cbb6ff" opacity="0.52" />'
        '<circle cx="-265" cy="-392" r="18" fill="#8e6de8" opacity="0.8" />'
    )
    surface = "".join(
        f'<g transform="rotate({deg})">{quadrant}</g>'
        for deg in (0, 90, 180, 270)
    )
    cx_h, cy_h, r_h = 450, 1930, 600
    body.append(
        f'  <g{_anim("sp-launch", 1.2, 0.25, "cubic-bezier(.2,.8,.2,1)")}>'
        f'<clipPath id="clip-horizon">'
        f'<circle cx="{cx_h}" cy="{cy_h}" r="{r_h}" /></clipPath>'
        f'<circle cx="{cx_h}" cy="{cy_h}" r="{r_h + 22}" fill="none" '
        'stroke="rgba(255,255,255,0.22)" stroke-width="3" '
        'stroke-dasharray="3 16" stroke-linecap="round"'
        f'{_loop("sp-orbit", 12, 0, "linear")} />'
        f'<circle cx="{cx_h}" cy="{cy_h}" r="{r_h}" fill="{LILAC}" />'
        '<g clip-path="url(#clip-horizon)">'
        f'<g transform="translate({cx_h} {cy_h})">'
        '<g class="horizon-spin" style="transform-origin: 0px 0px; '
        f'animation: sp-spin 20s linear 0s infinite both;">{surface}</g></g>'
        f'<circle cx="{cx_h}" cy="{cy_h}" r="{r_h - 8}" fill="none" '
        'stroke="#e1d6ff" stroke-width="16" opacity="0.48" />'
        f'<circle cx="{cx_h + 210}" cy="{cy_h + 180}" r="{r_h}" '
        f'fill="{NAVY}" opacity="0.16" /></g></g>'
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
