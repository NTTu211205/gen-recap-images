# The 5 recap slides as a metro / transit map: clean signage on a light
# platform background (one dark night-map slide), thick lines at 0/45/90
# degrees in a transit palette, white stations with dark outlines, line
# badges and dark platform-sign bars. No 3D artwork.
#   image_1  cover: "Cùng MWG nhìn lại" on a station sign, the year as a
#            big line badge at the hub of the network, a green exit sign
#            "BẮT ĐẦU NÀO →"
#   image_2  the order count, the year's route, savings and total spend as
#            departure-board rows
#   image_3  night map: the MWG interchange with one line per chain; the
#            visited chains' stations lit with their logo and a check,
#            "n/6 chuỗi MWG"
#   image_4  the main station: the most bought chain's logo on a big
#            station sign, its name on the platform bar, a "#1" badge and
#            the order count on the line
#   image_5  the new line to the next year: greeting, year sign, wish
# Every slide has a platform-sign header (MWG logo, "RECAP <year>", line
# badge with the slide number) and a 5-station route as progress.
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

PAPER = "#fafaf7"
NIGHT = "#14213d"
DARK = "#1d1d1f"
WHITE = "#ffffff"
GREEN = "#00a650"
BLUE = "#0072ce"
YELLOW = "#ffc20e"
RED = "#e4002b"
PURPLE = "#8e44ad"
ORANGE = "#f58220"
GREY = "#c9c9c4"
MUTED = "rgba(29,29,31,0.55)"

SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
MARGIN = 48
LINE_W = 16

# One metro line per chain: colour and the short code on its badge
CHAIN_LINES = {
    "dienmayxanh": (BLUE, "ĐM"),
    "thegioididong": (YELLOW, "TG"),
    "bachhoaxanh": (GREEN, "BH"),
    "topzone": (PURPLE, "TZ"),
    "avakids": (RED, "AV"),
    "ankhang": (ORANGE, "AK"),
}

# image_3: MWG interchange and the 6 stations (chain, sign centre, path
# from the hub)
HUB = (450, 960)
NETWORK_STATIONS = (
    ("dienmayxanh", (170, 680), "M450 960 L170 680"),
    ("thegioididong", (730, 680), "M450 960 L730 680"),
    ("bachhoaxanh", (170, 960), "M450 960 H170"),
    ("topzone", (730, 960), "M450 960 H730"),
    ("avakids", (170, 1240), "M450 960 L170 1240"),
    ("ankhang", (730, 1240), "M450 960 L730 1240"),
)
SIGN_W, SIGN_H = 250, 100

_EXTRA_CSS = """
  @keyframes mt-train {
    from { transform: translateX(0); }
    to { transform: translateX(var(--run)); }
  }
  @keyframes mt-glide {
    from { stroke-dashoffset: 100; }
    to { stroke-dashoffset: 0; }
  }
  @keyframes mt-nudge {
    0%, 100% { transform: translateX(0); }
    50% { transform: translateX(8px); }
  }
  @keyframes mt-pulse {
    0%, 100% { opacity: 0.3; transform: scale(1); }
    50% { opacity: 0; transform: scale(1.48); }
  }
  @keyframes mt-sheen {
    0% { transform: translateX(-860px); }
    100% { transform: translateX(860px); }
  }
  @keyframes mt-step-on {
    0% { opacity: 1; }
    100% { opacity: 0; }
  }
  @keyframes mt-step-hold {
    from { opacity: 0; }
    to { opacity: 1; }
  }
"""


# ------------------------------------------------------------------ helpers


def _css(fonts: PosterFonts, weights: tuple[int, ...]) -> str:
    return _font_face_css(fonts, weights) + _EXTRA_CSS


def _line(d: str, color: str, delay: float, duration: float = 0.9,
          width: float = LINE_W) -> str:
    """Metro line that draws itself."""
    return (
        f'  <path d="{d}" fill="none" stroke="{color}" '
        f'stroke-width="{width:g}" stroke-linecap="round" '
        'stroke-linejoin="round" pathLength="100" stroke-dasharray="100" '
        'stroke-dashoffset="100"'
        f'{_anim("rc-draw", duration, delay, "ease-in-out")} />'
    )


