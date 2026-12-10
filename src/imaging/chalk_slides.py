# The 5 recap slides on a classroom chalkboard: dark green board in a
# wooden frame with a chalk tray, faint eraser smudges, chalk-white and
# pastel chalk line art (roughened strokes that draw themselves), hand-drawn
# underlines, loops around numbers, arrows and a checklist of the chains.
# Logos sit on small white paper notes taped to the board. No 3D artwork.
#   image_1  cover: "Cùng MWG nhìn lại", the year circled, a start box
#   image_2  the order count circled, savings and total spend as a sum
#   image_3  "n/6 chuỗi MWG" and a 6-row checklist of chain notes
#   image_4  the most bought chain: crown, logo note, "#1", name, orders
#   image_5  chalk fireworks and blossoms, the greeting and the new year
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

BOARD = "#23362b"
WOOD = "#8b5a2b"
WOOD_DARK = "#6b4421"
CHALK = "#f4f1e8"
YELLOW = "#f9e79f"
PINK = "#f5b7b1"
BLUE = "#aed6f1"
GREEN = "#abebc6"
PAPER = "#fdfbf5"
TAPE = "rgba(249,231,159,0.7)"
DIM = "rgba(244,241,232,0.4)"

SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
TEXT_W = 760

# image_3 checklist rows
ROW_TOP, ROW_STEP = 590, 138
BOX_X, NOTE_X, NOTE_W, NOTE_H = 118, 210, 320, 104

_EXTRA_CSS = """
  .ch { opacity: 0.95; }
  @keyframes ch-erase {
    0%, 100% { transform: translateX(0); }
    50% { transform: translateX(60px); }
  }
  @keyframes ch-wiggle {
    0%, 100% { transform: rotate(-3deg); }
    50% { transform: rotate(3deg); }
  }
  @keyframes ch-twinkle {
    0%, 100% { opacity: 0.25; transform: scale(0.8); }
    50% { opacity: 0.95; transform: scale(1.18); }
  }
  @keyframes ch-slot {
    0%, 100% { opacity: 0; }
    0.5%, 99.5% { opacity: 1; }
  }
  @keyframes ch-hold {
    0% { opacity: 0; }
    100% { opacity: 1; }
  }
"""

# Roughened chalk strokes (canvas units, so straight lines keep the
# filter region).
_CHALK_FILTER = (
    '    <radialGradient id="board-vig" cx="50%" cy="44%" r="70%">'
    '<stop offset="0%" stop-color="#2e4739" stop-opacity="0.45" />'
    '<stop offset="100%" stop-color="#131f18" stop-opacity="0.55" />'
    "</radialGradient>\n"
    '    <filter id="chalk" filterUnits="userSpaceOnUse" x="0" y="0" '
    f'width="{CANVAS_W}" height="{CANVAS_H}">'
    '<feTurbulence type="fractalNoise" baseFrequency="0.8" numOctaves="1" '
    'seed="3" result="n" />'
    '<feDisplacementMap in="SourceGraphic" in2="n" scale="3.5" '
    'xChannelSelector="R" yChannelSelector="G" /></filter>\n'
    '    <filter id="grey"><feColorMatrix type="matrix" values="'
    '.2 .5 .1 0 0  .2 .5 .1 0 0  .2 .5 .1 0 0  0 0 0 1 0" /></filter>'
)


# ------------------------------------------------------------------ helpers


def _css(fonts: PosterFonts, weights: tuple[int, ...]) -> str:
    return _font_face_css(fonts, weights) + _EXTRA_CSS


def _stroke(d: str, color: str, width: float, delay: float,
            duration: float = 0.6, fill: str = "none") -> str:
    """Chalk line that draws itself."""
    return (
        f'  <path d="{d}" fill="{fill}" stroke="{color}" '
        f'stroke-width="{width:g}" stroke-linecap="round" '
        'stroke-linejoin="round" filter="url(#chalk)" pathLength="100" '
        'stroke-dasharray="100" stroke-dashoffset="100"'
        f'{_anim("rc-draw", duration, delay, "ease-out")} />'
    )


