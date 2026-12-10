# The 5 recap slides in a calm "zen minimal" style: rice paper with a faint
# fibre texture, sumi ink, one vermilion accent (a square seal), a brush
# enso circle that draws itself, thin bamboo / pine / plum line art and a
# lot of empty space. No 3D artwork.
#   image_1  cover: the year inside a large enso, "Cùng MWG nhìn lại", the
#            MWG seal and a quiet "BẮT ĐẦU NÀO →" line
#   image_2  the order count, then savings and total spend as ruled rows
#   image_3  "n/6" in a small enso and 6 paper cards, the visited chains
#            stamped with a vermilion seal
#   image_4  the most bought chain: logo card inside an enso, "#1" seal,
#            name and order count
#   image_5  a plum branch, "Chúc mừng năm mới", the new year in an enso
# Every slide has the MWG logo, "RECAP <year>" and "— 0n / 05 —".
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

PAPER = "#f5f0e6"
INK = "#1f1f1f"
SEAL = "#c8372d"
MUTED = "rgba(31,31,31,0.5)"
FAINT = "rgba(31,31,31,0.14)"

SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
LEFT = 140  # text column
RULE_X = 100  # vertical hairline of the text column

# image_3 cards
CARD_W, CARD_H = 300, 130
CARD_X = (140, 470)
CARD_Y = (780, 940, 1100)

_ZEN_DEFS = (
    '    <radialGradient id="zn-wash" cx="50%" cy="46%" r="62%">'
    '<stop offset="0%" stop-color="#fffdf8" stop-opacity="0.72" />'
    '<stop offset="70%" stop-color="#ede3cf" stop-opacity="0.18" />'
    '<stop offset="100%" stop-color="#d8c8ab" stop-opacity="0.28" />'
    "</radialGradient>\n"
    '    <radialGradient id="zn-ink-glow" cx="50%" cy="50%" r="50%">'
    '<stop offset="0%" stop-color="#c8372d" stop-opacity="0.11" />'
    '<stop offset="55%" stop-color="#1f1f1f" stop-opacity="0.05" />'
    '<stop offset="100%" stop-color="#1f1f1f" stop-opacity="0" />'
    "</radialGradient>"
)

_EXTRA_CSS = """
  @keyframes zn-stamp {
    0% { opacity: 0; transform: scale(1.7) rotate(-6deg); }
    60% { opacity: 1; transform: scale(0.95); }
    100% { opacity: 1; transform: scale(1); }
  }
  @keyframes zn-sway {
    0%, 100% { transform: rotate(-1.5deg); }
    50% { transform: rotate(1.5deg); }
  }
  @keyframes zn-breathe {
    0%, 100% { opacity: 0.72; }
    50% { opacity: 1; }
  }
  @keyframes zn-petal {
    0% { opacity: 0; transform: translate(0, 0) rotate(0deg); }
    18% { opacity: 0.78; }
    82% { opacity: 0.65; }
    100% { opacity: 0; transform: translate(-110px, 240px) rotate(135deg); }
  }
  @keyframes zn-step-on {
    0% { opacity: 1; }
    100% { opacity: 0; }
  }
  @keyframes zn-step-hold {
    from { opacity: 0; }
    to { opacity: 1; }
  }
  .sway { transform-box: fill-box; transform-origin: center bottom; }
"""


# ------------------------------------------------------------------ helpers


def _css(fonts: PosterFonts, weights: tuple[int, ...]) -> str:
    return _font_face_css(fonts, weights) + _EXTRA_CSS


def _rand(seed: str) -> bytes:
    return hashlib.sha256(seed.encode("utf-8")).digest()


def _paper(seed: str) -> list[str]:
    """Rice paper: flat colour, warm washi wash and faint fibre strokes."""
    body = [
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" fill="{PAPER}" />',
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
        'fill="url(#zn-wash)" />',
    ]
    digest = _rand(seed) * 2
    fibres = []
    for i in range(0, 56, 2):
        x = digest[i] / 255 * CANVAS_W
        y = digest[i + 1] / 255 * CANVAS_H
        length = 20 + digest[i] % 40
        bend = (digest[i + 1] % 21) - 10
        angle = math.radians((digest[i] * 7) % 180)
        dx, dy = math.cos(angle) * length, math.sin(angle) * length
        fibres.append(
            f"M{x:.0f} {y:.0f} q{dx / 2 + bend:.0f} {dy / 2 - bend:.0f} "
            f"{dx:.0f} {dy:.0f}"
        )
    body.append(
        f'  <path d="{" ".join(fibres)}" fill="none" '
        'stroke="rgba(120,100,70,0.16)" stroke-width="1.2" '
        'stroke-linecap="round" />'
    )
    return body