def _pulse_line(d: str, color: str, delay: float, duration: float = 3.2,
                width: float = 6) -> str:
    """Glowing energy pulse gliding continuously along a metro line."""
    return (
        f'  <path d="{d}" fill="none" stroke="{color}" '
        f'stroke-width="{width:g}" stroke-linecap="round" opacity="0.88" '
        'pathLength="100" stroke-dasharray="12 88" stroke-dashoffset="100"'
        f'{_loop("mt-glide", duration, delay, "linear")} />'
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
            f' style="opacity:0;animation:mt-step-on {slot:.3f}s '
            f'steps(1, end) {t:.3f}s 1;"'
        )
        parts.append(f"<g{style}>{content}</g>")
    t_end = start + (len(frames) - 1) * slot
    end_style = (
        f' style="opacity:0;animation:mt-step-hold 0.01s '
        f'steps(1, end) {t_end:.3f}s 1 forwards;"'
    )
    parts.append(f"<g{end_style}>{frames[-1]}</g>")
    return "".join(parts)


_SHEEN_DEF = (
    '    <linearGradient id="mt-sheen-grad" x1="0" y1="0" x2="1" y2="1">'
    '<stop offset="0%" stop-color="#ffffff" stop-opacity="0" />'
    '<stop offset="50%" stop-color="#ffffff" stop-opacity="0.34" />'
    '<stop offset="100%" stop-color="#ffffff" stop-opacity="0" />'
    "</linearGradient>"
)


def _station(cx: float, cy: float, delay: float, r: float = 14,
             outline: str = DARK) -> str:
    return (
        f'  <g class="in"{_anim("rc-pop", 0.4, delay)}>'
        f'<circle cx="{cx:g}" cy="{cy:g}" r="{r:g}" fill="{WHITE}" '
        f'stroke="{outline}" stroke-width="5" /></g>'
    )


def _badge(cx: float, cy: float, r: float, color: str, label: str,
           size: float, text_color: str = WHITE) -> str:
    """Coloured line badge (circle with a white ring) and its label."""
    return (
        f'<circle cx="{cx:g}" cy="{cy:g}" r="{r + 5:g}" fill="{WHITE}" />'
        f'<circle cx="{cx:g}" cy="{cy:g}" r="{r:g}" fill="{color}" />'
        + _text(cx, cy + size * 0.36, label, size, text_color,
                anchor="middle", extra=' letter-spacing="-0.5"')
    )


def _train(y: float, x0: float, run: float, color: str, duration: float,
           delay: float) -> str:
    """Small train running along a straight horizontal stretch."""
    return (
        f'  <g style="--run: {run:g}px; animation: mt-train '
        f'{duration:.2f}s linear {delay:.2f}s infinite both;">'
        f'<rect x="{x0 - 30:g}" y="{y - 13:g}" width="60" height="26" '
        f'rx="13" fill="{color}" stroke="{WHITE}" stroke-width="4" />'
        f'<rect x="{x0 - 16:g}" y="{y - 5:g}" width="10" height="10" '
        f'rx="2" fill="{WHITE}" />'
        f'<rect x="{x0 + 2:g}" y="{y - 5:g}" width="10" height="10" '
        f'rx="2" fill="{WHITE}" /></g>'
    )


def _header(icons_dir: Path, text: SlideText, index: int,
            color: str) -> list[str]:
    """Platform sign: MWG logo chip, "RECAP 2026", slide-number badge and
    a coloured stripe under it."""
    x, y, w, h = MARGIN, 44, CANVAS_W - 2 * MARGIN, 88
    return [
        f'  <g class="in"{_anim("rc-drop", 0.5, 0.05)}>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" '
        f'fill="{DARK}" />'
        f'<rect x="{x}" y="{y + h - 12}" width="{w}" height="12" '
        f'fill="{color}" />'
        f'<rect x="{x}" y="{y + h - 20}" width="{w}" height="8" '
        f'fill="{DARK}" />'
        f'<rect x="{x + 14}" y="{y + 12}" width="164" height="52" rx="10" '
        f'fill="{WHITE}" />'
        + _image_centered(icons_dir / "mwg_logo.png", x + 96, y + 38, 124)
        + _text(x + w - 92, y + 48, f"RECAP {text.fill(text.year)}", 26,
                WHITE, 600, "end", ' letter-spacing="3"')
        + _badge(x + w - 44, y + 38, 24, color, str(index + 1), 28,
                 DARK if color == YELLOW else WHITE)
        + "</g>"
    ]


