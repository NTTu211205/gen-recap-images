# The 5 recap slides as an original comic-book pop-art page: every slide is
# 2-4 slanted panels with thick black gutters, Ben-Day dot fields in primary
# colours, jagged "boom" starbursts behind the big numbers, speech balloons
# and caption boxes for the copy, and action lines. No 3D artwork.
#   image_1  cover: "Cùng MWG nhìn lại" in a balloon, the year on a red
#            burst, a "BẮT ĐẦU NÀO" balloon with an arrow
#   image_2  the order count on a burst, savings and total spend panels
#   image_3  "n/6" on a burst and one panel per chain: visited chains in
#            colour with a check burst, the others grey
#   image_4  the most bought chain's logo on a white card in an action
#            panel, a "#1" burst, its name and the order count balloon
#   image_5  fireworks bursts, the greeting balloon, the new year on a burst
#            and the wish caption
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

INK = "#111111"
RED = "#e63946"
YELLOW = "#ffd60a"
CYAN = "#00b4d8"
WHITE = "#ffffff"
GREY = "#e3e3e3"

# panel colour -> Ben-Day dot colour
DOTS = {
    RED: "#9d0208",
    YELLOW: "#f77f00",
    CYAN: "#0077b6",
    GREY: "#b5b5b5",
    WHITE: "#ffd60a",
}
DOT_IDS = {RED: "red", YELLOW: "yellow", CYAN: "cyan", GREY: "grey",
           WHITE: "white"}

SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
GUTTER = 18
EDGE = CANVAS_W - GUTTER  # right panel edge
BOTTOM = CANVAS_H - GUTTER

_EXTRA_CSS = """
  @keyframes cm-slam {
    0% { opacity: 0; transform: scale(1.18) rotate(-2.5deg); }
    62% { opacity: 1; transform: scale(0.97) rotate(0.6deg); }
    84% { opacity: 1; transform: scale(1.015) rotate(-0.2deg); }
    100% { opacity: 1; transform: none; }
  }
  @keyframes cm-pow {
    0% { opacity: 0; transform: scale(0.15) rotate(-25deg); }
    60% { opacity: 1; transform: scale(1.22) rotate(6deg); }
    82% { opacity: 1; transform: scale(0.95) rotate(-2deg); }
    100% { opacity: 1; transform: none; }
  }
  @keyframes cm-flicker {
    0%, 100% { opacity: 0.62; }
    50% { opacity: 0.24; }
  }
  @keyframes cm-wobble {
    0%, 100% { transform: rotate(-3deg) scale(1); }
    50% { transform: rotate(3deg) scale(1.055); }
  }
  @keyframes cm-shake {
    0%, 100% { transform: translateX(0); }
    25% { transform: translateX(-3px); }
    75% { transform: translateX(3px); }
  }
  @keyframes cm-slot {
    0%, 100% { opacity: 1; }
  }
  @keyframes cm-hold {
    0% { opacity: 0; }
    100% { opacity: 1; }
  }
"""


# ------------------------------------------------------------------ helpers


def _css(fonts: PosterFonts) -> str:
    return _font_face_css(fonts, (600, 900)) + _EXTRA_CSS


def _dot_defs(colors: Sequence[str]) -> str:
    """Ben-Day dot patterns (ids dots-<name>), staggered rows."""
    out = []
    for color in colors:
        dot = DOTS[color]
        opacity = 0.75 if color == WHITE else 0.5
        out.append(
            f'    <pattern id="dots-{DOT_IDS[color]}" width="24" height="24" '
            'patternUnits="userSpaceOnUse" patternTransform="rotate(20)">'
            f'<circle cx="6" cy="6" r="4.6" fill="{dot}" '
            f'opacity="{opacity}" />'
            f'<circle cx="18" cy="18" r="4.6" fill="{dot}" '
            f'opacity="{opacity}" /></pattern>'
        )
    return "\n".join(out)


def _pts(points: Sequence[tuple[float, float]]) -> str:
    return " ".join(f"{x:g} {y:g}" for x, y in points)


