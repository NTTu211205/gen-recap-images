# The 5 recap slides as a stadium scoreboard / jumbotron: charcoal board
# panels with bolted frames, numbers as 7-segment LED digits (dim "off"
# segments visible), uppercase tracked labels, flat floodlights at the top,
# a scrolling LED ticker and a crowd silhouette band at the bottom.
#   image_1  the match board: "Cùng MWG nhìn lại", the year in LED digits,
#            a red start button, pitch stripes
#   image_2  scoreboard rows: order count, savings, total spend
#   image_3  a league table of the 6 chains (logo + check column), "n/6"
#   image_4  the MVP jumbotron: "#1", the chain's logo and name, its orders
#   image_5  fireworks over the stadium, the new year in LED digits
# No 3D artwork. Same data, copy (SlideText) and builder signatures as
# wrapped_slides; recap_slides provides the shared helpers. Every LED number
# carries a <title> with its text value.

from __future__ import annotations

import html as html_lib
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

NIGHT = "#0c0e11"
BOARD = "#121417"
FRAME = "#2a2e35"
BOLT = "#4a505a"
SCREEN = "#08090b"
AMBER = "#ffb000"
RED = "#ff3b30"
GREEN = "#36f07a"
WHITE = "#ffffff"
DIM_WHITE = "rgba(255,255,255,0.62)"
PITCH_A, PITCH_B = "#0f5a2e", "#137038"

SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
TEXT_W = 760

# 7-segment map: which of a b c d e f g are lit
_SEGMENTS = {
    "0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc",
    "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abfgcd",
    "-": "g",
}

_EXTRA_CSS = """
  @keyframes sb-led {
    0% { opacity: 0; } 12% { opacity: 1; } 18% { opacity: 0.25; }
    28% { opacity: 1; } 34% { opacity: 0.6; } 42%, 100% { opacity: 1; }
  }
  @keyframes sb-beam {
    0%, 100% { opacity: 0.55; } 50% { opacity: 1; }
  }
  @keyframes sb-sweep {
    0%, 100% { transform: rotate(-4deg); }
    50% { transform: rotate(4deg); }
  }
  @keyframes sb-bob {
    0%, 100% { transform: translateY(0); } 50% { transform: translateY(-7px); }
  }
  @keyframes sb-ticker {
    from { transform: translateX(0); }
    to { transform: translateX(var(--period)); }
  }
  @keyframes sb-burst {
    0% { opacity: 0; transform: scale(0.2); }
    30% { opacity: 1; }
    75% { opacity: 1; transform: scale(1); }
    100% { opacity: 0; transform: scale(1.08); }
  }
  @keyframes sb-pyro {
    0% { opacity: 0; transform: scale(0.2) rotate(0deg); }
    32% { opacity: 1; }
    78% { opacity: 0.9; transform: scale(1.05) rotate(14deg); }
    100% { opacity: 0; transform: scale(1.18) rotate(22deg); }
  }
  @keyframes sb-blink { 0%, 55% { opacity: 1; } 56%, 100% { opacity: 0.2; } }
  @keyframes sb-aura {
    0%, 100% { opacity: 0.45; } 50% { opacity: 0.9; }
  }
  @keyframes sb-step {
    0% { opacity: 0; } 1% { opacity: 1; } 100% { opacity: 0; }
  }
  @keyframes sb-final {
    0% { opacity: 0; } 100% { opacity: 1; }
  }
  @keyframes sb-check {
    from { stroke-dashoffset: 48; } to { stroke-dashoffset: 0; }
  }
"""

_GLOW = (
    '    <filter id="ledglow" filterUnits="userSpaceOnUse" x="0" y="0" '
    f'width="{CANVAS_W}" height="{CANVAS_H}">'
    '<feGaussianBlur stdDeviation="3.5" result="b" />'
    '<feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" />'
    "</feMerge></filter>"
    '\n    <linearGradient id="beam-g" x1="0" y1="0" x2="0" y2="1">'
    '<stop offset="0" stop-color="#fff6d0" stop-opacity="0.22" />'
    '<stop offset="0.55" stop-color="#fff6d0" stop-opacity="0.06" />'
    '<stop offset="1" stop-color="#fff6d0" stop-opacity="0" />'
    "</linearGradient>"
    '\n    <radialGradient id="amber-aura">'
    '<stop offset="0" stop-color="#ffb000" stop-opacity="0.28" />'
    '<stop offset="1" stop-color="#ffb000" stop-opacity="0" />'
    "</radialGradient>"
    '\n    <radialGradient id="red-aura">'
    '<stop offset="0" stop-color="#ff3b30" stop-opacity="0.26" />'
    '<stop offset="1" stop-color="#ff3b30" stop-opacity="0" />'
    "</radialGradient>"
)