def _chrome(index: int, icons_dir: Path, text: SlideText) -> list[str]:
    """MWG logo (top left), "RECAP 2026" (top right), "— 0n / 05 —"."""
    return [
        f'  <g{_anim("rc-fade", 0.8, 0.1, "linear")}>'
        + _image_centered(icons_dir / "mwg_logo.png", 120, 100, 120)
        + _text(CANVAS_W - 60, 108, f"RECAP {text.fill(text.year)}", 20,
                MUTED, 600, "end", ' letter-spacing="6"')
        + _text(450, 1548,
                f"— {index + 1:02d} / {SLIDE_COUNT:02d} —", 20, MUTED, 600,
                "middle", ' letter-spacing="5"')
        + "</g>"
    ]


def _enso(uid: str, cx: float, cy: float, r: float, width: float,
          delay: float, start: float = -64, sweep: float = 322,
          duration: float = 1.6) -> tuple[str, str]:
    """Brush enso: a filled stroke of varying width (heavy start, dry
    tapering tail), revealed by an animated mask. Returns (defs, body)."""
    steps = 72
    outer, inner, centre = [], [], []
    for i in range(steps + 1):
        t = i / steps
        a = math.radians(start + sweep * t)
        head = min(1.0, t / 0.06) ** 0.6
        tail = 1 - 0.82 * t ** 1.4
        wobble = 1 + 0.08 * math.sin(7 * a) + 0.04 * math.sin(13 * a)
        w = width * max(0.08, head * tail * wobble)
        rr = r * (1 + 0.012 * math.sin(4 * a + 1))
        cos, sin = math.cos(a), math.sin(a)
        outer.append((cx + (rr + w / 2) * cos, cy + (rr + w / 2) * sin))
        inner.append((cx + (rr - w / 2) * cos, cy + (rr - w / 2) * sin))
        centre.append((cx + rr * cos, cy + rr * sin))
    pts = outer + inner[::-1]
    shape = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + " Z"
    line = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in centre)
    defs = (
        f'    <mask id="enso-{uid}" maskUnits="userSpaceOnUse" x="0" y="0" '
        f'width="{CANVAS_W}" height="{CANVAS_H}">'
        f'<path d="{line}" fill="none" stroke="#ffffff" '
        f'stroke-width="{width * 1.8:.0f}" stroke-linecap="round" '
        'pathLength="100" stroke-dasharray="100" stroke-dashoffset="100"'
        f'{_anim("rc-draw", duration, delay, "cubic-bezier(.4,.1,.3,1)")} />'
        "</mask>"
    )
    body = (
        f'  <path d="{shape}" fill="{INK}" opacity="0.92" '
        f'mask="url(#enso-{uid})" />'
    )
    return defs, body


def _seal(cx: float, cy: float, size: float, label: str, px: float,
          rotation: float, delay: float) -> str:
    """Square vermilion seal with an inner paper border, stamped."""
    s = size / 2
    return (
        f'  <g transform="rotate({rotation} {cx} {cy})">'
        f'<g class="in"{_anim("zn-stamp", 0.45, delay)}>'
        f'<rect x="{cx - s:.1f}" y="{cy - s:.1f}" width="{size}" '
        f'height="{size}" rx="6" fill="{SEAL}" />'
        f'<rect x="{cx - s + 7:.1f}" y="{cy - s + 7:.1f}" '
        f'width="{size - 14}" height="{size - 14}" rx="3" fill="none" '
        f'stroke="{PAPER}" stroke-width="2" />'
        + _text(cx, cy + px * 0.36, label, px, PAPER, anchor="middle")
        + "</g></g>"
    )