def _route(index: int, dark: bool) -> str:
    """5-station route at the bottom: stations passed are filled."""
    y, x0, x1 = 1516, 230, 670
    step = (x1 - x0) / (SLIDE_COUNT - 1)
    base = "rgba(255,255,255,0.25)" if dark else "rgba(29,29,31,0.15)"
    done = WHITE if dark else DARK
    parts = [
        f'<path d="M{x0} {y} H{x1}" stroke="{base}" stroke-width="8" '
        'stroke-linecap="round" />',
        f'<path d="M{x0} {y} H{x0 + index * step:g}" stroke="{done}" '
        'stroke-width="8" stroke-linecap="round" />',
    ]
    for i in range(SLIDE_COUNT):
        cx = x0 + i * step
        if i == index:
            parts.append(
                f'<circle cx="{cx:g}" cy="{y}" r="18" fill="{YELLOW}" '
                f'stroke="{done}" stroke-width="5" />'
            )
        else:
            fill = done if i < index else (NIGHT if dark else PAPER)
            parts.append(
                f'<circle cx="{cx:g}" cy="{y}" r="10" fill="{fill}" '
                f'stroke="{done if i < index else base}" '
                'stroke-width="4" />'
            )
    return (
        f'  <g{_anim("rc-fade", 0.5, 0.3, "linear")}>' + "".join(parts)
        + "</g>"
    )


def _background(color: str) -> list[str]:
    return [f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
            f'fill="{color}" />']


def _arrow(cx: float, cy: float, color: str) -> str:
    return (
        f'<path d="M{cx - 20:g} {cy:g} h40 m-16 -16 l16 16 l-16 16" '
        f'fill="none" stroke="{color}" stroke-width="7" '
        'stroke-linecap="round" stroke-linejoin="round" />'
    )