# ------------------------------------------------------------------ helpers


def _css(fonts: PosterFonts, weights: tuple[int, ...]) -> str:
    return _font_face_css(fonts, weights) + _EXTRA_CSS


def _step_anim(dur: float, delay: float) -> str:
    return (f' style="animation:sb-step {dur:.3f}s steps(1, end) '
            f'{delay:.3f}s 1 both;"')


def _final_anim(delay: float) -> str:
    return (f' style="animation:sb-final 0.01s steps(1, end) '
            f'{delay:.3f}s 1 both;"')


def _pyro(x: float, y: float, r: float, color: str, delay: float) -> str:
    """Championship pyrotechnic starburst with glowing tips."""
    rays = []
    for k in range(12):
        a = math.radians(k * 30)
        x0, y0 = math.cos(a) * r * 0.25, math.sin(a) * r * 0.25
        x1, y1 = math.cos(a) * r * 0.85, math.sin(a) * r * 0.85
        rays.append(
            f'<path d="M{x0:.1f} {y0:.1f} L{x1:.1f} {y1:.1f}" '
            f'stroke="{color}" stroke-width="5" stroke-linecap="round" />'
            f'<circle cx="{math.cos(a) * r:.1f}" cy="{math.sin(a) * r:.1f}" '
            f'r="4.5" fill="{WHITE}" />'
        )
    return (
        f'  <g transform="translate({x} {y})"><g class="in"'
        f'{_loop("sb-pyro", 2.6, delay, "ease-out")}>'
        f'<circle cx="0" cy="0" r="{r * 0.14:.1f}" fill="{WHITE}" />'
        + "".join(rays) + "</g></g>"
    )


def _hseg(x0: float, x1: float, cy: float, t: float) -> str:
    h = t / 2
    return (
        f"{x0:.1f},{cy:.1f} {x0 + h:.1f},{cy - h:.1f} {x1 - h:.1f},"
        f"{cy - h:.1f} {x1:.1f},{cy:.1f} {x1 - h:.1f},{cy + h:.1f} "
        f"{x0 + h:.1f},{cy + h:.1f}"
    )


def _vseg(cx: float, y0: float, y1: float, t: float) -> str:
    h = t / 2
    return (
        f"{cx:.1f},{y0:.1f} {cx + h:.1f},{y0 + h:.1f} {cx + h:.1f},"
        f"{y1 - h:.1f} {cx:.1f},{y1:.1f} {cx - h:.1f},{y1 - h:.1f} "
        f"{cx - h:.1f},{y0 + h:.1f}"
    )


def _digit_segments(x: float, w: float, h: float, t: float
                    ) -> dict[str, str]:
    s = t * 0.32
    return {
        "a": _hseg(x + t / 2 + s, x + w - t / 2 - s, t / 2, t),
        "g": _hseg(x + t / 2 + s, x + w - t / 2 - s, h / 2, t),
        "d": _hseg(x + t / 2 + s, x + w - t / 2 - s, h - t / 2, t),
        "f": _vseg(x + t / 2, t / 2 + s, h / 2 - s, t),
        "b": _vseg(x + w - t / 2, t / 2 + s, h / 2 - s, t),
        "e": _vseg(x + t / 2, h / 2 + s, h - t / 2 - s, t),
        "c": _vseg(x + w - t / 2, h / 2 + s, h - t / 2 - s, t),
    }


def _char_width(ch: str, h: float) -> float:
    if ch in _SEGMENTS:
        return h * 0.56
    if ch == ".":
        return h * 0.16
    if ch == "/":
        return h * 0.4
    return h * 0.34  # space or unknown


def _led_width(value: str, h: float) -> float:
    gap = h * 0.12
    return sum(_char_width(c, h) for c in value) + gap * max(0, len(value) - 1)


def _led_lit_polys(value: str, h: float, x_off: float = 0.0) -> str:
    """Lit 7-segment polygons for `value` starting at local x_off."""
    t = h * 0.13
    gap = h * 0.12
    lit = []
    cx = x_off
    for ch in value:
        w = _char_width(ch, h)
        if ch in _SEGMENTS:
            segs = _digit_segments(cx, w, h, t)
            for key, pts in segs.items():
                if key in _SEGMENTS[ch]:
                    lit.append(f'<polygon points="{pts}" />')
        elif ch == ".":
            lit.append(
                f'<rect x="{cx:.1f}" y="{h - t:.1f}" width="{t:.1f}" '
                f'height="{t:.1f}" />'
            )
        elif ch == "/":
            lit.append(
                f'<polygon points="{cx + w - t * 0.6:.1f},0 {cx + w:.1f},0 '
                f'{cx + t * 0.6:.1f},{h:.1f} {cx:.1f},{h:.1f}" />'
            )
        cx += w + gap
    return "".join(lit)


