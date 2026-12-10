# The 5 recap slides in a luminous geometric low-poly style: every
# background is a deterministic jittered triangle mesh whose facets vary
# subtly around one hue (indigo, teal, magenta, amber, crimson), giving a
# faceted crystal texture with sweeping light sheens and floating prism
# glints. Content sits on clean white or dark rounded cards with sharp
# polygon accents: faceted hexagon "gems", diamond badges, prism bursts.
#   image_1  cover: "Cùng MWG nhìn lại", the year in a faceted gem, start
#            pill
#   image_2  the order count in a gem, savings and total spend cards
#   image_3  "n/6" gem and the 6 chain cards, visited ones white with a
#            diamond check
#   image_4  the most bought chain: logo card, "#1" diamond, name, orders
#   image_5  the greeting with the new year in a gold gem
# Every slide has a "MWG Recap <year>" pill on top and 5 diamond page
# markers at the bottom. Same data, copy (SlideText) and builder signatures
# as wrapped_slides; recap_slides provides the shared helpers.

from __future__ import annotations

import colorsys
import hashlib
import math
import random
from pathlib import Path
from typing import Callable, Sequence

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
SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
TEXT_W = 780

# Per slide: hue (0-1), base lightness, saturation, dark ink for text on
# white, light facet tint
PALETTES = {
    "cover": (0.65, 0.36, 0.62, "#1e1b4b", "#e8e9ff"),
    "spending": (0.48, 0.32, 0.62, "#053b38", "#dcf7f3"),
    "network": (0.87, 0.36, 0.58, "#4a0a3c", "#fde4f6"),
    "top": (0.09, 0.46, 0.85, "#3b1d00", "#fff0d6"),
    "outro": (0.98, 0.38, 0.72, "#4c0612", "#ffe3e7"),
}
GOLD = ("#ffd166", "#ffe29a")
MINT = ("#2ecc9a", "#7be8c4")
CORAL = ("#ff6b6b", "#ff9a9a")

# Triangle mesh: grid of points, jittered inside
MESH_COLS, MESH_ROWS = 6, 10
MESH_JITTER = 46
MESH_BANDS = 8

_EXTRA_CSS = """
  @keyframes lp-sheen {
    from { transform: translateX(-420px); }
    to { transform: translateX(1520px); }
  }
  @keyframes lp-sheen-rev {
    from { transform: translateX(1480px); }
    to { transform: translateX(-420px); }
  }
  @keyframes lp-spin-in {
    from { opacity: 0; transform: rotate(-90deg) scale(0.4); }
    to { opacity: 1; transform: none; }
  }
  @keyframes lp-nudge {
    0%, 100% { transform: translateX(0); }
    50% { transform: translateX(8px); }
  }
  @keyframes lp-drift {
    0%, 100% { transform: translateY(0) rotate(0deg); }
    50% { transform: translateY(-14px) rotate(12deg); }
  }
  @keyframes lp-glint {
    0%, 100% { transform: scale(0.45) rotate(0deg); opacity: 0.28; }
    50% { transform: scale(1.25) rotate(45deg); opacity: 1; }
  }
  @keyframes lp-burst {
    0%, 100% { transform: scale(0.94) rotate(0deg); opacity: 0.45; }
    50% { transform: scale(1.06) rotate(8deg); opacity: 0.85; }
  }
  @keyframes lp-facet-flash {
    0% { transform: scale(0.92); opacity: 0; }
    45% { transform: scale(1.06); opacity: 0.9; }
    100% { transform: scale(1.12); opacity: 0; }
  }
  @keyframes lp-step {
    0% { opacity: 0; }
    1% { opacity: 1; }
    100% { opacity: 0; }
  }
  @keyframes lp-step-last {
    0% { opacity: 0; }
    100% { opacity: 1; }
  }
"""


# ------------------------------------------------------------------ helpers


def _css(fonts: PosterFonts, weights: tuple[int, ...]) -> str:
    return _font_face_css(fonts, weights) + _EXTRA_CSS


def _hls(h: float, lightness: float, s: float) -> str:
    r, g, b = colorsys.hls_to_rgb(h % 1.0, max(0.0, min(1.0, lightness)),
                                  max(0.0, min(1.0, s)))
    return f"#{round(r * 255):02x}{round(g * 255):02x}{round(b * 255):02x}"