def _panel(pid: str, points: Sequence[tuple[float, float]], color: str,
           delay: float, content: Sequence[str] = (),
           dots: bool = True) -> list[str]:
    """Slanted panel: colour, dot field, clipped content, black border;
    slams in."""
    pts = _pts(points)
    return [
        f'  <clipPath id="clip-{pid}"><polygon points="{pts}" /></clipPath>',
        f'  <g class="in"{_anim("cm-slam", 0.45, delay)}>'
        f'<polygon points="{pts}" fill="{color}" />'
        + (f'<polygon points="{pts}" fill="url(#dots-{DOT_IDS[color]})" />'
           if dots else "")
        + f'<g clip-path="url(#clip-{pid})">' + "".join(content) + "</g>"
        + f'<polygon points="{pts}" fill="none" stroke="{INK}" '
        'stroke-width="7" stroke-linejoin="miter" />'
        "</g>",
    ]


def _speed_lines(cx: float, cy: float, start: float = 120,
                 step_deg: float = 7.5, delay: float = 0.8,
                 color: str = INK, width: float = 4) -> str:
    """Radial action lines from (cx, cy), flickering."""
    lines = []
    for i in range(int(360 / step_deg)):
        a = math.radians(i * step_deg)
        r0 = start + (i % 3) * 40
        x0, y0 = cx + math.cos(a) * r0, cy + math.sin(a) * r0
        x1, y1 = cx + math.cos(a) * 1400, cy + math.sin(a) * 1400
        lines.append(
            f'M{x0:.0f} {y0:.0f} L{x1:.0f} {y1:.0f}'
        )
    return (
        f'<g{_loop("cm-flicker", 0.6, delay, "steps(2)")}>'
        f'<path d="{" ".join(lines)}" stroke="{color}" '
        f'stroke-width="{width:g}" fill="none" /></g>'
    )