def _check(cx: float, cy: float, r: float = 22, delay: float = 0.0) -> str:
    return (
        f'<g class="in"{_anim("rc-pop", 0.4, delay)}>'
        f'<circle cx="{cx:g}" cy="{cy:g}" r="{r + 4:g}" fill="{WHITE}" />'
        f'<circle cx="{cx:g}" cy="{cy:g}" r="{r:g}" fill="{GREEN}" />'
        f'<path d="M{cx - r * 0.42:.1f} {cy + r * 0.02:.1f} '
        f'l{r * 0.3:.1f} {r * 0.3:.1f} l{r * 0.56:.1f} {-r * 0.6:.1f}" '
        f'fill="none" stroke="{WHITE}" stroke-width="{r * 0.24:.1f}" '
        'stroke-linecap="round" stroke-linejoin="round" '
        'pathLength="100" stroke-dasharray="100" stroke-dashoffset="100"'
        f'{_anim("rc-draw", 0.35, delay + 0.12, "ease-out")} /></g>'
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
    """Slide 1: station sign with the title, the year's network map with
    the year as the hub badge, and the exit sign."""
    body = _background(PAPER)
    body += _header(icons_dir, text, 0, YELLOW)

    # Title on a station sign
    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.black, 84, 700) for line in lines)
    sign = (
        f'<rect x="{MARGIN}" y="176" width="{CANVAS_W - 2 * MARGIN}" '
        f'height="{80 + len(lines) * size * 1.06:.0f}" rx="22" '
        f'fill="{DARK}" />'
        f'<rect x="{MARGIN + 28}" y="204" width="14" '
        f'height="{24 + len(lines) * size * 1.06:.0f}" rx="7" '
        f'fill="{YELLOW}" />'
    )
    for i, line in enumerate(lines):
        sign += _text(MARGIN + 70, 196 + size + i * size * 1.06, line, size,
                      WHITE, extra=f' letter-spacing="{-0.015 * size:.2f}"')
    body.append(f'  <g class="in"{_anim("rc-rise", 0.55, 0.2)}>{sign}</g>')

    # Network map around the hub
    hx, hy = 450, 830
    body += [
        _line("M-20 830 H920", RED, 0.4),
        _line("M450 450 V1210", GREEN, 0.55),
        _line("M-20 560 H180 L720 1100 H920", BLUE, 0.7, 1.1),
        _line("M920 560 H720 L180 1100 H-20", ORANGE, 0.85, 1.1),
        _pulse_line("M-20 560 H180 L720 1100 H920", WHITE, 1.8, 3.6, 5),
        _pulse_line("M920 560 H720 L180 1100 H-20", YELLOW, 2.2, 4.0, 5),
        _pulse_line("M450 450 V1210", WHITE, 1.6, 3.0, 5),
    ]
    body.append(_train(830, 60, 780, RED, 5.5, 1.4))
    for i, (x, y) in enumerate((
        (70, 830), (200, 830), (700, 830), (830, 830),
        (450, 520), (450, 1150), (110, 560), (250, 630), (650, 1030),
        (850, 1100), (830, 560), (650, 630), (250, 1030), (60, 1100),
    )):
        body.append(_station(x, y, 1.0 + i * 0.05))
    # Year badge at the hub
    year = text.fill(text.year)
    year_px = _fit(year, fonts.black, 170, 320, -0.04)
    body.append(
        f'  <g class="in"{_loop("mt-pulse", 2.8, 1.6)}>'
        f'<circle cx="{hx}" cy="{hy}" r="218" fill="none" '
        f'stroke="{YELLOW}" stroke-width="6" /></g>'
    )
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.7, 0.9)}>'
        f'<circle cx="{hx}" cy="{hy}" r="212" fill="{WHITE}" '
        f'stroke="{DARK}" stroke-width="10" />'
        f'<circle cx="{hx}" cy="{hy}" r="188" fill="{YELLOW}" />'
        + _text(hx, hy + 0.36 * year_px, year, year_px, DARK,
                anchor="middle",
                extra=f' letter-spacing="{-0.04 * year_px:.2f}"')
        + "</g>"
    )

    # Exit sign
    label = text.fill(text.cover_ribbon)
    label_px = _fit(label, fonts.black, 40, 520)
    label_w = _text_width(label, fonts.black, label_px, 2)
    h = 104
    w = 36 + label_w + 30 + 60 + 24
    x, y = 450 - w / 2, 1300
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.7)}>'
        f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="20" '
        f'fill="{GREEN}" />'
        + _text(x + 36, y + h / 2 + 14, label, label_px, WHITE,
                extra=' letter-spacing="2"')
        + f'<g{_loop("mt-nudge", 1.4, 2.2)}>'
        + _arrow(x + w - 24 - 30, y + h / 2, WHITE)
        + "</g></g>"
    )
    body.append(_route(0, False))
    return _svg(width, height, body, css=_css(fonts, (600, 900)))


# ------------------------------------------------------------- image_2