def _mesh(slide: str) -> list[str]:
    """Jittered triangle mesh over the canvas, facets shading around the
    slide hue (darker towards the bottom), fading in by diagonal bands."""
    hue, light, sat, _, _ = PALETTES[slide]
    rnd = random.Random(hashlib.sha256(slide.encode()).hexdigest())
    step_x = CANVAS_W / MESH_COLS
    step_y = CANVAS_H / MESH_ROWS
    points = []
    for j in range(MESH_ROWS + 1):
        row = []
        for i in range(MESH_COLS + 1):
            x, y = i * step_x, j * step_y
            if 0 < i < MESH_COLS:
                x += rnd.uniform(-MESH_JITTER, MESH_JITTER)
            if 0 < j < MESH_ROWS:
                y += rnd.uniform(-MESH_JITTER, MESH_JITTER)
            row.append((x, y))
        points.append(row)
    bands: list[list[str]] = [[] for _ in range(MESH_BANDS)]
    for j in range(MESH_ROWS):
        for i in range(MESH_COLS):
            a, b = points[j][i], points[j][i + 1]
            c, d = points[j + 1][i], points[j + 1][i + 1]
            tris = ((a, b, d), (a, d, c)) if (i + j) % 2 else (
                (a, b, c), (b, d, c))
            for tri in tris:
                cx = sum(p[0] for p in tri) / 3
                cy = sum(p[1] for p in tri) / 3
                shade = (
                    light + 0.09 * (0.5 - cy / CANVAS_H)
                    + rnd.uniform(-0.045, 0.045)
                )
                fill = _hls(hue + rnd.uniform(-0.015, 0.015), shade,
                            sat + rnd.uniform(-0.05, 0.05))
                pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in tri)
                band = min(MESH_BANDS - 1, int(
                    (cx / CANVAS_W + cy / CANVAS_H) / 2 * MESH_BANDS))
                bands[band].append(
                    f'<polygon points="{pts}" fill="{fill}" '
                    f'stroke="{fill}" stroke-width="1" />'
                )
    body = [f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
            f'fill="{_hls(hue, light - 0.04, sat)}" />']
    for k, tris in enumerate(bands):
        body.append(
            f'  <g{_anim("rc-fade", 0.5, 0.05 + k * 0.08, "linear")}>'
            + "".join(tris) + "</g>"
        )
    return body


def _sheen() -> str:
    """Dual luminous crystal light bands sweeping across the facets."""
    ray_pts = f"0,-200 120,-200 120,{CANVAS_H + 200} 0,{CANVAS_H + 200}"
    return (
        '  <g transform="skewX(-20)">'
        f'<g{_loop("lp-sheen", 5.2, 1.0, "ease-in-out")}>'
        f'<rect x="0" y="-200" width="260" height="{CANVAS_H + 400}" '
        'fill="url(#sheen)" /></g></g>\n'
        '  <g transform="skewX(-26)">'
        f'<g{_loop("lp-sheen-rev", 7.4, 2.6, "ease-in-out")}>'
        f'<polygon points="{ray_pts}" fill="url(#prism-ray)" /></g></g>'
    )


_SHEEN_DEFS = (
    '    <linearGradient id="sheen" gradientUnits="userSpaceOnUse" '
    'x1="0" y1="0" x2="260" y2="0">'
    '<stop offset="0" stop-color="#ffffff" stop-opacity="0" />'
    '<stop offset="0.5" stop-color="#ffffff" stop-opacity="0.22" />'
    '<stop offset="1" stop-color="#ffffff" stop-opacity="0" />'
    "</linearGradient>\n"
    '    <linearGradient id="prism-ray" gradientUnits="userSpaceOnUse" '
    'x1="0" y1="0" x2="120" y2="0">'
    '<stop offset="0" stop-color="#a5f3fc" stop-opacity="0" />'
    '<stop offset="0.5" stop-color="#fde68a" stop-opacity="0.18" />'
    '<stop offset="1" stop-color="#f9a8d4" stop-opacity="0" />'
    "</linearGradient>\n"
    '    <radialGradient id="lp-aura" cx="50%" cy="50%" r="50%">'
    '<stop offset="0%" stop-color="#ffffff" stop-opacity="0.45" />'
    '<stop offset="55%" stop-color="#ffd166" stop-opacity="0.16" />'
    '<stop offset="100%" stop-color="#ffffff" stop-opacity="0" />'
    "</radialGradient>"
)


