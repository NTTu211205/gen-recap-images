# The 5 recap slides as layered paper cut-outs: every slide is a stack of
# cut-paper layers with soft wavy edges in one tonal family, depth comes
# only from soft shadows between the layers, text and logos sit on white
# paper cards and tags. No 3D artwork.
#   image_1  teal hills, a paper sun and clouds: "Cùng MWG nhìn lại", the
#            year and a "BẮT ĐẦU NÀO" paper pill
#   image_2  coral waves: the order count, savings and total spend cards
#   image_3  lavender: "n/6 chuỗi MWG" and 6 paper tags, one per chain,
#            the visited ones raised and checked
#   image_4  golden arches: the most bought chain's logo card, "#1" badge,
#            name and order count
#   image_5  rosy-red Tết: paper blossoms, the greeting and the new year
# Every slide has the MWG paper tag and "Recap <year> · 0n/05". Same data,
# copy (SlideText) and builder signatures as wrapped_slides; recap_slides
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

WHITE = "#ffffff"
SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
TEXT_W = 780

# Tonal families: (background, layers back -> front, deep text, accent)
TEAL = ("#e9fbf7", ("#a7f3e4", "#6ee7d3", "#2dd4bf", "#14a394", "#0f766e"),
        "#134e4a", "#0f766e")
CORAL = ("#fff3ee", ("#ffd9cc", "#ffb8a3", "#ff9478", "#f26b55", "#c2462f"),
         "#7c2d12", "#c2462f")
LAVENDER = ("#f4f0ff", ("#ddd3ff", "#c4b5fd", "#a78bfa", "#7c5cd6"),
            "#3b2a72", "#6d4fc2")
GOLD = ("#fff8e6", ("#fde68a", "#fcd34d", "#fbbf24", "#f59e0b", "#b45309"),
        "#78350f", "#b45309")
ROSE = ("#fff1f1", ("#fecaca", "#fca5a5", "#f87171", "#dc2626", "#991b1b"),
        "#7f1d1d", "#dc2626")

_PAPER_DEFS = (
    '    <filter id="paper" x="-10%" y="-22%" width="120%" height="145%">'
    '<feDropShadow dx="0" dy="-8" stdDeviation="11" flood-color="#0f172a" '
    'flood-opacity="0.22" />'
    '<feDropShadow dx="0" dy="-2" stdDeviation="3" flood-color="#0f172a" '
    'flood-opacity="0.14" /></filter>\n'
    '    <filter id="card" x="-15%" y="-20%" width="130%" height="150%">'
    '<feDropShadow dx="0" dy="12" stdDeviation="14" flood-color="#0f172a" '
    'flood-opacity="0.18" />'
    '<feDropShadow dx="0" dy="3" stdDeviation="4" flood-color="#0f172a" '
    'flood-opacity="0.1" /></filter>\n'
    '    <linearGradient id="pc-sheen" x1="0" y1="0" x2="1" y2="1">'
    '<stop offset="0%" stop-color="#ffffff" stop-opacity="0" />'
    '<stop offset="48%" stop-color="#fffdf5" stop-opacity="0.34" />'
    '<stop offset="100%" stop-color="#ffffff" stop-opacity="0" />'
    "</linearGradient>"
)

_EXTRA_CSS = """
  @keyframes pc-rise {
    from { opacity: 0; transform: translateY(200px); }
    to { opacity: 1; transform: none; }
  }
  @keyframes pc-bob {
    0%, 100% { transform: translateY(0); }
    50% { transform: translateY(-7px); }
  }
  @keyframes pc-drift {
    0%, 100% { transform: translateX(-10px); }
    50% { transform: translateX(10px); }
  }
  @keyframes pc-sway {
    0%, 100% { transform: rotate(-3deg); }
    50% { transform: rotate(3deg); }
  }
  @keyframes pc-nudge {
    0%, 100% { transform: translateX(0); }
    50% { transform: translateX(7px); }
  }
  @keyframes pc-sheen-sweep {
    0% { transform: translateX(-950px); }
    100% { transform: translateX(950px); }
  }
  @keyframes pc-twinkle {
    0%, 100% { opacity: 0.45; transform: scale(0.82); }
    50% { opacity: 1; transform: scale(1.12); }
  }
  @keyframes pc-step-on {
    0% { opacity: 1; }
    100% { opacity: 0; }
  }
  @keyframes pc-step-hold {
    from { opacity: 0; }
    to { opacity: 1; }
  }
"""