def _led_dim_polys(value: str, h: float) -> str:
    """Dim background 7-segment polygons for `value`."""
    t = h * 0.13
    gap = h * 0.12
    dim = []
    cx = 0.0
    for ch in value:
        w = _char_width(ch, h)
        if ch in _SEGMENTS:
            for pts in _digit_segments(cx, w, h, t).values():
                dim.append(f'<polygon points="{pts}" />')
        cx += w + gap
    return "".join(dim)


def _led(value: str, x: float, y: float, h: float, color: str,
         anchor: str = "start", delay: float = 0.0, max_w: float | None = None,
         label: str | None = None,
         step_values: Sequence[tuple[str, float, float]] | None = None
         ) -> str:
    """7-segment LED number at (x, y = top). Dim segments show behind the
    lit ones; optional step_values=(text, t0, dur) animates pure-CSS
    steps(1, end) count-up inside the exact same LED matrix."""
    if max_w:
        full = h
        while h > 20 and _led_width(value, h) > max_w:
            h -= 2
        y += (full - h) / 2  # stay centred on the requested box
    total = _led_width(value, h)
    if anchor == "middle":
        x -= total / 2
    elif anchor == "end":
        x -= total
    dim = _led_dim_polys(value, h)
    title = html_lib.escape(label if label is not None else value)
    layers = []
    if step_values:
        for sv, t0, dur in step_values:
            sw = _led_width(sv, h)
            x_off = ((total - sw) / 2 if anchor == "middle"
                     else (total - sw if anchor == "end" else 0.0))
            layers.append(
                f'<g fill="{color}" filter="url(#ledglow)"'
                f'{_step_anim(dur, t0)}>{_led_lit_polys(sv, h, x_off)}</g>'
            )
        end_t = step_values[-1][1] + step_values[-1][2] - 0.015
        layers.append(
            f'<g fill="{color}" filter="url(#ledglow)"'
            f'{_final_anim(end_t)}>{_led_lit_polys(value, h)}</g>'
        )
    else:
        layers.append(
            f'<g fill="{color}" filter="url(#ledglow)"'
            f'{_anim("sb-led", 0.9, delay, "linear")}>'
            f'{_led_lit_polys(value, h)}</g>'
        )
    return (
        f'<g><title>{title}</title>'
        f'<g transform="translate({x:.1f} {y:.1f}) skewX(-6)">'
        f'<g fill="{color}" opacity="0.07">{dim}</g>'
        + "".join(layers)
        + "</g></g>"
    )


def _led_steps(target: int, delay: float, duration: float = 0.85,
               steps: int = 8) -> list[tuple[str, float, float]] | None:
    """Ease-out count-up schedule for _led(step_values=...)."""
    if target <= 0:
        return None
    vals: list[int] = []
    for k in range(steps):
        frac = 1.0 - (1.0 - k / steps) ** 2.2
        v = int(round(target * frac))
        if v < target and (not vals or v != vals[-1]):
            vals.append(v)
    if not vals:
        return None
    dt = duration / len(vals)
    return [(format_count(v), delay + i * dt, dt + 0.015)
            for i, v in enumerate(vals)]


def _panel(x: float, y: float, w: float, h: float, delay: float = 0.0,
           fill: str = BOARD) -> str:
    """Board panel with a thick frame and 4 bolts."""
    bolts = "".join(
        f'<circle cx="{bx}" cy="{by}" r="6" fill="{BOLT}" />'
        for bx in (x + 16, x + w - 16) for by in (y + 16, y + h - 16)
    )
    return (
        f'  <g class="in"{_anim("rc-fade", 0.5, delay, "linear")}>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="20" '
        f'fill="{fill}" stroke="{FRAME}" stroke-width="8" />{bolts}</g>'
    )


