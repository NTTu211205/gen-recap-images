# The 5 recap slides as an original tabletop board game: felt table
# backgrounds, a winding path of coloured spaces, bouncy flat pawns,
# rolling dice, game cards with coloured headers, golden trophy shine and
# festive confetti. No 3D artwork.
#   image_1  cover: "Cùng MWG nhìn lại", the year on a season card, a path
#            of spaces leading to the "BẮT ĐẦU NÀO" start square, a pawn
#            and two dice
#   image_2  dice + the order count, the total spend on a game card
#   image_3  a board of 6 property cards, one per chain: owned (visited)
#            ones show the logo, a token and a check; "n/6 chuỗi MWG"
#   image_4  the winner's card: trophy header, the chain's logo, "#1"
#            rosette, name and order count
#   image_5  finish line: checkered banner, confetti, the greeting
# Every slide has the MWG logo card, a "Recap <year> · Lượt n/5" chip and a
# 5-space score track with the pawn on the current turn.
# Same data, copy (SlideText) and builder signatures as wrapped_slides;
# recap_slides provides the shared helpers.

from __future__ import annotations

import math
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

RED = "#e74c3c"
BLUE = "#3498db"
YELLOW = "#f1c40f"
GOLD_LIGHT = "#ffe57f"
GREEN = "#2ecc71"
DEEP_GREEN = "#1e9e55"
PURPLE = "#8e44ad"
ORANGE = "#e67e22"
CREAM = "#fff8e7"
INK = "#1d1d1f"
SHADOW = "rgba(0,0,0,0.28)"
MUTED = "rgba(29,29,31,0.55)"

SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
MARGIN = 64
TRACK_COLORS = (RED, BLUE, YELLOW, GREEN, PURPLE)
# felt colour per slide
FELT = ("#2e7d4f", "#24477a", "#1f6f73", "#7d2333", "#1f5e3b")

# image_3 property cards
CARD_W, CARD_H = 372, 250
CARD_X = (64, 464)
CARD_Y = (590, 860, 1130)
CHAIN_COLORS = (BLUE, RED, GREEN, ORANGE, PURPLE, YELLOW)

_EXTRA_CSS = """
  @keyframes bg-hop {
    0%, 100% { transform: translateY(0) scale(1, 1); }
    12% { transform: translateY(3px) scale(1.08, 0.9); }
    45% { transform: translateY(-38px) scale(0.95, 1.07); }
    58% { transform: translateY(-34px) scale(0.97, 1.04); }
    85% { transform: translateY(2px) scale(1.06, 0.93); }
  }
  @keyframes bg-advance {
    0% { transform: translate(var(--step), 0); }
    50% { transform: translate(calc(var(--step) / 2), -46px); }
    100% { transform: none; }
  }
  @keyframes bg-tumble {
    0% { opacity: 0; transform: rotate(-260deg) scale(0.35); }
    72% { opacity: 1; transform: rotate(14deg) scale(1.08); }
    100% { opacity: 1; transform: none; }
  }
  @keyframes bg-rattle {
    0%, 80%, 100% { transform: rotate(0deg) translateY(0); }
    85% { transform: rotate(-7deg) translateY(-5px); }
    90% { transform: rotate(7deg) translateY(-3px); }
    95% { transform: rotate(-4deg) translateY(-1px); }
  }
  @keyframes bg-flip {
    0% { transform: scaleX(0); }
    100% { transform: scaleX(1); }
  }
  @keyframes bg-fall {
    from { transform: translateY(-120px) rotate(0deg); }
    to { transform: translateY(1750px) rotate(420deg); }
  }
  @keyframes bg-shine {
    0%, 100% { transform: scale(0.55) rotate(0deg); opacity: 0.35; }
    50% { transform: scale(1.22) rotate(35deg); opacity: 1; }
  }
  @keyframes bg-tile-glow {
    0% { transform: scale(0.94); opacity: 0; }
    45% { transform: scale(1.05); opacity: 0.95; }
    100% { transform: scale(1.1); opacity: 0; }
  }
  @keyframes bg-nudge {
    0%, 100% { transform: translateX(0); }
    50% { transform: translateX(8px); }
  }
  @keyframes bg-step {
    0%, 100% { opacity: 1; }
  }
  /* count-up frames: hidden unless their own animation runs, so a
     finished frame never stays visible in <img> SVGs */
  [style*="bg-step "] { opacity: 0; animation-fill-mode: none !important; }
  [style*="bg-step-last "] { opacity: 0; }
  @keyframes bg-step-last {
    0%, 100% { opacity: 1; }
  }
"""


# ------------------------------------------------------------------ helpers


def _css(fonts: PosterFonts, weights: tuple[int, ...]) -> str:
    return _font_face_css(fonts, weights) + _EXTRA_CSS