def _gem(cx: float, cy: float, w: float, h: float,
         colors: tuple[str, str], edge: str = "rgba(255,255,255,0.65)"
         ) -> str:
    """Faceted flat hexagon: 6 triangles from the centre, alternating two
    tones, crisp luminous edges."""
    tip = min(h * 0.42, w * 0.2)
    verts = (
        (cx - w / 2, cy), (cx - w / 2 + tip, cy - h / 2),
        (cx + w / 2 - tip, cy - h / 2), (cx + w / 2, cy),
        (cx + w / 2 - tip, cy + h / 2), (cx - w / 2 + tip, cy + h / 2),
    )
    fx, fy = cx, cy - h * 0.08
    parts = []
    for k in range(6):
        a, b = verts[k], verts[(k + 1) % 6]
        fill = colors[k % 2]
        parts.append(
            f'<polygon points="{a[0]:.1f},{a[1]:.1f} {b[0]:.1f},{b[1]:.1f} '
            f'{fx:.1f},{fy:.1f}" fill="{fill}" stroke="{edge}" '
            'stroke-width="2" stroke-linejoin="round" />'
        )
    return "".join(parts)


def _diamond(cx: float, cy: float, r: float,
             colors: tuple[str, str]) -> str:
    """Faceted diamond badge: 4 triangles from the centre."""
    verts = ((cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy))
    parts = []
    for k in range(4):
        a, b = verts[k], verts[(k + 1) % 4]
        parts.append(
            f'<polygon points="{a[0]:.1f},{a[1]:.1f} {b[0]:.1f},{b[1]:.1f} '
            f'{cx:.1f},{cy:.1f}" fill="{colors[k % 2]}" />'
        )
    return "".join(parts)


def _glint(cx: float, cy: float, r: float, delay: float,
           color: str = WHITE) -> str:
    """Luminous 4-point prism glint that pulses and rotates."""
    pts = (
        f"0,{-r:.1f} {r * 0.24:.1f},{-r * 0.24:.1f} {r:.1f},0 "
        f"{r * 0.24:.1f},{r * 0.24:.1f} 0,{r:.1f} "
        f"{-r * 0.24:.1f},{r * 0.24:.1f} {-r:.1f},0 "
        f"{-r * 0.24:.1f},{-r * 0.24:.1f}"
    )
    return (
        f'  <g transform="translate({cx:.1f} {cy:.1f})">'
        f'<g class="in"{_loop("lp-glint", 2.8 + (cx % 1.5), delay)}>'
        f'<polygon points="{pts}" fill="{color}" opacity="0.92" /></g></g>'
    )


def _prism_burst(cx: float, cy: float, r_inner: float, r_outer: float,
                 rays: int, delay: float) -> str:
    """Radiating crystalline prism burst behind a hero gem."""
    tris = []
    for k in range(rays):
        a0 = math.radians(k * 360 / rays)
        a1 = math.radians(k * 360 / rays + 14)
        a2 = math.radians(k * 360 / rays - 14)
        x0, y0 = cx + r_outer * math.cos(a0), cy + r_outer * math.sin(a0)
        x1, y1 = cx + r_inner * math.cos(a1), cy + r_inner * math.sin(a1)
        x2, y2 = cx + r_inner * math.cos(a2), cy + r_inner * math.sin(a2)
        op = "0.24" if k % 2 == 0 else "0.14"
        fill = "#ffe29a" if k % 2 == 0 else WHITE
        tris.append(
            f'<polygon points="{x0:.1f},{y0:.1f} {x1:.1f},{y1:.1f} '
            f'{x2:.1f},{y2:.1f}" fill="{fill}" opacity="{op}" />'
        )
    return (
        f'  <g class="in"{_anim("rc-fade", 0.7, delay, "linear")}>'
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r_outer * 0.92:.1f}" '
        'fill="url(#lp-aura)" />'
        f'<g class="in"{_loop("lp-burst", 4.8, delay + 0.3)}>'
        + "".join(tris) + "</g></g>"
    )