def _floodlights() -> list[str]:
    """Two flat light towers in the top corners with sweeping beams."""
    out = []
    for i, (x, tilt) in enumerate(((36, 1), (CANVAS_W - 36 - 132, -1))):
        lamps = "".join(
            f'<circle cx="{x + 22 + c * 29}" cy="{44 + r * 26}" r="10" '
            'fill="#fff6d0" />'
            for r in range(3) for c in range(4)
        )
        cx = x + 66
        far = cx + tilt * 330
        out.append(
            f'  <g style="transform-origin:{cx}px 96px;'
            f'animation:sb-sweep {4.6 + i * 0.8:.1f}s ease-in-out '
            f'{i * 1.1:.1f}s infinite both;">'
            f'<g{_loop("sb-beam", 2.6, i * 1.3)}>'
            f'<polygon points="{x + 10},96 {x + 122},96 {far + 230},'
            f'{CANVAS_H * 0.72} {far - 230},{CANVAS_H * 0.72}" '
            'fill="url(#beam-g)" /></g></g>'
            f'  <rect x="{x}" y="26" width="132" height="92" rx="10" '
            f'fill="#22262d" stroke="{FRAME}" stroke-width="4" />'
            f'  <g{_loop("sb-beam", 2.6, i * 1.3)}>{lamps}</g>'
        )
    return out


def _header(icons_dir: Path, text: SlideText, index: int,
            fonts: PosterFonts) -> list[str]:
    label = (
        f"RECAP {text.fill(text.year)} · {index + 1:02d}/{SLIDE_COUNT:02d}"
    )
    return [
        f'  <g class="in"{_anim("rc-drop", 0.5, 0.1)}>'
        f'<rect x="355" y="38" width="190" height="66" rx="14" '
        f'fill="{WHITE}" />'
        + _image_centered(icons_dir / "mwg_logo.png", 450, 71, 150)
        + _text(450, 148, label, 22, DIM_WHITE, 600, "middle",
                ' letter-spacing="4"')
        + "</g>",
    ]