def _loop_path(cx: float, cy: float, rx: float, ry: float,
               turn: float = 1.12) -> str:
    """Hand-drawn loop around (cx, cy): a bit more than one turn with a
    slight wobble, so the ends overlap like chalk."""
    pts = []
    steps = 40
    for i in range(steps + 1):
        a = math.radians(-120 + 360 * turn * i / steps)
        wobble = 1 + 0.035 * math.sin(i * 1.7) + 0.04 * i / steps
        pts.append((cx + rx * wobble * math.cos(a),
                    cy + ry * wobble * math.sin(a)))
    return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)


def _wavy(x0: float, x1: float, y: float, amp: float = 6) -> str:
    """Wavy underline."""
    pts = []
    n = max(4, int((x1 - x0) / 30))
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        pts.append(f"{x:.1f} {y + (amp if i % 2 else -amp):.1f}")
    return "M" + " L".join(pts)


def _rough_box(x: float, y: float, w: float, h: float) -> str:
    """Rectangle drawn in one go with overshooting corners."""
    return (
        f"M{x - 6} {y + 2} L{x + w + 8} {y - 3} L{x + w + 3} {y + h + 6} "
        f"L{x - 4} {y + h + 2} L{x + 2} {y - 8}"
    )


def _star(cx: float, cy: float, r: float) -> str:
    pts = []
    for i in range(11):
        rad = r if i % 2 == 0 else r * 0.45
        a = math.radians(-90 + i * 36)
        pts.append(f"{cx + rad * math.cos(a):.1f} "
                   f"{cy + rad * math.sin(a):.1f}")
    return "M" + " L".join(pts)


def _arrow(x0: float, y0: float, x1: float, y1: float, bend: float) -> str:
    """Curved arrow from (x0, y0) to (x1, y1) with a head."""
    mx, my = (x0 + x1) / 2 + bend, (y0 + y1) / 2
    ang = math.atan2(y1 - my, x1 - mx)
    head = []
    for side in (-1, 1):
        a = ang + math.pi + side * 0.5
        head.append(f"M{x1:.1f} {y1:.1f} L{x1 + 26 * math.cos(a):.1f} "
                    f"{y1 + 26 * math.sin(a):.1f}")
    return f"M{x0} {y0} Q{mx:.1f} {my:.1f} {x1} {y1} " + " ".join(head)


def _dust_stars(items: Sequence[tuple[float, float, float, str]],
                delay: float = 0.6) -> list[str]:
    """Soft chalk-dust sparkle stars twinkling on the board."""
    out = []
    for i, (cx, cy, r, color) in enumerate(items):
        d = (
            f"M{cx - r} {cy} Q{cx} {cy} {cx} {cy - r} "
            f"Q{cx} {cy} {cx + r} {cy} Q{cx} {cy} {cx} {cy + r} "
            f"Q{cx} {cy} {cx - r} {cy} Z"
        )
        dur = 2.4 + (i % 3) * 0.5
        out.append(
            f'  <g class="in"{_loop("ch-twinkle", dur, delay + i * 0.25)}>'
            f'<path d="{d}" fill="{color}" opacity="0.85" /></g>'
        )
    return out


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
    return (
        f' style="animation: {name} {dur:.2f}s steps(1, end) '
        f'{delay:.2f}s 1 both;"'
    )


def _count_up_write(x: float, y: float, target: int, fmt, size: float,
                    color: str, delay: float, duration: float = 0.85,
                    anchor: str = "middle", tracking: float = 0.0) -> str:
    """Chalk number counting up via pure-CSS steps(1, end)."""
    vals = _ease_out_values(target, 8)
    extra = f' letter-spacing="{tracking:.2f}"' if tracking else ""
    if len(vals) <= 1:
        return _write(x, y, fmt(target), size, color, delay,
                      anchor=anchor, tracking=tracking)
    parts: list[str] = []
    m = len(vals)
    times = [delay + duration * ((i / (m - 1)) ** 1.35) for i in range(m)]
    for i, val in enumerate(vals):
        node = _text(x, y, fmt(val), size, color, 900, anchor, extra)
        if i < m - 1:
            dur = max(0.04, times[i + 1] - times[i])
            parts.append(
                f'<g{_step_css("ch-slot", dur, times[i])}>{node}</g>'
            )
        else:
            parts.append(
                f'<g{_step_css("ch-hold", 0.01, times[i])}>{node}</g>'
            )
    return (f'  <g class="in ch"{_anim("rc-rise", 0.5, delay)}>'
            + "".join(parts) + "</g>")