# ------------------------------------------------------------------ helpers


def _css(fonts: PosterFonts, weights: tuple[int, ...]) -> str:
    return _font_face_css(fonts, weights) + _EXTRA_CSS


def _wave_path(base: float, amp: float, waves: float, phase: float,
               bottom: float = CANVAS_H + 40) -> str:
    """Closed shape with a smooth wavy top edge at `base`, filled down to
    `bottom` (quadratic curves through sampled midpoints)."""
    pts = []
    steps = 24
    for i in range(steps + 1):
        x = -40 + i * (CANVAS_W + 80) / steps
        y = base + amp * math.sin(phase + waves * 2 * math.pi * i / steps)
        pts.append((x, y))
    d = [f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        d.append(f"Q{x0:.1f} {y0:.1f} {(x0 + x1) / 2:.1f} "
                 f"{(y0 + y1) / 2:.1f}")
    d.append(f"L{pts[-1][0]:.1f} {pts[-1][1]:.1f}")
    d.append(f"L{CANVAS_W + 40} {bottom} L-40 {bottom} Z")
    return " ".join(d)


def _layers(colors: Sequence[str], bases: Sequence[float],
            amps: Sequence[float], delay: float = 0.0,
            bob_front: bool = True) -> list[str]:
    """Paper layers back to front, each rising in with parallax drift;
    the front one bobs gently."""
    out = []
    for i, (color, base, amp) in enumerate(zip(colors, bases, amps)):
        path = _wave_path(base, amp, 1.2 + (i % 3) * 0.35, i * 1.7)
        inner = (
            f'<path d="{path}" fill="{color}" '
            'stroke="rgba(255,255,255,0.45)" stroke-width="2.5" />'
        )
        if bob_front and i == len(colors) - 1:
            inner = f'<g{_loop("pc-bob", 4.0, 1.6)}>{inner}</g>'
        else:
            dur = 7.5 - i * 0.7
            inner = f'<g{_loop("pc-drift", dur, 0.4 * i)}>{inner}</g>'
        out.append(
            f'  <g filter="url(#paper)"><g'
            f'{_anim("pc-rise", 0.8, delay + i * 0.12)}>{inner}</g></g>'
        )
    return out


def _sheen_overlay(delay: float = 1.2) -> str:
    """Warm soft light sheen gliding across cut-paper tiers."""
    return (
        f'  <g{_loop("pc-sheen-sweep", 6.5, delay, "ease-in-out")}>'
        '<polygon points="-260,0 120,0 -180,1600 -560,1600" '
        'fill="url(#pc-sheen)" /></g>'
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
            f' style="opacity:0;animation:pc-step-on {slot:.3f}s '
            f'steps(1, end) {t:.3f}s 1;"'
        )
        parts.append(f"<g{style}>{content}</g>")
    t_end = start + (len(frames) - 1) * slot
    end_style = (
        f' style="opacity:0;animation:pc-step-hold 0.01s '
        f'steps(1, end) {t_end:.3f}s 1 forwards;"'
    )
    parts.append(f"<g{end_style}>{frames[-1]}</g>")
    return "".join(parts)


def _cloud(cx: float, cy: float, s: float, fill: str = WHITE) -> str:
    return (
        f'<g transform="translate({cx} {cy}) scale({s})">'
        f'<path d="M-70 20 Q-80 -10 -48 -14 Q-40 -46 -6 -40 Q14 -62 40 -40 '
        f'Q74 -42 72 -10 Q92 4 78 20 Z" fill="{fill}" /></g>'
    )


def _star(cx: float, cy: float, r: float, fill: str) -> str:
    pts = []
    for i in range(10):
        rad = r if i % 2 == 0 else r * 0.46
        a = math.radians(-90 + i * 36)
        x, y = cx + rad * math.cos(a), cy + rad * math.sin(a)
        pts.append(f"{x:.1f} {y:.1f}")
    return f'<polygon points="{" ".join(pts)}" fill="{fill}" />'


def _blossom(cx: float, cy: float, r: float, petal: str, center: str) -> str:
    petals = "".join(
        f'<ellipse cx="0" cy="{-r * 0.55:.1f}" rx="{r * 0.42:.1f}" '
        f'ry="{r * 0.55:.1f}" fill="{petal}" transform="rotate({k * 72})" />'
        for k in range(5)
    )
    return (
        f'<g transform="translate({cx} {cy})">{petals}'
        f'<circle r="{r * 0.28:.1f}" fill="{center}" /></g>'
    )


def _header(icons_dir: Path, text: SlideText, index: int, deep: str,
            fonts: PosterFonts) -> str:
    """MWG logo on a paper tag (top left) and "Recap 2026 · 0n/05"."""
    x, y, w, h = 56, 60, 196, 78
    label = (
        f"Recap {text.fill(text.year)} · {index + 1:02d}/{SLIDE_COUNT:02d}"
    )
    return (
        f'  <g{_anim("rc-drop", 0.5, 0.1)}>'
        f'<g filter="url(#card)"><rect x="{x}" y="{y}" width="{w}" '
        f'height="{h}" rx="16" fill="{WHITE}" /></g>'
        f'<circle cx="{x + 20}" cy="{y + h / 2}" r="6" '
        'fill="rgba(0,0,0,0.12)" />'
        + _image_centered(icons_dir / "mwg_logo.png", x + w / 2 + 10,
                          y + h / 2, 140)
        + _text(CANVAS_W - 56, y + h / 2 + 9, label, 25, deep, 600, "end",
                ' letter-spacing="1"')
        + "</g>"
    )


def _card(x: float, y: float, w: float, h: float, rx: float = 30,
          fill: str = WHITE) -> str:
    return (
        f'<g filter="url(#card)"><rect x="{x:.1f}" y="{y:.1f}" '
        f'width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}" /></g>'
    )


def _center_text(y: float, value: str, size: float, fill: str,
                 delay: float, weight: int = 900,
                 tracking: float = -0.015) -> str:
    return (
        f'  <g class="in"{_anim("rc-rise", 0.55, delay)}>'
        + _text(450, y, value, size, fill, weight, "middle",
                f' letter-spacing="{tracking * size:.2f}"')
        + "</g>"
    )


def _bg(color: str) -> str:
    return f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" fill="{color}" />'


# ------------------------------------------------------------- image_1


def build_cover_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 1: teal paper hills, a paper sun and clouds, the title, the
    year and the start pill."""
    bg, layers, deep, accent = TEAL
    body = [bg and _bg(bg)]
    body += [
        f'  <g class="in"{_anim("rc-pop", 0.8, 0.2)}>'
        f'<g filter="url(#card)"><circle cx="700" cy="330" r="112" '
        'fill="#fde68a" /></g>'
        '<circle cx="700" cy="330" r="76" fill="#fcd34d" /></g>',
        f'  <g{_loop("pc-bob", 5.0, 0)}><g filter="url(#card)">'
        + _cloud(190, 300, 1.1) + _cloud(560, 470, 0.8) + "</g></g>",
    ]
    body.append(_header(icons_dir, text, 0, deep, fonts))
    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.black, 92, TEXT_W) for line in lines)
    for i, line in enumerate(lines):
        body.append(_center_text(640 + i * size * 1.06, line, size, deep,
                                 0.3 + i * 0.12))
    year = text.fill(text.year)
    year_px = _fit(year, fonts.black, 290, TEXT_W, -0.04)
    year_y = 640 + size * 1.06 + 40 + 0.74 * year_px
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.8, 0.6)}>'
        + _text(450, year_y, year, year_px, accent, anchor="middle",
                extra=f' letter-spacing="{-0.04 * year_px:.2f}"')
        + "</g>"
    )
    body += _layers(layers, (1120, 1220, 1320, 1420, 1505),
                    (26, 34, 22, 30, 18), 0.5)
    body.append(_sheen_overlay(1.4))
    # Start pill on the front hills
    label = text.fill(text.cover_ribbon)
    label_w = _text_width(label, fonts.black, 34, 3)
    h = 100
    w = 48 + label_w + 26 + 2 * 36 + 14
    x, y = 450 - w / 2, 1300
    bx = x + w - 14 - 36
    body.append(
        f'  <g class="in"{_anim("rc-drop", 0.6, 1.4)}>'
        + _card(x, y, w, h, h / 2)
        + _text(x + 48, y + h / 2 + 12, label, 34, deep,
                extra=' letter-spacing="3"')
        + f'<g{_loop("pc-nudge", 1.4, 2.2)}>'
        f'<circle cx="{bx:.1f}" cy="{y + h / 2}" r="36" fill="{accent}" />'
        f'<path d="M{bx - 12:.1f} {y + h / 2} h24 m-10 -10 l10 10 l-10 10" '
        f'fill="none" stroke="{WHITE}" stroke-width="6" '
        'stroke-linecap="round" stroke-linejoin="round" /></g>'
        "</g>"
    )
    body += [
        f'  <g class="in"{_anim("rc-pop", 0.5, 1.6)}>'
        f'<g class="in"{_loop("pc-twinkle", 2.8, 1.6)}>'
        + _star(130, 1040, 18, WHITE) + "</g></g>",
        f'  <g class="in"{_anim("rc-pop", 0.5, 1.8)}>'
        f'<g class="in"{_loop("pc-twinkle", 3.2, 2.0)}>'
        + _star(780, 1000, 13, WHITE) + "</g></g>",
    ]
    return _svg(width, height, body, _PAPER_DEFS, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_2


def _stat_card(cy: float, rotation: float, tint: str, glyph: str,
               glyph_color: str, label: str, amount: int, value_color: str,
               deep: str, fonts: PosterFonts, delay: float) -> str:
    w, h = 740, 188
    final = format_money(amount)
    value_px = _fit(final, fonts.black, 72, w - 240, -0.02)
    vals = _countup_values(max(0, int(amount)), steps=6)
    frames = [
        _text(-w / 2 + 182, 50, format_money(v), value_px, value_color,
              extra=f' letter-spacing="{-0.02 * value_px:.2f}"')
        for v in vals
    ]
    return (
        f'  <g transform="translate(450 {cy}) rotate({rotation})">'
        f'<g class="in"{_anim("rc-drop", 0.6, delay)}>'
        + _card(-w / 2, -h / 2, w, h, 32)
        + f'<circle cx="{-w / 2 + 100}" cy="0" r="56" fill="{tint}" />'
        + _text(-w / 2 + 100, 18, glyph, 50, glyph_color, anchor="middle")
        + _text(-w / 2 + 186, -26, label, 26, deep, 600,
                extra=' letter-spacing="2" opacity="0.7"')
        + _stepped_frames(frames, delay + 0.25, 0.7)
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
    """Slide 2: coral paper waves, the order count, savings and total
    spend on white paper cards."""
    bg, layers, deep, accent = CORAL
    body = [_bg(bg), _header(icons_dir, text, 1, deep, fonts)]
    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    count = format_count(data.order_count)
    count_px = _fit(count, fonts.black, 280, TEXT_W, -0.04)
    count_base = 330 + 0.74 * count_px
    body.append(_center_text(290, title,
                             _fit(title, fonts.semibold, 46, TEXT_W), deep,
                             0.25, 600, 0))
    count_vals = _countup_values(max(0, int(data.order_count)), steps=8)
    count_frames = [
        _text(450, count_base, format_count(v), count_px, accent,
              anchor="middle",
              extra=f' letter-spacing="{-0.04 * count_px:.2f}"')
        for v in count_vals
    ]
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.7, 0.45)}>'
        + _stepped_frames(count_frames, 0.65, 0.9)
        + "</g>"
    )
    body.append(_center_text(count_base + 82, subtitle,
                             _fit(subtitle, fonts.black, 52, TEXT_W), deep,
                             0.7))
    body += _layers(layers, (880, 1010, 1160, 1320, 1475),
                    (24, 30, 26, 32, 18), 0.6)
    body.append(_stat_card(
        1040, -2, "#d9f7ea", "%", "#15803d", text.fill(text.savings_label),
        data.savings, "#15803d", deep, fonts, 1.3,
    ))
    body.append(_stat_card(
        1270, 2, "#ffe1d6", "đ", accent, text.fill(text.spend_label),
        data.total_spend, deep, deep, fonts, 1.5,
    ))
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.5, 1.8)}>'
        f'<g class="in"{_loop("pc-twinkle", 3.0, 1.8)}>'
        + _star(110, 700, 16, accent) + _star(800, 560, 12, accent)
        + "</g></g>"
    )
    return _svg(width, height, body, _PAPER_DEFS, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_3


TAG_W, TAG_H, TAG_GAP_Y = 360, 168, 26
TAG_X = (70, 470)
TAG_TOP = 580


def _check(cx: float, cy: float, fill: str, delay: float = 0.0) -> str:
    return (
        f'<g class="in"{_anim("rc-pop", 0.42, delay)}>'
        f'<circle cx="{cx}" cy="{cy}" r="26" fill="{fill}" />'
        f'<path d="M{cx - 11} {cy + 1} l7 7 l15 -15" fill="none" '
        f'stroke="{WHITE}" stroke-width="5.5" stroke-linecap="round" '
        'stroke-linejoin="round" pathLength="100" stroke-dasharray="100" '
        'stroke-dashoffset="100"'
        f'{_anim("rc-draw", 0.36, delay + 0.12, "ease-out")} /></g>'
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
    """Slide 3: lavender paper, "n/6 chuỗi MWG" and 6 paper tags; the
    visited chains are raised white tags with a check, the others are
    flat dashed outlines."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    bg, layers, deep, accent = LAVENDER
    body = [_bg(bg)]
    body += _layers(layers, (1300, 1390, 1470, 1535), (24, 28, 20, 14),
                    0.2)
    body.append(_header(icons_dir, text, 2, deep, fonts))
    lines = text.lines(text.network_title)[:2]
    size = min(_fit(line, fonts.black, 64, TEXT_W) for line in lines)
    for i, line in enumerate(lines):
        body.append(_center_text(250 + i * size * 1.1, line, size, deep,
                                 0.25 + i * 0.1))

    lit_count = len(visited_set)
    count = f"{lit_count}/{len(CHAINS)}"
    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    count_px, unit_px = 118, 42
    count_w = _text_width(count, fonts.black, count_px, -3)
    unit_w = _text_width(unit, fonts.semibold, unit_px) if unit else 0
    left = 450 - (count_w + (20 + unit_w if unit else 0)) / 2
    count_frames = [
        _text(left, 510, f"{k}/{len(CHAINS)}", count_px, accent,
              extra=' letter-spacing="-3"')
        for k in range(lit_count + 1)
    ]
    count_svg = (
        _stepped_frames(count_frames, 0.85, max(0.35, lit_count * 0.22))
        if lit_count > 0 else count_frames[0]
    )
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.6, 0.5)}>'
        + count_svg
        + (_text(left + count_w + 20, 502, unit, unit_px, deep, 600)
           if unit else "")
        + "</g>"
    )

    lit_idx = 0
    for i, chain in enumerate(CHAINS):
        lit = chain in visited_set
        x = TAG_X[i % 2]
        y = TAG_TOP + (i // 2) * (TAG_H + TAG_GAP_Y)
        rot = -2 if i % 2 == 0 else 2
        logo = brands_dir / f"{chain}.png"
        ratio = _image_ratio(str(logo))
        logo_w = min(TAG_W - 110, 78 / ratio)
        cx, cy = x + TAG_W / 2, y + TAG_H / 2
        state = "lit" if lit else "dim"
        if lit:
            delay = 0.85 + lit_idx * 0.22
            lit_idx += 1
            tag = (
                _card(x, y, TAG_W, TAG_H, 22)
                + f'<circle cx="{x + 26}" cy="{y + 26}" r="8" fill="{bg}" />'
                + _image_centered(logo, cx + 6, cy + 4, logo_w)
                + _check(x + TAG_W - 30, y + 30, accent, delay=delay + 0.14)
            )
        else:
            delay = 0.72 + i * 0.06
            tag = (
                f'<rect x="{x + 1.5}" y="{y + 1.5}" width="{TAG_W - 3}" '
                f'height="{TAG_H - 3}" rx="21" '
                'fill="rgba(255,255,255,0.45)" stroke="#a78bfa" '
                'stroke-width="3" stroke-dasharray="10 8" />'
                + f'<circle cx="{x + 26}" cy="{y + 26}" r="8" '
                'fill="rgba(124,92,214,0.18)" />'
                + _image_centered(logo, cx + 6, cy + 4, logo_w,
                                  ' filter="url(#grey)" opacity="0.35"')
            )
        body.append(
            f'  <g transform="rotate({rot} {cx} {cy})">'
            f'<g class="in station {state}-{chain}"'
            f'{_anim("rc-drop", 0.55, delay)}>{tag}</g></g>'
        )
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.5, 1.6)}>'
        f'<g class="in"{_loop("pc-twinkle", 3.0, 1.6)}>'
        + _star(100, 440, 15, accent) + _star(810, 420, 11, accent)
        + "</g></g>"
    )
    defs = _PAPER_DEFS + (
        '\n    <filter id="grey"><feColorMatrix type="matrix" values="'
        '.2 .5 .1 0 0  .2 .5 .1 0 0  .2 .5 .1 0 0  0 0 0 1 0" />'
        "</filter>"
    )
    return _svg(width, height, body, defs, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_4


def _arch(cx: float, top: float, w: float, fill: str) -> str:
    """Paper arch: half circle on top of a column down to the bottom."""
    r = w / 2
    return (
        f'<path d="M{cx - r} {CANVAS_H + 10} V{top + r} '
        f'A{r} {r} 0 0 1 {cx + r} {top + r} V{CANVAS_H + 10} Z" '
        f'fill="{fill}" />'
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
    """Slide 4: golden paper arches framing the chain's logo card, the
    "#1" badge, its name and the order count."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    bg, layers, deep, accent = GOLD
    body = [_bg(bg)]
    for i, (top, w, color) in enumerate((
        (470, 820, layers[0]), (560, 660, layers[1]), (650, 500, layers[2]),
    )):
        body.append(
            f'  <g filter="url(#paper)"><g'
            f'{_anim("pc-rise", 0.8, 0.2 + i * 0.12)}>'
            + _arch(450, top, w, color) + "</g></g>"
        )
    body += _layers(layers[3:], (1340, 1470), (26, 18), 0.6)
    body.append(_sheen_overlay(1.5))
    body.append(_header(icons_dir, text, 3, deep, fonts))
    lines = _wrap(text.fill(text.top_chain_title), fonts.black, 54,
                  TEXT_W)[:2]
    for i, line in enumerate(lines):
        body.append(_center_text(262 + i * 66, line, 54, deep,
                                 0.25 + i * 0.1))

    w, h = 580, 270
    logo = brands_dir / f"{chain}.png"
    ratio = _image_ratio(str(logo))
    logo_w = min(w - 120, (h - 110) / ratio)
    body.append(
        f'  <g class="in"{_anim("rc-drop", 0.7, 0.9)}>'
        f'<g{_loop("pc-bob", 3.6, 1.8)}>'
        f'<g filter="url(#deep)"><rect x="{450 - w / 2}" y="{800 - h / 2}" '
        f'width="{w}" height="{h}" rx="34" fill="{WHITE}" /></g>'
        + _image_centered(logo, 450, 800, logo_w)
        + "</g></g>"
    )
    body.append(
        '  <g transform="translate(708 668) rotate(8)">'
        f'<g class="in"{_anim("rc-pop", 0.55, 1.3)}>'
        f'<g filter="url(#card)"><circle r="78" fill="{accent}" /></g>'
        f'<circle r="64" fill="none" stroke="{WHITE}" stroke-width="3" '
        'stroke-dasharray="6 7" />'
        + _text(0, 22, "#1", 64, WHITE, anchor="middle",
                extra=' letter-spacing="-2"')
        + "</g></g>"
    )
    name_px = _fit(chain_label, fonts.black, 88, TEXT_W, -0.02)
    body.append(_center_text(1110, chain_label, name_px, deep, 1.5,
                             tracking=-0.02))
    label = text.fill(text.top_chain_orders, orders=orders)
    pill_px = _fit(label, fonts.black, 46, 680)
    pill_w = _text_width(label, fonts.black, pill_px) + 100
    pill_h = 98
    body.append(
        f'  <g class="in"{_anim("rc-drop", 0.5, 1.7)}>'
        + _card(450 - pill_w / 2, 1166, pill_w, pill_h, pill_h / 2)
        + _text(450, 1166 + pill_h / 2 + 16, label, pill_px, accent,
                anchor="middle")
        + "</g>"
    )
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.5, 1.9)}>'
        f'<g class="in"{_loop("pc-twinkle", 2.8, 1.9)}>'
        + _star(150, 640, 20, WHITE) + _star(770, 980, 14, WHITE)
        + _star(130, 1010, 11, accent)
        + "</g></g>"
    )
    defs = _PAPER_DEFS + (
        '\n    <filter id="deep" x="-15%" y="-25%" width="130%" '
        'height="160%"><feDropShadow dx="0" dy="18" stdDeviation="18" '
        'flood-color="#78350f" flood-opacity="0.28" /></filter>'
    )
    return _svg(width, height, body, defs, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_5


_BLOSSOMS = (
    (120, 250, 34), (250, 190, 26), (330, 300, 30), (760, 230, 30),
    (840, 360, 22), (650, 170, 20),
)


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 5: rosy-red paper hills, paper blossoms swaying, the greeting,
    the new year and the wish; the MWG logo on a paper card."""
    bg, layers, deep, accent = ROSE
    body = [_bg(bg)]
    # branches and blossoms hanging from the top
    body.append(
        f'  <g{_anim("rc-fade", 0.6, 0.2, "linear")}>'
        '<path d="M-20 140 Q140 200 330 300 M60 170 Q120 230 120 250 '
        'M900 120 Q800 180 760 230 M820 160 Q840 260 840 360" fill="none" '
        'stroke="#9a5b45" stroke-width="7" stroke-linecap="round" /></g>'
    )
    for i, (x, y, r) in enumerate(_BLOSSOMS):
        petal = "#fda4af" if i % 2 else "#fecdd3"
        body.append(
            f'  <g class="in"{_anim("rc-pop", 0.5, 0.4 + i * 0.1)}>'
            f'<g class="in"{_loop("pc-sway", 3.0 + i % 3, 1.2 + i * 0.2)}>'
            f'<g filter="url(#card)">{_blossom(x, y, r, petal, "#f59e0b")}'
            "</g></g></g>"
        )
    body.append(_header(icons_dir, text, 4, deep, fonts))
    title = text.fill(text.outro_title)
    year = text.fill(text.next_year)
    wish = text.fill(text.outro_wish)
    title_px = _fit(title, fonts.black, 82, TEXT_W, -0.02)
    year_px = _fit(year, fonts.black, 300, TEXT_W, -0.04)
    body.append(_center_text(560, title, title_px, deep, 0.5,
                             tracking=-0.02))
    year_y = 590 + 0.76 * year_px
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.8, 0.8)}>'
        + _text(450, year_y, year, year_px, accent, anchor="middle",
                extra=f' letter-spacing="{-0.04 * year_px:.2f}"')
        + "</g>"
    )
    wish_px = _fit(wish, fonts.semibold, 36, TEXT_W, min_size=26)
    body.append(_center_text(year_y + 90, wish, wish_px, deep, 1.1, 600, 0))
    body += _layers(layers, (1120, 1230, 1330, 1430, 1515),
                    (28, 22, 32, 24, 16), 0.6)
    body.append(_sheen_overlay(1.6))
    pw, ph = 250, 90
    body.append(
        f'  <g class="in"{_anim("rc-drop", 0.6, 1.5)}>'
        + _card(450 - pw / 2, 1260, pw, ph, ph / 2)
        + _image_centered(icons_dir / "mwg_logo.png", 450, 1260 + ph / 2,
                          170)
        + "</g>"
    )
    body.append(
        f'  <g{_anim("rc-pop", 0.5, 1.8)}>'
        + _blossom(150, 1180, 20, "#fecdd3", "#f59e0b")
        + _blossom(760, 1215, 16, WHITE, "#f59e0b")
        + "</g>"
    )
    return _svg(width, height, body, _PAPER_DEFS, _css(fonts, (600, 900)))