def _ticker(text: SlideText, fonts: PosterFonts, y: float = 1404) -> str:
    unit = f"MWG RECAP {text.fill(text.year)}   ★   "
    unit_w = _text_width(unit, fonts.semibold, 24, 3)
    copies = int(CANVAS_W // unit_w) + 3
    items = "".join(
        _text(-unit_w + i * unit_w, y + 29, unit, 24, AMBER, 600,
              extra=' letter-spacing="3" xml:space="preserve"')
        for i in range(copies)
    )
    return (
        f'  <rect x="0" y="{y}" width="{CANVAS_W}" height="42" '
        f'fill="#050607" />'
        f'  <rect x="0" y="{y}" width="{CANVAS_W}" height="3" '
        f'fill="{AMBER}" opacity="0.6" />'
        f'  <rect x="0" y="{y + 39}" width="{CANVAS_W}" height="3" '
        f'fill="{FRAME}" />'
        f'  <clipPath id="ticker-clip"><rect x="0" y="{y}" '
        f'width="{CANVAS_W}" height="42" /></clipPath>'
        f'  <g clip-path="url(#ticker-clip)"><g style="--period: '
        f'{unit_w:.1f}px; animation: sb-ticker {unit_w / 78:.2f}s linear '
        f'0s infinite both;" filter="url(#ledglow)">{items}</g></g>'
    )


def _crowd() -> list[str]:
    """Two rows of flat crowd silhouettes bobbing out of step."""
    rows = []
    for r, (y, color, offset, delay) in enumerate((
        (1490, "#1b1e24", 0, 0.0), (1545, "#262a31", 32, 0.45),
    )):
        people = "".join(
            f'<circle cx="{x}" cy="{y}" r="22" />'
            f'<rect x="{x - 30}" y="{y + 20}" width="60" height="90" '
            'rx="26" />'
            for x in range(offset - 10, CANVAS_W + 60, 64)
        )
        rows.append(
            f'  <g fill="{color}"{_loop("sb-bob", 1.1 + r * 0.2, delay)}>'
            f"{people}</g>"
        )
    return rows


def _pitch(y0: float, y1: float) -> str:
    stripes = "".join(
        f'<rect x="{i * 100}" y="{y0}" width="100" height="{y1 - y0}" '
        f'fill="{PITCH_A if i % 2 == 0 else PITCH_B}" />'
        for i in range(9)
    )
    return (
        f"  {stripes}"
        f'<path d="M0 {y0 + 40} H{CANVAS_W} M450 {y0 + 40} V{y1}" '
        'stroke="rgba(255,255,255,0.55)" stroke-width="4" fill="none" />'
        f'<circle cx="450" cy="{y0 + 40}" r="70" fill="none" '
        'stroke="rgba(255,255,255,0.55)" stroke-width="4" />'
    )


def _base(text: SlideText, icons_dir: Path, index: int, fonts: PosterFonts,
          pitch: bool = False) -> list[str]:
    body = [f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
            f'fill="{NIGHT}" />']
    body += _floodlights()
    if pitch:
        body.append(_pitch(1250, 1404))
    body += _header(icons_dir, text, index, fonts)
    return body


def _footer(text: SlideText, fonts: PosterFonts) -> list[str]:
    return [_ticker(text, fonts)] + _crowd()


def _label(x: float, y: float, value: str, size: float = 26,
           color: str = DIM_WHITE, anchor: str = "start") -> str:
    return _text(x, y, value, size, color, 600, anchor,
                 f' letter-spacing="{size * 0.14:.1f}"')


# ------------------------------------------------------------- image_1


def build_cover_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 1: the match board with the title and the year in LED digits,
    a red start button over the pitch."""
    body = _base(text, icons_dir, 0, fonts, pitch=True)
    bx, by, bw, bh = 60, 200, 780, 860
    body.append(_panel(bx, by, bw, bh, 0.2))
    body.append(
        f'  <rect x="{bx + 30}" y="{by + 30}" width="{bw - 60}" height="64" '
        f'rx="10" fill="{SCREEN}" />'
        + _label(450, by + 72, "MWG · RECAP", 28, AMBER, "middle")
    )
    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.black, 92, bw - 120) for line in lines)
    for i, line in enumerate(lines):
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.5, 0.4 + i * 0.12)}>'
            + _text(450, by + 220 + i * size * 1.08, line, size, WHITE,
                    anchor="middle",
                    extra=f' letter-spacing="{-0.015 * size:.2f}"')
            + "</g>"
        )
    year = text.fill(text.year)
    sy = by + 270 + size * 1.08
    body.append(
        f'  <rect x="{bx + 40}" y="{sy}" width="{bw - 80}" height="300" '
        f'rx="14" fill="{SCREEN}" />'
        f'  <g{_loop("sb-aura", 3.0, 0.8, "ease-in-out")}>'
        f'<ellipse cx="450" cy="{sy + 150}" rx="310" ry="120" '
        'fill="url(#amber-aura)" /></g>'
    )
    body.append(_led(year, 450, sy + 40, 220, AMBER, "middle", 0.8,
                     max_w=bw - 140))
    body.append(
        _label(bx + 60, by + bh - 40, "HOME", 24, DIM_WHITE)
        + _label(bx + bw - 60, by + bh - 40, "MWG", 24, DIM_WHITE, "end")
    )

    # Start button
    label = text.fill(text.cover_ribbon)
    label_w = _text_width(label, fonts.black, 36, 3)
    w, h = label_w + 150, 92
    x, y = 450 - w / 2, 1110
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.5, 1.5)}>'
        f'<rect x="{x:.1f}" y="{y + 8}" width="{w:.1f}" height="{h}" '
        'rx="18" fill="#8c1a14" />'
        f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="18" '
        f'fill="{RED}" />'
        + _text(x + 50, y + h / 2 + 13, label, 36, WHITE,
                extra=' letter-spacing="3"')
        + f'<g{_loop("sb-blink", 1.0, 2.0, "linear")}>'
        f'<polygon points="{x + w - 70:.1f},{y + 28} {x + w - 38:.1f},'
        f'{y + h / 2} {x + w - 70:.1f},{y + h - 28}" fill="{WHITE}" /></g>'
        "</g>"
    )
    body += _footer(text, fonts)
    return _svg(width, height, body, _GLOW, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_2


def _money_row(y: float, label: str, value: int, color: str,
               fonts: PosterFonts, delay: float) -> str:
    x0, x1 = 110, 790
    digits = format_count(value)
    suffix_px = 56
    return (
        f'  <rect x="{x0 - 20}" y="{y}" width="{x1 - x0 + 40}" height="190" '
        f'rx="14" fill="{SCREEN}" />'
        + _label(x0 + 10, y + 46, label, 26)
        + _led(digits, x1 - 60, y + 74, 92, color, "end", delay,
               max_w=x1 - x0 - 90, label=format_money(value),
               step_values=_led_steps(value, delay, 0.78, 8))
        + _text(x1 - 6, y + 160, "đ", suffix_px, color, anchor="end")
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
    """Slide 2: scoreboard rows: the order count big, then savings (green)
    and total spend (red) in LED digits with pure-CSS ease-out count-up."""
    body = _base(text, icons_dir, 1, fonts)
    body.append(_panel(60, 200, 780, 1080, 0.2))
    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 0.3)}>'
        + _text(450, 300, title, _fit(title, fonts.semibold, 44, TEXT_W - 80),
                WHITE, 600, "middle")
        + "</g>"
    )
    body.append(
        f'  <rect x="100" y="340" width="700" height="290" rx="14" '
        f'fill="{SCREEN}" />'
        f'  <g{_loop("sb-aura", 3.0, 0.6, "ease-in-out")}>'
        '<ellipse cx="450" cy="485" rx="310" ry="120" '
        'fill="url(#amber-aura)" /></g>'
    )
    body.append(_led(format_count(data.order_count), 450, 380, 210, AMBER,
                     "middle", 0.5, max_w=620,
                     step_values=_led_steps(data.order_count, 0.5, 0.88, 9)))
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 0.8)}>'
        + _text(450, 710, subtitle, _fit(subtitle, fonts.black, 52, 680),
                WHITE, anchor="middle")
        + "</g>"
    )
    body.append(
        '  <path d="M110 770 H790" stroke="#2a2e35" stroke-width="4" '
        'stroke-dasharray="4 10" />'
    )
    body.append(_money_row(810, text.fill(text.savings_label), data.savings,
                           GREEN, fonts, 1.1))
    body.append(_money_row(1030, text.fill(text.spend_label),
                           data.total_spend, RED, fonts, 1.4))
    body += _footer(text, fonts)
    return _svg(width, height, body, _GLOW, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_3


def _check(cx: float, cy: float, draw_delay: float = 0.0) -> str:
    extra = ""
    if draw_delay > 0:
        extra = (
            ' stroke-dasharray="48" '
            f'style="animation:sb-check 0.35s ease-out '
            f'{draw_delay:.2f}s 1 both;"'
        )
    return (
        f'<circle cx="{cx}" cy="{cy}" r="26" fill="{GREEN}" />'
        f'<path d="M{cx - 11} {cy + 1} l8 8 l15 -16" fill="none" '
        f'stroke="{SCREEN}" stroke-width="6" stroke-linecap="round" '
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
    """Slide 3: a league table of the 6 chains; visited chains light up
    sequentially with a green drawn check and stepped 0/6 -> n/6."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    body = _base(text, icons_dir, 2, fonts)
    lines = text.lines(text.network_title)[:2]
    size = min(_fit(line, fonts.black, 58, TEXT_W) for line in lines)
    for i, line in enumerate(lines):
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.5, 0.25 + i * 0.1)}>'
            + _text(450, 232 + i * size * 1.1, line, size, WHITE,
                    anchor="middle")
            + "</g>"
        )
    top = 232 + size * 1.1 + 40
    body.append(_panel(60, top, 780, 1386 - top, 0.3))

    n_lit = len(visited_set)
    total = len(CHAINS)
    count = f"{n_lit}/{total}"
    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    body.append(
        f'  <rect x="100" y="{top + 36}" width="700" height="170" rx="14" '
        f'fill="{SCREEN}" />'
        f'  <g{_loop("sb-aura", 3.0, 0.5, "ease-in-out")}>'
        f'<ellipse cx="290" cy="{top + 121}" rx="180" ry="75" '
        'fill="url(#amber-aura)" /></g>'
    )
    led_h = 120
    step_t0, step_dt = 0.8, 0.22
    ratio_steps = None
    if n_lit > 0:
        ratio_steps = [
            (f"{k}/{total}",
             0.55 if k == 0 else step_t0 + (k - 1) * step_dt,
             (step_t0 + k * step_dt)
             - (0.55 if k == 0 else step_t0 + (k - 1) * step_dt) + 0.015)
            for k in range(n_lit)
        ]
    body.append(_led(count, 140, top + 61, led_h, AMBER, "start", 0.6,
                     step_values=ratio_steps))
    score_y = top + (120 if unit else 136)
    if ratio_steps:
        score_parts = [
            f'<g{_step_anim(dur, t0)}>'
            + _text(760, score_y, sv, 44, WHITE, anchor="end") + "</g>"
            for sv, t0, dur in ratio_steps
        ]
        score_parts.append(
            f'<g{_final_anim(step_t0 + (n_lit - 1) * step_dt)}>'
            + _text(760, score_y, count, 44, WHITE, anchor="end") + "</g>"
        )
        score_svg = "".join(score_parts)
    else:
        score_svg = _text(760, score_y, count, 44, WHITE, anchor="end")
    if unit:
        body.append(
            score_svg
            + _label(760, top + 164, unit.upper(), 24, DIM_WHITE, "end")
        )
    else:
        body.append(score_svg)

    # Table
    ty = top + 236
    body.append(
        _label(120, ty + 22, "#", 22) + _label(200, ty + 22, "CHUỖI", 22)
        + _label(780, ty + 22, "✓", 22, DIM_WHITE, "end")
    )
    ordered = [c for c in CHAINS if c in visited_set] + [
        c for c in CHAINS if c not in visited_set
    ]
    row_h, gap = 104, 10
    for i, chain in enumerate(ordered):
        lit = chain in visited_set
        y = ty + 44 + i * (row_h + gap)
        logo = brands_dir / f"{chain}.png"
        ratio = _image_ratio(str(logo))
        logo_w = min(250, 58 / ratio)
        state = "lit" if lit else "dim"
        bg = "#1a1e24" if i % 2 == 0 else "#15181d"
        t_row = step_t0 + i * step_dt if lit else 0.78 + i * 0.1
        row = (
            f'<rect x="100" y="{y}" width="700" height="{row_h}" rx="12" '
            f'fill="{bg}" />'
        )
        if lit:
            row += (
                f'<rect x="100" y="{y}" width="8" height="{row_h}" '
                f'fill="{AMBER}" filter="url(#ledglow)" />'
                + _led(str(i + 1), 132, y + 27, 50, AMBER, delay=t_row)
                + f'<rect x="196" y="{y + 14}" width="{logo_w + 40:.1f}" '
                f'height="{row_h - 28}" rx="10" fill="{WHITE}" />'
                + _image_centered(logo, 216 + logo_w / 2, y + row_h / 2,
                                  logo_w)
                + f'<g class="in"{_anim("rc-pop", 0.35, t_row + 0.14)}>'
                + _check(752, y + row_h / 2, draw_delay=t_row + 0.22)
                + "</g>"
            )
        else:
            row += (
                _led(str(i + 1), 132, y + 27, 50, "#5a606b", delay=t_row)
                + f'<rect x="196" y="{y + 14}" width="{logo_w + 40:.1f}" '
                f'height="{row_h - 28}" rx="10" fill="#2a2e35" />'
                + _image_centered(logo, 216 + logo_w / 2, y + row_h / 2,
                                  logo_w, ' filter="url(#grey)" '
                                  'opacity="0.35"')
                + f'<path d="M738 {y + row_h / 2} H766" stroke="#5a606b" '
                'stroke-width="6" stroke-linecap="round" />'
            )
        body.append(
            f'  <g class="in station {state}-{chain}"'
            f'{_anim("rc-left", 0.45, t_row)}>{row}</g>'
        )
    body += _footer(text, fonts)
    defs = _GLOW + "\n" + (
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
    """Slide 4: the MVP jumbotron: "#1", the chain's logo and name, then
    the order count on a scoreboard strip."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    body = _base(text, icons_dir, 3, fonts)
    body += [
        _pyro(120, 320, 74, AMBER, 0.3),
        _pyro(780, 310, 78, RED, 1.1),
        _pyro(125, 1130, 58, GREEN, 1.6),
        _pyro(775, 1140, 62, AMBER, 0.8),
    ]
    lines = _wrap(text.fill(text.top_chain_title), fonts.black, 52,
                  TEXT_W)[:2]
    for i, line in enumerate(lines):
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.5, 0.25 + i * 0.1)}>'
            + _text(450, 236 + i * 62, line, 52, WHITE, anchor="middle")
            + "</g>"
        )
    # Jumbotron
    jx, jy, jw, jh = 70, 340, 760, 640
    body.append(_panel(jx, jy, jw, jh, 0.3))
    body.append(
        f'  <rect x="{jx + 34}" y="{jy + 34}" width="{jw - 68}" '
        f'height="{jh - 68}" rx="12" fill="{SCREEN}" />'
        f'  <g{_loop("sb-aura", 3.2, 0.5, "ease-in-out")}>'
        f'<ellipse cx="450" cy="{jy + 330}" rx="300" ry="200" '
        'fill="url(#amber-aura)" /></g>'
        f'  <rect x="{jx + 34}" y="{jy + 34}" width="{jw - 68}" '
        f'height="{jh - 68}" rx="12" fill="url(#scan)" />'
    )
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.5, 0.7)}>'
        f'<rect x="{jx + 64}" y="{jy + 64}" width="170" height="92" rx="12" '
        f'fill="{RED}" />'
        + _text(jx + 149, jy + 136, "#1", 76, WHITE, anchor="middle",
                extra=' letter-spacing="-2"')
        + "</g>"
        + _label(jx + jw - 64, jy + 122, "MVP", 34, AMBER, "end")
    )
    logo = brands_dir / f"{chain}.png"
    ratio = _image_ratio(str(logo))
    logo_w = min(500, 170 / ratio)
    logo_h = logo_w * ratio
    body.append(
        f'  <g class="in"{_anim("rc-zoom", 0.6, 1.0)}>'
        f'<rect x="{450 - logo_w / 2 - 34:.1f}" '
        f'y="{jy + 330 - logo_h / 2 - 30:.1f}" width="{logo_w + 68:.1f}" '
        f'height="{logo_h + 60:.1f}" rx="18" fill="{WHITE}" />'
        + _image_centered(logo, 450, jy + 330, logo_w)
        + "</g>"
    )
    name_px = _fit(chain_label, fonts.black, 70, jw - 120, -0.01)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.3)}>'
        + _text(450, jy + jh - 74, chain_label, name_px, WHITE,
                anchor="middle")
        + "</g>"
    )
    # Orders strip
    label = text.fill(text.top_chain_orders, orders=orders)
    label_px = _fit(label, fonts.black, 64, 570)
    body.append(_panel(110, 1040, 680, 200, 0.5))
    body.append(
        f'  <rect x="140" y="1070" width="620" height="140" rx="12" '
        f'fill="{SCREEN}" />'
        f'  <g class="in"{_anim("sb-led", 0.9, 1.6, "linear")}>'
        + _text(450, 1140 + label_px * 0.35, label, label_px, AMBER,
                anchor="middle", extra=' filter="url(#ledglow)"')
        + "</g>"
    )
    body += _footer(text, fonts)
    defs = _GLOW + "\n" + (
        '    <pattern id="scan" width="6" height="6" '
        'patternUnits="userSpaceOnUse"><rect width="6" height="2" '
        'fill="rgba(255,255,255,0.035)" /></pattern>'
    )
    return _svg(width, height, body, defs, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_5


def _firework(x: float, y: float, r: float, color: str, delay: float
              ) -> str:
    rays = []
    for k in range(14):
        a = math.radians(k * 360 / 14)
        rays.append(
            f'<path d="M{math.cos(a) * r * .3:.1f} {math.sin(a) * r * .3:.1f} '
            f'L{math.cos(a) * r:.1f} {math.sin(a) * r:.1f}" '
            f'stroke="{color}" stroke-width="6" stroke-linecap="round" />'
        )
    return (
        f'  <g transform="translate({x} {y})"><g class="in"'
        f'{_loop("sb-burst", 2.4, delay, "ease-out")}>'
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
    """Slide 5: fireworks over the stadium, the greeting and the new year
    in LED digits over the pitch."""
    body = _base(text, icons_dir, 4, fonts, pitch=True)
    body += [
        _firework(180, 330, 110, AMBER, 0.2),
        _firework(720, 300, 90, RED, 1.0),
        _firework(470, 420, 70, GREEN, 1.7),
        _pyro(120, 560, 66, RED, 0.7),
        _pyro(785, 550, 70, AMBER, 1.4),
    ]
    title = text.fill(text.outro_title)
    title_px = _fit(title, fonts.black, 80, TEXT_W, -0.01)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.55, 0.4)}>'
        + _text(450, 640, title, title_px, WHITE, anchor="middle",
                extra=f' letter-spacing="{-0.01 * title_px:.2f}"')
        + "</g>"
    )
    body.append(_panel(110, 690, 680, 340, 0.5))
    body.append(
        f'  <rect x="140" y="720" width="620" height="280" rx="12" '
        f'fill="{SCREEN}" />'
        f'  <g{_loop("sb-aura", 2.8, 0.9, "ease-in-out")}>'
        '<ellipse cx="450" cy="860" rx="280" ry="120" '
        'fill="url(#amber-aura)" /></g>'
    )
    body.append(_led(text.fill(text.next_year), 450, 755, 210, AMBER,
                     "middle", 0.9, max_w=560))
    wish = text.fill(text.outro_wish)
    wish_px = _fit(wish, fonts.semibold, 36, TEXT_W, min_size=26)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.3)}>'
        + _text(450, 1100, wish, wish_px, WHITE, 600, "middle")
        + "</g>"
    )
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.5)}>'
        f'<rect x="355" y="1140" width="190" height="66" rx="14" '
        f'fill="{WHITE}" />'
        + _image_centered(icons_dir / "mwg_logo.png", 450, 1173, 150)
        + "</g>"
    )
    body += _footer(text, fonts)
    return _svg(width, height, body, _GLOW, _css(fonts, (600, 900)))