def _board(index: int, icons_dir: Path, text: SlideText) -> list[str]:
    """Board, smudges, frame, chalk tray, the taped MWG note and the
    page label."""
    body = [
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" fill="{BOARD}" />',
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
        'fill="url(#board-vig)" />',
        '  <ellipse cx="260" cy="420" rx="300" ry="120" '
        'fill="rgba(255,255,255,0.045)" />',
        '  <ellipse cx="700" cy="1120" rx="260" ry="140" '
        'fill="rgba(255,255,255,0.04)" />',
        f'  <g{_loop("ch-erase", 7, 0)}><ellipse cx="560" cy="300" '
        'rx="180" ry="60" fill="rgba(255,255,255,0.035)" /></g>',
        f'  <rect x="14" y="14" width="{CANVAS_W - 28}" '
        f'height="{CANVAS_H - 28}" rx="12" fill="none" stroke="{WOOD}" '
        'stroke-width="28" />',
        f'  <rect x="29" y="29" width="{CANVAS_W - 58}" '
        f'height="{CANVAS_H - 58}" rx="4" fill="none" '
        f'stroke="{WOOD_DARK}" stroke-width="3" />',
        f'  <rect x="40" y="1528" width="820" height="26" rx="6" '
        f'fill="{WOOD_DARK}" />',
        f'  <rect x="140" y="1512" width="74" height="16" rx="7" '
        f'fill="{CHALK}" />',
        f'  <rect x="236" y="1514" width="52" height="14" rx="6" '
        f'fill="{YELLOW}" />',
        '  <rect x="610" y="1508" width="130" height="20" rx="5" '
        'fill="#c9b79c" /><rect x="610" y="1508" width="130" height="8" '
        'rx="4" fill="#5a4a3a" />',
    ]
    # taped MWG note (top left)
    x, y, w, h = 66, 66, 210, 84
    body.append(
        f'  <g transform="rotate(-3 {x + w / 2} {y + h / 2})">'
        f'<g class="in"{_anim("rc-drop", 0.5, 0.1)}>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" '
        f'fill="{PAPER}" />'
        + _image_centered(icons_dir / "mwg_logo.png", x + w / 2, y + h / 2,
                          156)
        + f'<rect x="{x + w / 2 - 40}" y="{y - 12}" width="80" height="24" '
        f'fill="{TAPE}" transform="rotate(4 {x + w / 2} {y})" />'
        "</g></g>"
    )
    label = f"Recap {text.fill(text.year)} · {index + 1}/{SLIDE_COUNT}"
    body.append(
        f'  <g class="ch"{_anim("rc-fade", 0.5, 0.2, "linear")}>'
        + _text(CANVAS_W - 66, 120, label, 28, CHALK, 600, "end")
        + "</g>"
    )
    return body


def _write(x: float, y: float, value: str, size: float, color: str,
           delay: float, weight: int = 900, anchor: str = "middle",
           tracking: float = 0.0) -> str:
    """Chalk text writing in."""
    extra = f' letter-spacing="{tracking:.2f}"' if tracking else ""
    return (
        f'  <g class="in ch"{_anim("rc-rise", 0.5, delay)}>'
        + _text(x, y, value, size, color, weight, anchor, extra)
        + "</g>"
    )