def _felt(index: int) -> tuple[list[str], str]:
    """Felt table: flat colour, faint dot weave, warm lamp spotlight and
    a soft vignette."""
    defs = (
        '    <pattern id="felt" width="24" height="24" '
        'patternUnits="userSpaceOnUse"><circle cx="12" cy="12" r="1.6" '
        'fill="rgba(255,255,255,0.07)" /></pattern>\n'
        '    <radialGradient id="lamp" cx="0.5" cy="0.36" r="0.58">'
        '<stop offset="0" stop-color="#fff8e7" stop-opacity="0.16" />'
        '<stop offset="1" stop-color="#fff8e7" stop-opacity="0" />'
        "</radialGradient>\n"
        '    <radialGradient id="vignette" cx="0.5" cy="0.45" r="0.75">'
        '<stop offset="0.6" stop-color="#000" stop-opacity="0" />'
        '<stop offset="1" stop-color="#000" stop-opacity="0.35" />'
        "</radialGradient>"
    )
    body = [
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
        f'fill="{FELT[index]}" />',
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" fill="url(#felt)" />',
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" fill="url(#lamp)" />',
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
        'fill="url(#vignette)" />',
    ]
    return body, defs


def _sparkle(cx: float, cy: float, r: float, delay: float,
             color: str = GOLD_LIGHT) -> str:
    """Four-point tabletop star sparkle."""
    d = (
        f"M0 {-r:.1f} Q0 0 {r:.1f} 0 Q0 0 0 {r:.1f} "
        f"Q0 0 {-r:.1f} 0 Q0 0 0 {-r:.1f} Z"
    )
    return (
        f'  <g transform="translate({cx:.1f} {cy:.1f})">'
        f'<g class="in"{_loop("bg-shine", 2.4 + (cx % 1.4), delay)}>'
        f'<path d="{d}" fill="{color}" /></g></g>'
    )


def _count_frames(target: int, formatter: Callable[[int], str],
                  steps: int = 8) -> list[str]:
    """Ease-out sequence ending on the exact formatted target."""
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
    anchor: str = "start", extra: str = "", steps: int = 8,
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
                f' style="animation: bg-step {slot:.2f}s steps(1, end) '
                f'{t0:.2f}s 1 both;"'
            )
        else:
            anim = (
                f' style="animation: bg-step-last 0.01s steps(1, end) '
                f'{t0:.2f}s 1 both;"'
            )
        layers.append(
            f'<g{anim}>'
            + _text(x, y, label, size, fill, anchor=anchor, extra=extra)
            + "</g>"
        )
    return "".join(layers)


def _header(icons_dir: Path, text: SlideText, index: int,
            fonts: PosterFonts) -> str:
    """MWG logo card (left) and "Recap 2026 · Lượt n/5" chip (right)."""
    label = f"Recap {text.fill(text.year)} · Lượt {index + 1}/{SLIDE_COUNT}"
    label_w = _text_width(label, fonts.semibold, 24)
    cw = label_w + 48
    return (
        f'  <g class="in"{_anim("rc-drop", 0.5, 0.1)}>'
        f'<rect x="{MARGIN + 4}" y="62" width="196" height="76" rx="16" '
        f'fill="{SHADOW}" />'
        f'<rect x="{MARGIN}" y="56" width="196" height="76" rx="16" '
        f'fill="{CREAM}" />'
        f'<rect x="{MARGIN}" y="56" width="14" height="76" rx="7" '
        f'fill="{TRACK_COLORS[index]}" />'
        + _image_centered(icons_dir / "mwg_logo.png", MARGIN + 106, 94, 140)
        + f'<rect x="{CANVAS_W - MARGIN - cw:.1f}" y="68" width="{cw:.1f}" '
        f'height="52" rx="26" fill="{CREAM}" />'
        + _text(CANVAS_W - MARGIN - cw / 2, 102, label, 24, INK, 600,
                "middle")
        + "</g>"
    )


def _pawn(cx: float, base_y: float, color: str, scale: float = 1.0,
          extra: str = "") -> str:
    """Flat pawn standing on (cx, base_y)."""
    return (
        f'<g transform="translate({cx:g} {base_y:g}) scale({scale:g})"'
        f"{extra}>"
        '<ellipse cx="0" cy="2" rx="34" ry="8" fill="rgba(0,0,0,0.3)" />'
        f'<rect x="-30" y="-14" width="60" height="16" rx="7" '
        f'fill="{color}" />'
        f'<path d="M-20 -14 Q-12 -48 -10 -62 H10 Q12 -48 20 -14 Z" '
        f'fill="{color}" />'
        f'<rect x="-17" y="-68" width="34" height="9" rx="4.5" '
        f'fill="{color}" />'
        f'<circle cx="0" cy="-88" r="21" fill="{color}" />'
        '<circle cx="-7" cy="-95" r="6" fill="rgba(255,255,255,0.45)" />'
        '<path d="M-20 -14 Q-12 -48 -10 -62 H-3 Q-6 -40 -10 -14 Z" '
        'fill="rgba(255,255,255,0.18)" />'
        "</g>"
    )


_PIPS = {
    1: ((0.5, 0.5),),
    2: ((0.27, 0.27), (0.73, 0.73)),
    3: ((0.27, 0.27), (0.5, 0.5), (0.73, 0.73)),
    4: ((0.27, 0.27), (0.73, 0.27), (0.27, 0.73), (0.73, 0.73)),
    5: ((0.27, 0.27), (0.73, 0.27), (0.5, 0.5), (0.27, 0.73),
        (0.73, 0.73)),
    6: ((0.27, 0.25), (0.73, 0.25), (0.27, 0.5), (0.73, 0.5),
        (0.27, 0.75), (0.73, 0.75)),
}


def _die(cx: float, cy: float, size: float, value: int, rotation: float,
         delay: float, face: str = CREAM) -> str:
    """Flat die showing `value`, tumbling in with periodic lively rattle."""
    x, y = -size / 2, -size / 2
    pips = "".join(
        f'<circle cx="{x + px * size:.1f}" cy="{y + py * size:.1f}" '
        f'r="{size * 0.085:.1f}" fill="{INK}" />'
        for px, py in _PIPS[value]
    )
    return (
        f'  <g transform="translate({cx:g} {cy:g}) rotate({rotation:g})">'
        f'<g class="in"{_anim("bg-tumble", 0.8, delay)}>'
        f'<g class="in"{_loop("bg-rattle", 3.4, delay + 1.0)}>'
        f'<rect x="{x + 6:.1f}" y="{y + 8:.1f}" width="{size}" '
        f'height="{size}" rx="{size * 0.2:.1f}" fill="{SHADOW}" />'
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" '
        f'rx="{size * 0.2:.1f}" fill="{face}" />'
        f"{pips}</g></g></g>"
    )


def _card_shape(x: float, y: float, w: float, h: float, header: str,
                header_h: float, body_fill: str = CREAM,
                shadow: bool = True, r: float = 24) -> str:
    """Game card: rounded cream body with a coloured header band."""
    band = (
        f'<path d="M{x} {y + r} Q{x} {y} {x + r} {y} H{x + w - r} '
        f'Q{x + w} {y} {x + w} {y + r} V{y + header_h} H{x} Z" '
        f'fill="{header}" />'
    )
    return (
        (f'<rect x="{x + 7}" y="{y + 9}" width="{w}" height="{h}" '
         f'rx="{r}" fill="{SHADOW}" />' if shadow else "")
        + f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" '
        f'fill="{body_fill}" />'
        + band
    )


def _track(index: int) -> list[str]:
    """Score track: 5 spaces, the pawn hops onto the current one."""
    size, gap, y = 72, 24, 1450
    x0 = 450 - (SLIDE_COUNT * size + (SLIDE_COUNT - 1) * gap) / 2
    parts = []
    for i, color in enumerate(TRACK_COLORS):
        x = x0 + i * (size + gap)
        fill = color if i <= index else "rgba(255,255,255,0.16)"
        parts.append(
            f'<rect x="{x:.1f}" y="{y}" width="{size}" height="{size}" '
            f'rx="14" fill="{fill}" />'
            f'<rect x="{x + 6:.1f}" y="{y + 6}" width="{size - 12}" '
            f'height="{size - 12}" rx="10" fill="none" '
            'stroke="rgba(255,255,255,0.55)" stroke-width="3" />'
        )
    px = x0 + index * (size + gap) + size / 2
    step = -(size + gap) if index else 0
    hop = (
        f' style="--step: {step}px; animation: bg-advance 0.7s '
        'cubic-bezier(.3,.7,.4,1) 0.6s 1 both;"'
    )
    return [
        f'  <g{_anim("rc-fade", 0.4, 0.2, "linear")}>' + "".join(parts)
        + "</g>",
        f"  <g{hop}>" + _pawn(px, y + size / 2 + 10, CREAM, 0.62) + "</g>",
    ]


def _cream_lines(lines: Sequence[str], x: float, top: float, size: float,
                 delay: float, color: str = CREAM, step: float = 1.08,
                 anchor: str = "start", weight: int = 900) -> list[str]:
    return [
        f'  <g class="in"{_anim("rc-rise", 0.5, delay + i * 0.1)}>'
        + _text(x, top + i * size * step, line, size, color, weight,
                anchor, f' letter-spacing="{-0.012 * size:.2f}"')
        + "</g>"
        for i, line in enumerate(lines)
    ]


def _confetti_layer(pieces: Sequence[tuple[float, float, str]]) -> list[str]:
    """Falling festive tabletop confetti."""
    out = []
    for i, (x, delay, color) in enumerate(pieces):
        w, h = (14, 26) if i % 2 else (18, 18)
        out.append(
            f'  <g transform="translate({x} 0)"><g class="in"'
            f'{_loop("bg-fall", 5.5 + i % 3, delay, "linear")}>'
            f'<rect x="{-w / 2}" y="{-h / 2}" width="{w}" height="{h}" '
            f'rx="3" fill="{color}" /></g></g>'
        )
    return out


# ------------------------------------------------------------- image_1


def build_cover_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 1: the title, the year on a season card, a winding path of
    spaces ending at the start square with a bouncy pawn and rolling dice."""
    body, defs = _felt(0)
    body.append(_header(icons_dir, text, 0, fonts))
    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.black, 92, CANVAS_W - 2 * MARGIN)
               for line in lines)
    body += _cream_lines(lines, MARGIN, 290, size, 0.25)

    # Season card with the year
    year = text.fill(text.year)
    cx, cy, w, h = 450, 640, 640, 300
    year_px = _fit(year, fonts.black, 210, w - 80, -0.03)
    body.append(
        f'  <g transform="translate({cx} {cy}) rotate(-3)">'
        f'<g class="in"{_anim("bg-flip", 0.6, 0.5)}>'
        + _card_shape(-w / 2, -h / 2, w, h, RED, 64)
        + _text(0, -h / 2 + 44, "MÙA CHƠI", 28, CREAM, 600, "middle",
                ' letter-spacing="6"')
        + _text(0, -h / 2 + 64 + 0.76 * year_px + 18, year, year_px, INK,
                anchor="middle",
                extra=f' letter-spacing="{-0.03 * year_px:.2f}"')
        + "</g></g>"
    )
    body += [
        _sparkle(115, 515, 16, 0.9),
        _sparkle(795, 535, 18, 1.5),
        _sparkle(810, 770, 14, 2.0),
    ]

    # Winding path: row 1 left -> right, a turn, row 2 right -> left
    size, step = 80, 96
    colors = (RED, BLUE, YELLOW, GREEN, PURPLE, ORANGE)
    spaces = []
    for i in range(8):
        spaces.append((MARGIN + 8 + i * step, 860))
    spaces.append((MARGIN + 8 + 7 * step, 860 + step))
    for i in range(7, 1, -1):
        spaces.append((MARGIN + 8 + i * step, 860 + 2 * step))
    for k, (x, y) in enumerate(spaces):
        body.append(
            f'  <g class="in"{_anim("rc-pop", 0.35, 0.8 + k * 0.04)}>'
            f'<rect x="{x + 4}" y="{y + 6}" width="{size}" height="{size}" '
            f'rx="14" fill="{SHADOW}" />'
            f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="14" '
            f'fill="{colors[k % len(colors)]}" />'
            f'<rect x="{x + 7}" y="{y + 7}" width="{size - 14}" '
            f'height="{size - 14}" rx="9" fill="none" '
            'stroke="rgba(255,255,255,0.55)" stroke-width="3" /></g>'
        )
    # Start square joins the path's end
    label = text.fill(text.cover_ribbon)
    label_px = _fit(label, fonts.black, 40, 300)
    sx, sy, sw, sh = MARGIN, 860 + 2 * step - 4, 2 * step - 8, 88
    start_w = max(sw, _text_width(label, fonts.black, label_px, 1) + 160)
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.5, 1.3)}>'
        f'<rect x="{sx + 5}" y="{sy + 7 + 120}" width="{start_w:.1f}" '
        f'height="{sh + 30}" rx="20" fill="{SHADOW}" />'
        f'<rect x="{sx}" y="{sy + 120}" width="{start_w:.1f}" '
        f'height="{sh + 30}" rx="20" fill="{CREAM}" />'
        f'<rect x="{sx}" y="{sy + 120}" width="22" height="{sh + 30}" '
        f'rx="11" fill="{GREEN}" />'
        + _text(sx + 50, sy + 120 + (sh + 30) / 2 + 14, label, label_px, INK,
                extra=' letter-spacing="1"')
        + f'<g{_loop("bg-nudge", 1.3, 1.9)}>'
        f'<path d="M{sx + start_w - 66:.1f} {sy + 120 + (sh + 30) / 2} '
        f'h34 m-14 -14 l14 14 l-14 14" fill="none" stroke="{RED}" '
        'stroke-width="7" stroke-linecap="round" stroke-linejoin="round" />'
        "</g></g>"
    )
    # Pawn hopping on the first space of row 2's end, dice on the right
    px, py = MARGIN + 8 + 2 * step + size / 2, 860 + 2 * step + size - 8
    body.append(
        f'  <g class="in"{_anim("rc-drop", 0.5, 1.5)}>'
        f'<g class="in"{_loop("bg-hop", 1.05, 2.0)}>'
        + _pawn(px, py, RED, 0.95) + "</g></g>"
    )
    body += [
        _die(640, 1270, 96, 2, -14, 1.6),
        _die(770, 1250, 96, 6, 12, 1.75),
    ]
    body += _track(0)
    return _svg(width, height, body, defs, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_2


def _stat_card(y: float, header: str, label: str, amount: int,
               value_color: str, glyph: str, fonts: PosterFonts,
               rotation: float, delay: float, h: float = 250,
               max_px: float = 84) -> str:
    w = CANVAS_W - 2 * MARGIN
    x = MARGIN
    cx = x + w / 2
    mid = y + 70 + (h - 70) / 2  # centre of the card body
    r = 52 * (h - 70) / 180
    value = format_money(amount)
    value_px = _fit(value, fonts.black, max_px, w - 72 - 2 * r - 60, -0.02)
    extra = f' letter-spacing="{-0.02 * value_px:.2f}"'
    return (
        f'  <g transform="rotate({rotation} {cx} {y + h / 2})">'
        f'<g class="in"{_anim("bg-flip", 0.55, delay)}>'
        + _card_shape(x, y, w, h, header, 70)
        + _text(x + 40, y + 47, label, 28, CREAM, 600,
                extra=' letter-spacing="4"')
        + f'<circle cx="{x + 40 + r:.1f}" cy="{mid:.1f}" r="{r:.1f}" '
        f'fill="{header}" />'
        + _text(x + 40 + r, mid + 0.33 * r, glyph, r, CREAM,
                anchor="middle")
        + _count_up_text(
            x + 72 + 2 * r, mid + 0.36 * value_px, amount, format_money,
            value_px, value_color, delay + 0.18, 0.75, anchor="start",
            extra=extra, steps=7,
        )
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
    """Slide 2: energetic dice + ease-out count-up on the order count,
    then the total spend on a game card flipping in."""
    body, defs = _felt(1)
    body.append(_header(icons_dir, text, 1, fonts))
    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    count = format_count(data.order_count)
    count_px = _fit(count, fonts.black, 290, 560, -0.03)
    count_extra = f' letter-spacing="{-0.03 * count_px:.2f}"'
    body += _cream_lines([title], MARGIN, 320,
                         _fit(title, fonts.semibold, 48, 540), 0.25,
                         weight=600)
    count_base = 340 + 0.78 * count_px
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.6, 0.45)}>'
        + _count_up_text(
            MARGIN - 6, count_base, data.order_count, format_count,
            count_px, YELLOW, 0.48, 0.95, anchor="start", extra=count_extra,
            steps=9,
        )
        + "</g>"
    )
    body += _cream_lines([subtitle], MARGIN, count_base + 80,
                         _fit(subtitle, fonts.black, 52,
                              CANVAS_W - 2 * MARGIN), 0.75)
    body += [
        _die(730, 300, 104, 5, 14, 0.5),
        _die(780, 440, 84, 3, -10, 0.65),
        _sparkle(640, 225, 15, 1.0),
        _sparkle(830, 365, 14, 1.7),
    ]
    body.append(_stat_card(
        870, RED, text.fill(text.spend_label),
        data.total_spend, INK, "đ", fonts, -2, 1.0, h=320, max_px=110,
    ))
    body += _track(1)
    return _svg(width, height, body, defs, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_3


def _check(cx: float, cy: float, r: float = 24, delay: float = 0.0) -> str:
    """Green check disc with a drawn cream checkmark."""
    return (
        f'<g class="in"{_anim("rc-pop", 0.4, delay)}>'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{GREEN}" '
        f'stroke="{CREAM}" stroke-width="4" />'
        f'<path d="M{cx - r * 0.42:.1f} {cy + 1:.1f} l{r * 0.3:.1f} '
        f'{r * 0.3:.1f} l{r * 0.55:.1f} {-r * 0.6:.1f}" fill="none" '
        f'stroke="{CREAM}" stroke-width="{r * 0.24:.1f}" '
        'stroke-linecap="round" stroke-linejoin="round" '
        'stroke-dasharray="44" stroke-dashoffset="44"'
        f'{_anim("rc-draw", 0.36, delay + 0.12, "ease-out")} /></g>'
    )


def _stepped_board_counter(
    x: float, y: float, total: int, visited_delays: list[float],
) -> str:
    """Pure-CSS stepped counter 0/6 -> 1/6 -> ... -> n/6 synced to tiles."""
    n = len(visited_delays)
    if n == 0:
        return _text(x, y, f"0/{total}", 112, YELLOW,
                     extra=' letter-spacing="-2"')
    layers = []
    t_first = visited_delays[0]
    layers.append(
        f'<g style="animation: bg-step {t_first:.2f}s steps(1, end) '
        '0.00s 1 both;">'
        + _text(x, y, f"0/{total}", 112, YELLOW,
                extra=' letter-spacing="-2"')
        + "</g>"
    )
    for k, delay in enumerate(visited_delays, start=1):
        label = f"{k}/{total}"
        if k < n:
            dur = max(0.08, visited_delays[k] - delay)
            anim = (
                f' style="animation: bg-step {dur:.2f}s steps(1, end) '
                f'{delay:.2f}s 1 both;"'
            )
        else:
            anim = (
                f' style="animation: bg-step-last 0.01s steps(1, end) '
                f'{delay:.2f}s 1 both;"'
            )
        layers.append(
            f'<g{anim}>'
            + _text(x, y, label, 112, YELLOW, extra=' letter-spacing="-2"')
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
    """Slide 3: a board of 6 property cards, sequential tile light-up with
    bouncy pawns, drawn checks and stepped 0/6 -> n/6 counter."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    body, defs = _felt(2)
    defs += (
        '\n    <filter id="grey"><feColorMatrix type="matrix" values="'
        '.2 .5 .1 0 0  .2 .5 .1 0 0  .2 .5 .1 0 0  0 0 0 1 0" />'
        "</filter>"
    )
    body.append(_header(icons_dir, text, 2, fonts))
    lines = text.lines(text.network_title)[:2]
    size = min(_fit(line, fonts.black, 64, CANVAS_W - 2 * MARGIN)
               for line in lines)
    body += _cream_lines(lines, MARGIN, 250, size, 0.25)

    lit_delays: dict[str, float] = {}
    visited_order: list[float] = []
    for chain in CHAINS:
        if chain in visited_set:
            t_lit = 1.05 + len(visited_order) * 0.28
            lit_delays[chain] = t_lit
            visited_order.append(t_lit)

    count = f"{len(visited_set)}/{len(CHAINS)}"
    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    count_w = _text_width(count, fonts.black, 112, -2)
    counter_y = 250 + size * 1.08 + 140
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.6, 0.5)}>'
        + _stepped_board_counter(MARGIN, counter_y, len(CHAINS),
                                 visited_order)
        + (_text(MARGIN + count_w + 22, counter_y - 8, unit, 42,
                 CREAM, 600) if unit else "")
        + "</g>"
    )

    for i, chain in enumerate(CHAINS):
        lit = chain in visited_set
        x, y = CARD_X[i % 2], CARD_Y[i // 2]
        logo = brands_dir / f"{chain}.png"
        ratio = _image_ratio(str(logo))
        logo_w = min(CARD_W - 80, 96 / ratio)
        body_cy = y + 54 + (CARD_H - 54) / 2
        state = "lit" if lit else "dim"
        if lit:
            t_lit = lit_delays[chain]
            card = (
                f'<g class="in"{_anim("bg-tile-glow", 0.7, t_lit)}>'
                f'<rect x="{x - 7}" y="{y - 7}" width="{CARD_W + 14}" '
                f'height="{CARD_H + 14}" rx="30" fill="none" '
                f'stroke="{YELLOW}" stroke-width="6" /></g>'
                + _card_shape(x, y, CARD_W, CARD_H, CHAIN_COLORS[i], 54)
                + _text(x + 28, y + 37, f"Ô {i + 1:02d}", 24, CREAM, 600,
                        extra=' letter-spacing="3"')
                + _image_centered(logo, x + CARD_W / 2, body_cy - 8, logo_w)
                + f'<g class="in"{_loop("bg-hop", 1.3 + (i % 3) * 0.2, t_lit)}'
                + ">"
                + _pawn(x + 44, y + CARD_H - 14, CHAIN_COLORS[i], 0.42)
                + "</g>"
                + _check(x + CARD_W - 30, y + 27, 22, t_lit + 0.05)
            )
            card_delay = 0.75 + i * 0.09
        else:
            card = (
                f'<rect x="{x + 1.5}" y="{y + 1.5}" width="{CARD_W - 3}" '
                f'height="{CARD_H - 3}" rx="23" '
                'fill="rgba(255,255,255,0.08)" '
                'stroke="rgba(255,255,255,0.35)" stroke-width="3" '
                'stroke-dasharray="12 10" />'
                + _text(x + 28, y + 37, f"Ô {i + 1:02d}", 24,
                        "rgba(255,248,231,0.5)", 600,
                        extra=' letter-spacing="3"')
                + f'<rect x="{x + 30}" y="{body_cy - 62:.1f}" '
                f'width="{CARD_W - 60}" height="116" rx="16" '
                'fill="rgba(255,255,255,0.75)" />'
                + _image_centered(logo, x + CARD_W / 2, body_cy - 4,
                                  logo_w * 0.92,
                                  ' filter="url(#grey)" opacity="0.4"')
            )
            card_delay = 0.8 + i * 0.12
        body.append(
            f'  <g class="in station {state}-{chain}"'
            f'{_anim("bg-flip", 0.5, card_delay)}>{card}</g>'
        )
    body += _track(2)
    return _svg(width, height, body, defs, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_4


_WIN_CONFETTI = (
    (110, -0.5, YELLOW), (240, -2.8, CREAM), (680, -1.4, YELLOW),
    (800, -3.7, ORANGE), (390, -4.6, GREEN), (540, -2.1, BLUE),
)


def _trophy(cx: float, cy: float, s: float, color: str = YELLOW) -> str:
    """Flat trophy cup centred on (cx, cy), about 60*s tall."""
    return (
        f'<g transform="translate({cx:g} {cy:g}) scale({s:g})">'
        f'<path d="M-22 -30 H22 V-6 Q22 16 0 18 Q-22 16 -22 -6 Z" '
        f'fill="{color}" />'
        f'<path d="M-22 -24 Q-36 -24 -36 -12 Q-36 2 -20 4" fill="none" '
        f'stroke="{color}" stroke-width="6" />'
        f'<path d="M22 -24 Q36 -24 36 -12 Q36 2 20 4" fill="none" '
        f'stroke="{color}" stroke-width="6" />'
        f'<rect x="-6" y="16" width="12" height="12" fill="{color}" />'
        f'<rect x="-18" y="28" width="36" height="8" rx="3" '
        f'fill="{color}" />'
        '<path d="M-12 -24 V-8" stroke="rgba(255,255,255,0.75)" '
        'stroke-width="5" stroke-linecap="round" />'
        "</g>"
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
    """Slide 4: the winner's card with golden trophy shine and celebratory
    confetti, the "#1" rosette, the chain's name and order count."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    body, defs = _felt(3)
    defs += (
        '\n    <radialGradient id="trophy-glow" cx="0.5" cy="0.5" r="0.5">'
        '<stop offset="0" stop-color="#ffe57f" stop-opacity="0.45" />'
        '<stop offset="1" stop-color="#ffe57f" stop-opacity="0" />'
        "</radialGradient>"
    )
    body += _confetti_layer(_WIN_CONFETTI)
    body.append(_header(icons_dir, text, 3, fonts))
    lines = _wrap(text.fill(text.top_chain_title), fonts.black, 56,
                  CANVAS_W - 2 * MARGIN)[:2]
    body += _cream_lines(lines, MARGIN, 260, 56, 0.25, step=1.2)

    w, h = 640, 420
    x, y = 450 - w / 2, 470
    logo = brands_dir / f"{chain}.png"
    ratio = _image_ratio(str(logo))
    logo_w = min(w - 140, 170 / ratio)
    body.append(
        f'  <circle cx="450" cy="{y + 120}" r="360" fill="url(#trophy-glow)"'
        f'{_anim("rc-fade", 0.7, 0.4, "linear")} />'
    )
    body.append(
        f'  <g transform="rotate(-2 450 {y + h / 2})">'
        f'<g class="in"{_anim("bg-flip", 0.6, 0.5)}>'
        + _card_shape(x, y, w, h, YELLOW, 110)
        + _trophy(450, y + 58, 1.25, CREAM)
        + _image_centered(logo, 450, y + 110 + (h - 110) / 2, logo_w)
        + "</g></g>"
    )
    body += [
        _sparkle(365, y + 48, 16, 0.9, CREAM),
        _sparkle(535, y + 52, 18, 1.4, CREAM),
        _sparkle(135, y + 200, 16, 1.8, GOLD_LIGHT),
        _sparkle(775, y + 290, 18, 1.2, GOLD_LIGHT),
    ]
    # "#1" rosette with ribbon tails
    rx, ry = x + w - 30, y + 20
    petals = "".join(
        f'<circle cx="{rx + 70 * math.cos(math.radians(a)):.1f}" '
        f'cy="{ry + 70 * math.sin(math.radians(a)):.1f}" r="22" '
        f'fill="{RED}" />'
        for a in range(0, 360, 30)
    )
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.55, 1.1)}>'
        f'<path d="M{rx - 34} {ry + 40} L{rx - 58} {ry + 150} '
        f'L{rx - 30} {ry + 132} L{rx - 14} {ry + 160} L{rx} {ry + 50} Z" '
        f'fill="{BLUE}" />'
        f'<path d="M{rx + 34} {ry + 40} L{rx + 58} {ry + 150} '
        f'L{rx + 30} {ry + 132} L{rx + 14} {ry + 160} L{rx} {ry + 50} Z" '
        f'fill="{BLUE}" />'
        + petals
        + f'<circle cx="{rx}" cy="{ry}" r="72" fill="{RED}" />'
        f'<circle cx="{rx}" cy="{ry}" r="58" fill="{CREAM}" />'
        + _text(rx, ry + 22, "#1", 62, RED, anchor="middle",
                extra=' letter-spacing="-2"')
        + "</g>"
    )
    name_px = _fit(chain_label, fonts.black, 90, CANVAS_W - 2 * MARGIN,
                   -0.02)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.55, 1.35)}>'
        + _text(450, 1040, chain_label, name_px, CREAM, anchor="middle",
                extra=f' letter-spacing="{-0.02 * name_px:.2f}"')
        + "</g>"
    )
    label = text.fill(text.top_chain_orders, orders=orders)
    pill_px = _fit(label, fonts.black, 46, 680)
    pill_w = _text_width(label, fonts.black, pill_px) + 110
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.6)}>'
        f'<rect x="{450 - pill_w / 2 + 6:.1f}" y="1106" '
        f'width="{pill_w:.1f}" height="100" rx="50" fill="{SHADOW}" />'
        f'<rect x="{450 - pill_w / 2:.1f}" y="1098" width="{pill_w:.1f}" '
        f'height="100" rx="50" fill="{YELLOW}" />'
        + _text(450, 1164, label, pill_px, INK, anchor="middle")
        + "</g>"
    )
    body += [
        f'  <g class="in"{_anim("rc-drop", 0.5, 1.8)}>'
        f'<g class="in"{_loop("bg-hop", 1.1, 2.3)}>'
        + _pawn(150, 1330, YELLOW, 0.9) + "</g></g>",
        _die(760, 1290, 88, 1, 12, 1.9),
    ]
    body += _track(3)
    return _svg(width, height, body, defs, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_5


_CONFETTI = (
    (90, 0, RED), (190, -2.1, YELLOW), (300, -4.3, BLUE), (420, -1.2, GREEN),
    (520, -3.4, PURPLE), (630, -0.6, ORANGE), (730, -2.8, YELLOW),
    (820, -5.0, RED), (140, -5.6, GREEN), (370, -3.0, ORANGE),
    (580, -4.8, BLUE), (770, -1.7, PURPLE), (250, -0.9, GOLD_LIGHT),
    (480, -2.4, CREAM), (690, -4.0, RED), (850, -1.1, GREEN),
)


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 5: the finish line: checkered banner, rich confetti shower,
    golden trophy sparkles, the greeting and finish square with pawns."""
    body, defs = _felt(4)
    defs += (
        '\n    <pattern id="checker" width="40" height="40" '
        'patternUnits="userSpaceOnUse">'
        f'<rect width="40" height="40" fill="{CREAM}" />'
        f'<rect width="20" height="20" fill="{INK}" />'
        f'<rect x="20" y="20" width="20" height="20" fill="{INK}" />'
        "</pattern>\n"
        '    <radialGradient id="win-aura" cx="0.5" cy="0.5" r="0.5">'
        '<stop offset="0" stop-color="#f1c40f" stop-opacity="0.32" />'
        '<stop offset="1" stop-color="#f1c40f" stop-opacity="0" />'
        "</radialGradient>"
    )
    body += _confetti_layer(_CONFETTI)
    body.append(_header(icons_dir, text, 4, fonts))
    body.append(
        f'  <g class="left"{_anim("rc-wipe", 0.7, 0.3)}>'
        '<rect x="0" y="190" width="900" height="80" fill="url(#checker)" '
        'transform="rotate(-3 450 230)" /></g>'
    )
    title = text.fill(text.outro_title)
    year = text.fill(text.next_year)
    wish = text.fill(text.outro_wish)
    title_px = _fit(title, fonts.black, 82, CANVAS_W - 2 * MARGIN, -0.02)
    year_px = _fit(year, fonts.black, 300, CANVAS_W - 2 * MARGIN, -0.04)
    body.append(
        f'  <circle cx="450" cy="610" r="320" fill="url(#win-aura)"'
        f'{_anim("rc-fade", 0.7, 0.6, "linear")} />'
    )
    body += _cream_lines([title], 450, 440, title_px, 0.5, anchor="middle")
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.7, 0.75)}>'
        + _text(450, 460 + 0.8 * year_px, year, year_px, YELLOW,
                anchor="middle",
                extra=f' letter-spacing="{-0.04 * year_px:.2f}"')
        + "</g>"
    )
    body += [
        _sparkle(120, 560, 20, 0.8, GOLD_LIGHT),
        _sparkle(785, 575, 22, 1.3, GOLD_LIGHT),
        _sparkle(155, 1020, 16, 1.9, CREAM),
        _sparkle(750, 1015, 18, 1.1, GOLD_LIGHT),
    ]
    wish_px = _fit(wish, fonts.semibold, 36, CANVAS_W - 2 * MARGIN,
                   min_size=26)
    body += _cream_lines([wish], 450, 460 + 0.8 * year_px + 90, wish_px,
                         1.0, anchor="middle", weight=600)

    # Finish square with the MWG logo, pawns arriving
    w, h = 460, 230
    x, y = 450 - w / 2, 960
    body.append(
        f'  <g class="in"{_anim("bg-flip", 0.6, 1.2)}>'
        + _card_shape(x, y, w, h, INK, 64)
        + f'<rect x="{x}" y="{y + 52}" width="{w}" height="12" '
        'fill="url(#checker)" />'
        + _text(450, y + 44, "VỀ ĐÍCH", 30, CREAM, 600, "middle",
                ' letter-spacing="8"')
        + _image_centered(icons_dir / "mwg_logo.png", 450,
                          y + 64 + (h - 64) / 2, 230)
        + "</g>"
    )
    for i, (px, color) in enumerate(((150, RED), (260, BLUE),
                                     (640, GREEN), (750, PURPLE))):
        body.append(
            f'  <g class="in"{_anim("rc-drop", 0.45, 1.5 + i * 0.12)}>'
            f'<g class="in"{_loop("bg-hop", 0.95 + i * 0.14, 2.0 + i * 0.2)}>'
            + _pawn(px, 1300, color, 0.8) + "</g></g>"
        )
    body += _track(4)
    return _svg(width, height, body, defs, _css(fonts, (600, 900)))