def _comic_star(cx: float, cy: float, r: float, fill: str,
                delay: float) -> str:
    """4-point comic pop spark."""
    pts = []
    for i in range(8):
        rr = r if i % 2 == 0 else r * 0.34
        a = math.radians(-90 + i * 45)
        pts.append(f"{cx + math.cos(a) * rr:.1f} {cy + math.sin(a) * rr:.1f}")
    return (
        f'<g class="in"{_anim("cm-pow", 0.45, delay)}>'
        f'<g class="in"{_loop("cm-wobble", 2.0, delay + 0.5)}>'
        f'<polygon points="{" ".join(pts)}" fill="{fill}" stroke="{INK}" '
        'stroke-width="4" stroke-linejoin="miter" /></g></g>'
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
    """One frame of a stepped count-up. The base opacity is 0 so a frame
    stays hidden outside its own window even where <img> SVGs keep a
    finished animation's fill (stacked numbers); only the final frame
    (cm-hold) keeps its end state."""
    fill = "forwards" if name == "cm-hold" else "none"
    return (
        f' style="opacity: 0; animation: {name} {dur:.2f}s steps(1, end) '
        f'{delay:.2f}s 1 {fill};"'
    )


def _count_up_outlined(x: float, y: float, target: int, fmt, size: float,
                       fill: str, delay: float, duration: float = 0.85,
                       anchor: str = "middle",
                       tracking: float = -0.02) -> str:
    """Comic outlined lettering counting up via pure-CSS steps(1, end)."""
    vals = _ease_out_values(target, 8)
    if len(vals) <= 1:
        return _outlined(x, y, fmt(target), size, fill, anchor=anchor,
                         tracking=tracking)
    parts: list[str] = []
    m = len(vals)
    times = [delay + duration * ((i / (m - 1)) ** 1.35) for i in range(m)]
    for i, val in enumerate(vals):
        node = _outlined(x, y, fmt(val), size, fill, anchor=anchor,
                         tracking=tracking)
        if i < m - 1:
            dur = max(0.04, times[i + 1] - times[i])
            parts.append(
                f'<g{_step_css("cm-slot", dur, times[i])}>{node}</g>'
            )
        else:
            parts.append(
                f'<g{_step_css("cm-hold", 0.01, times[i])}>{node}</g>'
            )
    return "".join(parts)


def _burst_points(cx: float, cy: float, r: float, spikes: int = 16,
                  inner: float = 0.72) -> str:
    pts = []
    for i in range(spikes * 2):
        rr = r if i % 2 == 0 else r * (inner + 0.06 * ((i // 2) % 3 - 1))
        a = math.radians(-90 + i * 180 / spikes)
        pts.append((cx + math.cos(a) * rr * 1.08, cy + math.sin(a) * rr))
    return " ".join(f"{x:.1f} {y:.1f}" for x, y in pts)


def _burst(cx: float, cy: float, r: float, fill: str, delay: float,
           spikes: int = 16, wobble: bool = True) -> str:
    """Jagged starburst with a black outline; pops, then wobbles."""
    shape = (
        f'<polygon points="{_burst_points(cx + 10, cy + 12, r, spikes)}" '
        f'fill="{INK}" />'
        f'<polygon points="{_burst_points(cx, cy, r, spikes)}" '
        f'fill="{fill}" stroke="{INK}" stroke-width="6" '
        'stroke-linejoin="miter" />'
    )
    if wobble:
        shape = f'<g class="in"{_loop("cm-wobble", 2.4, delay + 0.6)}>' \
            f"{shape}</g>"
    return f'<g class="in"{_anim("cm-pow", 0.5, delay)}>{shape}</g>'


def _outlined(x: float, y: float, value: str, size: float,
              fill: str = WHITE, anchor: str = "middle",
              stroke: float | None = None, tracking: float = -0.02) -> str:
    """Comic lettering: Black weight with a thick black outline."""
    width = stroke if stroke is not None else max(6.0, size * 0.09)
    return _text(
        x, y, value, size, fill, anchor=anchor,
        extra=(f' letter-spacing="{tracking * size:.2f}" stroke="{INK}" '
               f'stroke-width="{width:.1f}" paint-order="stroke" '
               'stroke-linejoin="round"'),
    )


def _caption(x: float, y: float, value: str, size: float, fonts: PosterFonts,
             fill: str = YELLOW, rotation: float = -2,
             weight: int = 900, pad: float = 26) -> str:
    """Rectangular caption box (top-left at x, y) with the copy."""
    font = fonts.black if weight == 900 else fonts.semibold
    w = _text_width(value, font, size) + 2 * pad
    h = size * 1.55
    return (
        f'<g transform="rotate({rotation} {x + w / 2:.1f} {y + h / 2:.1f})">'
        f'<rect x="{x + 7:.1f}" y="{y + 7:.1f}" width="{w:.1f}" '
        f'height="{h:.1f}" fill="{INK}" />'
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
        f'fill="{fill}" stroke="{INK}" stroke-width="5" />'
        + _text(x + pad, y + h / 2 + size * 0.36, value, size, INK, weight)
        + "</g>"
    )


def _balloon(cx: float, cy: float, rx: float, ry: float,
             tail: tuple[float, float], lines: Sequence[str], size: float,
             delay: float, color: str = INK) -> str:
    """White speech balloon with a tail pointing at `tail`."""
    tx, ty = tail
    # tail base on the balloon, a little either side of the direction
    ang = math.atan2(ty - cy, tx - cx)
    b1 = (cx + math.cos(ang - 0.22) * rx * 0.8,
          cy + math.sin(ang - 0.22) * ry * 0.8)
    b2 = (cx + math.cos(ang + 0.22) * rx * 0.8,
          cy + math.sin(ang + 0.22) * ry * 0.8)
    tail_pts = f"{b1[0]:.1f} {b1[1]:.1f} {tx} {ty} {b2[0]:.1f} {b2[1]:.1f}"
    texts = "".join(
        _text(cx, cy + size * 0.36 + (i - (len(lines) - 1) / 2) * size * 1.08,
              line, size, color, anchor="middle",
              extra=f' letter-spacing="{-0.015 * size:.2f}"')
        for i, line in enumerate(lines)
    )
    return (
        f'<g class="in"{_anim("rc-pop", 0.5, delay)}>'
        f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{WHITE}" '
        f'stroke="{INK}" stroke-width="6" />'
        f'<polygon points="{tail_pts}" fill="{WHITE}" stroke="{INK}" '
        'stroke-width="6" stroke-linejoin="round" />'
        f'<ellipse cx="{cx}" cy="{cy}" rx="{rx - 3}" ry="{ry - 3}" '
        f'fill="{WHITE}" />'
        + texts + "</g>"
    )


def _header(icons_dir: Path, text: SlideText, index: int,
            fonts: PosterFonts, delay: float = 0.15) -> str:
    """MWG logo box (top left) and the issue caption (top right)."""
    label = f"RECAP {text.fill(text.year)} · SỐ {index + 1:02d}"
    label_w = _text_width(label, fonts.black, 24) + 44
    return (
        f'<g class="in"{_anim("rc-drop", 0.45, delay)}>'
        '<rect x="52" y="52" width="196" height="76" fill="#111111" />'
        '<rect x="44" y="44" width="196" height="76" fill="#ffffff" '
        'stroke="#111111" stroke-width="5" />'
        + _image_centered(icons_dir / "mwg_logo.png", 142, 82, 150)
        + _caption(EDGE - 34 - label_w, 52, label, 24, fonts, YELLOW, 2,
                   pad=22)
        + "</g>"
    )


def _arrow(x: float, y: float, length: float, color: str = INK) -> str:
    return (
        f'<path d="M{x} {y} h{length} m-26 -24 l26 24 l-26 24" fill="none" '
        f'stroke="{color}" stroke-width="12" stroke-linecap="round" '
        'stroke-linejoin="round" />'
    )


def _page(body: list[str], defs: str, width: int, height: int,
          fonts: PosterFonts) -> str:
    return _svg(width, height,
                [f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
                 f'fill="{INK}" />'] + body,
                defs, _css(fonts))


# ------------------------------------------------------------- image_1


def build_cover_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 1: title balloon over action lines, the year on a red burst,
    the start balloon."""
    lines = text.lines(text.cover_title)[:2]
    title_px = min(_fit(line, fonts.black, 82, 560) for line in lines)
    year = text.fill(text.year)
    year_px = _fit(year, fonts.black, 250, 640, -0.03)
    label = text.fill(text.cover_ribbon)
    label_px = _fit(label, fonts.black, 52, 520)
    label_w = _text_width(label, fonts.black, label_px)

    body: list[str] = []
    body += _panel("p1", ((GUTTER, GUTTER), (EDGE, GUTTER), (EDGE, 560),
                          (GUTTER, 640)), CYAN, 0.0, [
        _speed_lines(450, 360, 260, delay=0.6),
        _header(icons_dir, text, 0, fonts),
        _balloon(450, 360, 360, 150, (210, 560), lines, title_px, 0.35),
    ])
    body += _panel("p2", ((GUTTER, 660), (EDGE, 580), (EDGE, 1240),
                          (GUTTER, 1300)), YELLOW, 0.25, [
        _speed_lines(450, 935, 310, step_deg=12, delay=0.7,
                     color=WHITE, width=5),
        _burst(450, 935, 365, WHITE, 0.48, spikes=18),
        _burst(450, 935, 330, RED, 0.55, spikes=18),
        _comic_star(120, 760, 32, CYAN, 0.8),
        _comic_star(790, 1140, 36, WHITE, 0.95),
        f'<g class="in"{_anim("rc-pop", 0.55, 0.8)}>'
        + _outlined(450, 935 + 0.36 * year_px, year, year_px, WHITE,
                    tracking=-0.03)
        + "</g>",
    ])
    btn = (
        f'<g class="in"{_anim("rc-rise", 0.5, 1.2)}>'
        f'<g{_loop("cm-shake", 0.5, 2.0, "linear")}>'
        f'<rect x="{450 - (label_w + 190) / 2 + 9:.1f}" y="1366" '
        f'width="{label_w + 190:.1f}" height="124" rx="62" fill="{INK}" />'
        f'<rect x="{450 - (label_w + 190) / 2:.1f}" y="1356" '
        f'width="{label_w + 190:.1f}" height="124" rx="62" fill="{WHITE}" '
        f'stroke="{INK}" stroke-width="6" />'
        + _text(450 - 45, 1418 + label_px * 0.36, label, label_px, INK,
                anchor="middle")
        + _arrow(450 + label_w / 2 - 20, 1418, 70)
        + "</g></g>"
    )
    body += _panel("p3", ((GUTTER, 1320), (EDGE, 1260), (EDGE, BOTTOM),
                          (GUTTER, BOTTOM)), RED, 0.45, [btn])
    defs = _dot_defs((CYAN, YELLOW, RED))
    return _page(body, defs, width, height, fonts)


# ------------------------------------------------------------- image_2


def _amount_panel(label: str, raw_value: int, color: str, fonts: PosterFonts,
                  top: float, delay: float, glyph: str) -> list[str]:
    value = format_money(raw_value)
    value_px = _fit(value, fonts.black, 104, 590, -0.02)
    return [
        _caption(60, top, label, 30, fonts, WHITE, -2),
        _burst(780, top + 70, 74, YELLOW if color != YELLOW else RED,
               delay + 0.15, spikes=12, wobble=True),
        _text(780, top + 70 + 22, glyph, 62, INK, anchor="middle"),
        _comic_star(680, top + 28, 22, WHITE, delay + 0.35),
        f'<g class="in"{_anim("rc-left", 0.5, delay + 0.25)}>'
        + _count_up_outlined(70, top + 120 + 0.75 * value_px, raw_value,
                             format_money, value_px, WHITE, delay + 0.3,
                             0.75, anchor="start")
        + "</g>",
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
    """Slide 2: the order count on a cyan burst, savings and total spend
    in their own panels."""
    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    count = format_count(data.order_count)
    count_px = _fit(count, fonts.black, 230, 600, -0.03)

    body: list[str] = []
    body += _panel("p1", ((GUTTER, GUTTER), (EDGE, GUTTER), (EDGE, 760),
                          (GUTTER, 820)), YELLOW, 0.0, [
        _speed_lines(450, 480, 260, step_deg=11.25, delay=0.5,
                     color=WHITE, width=4),
        _header(icons_dir, text, 1, fonts),
        _caption(60, 168, title, 40, fonts, WHITE, -3),
        _burst(450, 480, 286, WHITE, 0.35, spikes=18),
        _burst(450, 480, 260, CYAN, 0.42, spikes=18),
        _comic_star(135, 420, 28, RED, 0.65),
        _comic_star(770, 560, 30, WHITE, 0.75),
        f'<g class="in"{_anim("rc-pop", 0.55, 0.55)}>'
        + _count_up_outlined(450, 480 + 0.36 * count_px, data.order_count,
                             format_count, count_px, WHITE, 0.6, 0.85,
                             tracking=-0.03)
        + "</g>",
        f'<g class="in"{_anim("rc-rise", 0.45, 0.85)}>'
        + _caption(450 - (_text_width(subtitle, fonts.black, 40) + 52) / 2,
                   660, subtitle, 40, fonts, WHITE, 2)
        + "</g>",
    ])
    body += _panel("p2", ((GUTTER, 840), (EDGE, 780), (EDGE, 1180),
                          (GUTTER, 1210)), CYAN, 0.3, _amount_panel(
        text.fill(text.savings_label), data.savings, CYAN,
        fonts, 850, 0.6, "%"))
    body += _panel("p3", ((GUTTER, 1230), (EDGE, 1200), (EDGE, BOTTOM),
                          (GUTTER, BOTTOM)), RED, 0.5, _amount_panel(
        text.fill(text.spend_label), data.total_spend, RED,
        fonts, 1250, 0.8, "đ"))
    defs = _dot_defs((YELLOW, CYAN, RED))
    return _page(body, defs, width, height, fonts)


# ------------------------------------------------------------- image_3


def _check_burst(cx: float, cy: float, delay: float) -> str:
    return (
        _burst(cx, cy, 44, YELLOW, delay, spikes=10, wobble=False)
        + f'<g class="in"{_anim("cm-pow", 0.38, delay + 0.08)}>'
        f'<path d="M{cx - 16} {cy + 1} l11 11 l22 -24" fill="none" '
        f'stroke="{INK}" stroke-width="8" stroke-linecap="round" '
        'stroke-linejoin="round" stroke-dasharray="56" '
        f'stroke-dashoffset="56"{_anim("rc-draw", 0.32, delay + 0.14)} />'
        "</g>"
    )


def _stepped_ratio(x: float, y: float, total: int,
                   hit_times: Sequence[float], base_delay: float) -> str:
    n = len(hit_times)
    if n == 0:
        return _outlined(x, y, f"0/{total}", 96, WHITE, tracking=-0.03)
    times = [base_delay] + list(hit_times)
    parts: list[str] = []
    for k in range(n + 1):
        node = _outlined(x, y, f"{k}/{total}", 96, WHITE, tracking=-0.03)
        if k < n:
            dur = max(0.05, times[k + 1] - times[k])
            parts.append(
                f'<g{_step_css("cm-slot", dur, times[k])}>{node}</g>'
            )
        else:
            parts.append(
                f'<g{_step_css("cm-hold", 0.01, times[k])}>{node}</g>'
            )
    return "".join(parts)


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
    """Slide 3: the title and "n/6" on a burst, then one panel per chain:
    visited ones white with a check burst, the others grey."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    lines = text.lines(text.network_title)[:2]
    title_px = min(_fit(line, fonts.black, 50, 440) for line in lines)

    head = [_header(icons_dir, text, 2, fonts)]
    for i, line in enumerate(lines):
        head.append(
            f'<g class="in"{_anim("rc-left", 0.45, 0.3 + i * 0.1)}>'
            + _caption(52, 176 + i * (title_px * 1.55 + 18), line, title_px,
                       fonts, YELLOW if i == 0 else WHITE, -2 + i * 2)
            + "</g>"
        )
    hit_times = [
        0.95 + i * 0.14 for i, c in enumerate(CHAINS) if c in visited_set
    ]
    head.append(_burst(676, 330, 178, YELLOW, 0.5, spikes=16))
    head.append(
        f'<g class="in"{_anim("rc-pop", 0.5, 0.6)}>'
        + _stepped_ratio(676, 330 + (10 if unit else 34), len(CHAINS),
                         hit_times, 0.6)
        + "</g>"
    )
    if unit:
        unit_px = _fit(unit, fonts.black, 32, 230)
        head.append(
            f'<g class="in"{_anim("rc-pop", 0.5, 0.8)}>'
            + _text(676, 396, unit, unit_px, INK, anchor="middle")
            + "</g>"
        )
    body: list[str] = []
    body += _panel("p0", ((GUTTER, GUTTER), (EDGE, GUTTER), (EDGE, 520),
                          (GUTTER, 548)), RED, 0.0, head)

    defs = [_dot_defs((RED, WHITE, GREY)),
            '    <filter id="grey"><feColorMatrix type="matrix" values="'
            '.2 .5 .1 0 0  .2 .5 .1 0 0  .2 .5 .1 0 0  0 0 0 1 0" />'
            "</filter>"]
    col_w = (CANVAS_W - 3 * GUTTER) / 2
    top = 566
    row_h = (BOTTOM - top - 2 * GUTTER) / 3
    for i, chain in enumerate(CHAINS):
        lit = chain in visited_set
        col, row = i % 2, i // 2
        x0 = GUTTER + col * (col_w + GUTTER)
        y0 = top + row * (row_h + GUTTER)
        x1, y1 = x0 + col_w, y0 + row_h
        slant = 10 if (col + row) % 2 == 0 else -10
        pts = ((x0, y0 + max(0, slant)), (x1, y0 + max(0, -slant)),
               (x1, y1), (x0, y1))
        logo = brands_dir / f"{chain}.png"
        ratio = _image_ratio(str(logo))
        logo_w = min(col_w - 90, 110 / ratio)
        cx, cy = x0 + col_w / 2, y0 + row_h / 2 + 6
        state = "lit" if lit else "dim"
        if lit:
            content = [
                f'<rect x="{cx - logo_w / 2 - 11:.1f}" '
                f'y="{cy - logo_w * ratio / 2 - 11:.1f}" '
                f'width="{logo_w + 36:.1f}" '
                f'height="{logo_w * ratio + 36:.1f}" rx="10" '
                f'fill="{INK}" />',
                f'<rect x="{cx - logo_w / 2 - 18:.1f}" '
                f'y="{cy - logo_w * ratio / 2 - 18:.1f}" '
                f'width="{logo_w + 36:.1f}" '
                f'height="{logo_w * ratio + 36:.1f}" rx="10" '
                f'fill="{WHITE}" stroke="{INK}" stroke-width="5" />',
                _image_centered(logo, cx, cy, logo_w),
                _check_burst(x1 - 58, y0 + 62, 0.95 + i * 0.14),
            ]
            color = WHITE
        else:
            content = [_image_centered(
                logo, cx, cy, logo_w, ' filter="url(#grey)" opacity="0.4"')]
            color = GREY
        panel = _panel(f"c{i}", pts, color, 0.45 + i * 0.14, content)
        # tag the panel group with the station class
        panel[1] = panel[1].replace(
            '<g class="in"', f'<g class="in station {state}-{chain}"', 1)
        body += panel
    return _page(body, "\n".join(defs), width, height, fonts)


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
    """Slide 4: title captions, the logo card in an action panel with a
    "#1" burst, the chain name and the orders balloon."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    lines = _wrap(text.fill(text.top_chain_title), fonts.black, 46, 700)[:2]

    head = [_header(icons_dir, text, 3, fonts)]
    for i, line in enumerate(lines):
        head.append(
            f'<g class="in"{_anim("rc-left", 0.45, 0.3 + i * 0.1)}>'
            + _caption(52, 178 + i * 90, line, 46, fonts,
                       WHITE if i == 0 else YELLOW, -2 + i * 2.5)
            + "</g>"
        )
    body: list[str] = []
    body += _panel("p1", ((GUTTER, GUTTER), (EDGE, GUTTER), (EDGE, 420),
                          (GUTTER, 470)), YELLOW, 0.0, head)

    logo = brands_dir / f"{chain}.png"
    ratio = _image_ratio(str(logo))
    w, h = 560, 260
    logo_w = min(w - 100, (h - 90) / ratio)
    card = (
        '<g transform="translate(450 790) rotate(-4)">'
        f'<g class="in"{_anim("rc-pop", 0.6, 0.6)}>'
        f'<g{_loop("rc-float", 3.0, 1.3)}>'
        f'<rect x="{-w / 2 + 16}" y="{-h / 2 + 18}" width="{w}" '
        f'height="{h}" fill="{INK}" />'
        f'<rect x="{-w / 2}" y="{-h / 2}" width="{w}" height="{h}" '
        f'fill="{WHITE}" stroke="{INK}" stroke-width="7" />'
        + _image_centered(logo, 0, 0, logo_w)
        + "</g></g></g>"
    )
    badge = (
        _burst(700, 600, 114, YELLOW, 0.94, spikes=14)
        + _burst(700, 600, 98, RED, 1.0, spikes=14)
        + _comic_star(140, 600, 34, YELLOW, 0.9)
        + _comic_star(760, 990, 30, WHITE, 1.1)
        + f'<g class="in"{_anim("cm-pow", 0.45, 1.15)}>'
        + _outlined(700, 600 + 26, "#1", 76, YELLOW)
        + "</g>"
    )
    body += _panel("p2", ((GUTTER, 490), (EDGE, 440), (EDGE, 1120),
                          (GUTTER, 1160)), CYAN, 0.25, [
        _speed_lines(450, 790, 260, step_deg=11.25, delay=0.7,
                     color=WHITE, width=5),
        _speed_lines(450, 790, 300, delay=0.9),
        card, badge,
    ])

    name_px = _fit(chain_label, fonts.black, 96, 780, -0.02)
    label = text.fill(text.top_chain_orders, orders=orders)
    label_px = _fit(label, fonts.black, 50, 520)
    rx = _text_width(label, fonts.black, label_px) / 2 + 80
    body += _panel("p3", ((GUTTER, 1180), (EDGE, 1140), (EDGE, BOTTOM),
                          (GUTTER, BOTTOM)), RED, 0.45, [
        f'<g class="in"{_anim("rc-rise", 0.5, 1.3)}>'
        + _outlined(450, 1265 + 0.36 * name_px, chain_label, name_px, WHITE)
        + "</g>",
        _balloon(450, 1460, rx, 70, (300, 1350), [label], label_px, 1.55),
    ])
    defs = _dot_defs((YELLOW, CYAN, RED))
    return _page(body, defs, width, height, fonts)


# ------------------------------------------------------------- image_5


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 5: fireworks bursts and the greeting balloon, the new year on
    a cyan burst, the wish caption and the MWG logo."""
    title = text.fill(text.outro_title)
    year = text.fill(text.next_year)
    wish = text.fill(text.outro_wish)
    title_px = _fit(title, fonts.black, 66, 640)
    year_px = _fit(year, fonts.black, 250, 640, -0.03)
    wish_px = _fit(wish, fonts.black, 34, 740, min_size=24)

    body: list[str] = []
    body += _panel("p1", ((GUTTER, GUTTER), (EDGE, GUTTER), (EDGE, 640),
                          (GUTTER, 700)), RED, 0.0, [
        _speed_lines(450, 430, 220, delay=0.7),
        _header(icons_dir, text, 4, fonts),
        _burst(140, 250, 64, YELLOW, 0.5, spikes=12),
        _burst(780, 560, 58, CYAN, 0.68, spikes=12),
        _burst(800, 250, 42, WHITE, 0.85, spikes=10),
        _comic_star(120, 560, 30, WHITE, 0.78),
        _comic_star(740, 180, 26, YELLOW, 0.95),
        _balloon(450, 410, 380, 130, (640, 620), [title], title_px, 0.4),
    ])
    body += _panel("p2", ((GUTTER, 720), (EDGE, 660), (EDGE, 1220),
                          (GUTTER, 1260)), YELLOW, 0.25, [
        _speed_lines(450, 960, 290, step_deg=12, delay=0.65,
                     color=WHITE, width=5),
        _burst(450, 960, 332, RED, 0.48, spikes=20),
        _burst(450, 960, 300, CYAN, 0.55, spikes=20),
        _burst(118, 820, 46, WHITE, 0.85, spikes=10),
        _burst(790, 1110, 48, RED, 0.95, spikes=10),
        _comic_star(780, 780, 30, WHITE, 1.05),
        f'<g class="in"{_anim("rc-pop", 0.55, 0.8)}>'
        + _outlined(450, 960 + 0.36 * year_px, year, year_px, WHITE,
                    tracking=-0.03)
        + "</g>",
    ])
    body += _panel("p3", ((GUTTER, 1280), (EDGE, 1240), (EDGE, BOTTOM),
                          (GUTTER, BOTTOM)), CYAN, 0.45, [
        f'<g class="in"{_anim("rc-rise", 0.5, 1.2)}>'
        + _caption(450 - (_text_width(wish, fonts.black, wish_px) + 48) / 2,
                   1310, wish, wish_px, fonts, WHITE, -1.5, pad=24)
        + "</g>",
        f'<g class="in"{_anim("rc-pop", 0.5, 1.45)}>'
        '<rect x="358" y="1438" width="200" height="84" fill="#111111" />'
        '<rect x="350" y="1430" width="200" height="84" fill="#ffffff" '
        'stroke="#111111" stroke-width="5" />'
        + _image_centered(icons_dir / "mwg_logo.png", 450, 1472, 156)
        + "</g>",
    ])
    defs = _dot_defs((RED, YELLOW, CYAN, WHITE))
    return _page(body, defs, width, height, fonts)