def _board_row(y: float, color: str, glyph: str, label: str, amount: int,
               value_color: str, fonts: PosterFonts, delay: float) -> str:
    x0, x1 = MARGIN + 40, CANVAS_W - MARGIN - 40
    final = format_money(amount)
    value_px = _fit(final, fonts.black, 66, x1 - x0 - 110, -0.01)
    vals = _countup_values(max(0, int(amount)), steps=6)
    frames = [
        _text(x0 + 94, y + 46, format_money(v), value_px, value_color,
              extra=f' letter-spacing="{-0.01 * value_px:.2f}"')
        for v in vals
    ]
    return (
        f'  <g class="in"{_anim("rc-rise", 0.5, delay)}>'
        + _badge(x0 + 34, y, 34, color, glyph, 36)
        + _text(x0 + 96, y - 22, label, 24, "rgba(255,255,255,0.65)", 600,
                extra=' letter-spacing="3"')
        + _stepped_frames(frames, delay + 0.25, 0.7)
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
    """Slide 2: the order count, the year's route from 01.01 to 31.12 and
    the departure board with savings and total spend."""
    body = _background(PAPER)
    body += _header(icons_dir, text, 1, BLUE)
    year = text.fill(text.year)
    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    count = format_count(data.order_count)
    count_px = _fit(count, fonts.black, 250, CANVAS_W - 2 * MARGIN - 20,
                    -0.04)
    count_base = 280 + 0.76 * count_px
    count_vals = _countup_values(max(0, int(data.order_count)), steps=8)
    count_frames = [
        _text(MARGIN - 4, count_base, format_count(v), count_px, BLUE,
              extra=f' letter-spacing="{-0.04 * count_px:.2f}"')
        for v in count_vals
    ]
    body += [
        f'  <g class="in"{_anim("rc-rise", 0.5, 0.2)}>'
        + _text(MARGIN + 6, 250, title, _fit(title, fonts.semibold, 44, 780),
                DARK, 600)
        + "</g>",
        f'  <g class="in"{_anim("rc-pop", 0.6, 0.4)}>'
        + _stepped_frames(count_frames, 0.6, 0.85)
        + "</g>",
        f'  <g class="in"{_anim("rc-rise", 0.5, 0.6)}>'
        + _text(MARGIN + 6, count_base + 76, subtitle,
                _fit(subtitle, fonts.black, 52, 790), DARK,
                extra=' letter-spacing="-0.6"')
        + "</g>",
    ]

    # The year's route
    ry = count_base + 190
    x0, x1 = MARGIN + 40, CANVAS_W - MARGIN - 40
    body.append(_line(f"M{x0} {ry} H{x1}", BLUE, 0.8, 1.0))
    body.append(_pulse_line(f"M{x0} {ry} H{x1}", WHITE, 1.8, 3.0, 5))
    body.append(_train(ry, x0 + 30, x1 - x0 - 60, BLUE, 4.5, 1.8))
    for i in range(5):
        cx = x0 + i * (x1 - x0) / 4
        body.append(_station(cx, ry, 1.0 + i * 0.1, 16 if i in (0, 4) else 11))
    body.append(
        f'  <g{_anim("rc-fade", 0.4, 1.3, "linear")}>'
        + _text(x0, ry + 56, f"01.01.{year}", 24, MUTED, 600, "middle",
                ' letter-spacing="1"')
        + _text(x1, ry + 56, f"31.12.{year}", 24, MUTED, 600, "middle",
                ' letter-spacing="1"')
        + "</g>"
    )

    # Departure board
    by = ry + 120
    bh = CANVAS_H - by - 140
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.6, 1.2)}>'
        f'<rect x="{MARGIN}" y="{by:.0f}" width="{CANVAS_W - 2 * MARGIN}" '
        f'height="{bh:.0f}" rx="26" fill="{DARK}" />'
        + _text(MARGIN + 40, by + 56, f"MWG · {year}", 24, YELLOW, 600,
                extra=' letter-spacing="4"')
        + f'<path d="M{MARGIN + 40} {by + 84:.0f} H{CANVAS_W - MARGIN - 40}" '
        'stroke="rgba(255,255,255,0.14)" stroke-width="2" />'
        + "</g>"
    )
    row1 = by + 84 + (bh - 84) * 0.28
    row2 = by + 84 + (bh - 84) * 0.72
    body.append(_board_row(row1, GREEN, "%", text.fill(text.savings_label),
                           data.savings, "#3ddc84", fonts, 1.45))
    body.append(
        f'  <path d="M{MARGIN + 40} {(row1 + row2) / 2:.0f} '
        f'H{CANVAS_W - MARGIN - 40}" stroke="rgba(255,255,255,0.14)" '
        f'stroke-width="2" stroke-dasharray="6 10"'
        f'{_anim("rc-fade", 0.4, 1.6, "linear")} />'
    )
    body.append(_board_row(row2, RED, "đ", text.fill(text.spend_label),
                           data.total_spend, YELLOW, fonts, 1.7))
    body.append(_route(1, False))
    return _svg(width, height, body, css=_css(fonts, (600, 900)))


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
    """Slide 3: night map, the MWG interchange and one line per chain;
    visited chains are drawn in their colour with a lit station sign and
    a check, the others dotted grey with a hollow sign."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    body = _background(NIGHT)
    body += _header(icons_dir, text, 2, GREEN)

    lines = text.lines(text.network_title)[:2]
    size = min(_fit(line, fonts.black, 64, 790) for line in lines)
    for i, line in enumerate(lines):
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.5, 0.2 + i * 0.1)}>'
            + _text(MARGIN + 6, 236 + i * size * 1.1, line, size, WHITE,
                    extra=f' letter-spacing="{-0.015 * size:.2f}"')
            + "</g>"
        )
    lit_count = len(visited_set)
    count = f"{lit_count}/{len(CHAINS)}"
    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    count_w = _text_width(count, fonts.black, 104, -2)
    count_frames = [
        _text(MARGIN + 2, 480, f"{k}/{len(CHAINS)}", 104, YELLOW,
              extra=' letter-spacing="-2"')
        for k in range(lit_count + 1)
    ]
    count_svg = (
        _stepped_frames(count_frames, 1.0, max(0.35, lit_count * 0.22))
        if lit_count > 0 else count_frames[0]
    )
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.6, 0.45)}>'
        + count_svg
        + (_text(MARGIN + 2 + count_w + 20, 472, unit,
                 _fit(unit, fonts.semibold, 40, 760 - count_w), WHITE, 600)
           if unit else "")
        + "</g>"
    )

    paths, signs = [], []
    lit_idx = 0
    for i, (chain, (sx, sy), d) in enumerate(NETWORK_STATIONS):
        lit = chain in visited_set
        color, code = CHAIN_LINES[chain]
        if lit:
            delay = 0.72 + lit_idx * 0.22
            lit_idx += 1
            paths.append(_line(d, color, delay, 0.55))
            paths.append(_pulse_line(d, WHITE, delay + 0.65, 2.8, 5))
        else:
            delay = 0.65 + i * 0.08
            paths.append(
                f'  <path d="{d}" fill="none" '
                'stroke="rgba(255,255,255,0.28)" stroke-width="10" '
                'stroke-linecap="round" stroke-dasharray="1 24"'
                f'{_anim("rc-fade", 0.4, delay, "linear")} />'
            )
        logo = brands_dir / f"{chain}.png"
        ratio = _image_ratio(str(logo))
        logo_w = min(SIGN_W - 50, (SIGN_H - 40) / ratio)
        x, y = sx - SIGN_W / 2, sy - SIGN_H / 2
        state = "lit" if lit else "dim"
        if lit:
            sign = (
                f'<g class="in"{_loop("mt-pulse", 2.8, delay + 0.7)}>'
                f'<rect x="{x - 6}" y="{y - 6}" width="{SIGN_W + 12}" '
                f'height="{SIGN_H + 12}" rx="24" fill="none" '
                f'stroke="{color}" stroke-width="4" /></g>'
                f'<rect x="{x}" y="{y}" width="{SIGN_W}" height="{SIGN_H}" '
                f'rx="20" fill="{WHITE}" stroke="{color}" '
                'stroke-width="6" />'
                + _image_centered(logo, sx, sy, logo_w)
                + _check(x + SIGN_W - 6, y + 6, delay=delay + 0.45)
            )
        else:
            sign = (
                f'<rect x="{x + 2}" y="{y + 2}" width="{SIGN_W - 4}" '
                f'height="{SIGN_H - 4}" rx="18" fill="{NIGHT}" '
                'stroke="rgba(255,255,255,0.3)" stroke-width="3" '
                'stroke-dasharray="10 9" />'
                + _image_centered(logo, sx, sy, logo_w,
                                  ' filter="url(#grey)" opacity="0.3"')
            )
        sign += (
            f'<g opacity="{1 if lit else 0.45}">'
            + _badge(x + 4, y + SIGN_H - 4, 20,
                     color if lit else "#5b6478", code, 18,
                     DARK if lit and color == YELLOW else WHITE)
            + "</g>"
        )
        signs.append(
            f'  <g class="in station {state}-{chain}"'
            f'{_anim("rc-pop", 0.45, delay + 0.32)}>{sign}</g>'
        )
    body += paths

    # MWG interchange
    hx, hy = HUB
    body += [
        f'  <g class="in"{_loop("mt-pulse", 2.4, 1.6)}>'
        f'<rect x="{hx - 130}" y="{hy - 60}" width="260" height="120" '
        f'rx="60" fill="{WHITE}" /></g>',
        f'  <g class="in"{_anim("rc-pop", 0.6, 0.5)}>'
        f'<rect x="{hx - 120}" y="{hy - 50}" width="240" height="100" '
        f'rx="50" fill="{WHITE}" stroke="{DARK}" stroke-width="6" />'
        + _image_centered(icons_dir / "mwg_logo.png", hx, hy, 170)
        + "</g>",
    ]
    body += signs
    body.append(_route(2, True))
    defs = (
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
    """Slide 4: the main station: logo on a big station sign, the chain's
    name on the platform bar with a "#1" badge, its line with the order
    count."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    color, _code = CHAIN_LINES[chain]
    body = _background(PAPER)
    body += _header(icons_dir, text, 3, color)

    title_lines = _wrap(text.fill(text.top_chain_title), fonts.black, 54,
                        790)[:2]
    for i, line in enumerate(title_lines):
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.5, 0.2 + i * 0.1)}>'
            + _text(MARGIN + 6, 236 + i * 64, line, 54, DARK,
                    extra=' letter-spacing="-0.8"')
            + "</g>"
        )

    # Station sign with the logo
    sx, sy, sw, sh = 70, 390, 760, 440
    logo = brands_dir / f"{chain}.png"
    ratio = _image_ratio(str(logo))
    logo_w = min(sw - 160, (sh - 150) / ratio)
    body.append(
        f'  <g class="in"{_anim("rc-drop", 0.6, 0.45)}>'
        f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="28" '
        f'fill="{WHITE}" stroke="{DARK}" stroke-width="6" />'
        f'<path d="M{sx + 3} {sy + 50} V{sy + 28} Q{sx + 3} {sy + 3} '
        f'{sx + 28} {sy + 3} H{sx + sw - 28} Q{sx + sw - 3} {sy + 3} '
        f'{sx + sw - 3} {sy + 28} V{sy + 50} Z" fill="{color}" />'
        + _image_centered(logo, 450, sy + 50 + (sh - 50) / 2, logo_w)
        + '<g clip-path="url(#mt-sign-clip)">'
        f'<g{_loop("mt-sheen", 5.0, 1.4, "ease-in-out")}>'
        f'<polygon points="{sx - 180},{sy} {sx},{sy} '
        f'{sx - 140},{sy + sh} {sx - 320},{sy + sh}" '
        'fill="url(#mt-sheen-grad)" /></g></g>'
        + "</g>"
    )
    # Platform bar with the name and the #1 badge
    name_px = _fit(chain_label, fonts.black, 72, sw - 230, -0.02)
    by, bh = sy + sh + 30, 130
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.55, 0.85)}>'
        f'<rect x="{sx}" y="{by}" width="{sw}" height="{bh}" rx="24" '
        f'fill="{DARK}" />'
        + _text(sx + 190, by + bh / 2 + name_px * 0.36, chain_label,
                name_px, WHITE,
                extra=f' letter-spacing="{-0.02 * name_px:.2f}"')
        + "</g>"
    )
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.55, 1.15)}>'
        + _badge(sx + 90, by + bh / 2, 66, YELLOW, "#1", 58, DARK)
        + "</g>"
    )

    # The chain's line, the terminal and the order count
    ly = 1150
    body.append(_line(f"M-20 {ly} H920", color, 1.2, 1.0, 18))
    body.append(_pulse_line(f"M-20 {ly} H920", WHITE, 2.2, 3.2, 5))
    body.append(_train(ly, 40, 820, color, 6.0, 2.2))
    for i, x in enumerate((110, 260, 640, 790)):
        body.append(_station(x, ly, 1.5 + i * 0.08))
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.5, 1.6)}>'
        f'<rect x="390" y="{ly - 30}" width="120" height="60" rx="30" '
        f'fill="{WHITE}" stroke="{DARK}" stroke-width="6" /></g>'
    )
    label = text.fill(text.top_chain_orders, orders=orders)
    label_px = _fit(label, fonts.black, 84, 790, -0.02)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.8)}>'
        + _text(450, ly + 150, label, label_px, DARK, anchor="middle",
                extra=f' letter-spacing="{-0.02 * label_px:.2f}"')
        + "</g>"
    )
    body.append(_route(3, False))
    defs = (
        _SHEEN_DEF
        + f'\n    <clipPath id="mt-sign-clip"><rect x="{sx}" y="{sy}" '
        f'width="{sw}" height="{sh}" rx="28" /></clipPath>'
    )
    return _svg(width, height, body, defs, css=_css(fonts, (600, 900)))