def _hairline(x0: float, y0: float, x1: float, y1: float, delay: float,
              color: str = FAINT, width: float = 2) -> str:
    return (
        f'  <path d="M{x0:g} {y0:g} L{x1:g} {y1:g}" stroke="{color}" '
        f'stroke-width="{width:g}" stroke-linecap="round" '
        'pathLength="100" stroke-dasharray="100" stroke-dashoffset="100"'
        f'{_anim("rc-draw", 0.9, delay, "ease-out")} />'
    )


def _leaf(x: float, y: float, length: float, angle: float) -> str:
    """Slender bamboo leaf pointing at `angle` degrees."""
    w = length * 0.16
    return (
        f'<path d="M0 0 Q{length * 0.45:.1f} {-w:.1f} {length:.1f} 0 '
        f'Q{length * 0.45:.1f} {w:.1f} 0 0 Z" fill="{INK}" opacity="0.8" '
        f'transform="translate({x:.1f} {y:.1f}) rotate({angle})" />'
    )


def _bamboo(x: float, bottom: float, height: float, delay: float,
            flip: bool = False) -> str:
    """Thin bamboo stalk with nodes and a few leaves, swaying slightly."""
    top = bottom - height
    nodes = "".join(
        f'<path d="M{x - 7} {y:.0f} H{x + 7}" stroke="{INK}" '
        'stroke-width="2.5" stroke-linecap="round" />'
        for y in [bottom - k * height / 4 for k in range(1, 4)]
    )
    low_leaf = 170 if flip else -10
    leaves = (
        _leaf(x, top + height * 0.28, 110, -30 if not flip else -150)
        + _leaf(x, top + height * 0.28, 90, 8 if not flip else 172)
        + _leaf(x, top + height * 0.55, 80, low_leaf)
    )
    return (
        f'  <g class="sway"{_loop("zn-sway", 6.0, delay)}>'
        f'<g{_anim("rc-fade", 1.2, delay, "linear")}>'
        f'<path d="M{x} {bottom} L{x} {top}" stroke="{INK}" '
        'stroke-width="4" stroke-linecap="round" opacity="0.85" />'
        + nodes + leaves + "</g></g>"
    )


def _blossom(x: float, y: float, r: float) -> str:
    """Plum blossom: 5 vermilion petals, a paper centre."""
    petals = "".join(
        f'<circle cx="{x + math.cos(math.radians(k * 72 - 90)) * r:.1f}" '
        f'cy="{y + math.sin(math.radians(k * 72 - 90)) * r:.1f}" '
        f'r="{r * 0.72:.1f}" fill="{SEAL}" />'
        for k in range(5)
    )
    return petals + f'<circle cx="{x}" cy="{y}" r="{r * 0.4:.1f}" ' \
        f'fill="{PAPER}" />'


def _petal(x: float, y: float, r: float, color: str,
           delay: float, dur: float = 8.5) -> str:
    """Delicate drifting sakura or bamboo petal."""
    return (
        f'  <g class="in"{_loop("zn-petal", dur, delay, "ease-in-out")}>'
        f'<path d="M{x:.1f} {y:.1f} '
        f'Q{x + r:.1f} {y - r * 0.6:.1f} {x + r * 1.6:.1f} {y:.1f} '
        f'Q{x + r:.1f} {y + r * 0.6:.1f} {x:.1f} {y:.1f} Z" '
        f'fill="{color}" /></g>'
    )


def _ink_glow(cx: float, cy: float, r: float, delay: float = 0.6) -> str:
    """Subtle warm sumi/vermilion ink-wash halo breathing calmly."""
    return (
        f'  <g{_loop("zn-breathe", 5.2, delay, "ease-in-out")}>'
        f'<circle cx="{cx:g}" cy="{cy:g}" r="{r:g}" '
        'fill="url(#zn-ink-glow)" /></g>'
    )


def _countup_values(target: int, steps: int = 8) -> list[int]:
    """Ease-out integer progression ending at target."""
    if target <= 0:
        return [0]
    vals: list[int] = [0]
    for i in range(1, steps):
        frac = 1 - (1 - i / steps) ** 2
        v = int(round(target * frac))
        if v > vals[-1] and v < target:
            vals.append(v)
    vals.append(target)
    return vals