def _note(cx: float, cy: float, w: float, h: float, rot: float,
          logo: Path, delay: float, dim: bool = False,
          cls: str = "in") -> str:
    """White paper note with tape holding a logo."""
    ratio = _image_ratio(str(logo))
    logo_w = min(w - 50, (h - 34) / ratio)
    extra = ' filter="url(#grey)" opacity="0.45"' if dim else ""
    paper = "rgba(253,251,245,0.35)" if dim else PAPER
    return (
        f'  <g transform="rotate({rot} {cx} {cy})">'
        f'<g class="{cls}"{_anim("rc-pop", 0.45, delay)}>'
        f'<rect x="{cx - w / 2 + 6}" y="{cy - h / 2 + 8}" width="{w}" '
        f'height="{h}" rx="4" fill="rgba(0,0,0,0.22)" />'
        f'<rect x="{cx - w / 2}" y="{cy - h / 2}" width="{w}" height="{h}" '
        f'rx="4" fill="{paper}" />'
        + _image_centered(logo, cx, cy, logo_w, extra)
        + f'<rect x="{cx - 36}" y="{cy - h / 2 - 11}" width="72" '
        f'height="22" fill="{TAPE}" />'
        "</g></g>"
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
    """Slide 1: the title in chalk, the year circled in pink, doodles and
    a chalk box around the start label."""
    body = _board(0, icons_dir, text)
    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.black, 96, TEXT_W) for line in lines)
    for i, line in enumerate(lines):
        body.append(_write(450, 410 + i * size * 1.1, line, size, CHALK,
                           0.3 + i * 0.15))
    body.append(_stroke(_wavy(250, 650, 410 + size * 1.1 + 40), YELLOW, 6,
                        0.8))
    year = text.fill(text.year)
    year_px = _fit(year, fonts.black, 260, TEXT_W - 140, -0.03)
    year_y = 880
    body.append(_write(450, year_y, year, year_px, YELLOW, 1.0,
                       tracking=-0.03 * year_px))
    body.append(_stroke(
        _loop_path(450, year_y - 0.36 * year_px, 330, 0.5 * year_px + 36),
        PINK, 7, 1.3, 1.0,
    ))
    body += [
        _stroke(_star(140, 560, 34), YELLOW, 5, 1.6),
        _stroke(_star(770, 1000, 26), BLUE, 5, 1.8),
        _stroke(_star(790, 330, 20), PINK, 4, 1.9),
        _stroke(_arrow(250, 1030, 330, 1160, -60), GREEN, 6, 2.0),
    ]
    body += _dust_stars((
        (110, 320, 10, CHALK), (810, 620, 12, YELLOW),
        (130, 960, 11, PINK), (780, 1280, 10, GREEN),
        (220, 1340, 9, BLUE),
    ), 1.0)
    label = text.fill(text.cover_ribbon)
    label_px = _fit(label, fonts.black, 46, 520)
    lw = _text_width(label, fonts.black, label_px, 2)
    bx, by, bw, bh = 450 - (lw + 120) / 2, 1150, lw + 120, 120
    body += [
        _write(450 - 20, by + bh / 2 + 16, label, label_px, CHALK, 2.1,
               tracking=2),
        _stroke(_rough_box(bx, by, bw, bh), GREEN, 6, 2.2),
        _stroke(f"M{bx + bw - 50} {by + bh / 2} h28 m-12 -12 l12 12 l-12 12",
                CHALK, 6, 2.5, 0.3),
    ]
    return _svg(width, height, body, _CHALK_FILTER,
                _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_2


def build_spending_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    data: SpendingData,
    text: SlideText = SlideText(),
) -> str:
    """Slide 2: the order count circled in pink, then savings and total
    spend written as a sum."""
    body = _board(1, icons_dir, text)
    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    count = format_count(data.order_count)
    count_px = _fit(count, fonts.black, 260, TEXT_W - 60, -0.03)
    count_y = 380 + 0.74 * count_px
    body += [
        _write(450, 270, title, _fit(title, fonts.semibold, 48, TEXT_W),
               CHALK, 0.25, 600),
        _count_up_write(450, count_y, data.order_count, format_count,
                        count_px, YELLOW, 0.5, 0.85,
                        tracking=-0.03 * count_px),
        _stroke(_loop_path(450, count_y - 0.36 * count_px,
                           min(340, _text_width(count, fonts.black,
                                                count_px) / 2 + 80),
                           0.42 * count_px + 20), PINK, 7, 0.8, 0.9),
        _write(450, count_y + 120, subtitle,
               _fit(subtitle, fonts.black, 54, TEXT_W), CHALK, 0.9),
    ]
    x0, x1 = 110, 790
    rows = (
        (text.fill(text.savings_label), data.savings, GREEN, BLUE, 860),
        (text.fill(text.spend_label), data.total_spend, CHALK, PINK, 1090),
    )
    for i, (label, raw_val, color, label_color, y) in enumerate(rows):
        value = format_money(raw_val)
        value_px = _fit(value, fonts.black, 80, x1 - x0, -0.02)
        body += [
            _write(x0, y, label, 30, label_color, 1.2 + i * 0.3, 600,
                   "start", 3),
            _count_up_write(x1, y + 100, raw_val, format_money, value_px,
                            color, 1.3 + i * 0.3, 0.75, anchor="end",
                            tracking=-0.02 * value_px),
        ]
    body += [
        _stroke(f"M{x0} 1000 H{x1}", CHALK, 4, 1.6, 0.5),
        _stroke(f"M{x0} 1230 H{x1} M{x0} 1246 H{x1}", CHALK, 4, 1.9, 0.6),
        _stroke(_star(150, 1380, 26), YELLOW, 5, 2.1),
        _stroke(_arrow(620, 1420, 760, 1330, 40), GREEN, 5, 2.2),
    ]
    body += _dust_stars((
        (110, 430, 10, YELLOW), (790, 380, 11, BLUE),
        (800, 1390, 10, PINK), (260, 1420, 8, CHALK),
    ), 1.1)
    return _svg(width, height, body, _CHALK_FILTER,
                _css(fonts, (600, 900)))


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
    """Slide 3: "n/6 chuỗi MWG" circled and a checklist: one taped logo
    note per chain, a chalk check in the box when the customer bought
    there."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    body = _board(2, icons_dir, text)
    lines = text.lines(text.network_title)[:2]
    size = min(_fit(line, fonts.black, 66, TEXT_W) for line in lines)
    for i, line in enumerate(lines):
        body.append(_write(450, 255 + i * size * 1.12, line, size, CHALK,
                           0.25 + i * 0.12))

    count = f"{len(visited_set)}/{len(CHAINS)}"
    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    count_px, unit_px = 112, 44
    count_w = _text_width(count, fonts.black, count_px, -2)
    unit_w = _text_width(unit, fonts.semibold, unit_px) if unit else 0
    left = 450 - (count_w + (44 + unit_w if unit else 0)) / 2
    hit_times = [
        1.45 + i * 0.15 for i, c in enumerate(CHAINS) if c in visited_set
    ]
    if not hit_times:
        ratio_svg = _text(left, 500, f"0/{len(CHAINS)}", count_px, YELLOW,
                          extra=' letter-spacing="-2"')
    else:
        times = [0.5] + hit_times
        rparts: list[str] = []
        for k in range(len(hit_times) + 1):
            node = _text(left, 500, f"{k}/{len(CHAINS)}", count_px, YELLOW,
                         extra=' letter-spacing="-2"')
            if k < len(hit_times):
                dur = max(0.05, times[k + 1] - times[k])
                rparts.append(
                    f'<g{_step_css("ch-slot", dur, times[k])}>{node}</g>'
                )
            else:
                rparts.append(
                    f'<g{_step_css("ch-hold", 0.01, times[k])}>{node}</g>'
                )
        ratio_svg = "".join(rparts)
    body.append(
        f'  <g class="in ch"{_anim("rc-pop", 0.6, 0.5)}>'
        + ratio_svg
        + (_text(left + count_w + 44, 492, unit, unit_px, CHALK, 600)
           if unit else "")
        + "</g>"
    )
    body.append(_stroke(_loop_path(left + count_w / 2, 462, count_w / 2 + 22,
                                   66), PINK, 6, 0.8, 0.8))
    body += _dust_stars((
        (100, 460, 10, YELLOW), (800, 440, 11, BLUE),
    ), 0.9)

    for i, chain in enumerate(CHAINS):
        lit = chain in visited_set
        cy = ROW_TOP + i * ROW_STEP + NOTE_H / 2
        delay = 1.0 + i * 0.15
        box = 54
        body.append(_stroke(_rough_box(BOX_X, cy - box / 2, box, box),
                            CHALK if lit else DIM, 5, delay, 0.5))
        logo = brands_dir / f"{chain}.png"
        state = "lit" if lit else "dim"
        body.append(_note(NOTE_X + NOTE_W / 2, cy, NOTE_W, NOTE_H,
                          -2 if i % 2 else 1.5, logo, delay + 0.2,
                          dim=not lit, cls=f"in station {state}-{chain}"))
        if lit:
            body.append(_stroke(
                f"M{BOX_X + 8} {cy - 2} L{BOX_X + 24} {cy + 18} "
                f"L{BOX_X + 66} {cy - 34}", GREEN, 8, delay + 0.45, 0.35,
            ))
            body.append(_stroke(_wavy(NOTE_X + NOTE_W + 50, 780, cy, 5),
                                GREEN, 4, delay + 0.55, 0.5))
        else:
            body.append(_stroke(f"M{NOTE_X + NOTE_W + 50} {cy} H780",
                                DIM, 4, delay + 0.4, 0.5))
    return _svg(width, height, body, _CHALK_FILTER,
                _css(fonts, (600, 900)))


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
    """Slide 4: a chalk crown over the chain's logo note, "#1" circled,
    the name underlined and the order count in a chalk box."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    body = _board(3, icons_dir, text)
    lines = _wrap(text.fill(text.top_chain_title), fonts.black, 56,
                  TEXT_W)[:2]
    for i, line in enumerate(lines):
        body.append(_write(450, 260 + i * 68, line, 56, CHALK,
                           0.25 + i * 0.12))
    body.append(
        f'  <g class="in"{_loop("ch-wiggle", 3.0, 1.5)}>'
        + _stroke(
            "M330 560 L350 470 L405 520 L450 450 L495 520 L550 470 "
            "L570 560 Z", YELLOW, 7, 0.6, 0.8,
        )
        + "</g>"
    )
    body.append(_note(450, 740, 540, 250, -3,
                      brands_dir / f"{chain}.png", 0.9))
    body += [
        _write(740, 610, "#1", 92, YELLOW, 1.3, tracking=-2),
        _stroke(_loop_path(740, 578, 92, 70), PINK, 6, 1.5, 0.7),
        _stroke(_star(150, 520, 30), BLUE, 5, 1.6),
        _stroke(_star(170, 960, 22), PINK, 4, 1.8),
    ]
    body += _dust_stars((
        (110, 390, 11, YELLOW), (790, 440, 10, GREEN),
        (780, 920, 12, BLUE), (130, 1280, 10, PINK),
    ), 1.0)
    name_px = _fit(chain_label, fonts.black, 92, TEXT_W, -0.02)
    name_w = _text_width(chain_label, fonts.black, name_px)
    body += [
        _write(450, 1070, chain_label, name_px, CHALK, 1.6,
               tracking=-0.02 * name_px),
        _stroke(_wavy(450 - name_w / 2, 450 + name_w / 2, 1110, 6), YELLOW,
                6, 1.9),
    ]
    label = text.fill(text.top_chain_orders, orders=orders)
    label_px = _fit(label, fonts.black, 64, 640)
    lw = _text_width(label, fonts.black, label_px)
    body += [
        _write(450, 1260, label, label_px, BLUE, 2.0),
        _stroke(_rough_box(450 - lw / 2 - 40, 1180, lw + 80, 116), GREEN, 6,
                2.2),
    ]
    return _svg(width, height, body, _CHALK_FILTER,
                _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_5


def _burst(cx: float, cy: float, r: float, color: str,
           delay: float) -> list[str]:
    rays = " ".join(
        f"M{cx + r * 0.3 * math.cos(a):.1f} {cy + r * 0.3 * math.sin(a):.1f} "
        f"L{cx + r * math.cos(a):.1f} {cy + r * math.sin(a):.1f}"
        for a in (math.radians(k * 30) for k in range(12))
    )
    dots = "".join(
        f'<circle cx="{cx + r * 1.15 * math.cos(a):.1f}" '
        f'cy="{cy + r * 1.15 * math.sin(a):.1f}" r="4.5" fill="{color}" />'
        for a in (math.radians(k * 60 + 15) for k in range(6))
    )
    return [
        _stroke(rays, color, 5, delay, 0.8),
        f'  <g class="in"{_loop("ch-twinkle", 2.2, delay + 0.8)}>{dots}</g>',
    ]


def _flower(cx: float, cy: float, r: float, color: str) -> str:
    petals = " ".join(
        f"M{cx:.1f} {cy:.1f} Q{cx + r * 1.3 * math.cos(a - 0.5):.1f} "
        f"{cy + r * 1.3 * math.sin(a - 0.5):.1f} "
        f"{cx + r * math.cos(a):.1f} {cy + r * math.sin(a):.1f} "
        f"Q{cx + r * 1.3 * math.cos(a + 0.5):.1f} "
        f"{cy + r * 1.3 * math.sin(a + 0.5):.1f} {cx:.1f} {cy:.1f}"
        for a in (math.radians(-90 + k * 72) for k in range(5))
    )
    return petals


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 5: chalk fireworks and blossoms, the greeting, the new year
    double underlined, the wish and the MWG note."""
    body = _board(4, icons_dir, text)
    body += _burst(200, 350, 110, PINK, 0.3)
    body += _burst(690, 300, 95, YELLOW, 0.55)
    body += _burst(480, 470, 68, BLUE, 0.8)
    body += _burst(760, 520, 56, GREEN, 1.0)
    body += _dust_stars((
        (110, 220, 11, YELLOW), (360, 240, 10, CHALK),
        (810, 220, 12, PINK), (110, 740, 10, BLUE),
        (800, 820, 11, GREEN), (240, 1380, 10, YELLOW),
    ), 0.7)
    title = text.fill(text.outro_title)
    year = text.fill(text.next_year)
    wish = text.fill(text.outro_wish)
    title_px = _fit(title, fonts.black, 82, TEXT_W, -0.02)
    year_px = _fit(year, fonts.black, 290, TEXT_W - 40, -0.03)
    year_w = _text_width(year, fonts.black, year_px, -0.03 * year_px)
    wish_px = _fit(wish, fonts.semibold, 36, TEXT_W, min_size=26)
    body += [
        _write(450, 680, title, title_px, CHALK, 1.0,
               tracking=-0.02 * title_px),
        _write(450, 700 + 0.78 * year_px, year, year_px, YELLOW, 1.2,
               tracking=-0.03 * year_px),
        _stroke(f"M{450 - year_w / 2} {730 + 0.78 * year_px} "
                f"H{450 + year_w / 2} M{450 - year_w / 2 + 20} "
                f"{748 + 0.78 * year_px} H{450 + year_w / 2 - 20}",
                PINK, 6, 1.6, 0.7),
        _write(450, 840 + 0.78 * year_px, wish, wish_px, CHALK, 1.8, 600),
        _stroke(_flower(140, 1220, 40, PINK), PINK, 4, 2.0, 0.8),
        _stroke(_flower(770, 1200, 34, YELLOW), YELLOW, 4, 2.2, 0.8),
        _stroke(_flower(700, 1400, 24, PINK), PINK, 4, 2.4, 0.8),
    ]
    x, y, w, h = 330, 1330, 240, 100
    body.append(
        f'  <g transform="rotate(2 {x + w / 2} {y + h / 2})">'
        f'<g class="in"{_anim("rc-pop", 0.5, 2.3)}>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" '
        f'fill="{PAPER}" />'
        + _image_centered(icons_dir / "mwg_logo.png", x + w / 2, y + h / 2,
                          180)
        + f'<rect x="{x + w / 2 - 40}" y="{y - 12}" width="80" height="24" '
        f'fill="{TAPE}" />'
        "</g></g>"
    )
    return _svg(width, height, body, _CHALK_FILTER,
                _css(fonts, (600, 900)))