# ------------------------------------------------------------- image_5


def _burst(cx: float, cy: float, r: float, colors: Sequence[str],
           delay: float) -> str:
    """Firework of short metro-line rays."""
    rays = []
    for k in range(8):
        a = math.radians(k * 45)
        c = colors[k % len(colors)]
        rays.append(
            f'<path d="M{cx + math.cos(a) * r * 0.4:.1f} '
            f'{cy + math.sin(a) * r * 0.4:.1f} L{cx + math.cos(a) * r:.1f} '
            f'{cy + math.sin(a) * r:.1f}" stroke="{c}" stroke-width="12" '
            'stroke-linecap="round" />'
        )
    return (
        f'  <g class="in"{_loop("mt-pulse", 2.6, delay)}>'
        f'<circle cx="{cx}" cy="{cy}" r="{r * 0.2:.0f}" fill="{WHITE}" />'
        "</g>"
        f'  <g class="in"{_anim("rc-pop", 0.6, delay)}>{"".join(rays)}</g>'
    )


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 5: the new line to the next year: the 6 lines sweep in
    together, the greeting, the year on a platform sign and the wish."""
    body = _background(NIGHT)
    body += _header(icons_dir, text, 4, RED)
    colors = (BLUE, YELLOW, GREEN, PURPLE, RED, ORANGE)
    body += [
        _burst(140, 280, 90, (YELLOW, RED, BLUE, GREEN), 0.5),
        _burst(780, 330, 70, (ORANGE, PURPLE, YELLOW, GREEN), 0.9),
    ]
    title = text.fill(text.outro_title)
    year = text.fill(text.next_year)
    wish = text.fill(text.outro_wish)
    title_px = _fit(title, fonts.black, 80, 790, -0.02)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.55, 0.3)}>'
        + _text(450, 520, title, title_px, WHITE, anchor="middle",
                extra=f' letter-spacing="{-0.02 * title_px:.2f}"')
        + "</g>"
    )
    # Year on a yellow platform sign with crisp enamel sheen
    year_px = _fit(year, fonts.black, 230, 580, -0.04)
    sw, sh = 680, 290
    sx = 450 - sw / 2
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.7, 0.55)}>'
        f'<rect x="{sx}" y="580" width="{sw}" height="{sh}" '
        f'rx="36" fill="{WHITE}" />'
        f'<rect x="{sx + 12}" y="592" width="{sw - 24}" '
        f'height="{sh - 24}" rx="28" fill="{YELLOW}" />'
        + _text(450, 580 + sh / 2 + 0.36 * year_px, year, year_px, DARK,
                anchor="middle",
                extra=f' letter-spacing="{-0.04 * year_px:.2f}"')
        + '<g clip-path="url(#mt-year-clip)">'
        f'<g{_loop("mt-sheen", 4.8, 1.4, "ease-in-out")}>'
        f'<polygon points="{sx - 180},580 {sx},580 '
        f'{sx - 120},{580 + sh} {sx - 300},{580 + sh}" '
        'fill="url(#mt-sheen-grad)" /></g></g>'
        + "</g>"
    )
    wish_px = _fit(wish, fonts.semibold, 36, 800, min_size=26)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 0.9)}>'
        + _text(450, 950, wish, wish_px, WHITE, 600, "middle")
        + "</g>"
    )
    # Six parallel lines sweeping up to the right, a station at the end
    for i, c in enumerate(colors):
        off = i * 24
        d = (f"M-20 {1180 + off} H{380 + off * 0.41:.0f} "
             f"L{500 + off * 0.41:.0f} {1060 + off} H920")
        body.append(_line(d, c, 1.0 + i * 0.1, 1.2, 14))
        if i % 2 == 0:
            body.append(_pulse_line(d, WHITE, 2.2 + i * 0.35, 3.0, 5))
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.5, 1.9)}>'
        f'<rect x="680" y="1042" width="64" height="156" rx="32" '
        f'fill="{WHITE}" stroke="{DARK}" stroke-width="6" /></g>'
    )
    # MWG chip
    pw, ph = 250, 90
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 2.0)}>'
        f'<rect x="{450 - pw / 2}" y="1330" width="{pw}" height="{ph}" '
        f'rx="20" fill="{WHITE}" />'
        + _image_centered(icons_dir / "mwg_logo.png", 450, 1330 + ph / 2,
                          170)
        + "</g>"
    )
    body.append(_route(4, True))
    defs = (
        _SHEEN_DEF
        + f'\n    <clipPath id="mt-year-clip"><rect x="{sx + 12}" y="592" '
        f'width="{sw - 24}" height="{sh - 24}" rx="28" /></clipPath>'
    )
    return _svg(width, height, body, defs, css=_css(fonts, (600, 900)))