def _stepped_frames(
    frames: Sequence[str], start: float, dur: float,
) -> str:
    """Pure-CSS steps(1, end) sequence holding the final frame."""
    if len(frames) <= 1:
        return frames[0] if frames else ""
    slot = dur / (len(frames) - 1)
    parts = []
    for i, content in enumerate(frames[:-1]):
        t = start + i * slot
        style = (
            f' style="opacity:0;animation:zn-step-on {slot:.3f}s '
            f'steps(1, end) {t:.3f}s 1;"'
        )
        parts.append(f"<g{style}>{content}</g>")
    t_end = start + (len(frames) - 1) * slot
    end_style = (
        f' style="opacity:0;animation:zn-step-hold 0.01s '
        f'steps(1, end) {t_end:.3f}s 1 forwards;"'
    )
    parts.append(f"<g{end_style}>{frames[-1]}</g>")
    return "".join(parts)


def _text_block(x: float, y: float, value: str, size: float, color: str,
                delay: float, weight: int = 900, anchor: str = "start",
                tracking: float = 0.0) -> str:
    extra = f' letter-spacing="{tracking:.2f}"' if tracking else ""
    return (
        f'  <g class="in"{_anim("rc-rise", 0.7, delay)}>'
        + _text(x, y, value, size, color, weight, anchor, extra)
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
    """Slide 1: the year inside a large enso, the title under it, the MWG
    seal and a quiet start line."""
    body = _paper("cover")
    body += _chrome(0, icons_dir, text)
    enso_defs, enso = _enso("cover", 450, 640, 250, 38, 0.3)
    body.append(enso)
    year = text.fill(text.year)
    year_px = _fit(year, fonts.black, 170, 380, -0.03)
    body.append(_text_block(450, 640 + year_px * 0.36, year, year_px, INK,
                            1.2, anchor="middle",
                            tracking=-0.03 * year_px))
    body.append(_seal(668, 868, 92, "MWG", 26, 4, 1.9))

    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.black, 76, 720) for line in lines)
    for i, line in enumerate(lines):
        body.append(_text_block(450, 1060 + i * size * 1.15, line, size,
                                INK, 1.5 + i * 0.15, anchor="middle",
                                tracking=-0.01 * size))

    label = text.fill(text.cover_ribbon)
    label_w = _text_width(label, fonts.semibold, 24, 6)
    ly = 1330
    body.append(
        f'  <g class="in"{_anim("rc-fade", 0.8, 2.2, "linear")}>'
        + _text(450, ly, label, 24, INK, 600, "middle",
                ' letter-spacing="6"')
        + f'<path d="M{450 - label_w / 2:.1f} {ly + 30} '
        f'H{450 + label_w / 2 + 20:.1f} m-12 -8 l12 8 l-12 8" fill="none" '
        f'stroke="{INK}" stroke-width="2" stroke-linecap="round" '
        'stroke-linejoin="round" /></g>'
    )
    body.append(_bamboo(96, 1500, 520, 0.8))
    body.append(_bamboo(820, 1480, 360, 1.2, flip=True))
    body += [
        _petal(740, 310, 11, INK, 0.6, 9.0),
        _petal(240, 260, 9, SEAL, 2.2, 8.2),
        _petal(680, 940, 10, INK, 3.8, 9.5),
    ]
    return _svg(width, height, body, _ZEN_DEFS + "\n" + enso_defs,
                _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_2


def _ledger_row(y: float, label: str, amount: int, color: str,
                fonts: PosterFonts, delay: float) -> list[str]:
    final = format_money(amount)
    value_px = _fit(final, fonts.black, 70, 680, -0.02)
    vals = _countup_values(max(0, int(amount)), steps=6)
    extra = f' letter-spacing="{-0.02 * value_px:.2f}"'
    frames = [
        _text(LEFT - 3, y + 84, format_money(v), value_px, color,
              extra=extra)
        for v in vals
    ]
    return [
        _text_block(LEFT, y, label, 22, MUTED, delay, 600, tracking=6),
        f'  <g class="in"{_anim("rc-rise", 0.6, delay + 0.12)}>'
        + _stepped_frames(frames, delay + 0.3, 0.7)
        + "</g>",
        _hairline(LEFT, y + 130, 800, y + 130, delay + 0.3),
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
    """Slide 2: a left text column on a hairline; the order count large in
    ink, then savings and total spend as ruled rows."""
    body = _paper("spending")
    body += _chrome(1, icons_dir, text)
    body.append(_hairline(RULE_X, 260, RULE_X, 1420, 0.2))
    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    count = format_count(data.order_count)
    # stays clear of the enso on the right
    count_px = _fit(count, fonts.black, 250, 460, -0.04)
    count_base = 360 + 0.76 * count_px
    enso_defs, enso = _enso("spend", 720, 470, 96, 16, 0.4, sweep=300,
                            duration=1.2)
    count_vals = _countup_values(max(0, int(data.order_count)), steps=8)
    count_frames = [
        _text(LEFT - 8, count_base, format_count(v), count_px, INK,
              extra=f' letter-spacing="{-0.04 * count_px:.2f}"')
        for v in count_vals
    ]
    body += [
        enso,
        _text_block(LEFT, 330, title, _fit(title, fonts.semibold, 36, 520),
                    INK, 0.3, 600),
        f'  <g class="in"{_anim("rc-fade", 0.8, 0.55, "linear")}>'
        + _stepped_frames(count_frames, 0.65, 0.9)
        + "</g>",
        _text_block(LEFT, count_base + 76, subtitle,
                    _fit(subtitle, fonts.black, 46, 660), INK, 0.9),
    ]
    row_y = max(count_base + 250, 880)
    body += _ledger_row(row_y, text.fill(text.savings_label),
                        data.savings, SEAL, fonts, 1.2)
    body += _ledger_row(row_y + 210, text.fill(text.spend_label),
                        data.total_spend, INK, fonts, 1.5)
    body.append(_bamboo(830, 1500, 300, 1.0, flip=True))
    return _svg(width, height, body, _ZEN_DEFS + "\n" + enso_defs,
                _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_3


def _stamp_dot(cx: float, cy: float, delay: float) -> str:
    return (
        f'  <g class="in"{_anim("zn-stamp", 0.4, delay)}>'
        f'<rect x="{cx - 17}" y="{cy - 17}" width="34" height="34" rx="4" '
        f'fill="{SEAL}" transform="rotate(6 {cx} {cy})" />'
        f'<path d="M{cx - 8} {cy} l5 6 l11 -12" fill="none" '
        f'stroke="{PAPER}" stroke-width="3.5" stroke-linecap="round" '
        'stroke-linejoin="round" pathLength="100" stroke-dasharray="100" '
        'stroke-dashoffset="100"'
        f'{_anim("rc-draw", 0.34, delay + 0.14, "ease-out")} /></g>'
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
    """Slide 3: "n/6" in a small enso and 6 paper cards with thin ink
    borders; the visited chains are stamped with the vermilion seal."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    body = _paper("network")
    body += _chrome(2, icons_dir, text)
    lines = text.lines(text.network_title)[:2]
    size = min(_fit(line, fonts.black, 60, 680) for line in lines)
    for i, line in enumerate(lines):
        body.append(_text_block(LEFT, 262 + i * size * 1.15, line, size,
                                INK, 0.25 + i * 0.12,
                                tracking=-0.01 * size))

    enso_defs, enso = _enso("net", 250, 560, 112, 20, 0.5, sweep=310,
                            duration=1.3)
    body.append(enso)
    lit_count = len(visited_set)
    count = f"{lit_count}/{len(CHAINS)}"
    count_px = _fit(count, fonts.black, 92, 170, -0.02)
    count_extra = f' letter-spacing="{-0.02 * count_px:.2f}"'
    count_frames = [
        _text(250, 560 + count_px * 0.36, f"{k}/{len(CHAINS)}", count_px,
              INK, anchor="middle", extra=count_extra)
        for k in range(lit_count + 1)
    ]
    count_svg = (
        _stepped_frames(count_frames, 1.25, max(0.35, lit_count * 0.22))
        if lit_count > 0 else count_frames[0]
    )
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.6, 0.9)}>{count_svg}</g>'
    )
    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    if unit:
        body.append(_text_block(410, 574, unit,
                                _fit(unit, fonts.semibold, 34, 380), INK,
                                1.2, 600))

    stamps = []
    lit_idx = 0
    for i, chain in enumerate(CHAINS):
        lit = chain in visited_set
        x, y = CARD_X[i % 2], CARD_Y[i // 2]
        logo = brands_dir / f"{chain}.png"
        ratio = _image_ratio(str(logo))
        logo_w = min(CARD_W - 80, (CARD_H - 62) / ratio)
        state = "lit" if lit else "dim"
        if lit:
            delay = 1.15 + lit_idx * 0.22
            lit_idx += 1
            card = (
                f'<rect x="{x}" y="{y}" width="{CARD_W}" height="{CARD_H}" '
                f'rx="4" fill="#fbf8f1" stroke="{INK}" '
                'stroke-width="1.5" />'
                + _image_centered(logo, x + CARD_W / 2, y + CARD_H / 2,
                                  logo_w)
            )
            stamps.append(_stamp_dot(x + CARD_W - 6, y + 6, delay + 0.22))
        else:
            delay = 0.95 + i * 0.08
            card = (
                f'<rect x="{x}" y="{y}" width="{CARD_W}" height="{CARD_H}" '
                f'rx="4" fill="none" stroke="{FAINT}" stroke-width="1.5" '
                'stroke-dasharray="6 6" />'
                + _image_centered(logo, x + CARD_W / 2, y + CARD_H / 2,
                                  logo_w,
                                  ' filter="url(#grey)" opacity="0.3"')
            )
        body.append(
            f'  <g class="in station {state}-{chain}"'
            f'{_anim("rc-fade", 0.7, delay, "linear")}>{card}</g>'
        )
    body += stamps
    body.append(_hairline(LEFT, 1330, 770, 1330, 2.2))
    defs = _ZEN_DEFS + "\n" + enso_defs + (
        '\n    <filter id="grey"><feColorMatrix type="matrix" values="'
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
    """Slide 4: the chain's logo on a paper card inside an enso, a "#1"
    seal, the chain name and the order count."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    body = _paper("top")
    body += _chrome(3, icons_dir, text)
    for i, line in enumerate(_wrap(text.fill(text.top_chain_title),
                                   fonts.black, 50, 680)[:2]):
        body.append(_text_block(LEFT, 262 + i * 62, line, 50, INK,
                                0.25 + i * 0.12, tracking=-0.5))

    cx, cy = 450, 770
    body.append(_ink_glow(cx, cy, 310, 0.8))
    enso_defs, enso = _enso("top", cx, cy, 250, 34, 0.5)
    body.append(enso)
    w, h = 380, 160
    logo = brands_dir / f"{chain}.png"
    ratio = _image_ratio(str(logo))
    logo_w = min(w - 70, (h - 60) / ratio)
    body.append(
        f'  <g class="in"{_anim("rc-fade", 1.0, 1.3, "linear")}>'
        f'<rect x="{cx - w / 2}" y="{cy - h / 2}" width="{w}" '
        f'height="{h}" rx="4" fill="#fbf8f1" stroke="{INK}" '
        'stroke-width="1.5" />'
        + _image_centered(logo, cx, cy, logo_w)
        + "</g>"
    )
    body.append(_seal(660, 560, 110, "#1", 48, -5, 2.0))

    name_px = _fit(chain_label, fonts.black, 80, 720, -0.02)
    body.append(_text_block(cx, 1135, chain_label, name_px, INK, 1.7,
                            anchor="middle", tracking=-0.02 * name_px))
    label = text.fill(text.top_chain_orders, orders=orders)
    label_px = _fit(label, fonts.semibold, 38, 600)
    body.append(_hairline(390, 1180, 510, 1180, 2.0, INK, 2))
    body.append(_text_block(cx, 1248, label, label_px, INK, 2.1, 600,
                            "middle"))
    body.append(_bamboo(110, 1500, 330, 1.0))
    body += [
        _petal(760, 440, 10, SEAL, 1.0, 8.8),
        _petal(200, 920, 9, INK, 2.8, 9.2),
    ]
    return _svg(width, height, body, _ZEN_DEFS + "\n" + enso_defs,
                _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_5


def _plum_branch(delay: float) -> str:
    """Angular ink plum branch from the top right with vermilion
    blossoms."""
    strokes = (
        ("M920 250 L760 330 L640 300 L520 380", 7),
        ("M760 330 L720 430 L640 480", 4),
        ("M640 300 L600 220", 3),
        ("M520 380 L430 360", 3),
    )
    paths = "".join(
        f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="{w}" '
        'stroke-linecap="round" stroke-linejoin="round" pathLength="100" '
        'stroke-dasharray="100" stroke-dashoffset="100"'
        f'{_anim("rc-draw", 0.9, delay + i * 0.25, "ease-out")} />'
        for i, (d, w) in enumerate(strokes)
    )
    blossoms = "".join(
        f'<g class="in"{_anim("zn-stamp", 0.5, delay + 1.0 + i * 0.12)}>'
        f'{_blossom(x, y, r)}</g>'
        for i, (x, y, r) in enumerate((
            (700, 315, 16), (612, 300, 13), (600, 222, 10), (520, 380, 15),
            (436, 360, 11), (720, 430, 13), (645, 480, 10),
        ))
    )
    buds = "".join(
        f'<circle cx="{x}" cy="{y}" r="5" fill="{SEAL}" />'
        for x, y in ((800, 300), (680, 450), (470, 372))
    )
    return f"  <g>{paths}{blossoms}{buds}</g>"


def _pine(x: float, y: float, delay: float) -> str:
    """Small pine sprig: radiating needles on a short twig."""
    needles = []
    for cxn, cyn in ((x, y), (x + 70, y - 34), (x + 130, y - 20)):
        for k in range(9):
            a = math.radians(200 + k * 17)
            needles.append(
                f"M{cxn} {cyn} l{math.cos(a) * 34:.1f} "
                f"{math.sin(a) * 34:.1f}"
            )
    return (
        f'  <g{_anim("rc-fade", 1.2, delay, "linear")}>'
        f'<path d="M{x - 30} {y + 30} L{x} {y} L{x + 70} {y - 34} '
        f'L{x + 130} {y - 20}" fill="none" stroke="{INK}" '
        'stroke-width="4" stroke-linecap="round" stroke-linejoin="round" />'
        f'<path d="{" ".join(needles)}" fill="none" stroke="{INK}" '
        'stroke-width="1.6" stroke-linecap="round" opacity="0.8" />'
        "</g>"
    )


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 5: a plum branch, "Chúc mừng năm mới", the new year inside an
    enso, the wish and the MWG seal."""
    body = _paper("outro")
    body += _chrome(4, icons_dir, text)
    body.append(_plum_branch(0.3))

    title = text.fill(text.outro_title)
    year = text.fill(text.next_year)
    wish = text.fill(text.outro_wish)
    title_px = _fit(title, fonts.black, 72, 760, -0.01)
    body.append(_text_block(450, 700, title, title_px, INK, 1.0,
                            anchor="middle", tracking=-0.01 * title_px))
    body.append(_ink_glow(450, 960, 270, 1.0))
    enso_defs, enso = _enso("outro", 450, 960, 200, 32, 1.2)
    body.append(enso)
    year_px = _fit(year, fonts.black, 150, 300, -0.03)
    body.append(_text_block(450, 960 + year_px * 0.36, year, year_px, INK,
                            1.8, anchor="middle",
                            tracking=-0.03 * year_px))
    wish_px = _fit(wish, fonts.semibold, 30, 760, min_size=24)
    body.append(_text_block(450, 1270, wish, wish_px, MUTED, 2.1, 600,
                            "middle"))
    body.append(_seal(450, 1395, 84, "MWG", 24, -3, 2.5))
    body.append(_pine(90, 1470, 1.4))
    body += [
        _petal(690, 420, 10, SEAL, 1.2, 8.6),
        _petal(560, 480, 8, SEAL, 3.0, 9.4),
        _petal(780, 820, 9, SEAL, 4.4, 8.8),
    ]
    body.append(
        f'  <g{_loop("zn-breathe", 4.0, 2.6)}>'
        f'<circle cx="790" cy="1440" r="6" fill="{SEAL}" /></g>'
    )
    return _svg(width, height, body, _ZEN_DEFS + "\n" + enso_defs,
                _css(fonts, (600, 900)))