def _check_badge(cx: float, cy: float, r: float = 30,
                 delay: float = 0.0) -> str:
    """Faceted mint diamond with a drawn white checkmark."""
    draw_attr = (
        f' stroke-dasharray="44" stroke-dashoffset="44"'
        f'{_anim("rc-draw", 0.38, delay + 0.14, "ease-out")}'
    )
    return (
        f'<g class="in"{_anim("lp-spin-in", 0.45, delay)}>'
        + _diamond(cx, cy, r, MINT)
        + f'<path d="M{cx - r * 0.36:.1f} {cy + r * 0.02:.1f} '
        f'l{r * 0.24:.1f} {r * 0.24:.1f} l{r * 0.46:.1f} {-r * 0.48:.1f}" '
        f'fill="none" stroke="{WHITE}" stroke-width="{r * 0.17:.1f}"'
        f'{draw_attr} stroke-linecap="round" stroke-linejoin="round" />'
        "</g>"
    )


def _count_frames(target: int, formatter: Callable[[int], str],
                  steps: int = 8) -> list[str]:
    """Ease-out progression ending on the exact formatted target."""
    if target <= 0:
        return [formatter(0)]
    out: list[str] = []
    for k in range(steps):
        t = k / (steps - 1)
        val = (
            target if k == steps - 1
            else round(target * (1 - (1 - t) ** 2.4))
        )
        s = formatter(val)
        if not out or out[-1] != s:
            out.append(s)
    if out[-1] != formatter(target):
        out[-1] = formatter(target)
    return out


def _count_up_text(
    x: float, y: float, target: int, formatter: Callable[[int], str],
    size: float, fill: str, start: float, duration: float,
    anchor: str = "middle", extra: str = "", steps: int = 8,
) -> str:
    """Pure-CSS ease-out count-up using steps(1, end); final frame holds."""
    frames = _count_frames(target, formatter, steps)
    if len(frames) == 1:
        return _text(x, y, frames[0], size, fill, anchor=anchor, extra=extra)
    slot = duration / (len(frames) - 1)
    layers = []
    for i, label in enumerate(frames):
        t0 = start + i * slot
        if i < len(frames) - 1:
            anim = (
                f' style="animation: lp-step {slot:.2f}s steps(1, end) '
                f'{t0:.2f}s 1 both;"'
            )
        else:
            anim = (
                f' style="animation: lp-step-last 0.01s steps(1, end) '
                f'{t0:.2f}s 1 both;"'
            )
        layers.append(
            f'<g{anim}>'
            + _text(x, y, label, size, fill, anchor=anchor, extra=extra)
            + "</g>"
        )
    return "".join(layers)


def _header(icons_dir: Path, text: SlideText, fonts: PosterFonts) -> str:
    """Centred dark pill: MWG logo + "Recap 2026"."""
    label = f"Recap {text.fill(text.year)}"
    label_w = _text_width(label, fonts.semibold, 26)
    logo_w, h = 120, 68
    w = 28 + logo_w + 16 + label_w + 32
    x, y = 450 - w / 2, 56
    return (
        f'  <g class="in"{_anim("rc-drop", 0.5, 0.2)}>'
        f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" '
        f'rx="{h / 2}" fill="rgba(10,8,30,0.42)" '
        'stroke="rgba(255,255,255,0.22)" stroke-width="1.5" />'
        + _image_centered(icons_dir / "mwg_logo.png", x + 28 + logo_w / 2,
                          y + h / 2, logo_w)
        + _text(x + 28 + logo_w + 16, y + h / 2 + 9, label, 26, WHITE, 600)
        + "</g>"
    )


def _markers(index: int, y: float = 1516) -> str:
    """5 diamond page markers, the current one large and white."""
    parts = []
    for i in range(SLIDE_COUNT):
        x = 450 + (i - 2) * 40
        r = 12 if i == index else 7
        fill = WHITE if i == index else "rgba(255,255,255,0.45)"
        parts.append(
            f'<polygon points="{x} {y - r} {x + r} {y} {x} {y + r} '
            f'{x - r} {y}" fill="{fill}" />'
        )
    return (
        f'  <g{_anim("rc-fade", 0.5, 0.4, "linear")}>' + "".join(parts)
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


def _shard(x: float, y: float, r: float, color: str, rot: float,
           delay: float) -> str:
    """Floating triangle shard."""
    pts = (
        f"{x} {y - r} {x + r * 0.9} {y + r * 0.6} "
        f"{x - r * 0.9} {y + r * 0.6}"
    )
    return (
        f'  <g transform="rotate({rot} {x} {y})"><g class="in"'
        f'{_loop("lp-drift", 4.2, delay)}>'
        f'<polygon points="{pts}" fill="{color}" /></g></g>'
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
    """Slide 1: indigo crystal facets, luminous sheen sweeps, the year in a
    white gem with floating prism glints and the start pill."""
    ink, tint = PALETTES["cover"][3], PALETTES["cover"][4]
    body = _mesh("cover")
    body += [_sheen(), _header(icons_dir, text, fonts)]
    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.black, 96, TEXT_W) for line in lines)
    body += _centered(lines, 470, size, WHITE, 0.6)

    year = text.fill(text.year)
    gw, gh, gcy = 780, 340, 880
    year_px = _fit(year, fonts.black, 250, gw - 260, -0.03)
    body.append(_prism_burst(450, gcy, 150, 340, 8, 0.75))
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.75, 0.9)}>'
        + _gem(450, gcy, gw, gh, (WHITE, tint))
        + _text(450, gcy + 0.36 * year_px, year, year_px, ink,
                anchor="middle",
                extra=f' letter-spacing="{-0.03 * year_px:.2f}"')
        + "</g>"
    )
    body += [
        f'  <g class="in"{_anim("lp-spin-in", 0.6, 1.3)}>'
        + _diamond(120, 690, 34, GOLD) + "</g>",
        f'  <g class="in"{_anim("lp-spin-in", 0.6, 1.45)}>'
        + _diamond(790, 1080, 26, CORAL) + "</g>",
        _shard(760, 300, 30, "rgba(255,255,255,0.5)", 14, 0.5),
        _shard(140, 1110, 22, "rgba(255,255,255,0.4)", -20, 1.2),
        _glint(165, 340, 18, 0.8, "#ffe29a"),
        _glint(775, 675, 22, 1.4, WHITE),
        _glint(120, 1010, 16, 2.0, "#a5f3fc"),
        _glint(740, 1210, 15, 1.1, "#ffe29a"),
    ]

    # Start pill with a triangle arrow
    label = text.fill(text.cover_ribbon)
    label_w = _text_width(label, fonts.black, 34, 3)
    h = 104
    w = 52 + label_w + 30 + 64 + 18
    x, y = 450 - w / 2, 1260
    ax = x + w - 18 - 32
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.6, 1.5)}>'
        f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" '
        f'rx="{h / 2}" fill="{WHITE}" />'
        + _text(x + 52, y + h / 2 + 12, label, 34, ink,
                extra=' letter-spacing="3"')
        + f'<g{_loop("lp-nudge", 1.4, 2.2)}>'
        + _diamond(ax, y + h / 2, 32, GOLD)
        + f'<polygon points="{ax - 8:.1f} {y + h / 2 - 12} '
        f'{ax + 12:.1f} {y + h / 2} {ax - 8:.1f} {y + h / 2 + 12}" '
        f'fill="{ink}" /></g></g>'
    )
    body.append(_markers(0))
    return _svg(width, height, body, _SHEEN_DEFS, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_2


def _stat_card(cy: float, colors: tuple[str, str], glyph: str, label: str,
               amount: int, value_color: str, ink: str, fonts: PosterFonts,
               delay: float) -> str:
    x, w, h = 70, 760, 184
    value = format_money(amount)
    value_px = _fit(value, fonts.black, 70, w - 230, -0.02)
    extra = f' letter-spacing="{-0.02 * value_px:.2f}"'
    return (
        f'  <g class="in"{_anim("rc-rise", 0.55, delay)}>'
        f'<rect x="{x}" y="{cy - h / 2}" width="{w}" height="{h}" rx="36" '
        f'fill="{WHITE}" />'
        + _diamond(x + 96, cy, 62, colors)
        + _text(x + 96, cy + 16, glyph, 44, WHITE, anchor="middle")
        + _text(x + 186, cy - 26, label, 25, ink, 600,
                extra=' letter-spacing="2" opacity="0.6"')
        + _count_up_text(
            x + 182, cy + 50, amount, format_money, value_px, value_color,
            delay + 0.15, 0.75, anchor="start", extra=extra, steps=7,
        )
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
    """Slide 2: teal crystal facets with sheen sweeps, ease-out count-up
    in a faceted gem, savings and total spend cards with diamond badges."""
    ink, tint = PALETTES["spending"][3], PALETTES["spending"][4]
    body = _mesh("spending")
    body += [_sheen(), _header(icons_dir, text, fonts)]
    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    body += _centered([title], 300,
                      _fit(title, fonts.semibold, 46, TEXT_W), WHITE, 0.5,
                      weight=600)
    count = format_count(data.order_count)
    gw, gh, gcy = 780, 300, 530
    count_px = _fit(count, fonts.black, 230, gw - 250, -0.03)
    count_extra = f' letter-spacing="{-0.03 * count_px:.2f}"'
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.7, 0.7)}>'
        + _gem(450, gcy, gw, gh, (WHITE, tint))
        + _count_up_text(
            450, gcy + 0.36 * count_px, data.order_count, format_count,
            count_px, ink, 0.72, 0.95, anchor="middle", extra=count_extra,
            steps=9,
        )
        + "</g>"
    )
    body += _centered([subtitle], 780,
                      _fit(subtitle, fonts.black, 56, TEXT_W), WHITE, 0.95)
    body.append(_stat_card(
        1010, MINT, "%", text.fill(text.savings_label),
        data.savings, "#0f9d6b", ink, fonts, 1.15,
    ))
    body.append(_stat_card(
        1250, CORAL, "đ", text.fill(text.spend_label),
        data.total_spend, ink, ink, fonts, 1.35,
    ))
    body += [
        _shard(110, 360, 26, "rgba(255,255,255,0.45)", 10, 0.6),
        _shard(800, 1380, 30, "rgba(255,255,255,0.35)", -16, 1.4),
        _glint(775, 360, 18, 0.9, "#7be8c4"),
        _glint(120, 740, 16, 1.6, WHITE),
        _glint(800, 880, 15, 2.2, "#ffe29a"),
        _markers(1),
    ]
    return _svg(width, height, body, _SHEEN_DEFS, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_3


def _stepped_gem_counter(
    total: int, visited_delays: list[float], ink: str,
) -> str:
    """Pure-CSS stepped counter 0/6 -> 1/6 -> ... -> n/6 inside the gem."""
    n = len(visited_delays)
    if n == 0:
        return _text(450, 524, f"0/{total}", 96, ink, anchor="middle",
                     extra=' letter-spacing="-2"')
    layers = []
    t_first = visited_delays[0]
    layers.append(
        f'<g style="animation: lp-step {t_first:.2f}s steps(1, end) '
        '0.00s 1 both;">'
        + _text(450, 524, f"0/{total}", 96, ink, anchor="middle",
                extra=' letter-spacing="-2"')
        + "</g>"
    )
    for k, delay in enumerate(visited_delays, start=1):
        label = f"{k}/{total}"
        if k < n:
            dur = max(0.08, visited_delays[k] - delay)
            anim = (
                f' style="animation: lp-step {dur:.2f}s steps(1, end) '
                f'{delay:.2f}s 1 both;"'
            )
        else:
            anim = (
                f' style="animation: lp-step-last 0.01s steps(1, end) '
                f'{delay:.2f}s 1 both;"'
            )
        layers.append(
            f'<g{anim}>'
            + _text(450, 524, label, 96, ink, anchor="middle",
                    extra=' letter-spacing="-2"')
            + "</g>"
        )
    return "".join(layers)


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
    """Slide 3: magenta facets, stepped 0/6 -> n/6 in a gem, sequential
    crystal-facet illumination and drawn diamond checks on visited cards."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    ink, tint = PALETTES["network"][3], PALETTES["network"][4]
    body = _mesh("network")
    body += [_sheen(), _header(icons_dir, text, fonts)]
    lines = text.lines(text.network_title)[:2]
    size = min(_fit(line, fonts.black, 64, TEXT_W) for line in lines)
    body += _centered(lines, 250, size, WHITE, 0.5)

    illum_delays: dict[str, float] = {}
    visited_order: list[float] = []
    for chain in CHAINS:
        if chain in visited_set:
            t_lit = 1.1 + len(visited_order) * 0.28
            illum_delays[chain] = t_lit
            visited_order.append(t_lit)

    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.6, 0.75)}>'
        + _gem(450, 490, 400, 170, (WHITE, tint))
        + _stepped_gem_counter(len(CHAINS), visited_order, ink)
        + "</g>"
    )
    if unit:
        body += _centered([unit], 640, 40, WHITE, 0.9, weight=600)

    cw, ch, gap_y = 370, 186, 24
    xs = (70, 460)
    top = 720
    for i, chain in enumerate(CHAINS):
        lit = chain in visited_set
        x, y = xs[i % 2], top + (i // 2) * (ch + gap_y)
        logo = brands_dir / f"{chain}.png"
        ratio = _image_ratio(str(logo))
        logo_w = min(cw - 90, 76 / ratio)
        state = "lit" if lit else "dim"
        if lit:
            t_lit = illum_delays[chain]
            card = (
                f'<g class="in"{_anim("lp-facet-flash", 0.7, t_lit)}>'
                f'<rect x="{x - 7}" y="{y - 7}" width="{cw + 14}" '
                f'height="{ch + 14}" rx="36" fill="none" '
                f'stroke="{MINT[1]}" stroke-width="5" /></g>'
                f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="30" '
                f'fill="{WHITE}" />'
                + _image_centered(logo, x + cw / 2, y + ch / 2, logo_w)
                + _check_badge(x + cw - 8, y + 8, 26, t_lit + 0.06)
            )
            card_delay = 0.85 + i * 0.08
        else:
            card = (
                f'<rect x="{x + 1.5}" y="{y + 1.5}" width="{cw - 3}" '
                f'height="{ch - 3}" rx="29" fill="rgba(20,6,30,0.28)" '
                'stroke="rgba(255,255,255,0.4)" stroke-width="3" '
                'stroke-dasharray="12 10" />'
                + _image_centered(logo, x + cw / 2, y + ch / 2, logo_w,
                                  ' filter="url(#grey)" opacity="0.4"')
            )
            card_delay = 1.0 + i * 0.1
        body.append(
            f'  <g class="in station {state}-{chain}"'
            f'{_anim("rc-rise", 0.5, card_delay)}>{card}</g>'
        )
    body += [
        _shard(120, 470, 24, "rgba(255,255,255,0.45)", 12, 0.8),
        _shard(790, 520, 20, "rgba(255,255,255,0.35)", -18, 1.6),
        _glint(165, 585, 16, 1.0, "#ffe29a"),
        _glint(745, 430, 18, 1.7, WHITE),
        _markers(2),
    ]
    defs = (
        _SHEEN_DEFS + "\n"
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
    """Slide 4: amber crystal facets with sweeping sheen and glowing prism
    burst behind the faceted hexagon frame, "#1" diamond, name and orders."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    ink, tint = PALETTES["top"][3], PALETTES["top"][4]
    body = _mesh("top")
    body += [_sheen(), _header(icons_dir, text, fonts)]
    lines = _wrap(text.fill(text.top_chain_title), fonts.black, 56,
                  TEXT_W)[:2]
    body += _centered(lines, 250, 56, WHITE, 0.5, step=1.2)

    # glowing prism burst + faceted frame + white card with the logo
    cy = 790
    w, h = 580, 270
    logo = brands_dir / f"{chain}.png"
    ratio = _image_ratio(str(logo))
    logo_w = min(w - 120, (h - 110) / ratio)
    body.append(_prism_burst(450, cy, 175, 410, 10, 0.65))
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.7, 0.8)}>'
        + _gem(450, cy, 820, 420,
               ("rgba(255,255,255,0.26)", "rgba(255,255,255,0.12)"),
               "rgba(255,255,255,0.45)")
        + f'<rect x="{450 - w / 2}" y="{cy - h / 2}" width="{w}" '
        f'height="{h}" rx="40" fill="{WHITE}" />'
        + _image_centered(logo, 450, cy, logo_w)
        + "</g>"
    )
    bx, by = 450 + w / 2 - 6, cy - h / 2 - 6
    body.append(
        f'  <g class="in"{_anim("lp-spin-in", 0.6, 1.25)}>'
        + _diamond(bx, by, 78, CORAL)
        + _text(bx, by + 22, "#1", 60, WHITE, anchor="middle",
                extra=' letter-spacing="-2"')
        + "</g>"
    )
    name_px = _fit(chain_label, fonts.black, 92, TEXT_W, -0.02)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.55, 1.45)}>'
        + _text(450, 1120, chain_label, name_px, WHITE, anchor="middle",
                extra=f' letter-spacing="{-0.02 * name_px:.2f}"')
        + "</g>"
    )
    label = text.fill(text.top_chain_orders, orders=orders)
    pill_px = _fit(label, fonts.black, 46, 660)
    pill_w = _text_width(label, fonts.black, pill_px) + 110
    pill_h = 100
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.65)}>'
        f'<rect x="{450 - pill_w / 2:.1f}" y="1180" width="{pill_w:.1f}" '
        f'height="{pill_h}" rx="{pill_h / 2}" fill="{ink}" '
        'stroke="rgba(255,226,154,0.45)" stroke-width="2" />'
        + _text(450, 1180 + pill_h / 2 + 16, label, pill_px, tint,
                anchor="middle")
        + "</g>"
    )
    body += [
        _shard(110, 560, 28, "rgba(255,255,255,0.5)", 8, 0.7),
        _shard(800, 1090, 24, "rgba(255,255,255,0.4)", -14, 1.5),
        _glint(140, 480, 20, 0.9, "#ffe29a"),
        _glint(785, 560, 22, 1.4, WHITE),
        _glint(145, 1020, 16, 2.0, WHITE),
        _glint(770, 995, 18, 1.1, "#ffe29a"),
        _markers(3),
    ]
    return _svg(width, height, body, _SHEEN_DEFS, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_5


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 5: crimson facets, glowing prism burst, floating gold diamonds
    and glints, the greeting and the new year in a gold gem."""
    ink = PALETTES["outro"][3]
    body = _mesh("outro")
    body += [_sheen(), _header(icons_dir, text, fonts)]
    for i, (x, y, r) in enumerate((
        (140, 300, 30), (770, 360, 38), (170, 1290, 24), (740, 1300, 30),
        (460, 240, 18),
    )):
        body.append(
            f'  <g class="in"{_anim("lp-spin-in", 0.6, 0.6 + i * 0.12)}>'
            f'<g{_loop("lp-drift", 3.6 + i * 0.4, 1.4 + i * 0.3)}>'
            + _diamond(x, y, r, GOLD) + "</g></g>"
        )
    body += [
        _shard(110, 760, 26, "rgba(255,255,255,0.45)", 18, 0.9),
        _shard(800, 820, 22, "rgba(255,255,255,0.35)", -10, 1.7),
        _glint(240, 440, 20, 0.8, "#ffe29a"),
        _glint(675, 470, 18, 1.5, WHITE),
        _glint(135, 1080, 18, 2.0, "#ffe29a"),
        _glint(775, 1065, 22, 1.2, WHITE),
        _glint(450, 420, 15, 2.5, "#ffe29a"),
    ]
    title = text.fill(text.outro_title)
    year = text.fill(text.next_year)
    wish = text.fill(text.outro_wish)
    title_px = _fit(title, fonts.black, 84, TEXT_W, -0.02)
    body += _centered([title], 620, title_px, WHITE, 0.7)

    gw, gh, gcy = 780, 340, 870
    year_px = _fit(year, fonts.black, 250, gw - 260, -0.03)
    body.append(_prism_burst(450, gcy, 165, 420, 12, 0.8))
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.8, 0.95)}>'
        + _gem(450, gcy, gw, gh, GOLD)
        + _text(450, gcy + 0.36 * year_px, year, year_px, ink,
                anchor="middle",
                extra=f' letter-spacing="{-0.03 * year_px:.2f}"')
        + "</g>"
    )
    wish_px = _fit(wish, fonts.semibold, 38, TEXT_W, min_size=28)
    wish_lines = _wrap(wish, fonts.semibold, wish_px, TEXT_W)[:2]
    body += _centered(wish_lines, 1130, wish_px, WHITE, 1.3, step=1.35,
                      weight=600)

    pw, ph = 250, 84
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.6)}>'
        f'<rect x="{450 - pw / 2}" y="1350" width="{pw}" height="{ph}" '
        f'rx="{ph / 2}" fill="{WHITE}" />'
        + _image_centered(icons_dir / "mwg_logo.png", 450, 1350 + ph / 2,
                          168)
        + "</g>"
    )
    body.append(_markers(4))
    return _svg(width, height, body, _SHEEN_DEFS,
                _css(fonts, (600, 900)))
