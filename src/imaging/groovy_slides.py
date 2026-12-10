# The 5 recap slides in a retro 70s "groovy" style: warm cream / mustard /
# burnt orange / rust / chocolate / olive, stacked rounded rainbow arcs,
# wavy multi-stripe ribbons, sunbursts with rounded rays, flat daisies and
# chunky type with an offset rust shadow. No 3D artwork.
#   image_1  cover: "Cùng MWG nhìn lại", a rainbow over a sunburst, the
#            year, a flowing stripe ribbon and the start pill
#   image_2  the order count in a cream arch, savings and total spend on
#            rust-bordered panels
#   image_3  "n/6 chuỗi MWG" pill and the 6 chain logo panels, the visited
#            ones bordered in rust with an olive check
#   image_4  the most bought chain: logo panel on a sunburst, "#1" badge,
#            name and order count
#   image_5  the greeting under a sunset rainbow, daisies around
# Every slide has the chocolate "MWG Recap <year>" pill and "0n/05".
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

CREAM = "#fbead1"
MUSTARD = "#f2a922"
ORANGE = "#e2582b"
RUST = "#b23a1e"
CHOCOLATE = "#4a2618"
OLIVE = "#8a8b3a"

SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
TEXT_W = 780
SHADOW = 6  # offset of the rust copy behind display text

# Rainbow bands, outside in
BANDS = (CHOCOLATE, RUST, ORANGE, MUSTARD, OLIVE)
# Wavy ribbon stripes, top to bottom
STRIPES = (RUST, ORANGE, MUSTARD, OLIVE)
WAVE_LEN, WAVE_AMP, STRIPE_W = 300, 22, 26

# image_3 logo panels
PANEL_W, PANEL_H = 362, 150
PANEL_X = (76, 462)
PANEL_Y = (620, 800, 980)

_EXTRA_CSS = """
  @keyframes gv-spin { to { transform: rotate(360deg); } }
  @keyframes gv-flow {
    from { transform: translateX(0); }
    to { transform: translateX(-300px); }
  }
  @keyframes gv-slide {
    from { opacity: 0; transform: translateX(-200px); }
    to { opacity: 1; transform: none; }
  }
  @keyframes gv-nudge {
    0%, 100% { transform: translateX(0); }
    50% { transform: translateX(7px); }
  }
  @keyframes gv-twinkle {
    0%, 100% { opacity: 0.28; transform: scale(0.75) rotate(0deg); }
    50% { opacity: 1; transform: scale(1.12) rotate(12deg); }
  }
  @keyframes gv-pulse {
    0%, 100% { opacity: 0.55; transform: scale(0.96); }
    50% { opacity: 0.95; transform: scale(1.04); }
  }
  @keyframes gv-step-on {
    0% { opacity: 1; }
    100% { opacity: 0; }
  }
  @keyframes gv-step-hold {
    from { opacity: 0; }
    to { opacity: 1; }
  }
"""


# ------------------------------------------------------------------ helpers


def _css(fonts: PosterFonts, weights: tuple[int, ...]) -> str:
    return _font_face_css(fonts, weights) + _EXTRA_CSS


def _background(color: str, glow: str | None = None,
                cy: str = "38%") -> tuple[list[str], str]:
    """Solid retro base with optional soft radial warm halo."""
    body = [
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" fill="{color}" />',
    ]
    defs = ""
    if glow:
        defs = (
            f'    <radialGradient id="gv-bg-glow" cx="50%" cy="{cy}" '
            'r="68%">'
            f'<stop offset="0%" stop-color="{glow}" stop-opacity="0.55" />'
            f'<stop offset="100%" stop-color="{glow}" stop-opacity="0" />'
            "</radialGradient>"
        )
        body.append(
            f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
            'fill="url(#gv-bg-glow)" />'
        )
    return body, defs


def _sparkle(cx: float, cy: float, r: float, color: str,
             delay: float = 0.0, dur: float = 2.4) -> str:
    """Four-point retro starburst that twinkles softly."""
    k = r * 0.24
    d = (
        f"M{cx} {cy - r:.1f} Q{cx + k:.1f} {cy - k:.1f} {cx + r:.1f} {cy} "
        f"Q{cx + k:.1f} {cy + k:.1f} {cx} {cy + r:.1f} "
        f"Q{cx - k:.1f} {cy + k:.1f} {cx - r:.1f} {cy} "
        f"Q{cx - k:.1f} {cy - k:.1f} {cx} {cy - r:.1f} Z"
    )
    return (
        f'  <g class="in"{_anim("rc-pop", 0.45, delay)}>'
        f'<g class="in"{_loop("gv-twinkle", dur, delay, "ease-in-out")}>'
        f'<path d="{d}" fill="{color}" /></g></g>'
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
            f' style="opacity:0;animation:gv-step-on {slot:.3f}s '
            f'steps(1, end) {t:.3f}s 1;"'
        )
        parts.append(f"<g{style}>{content}</g>")
    t_end = start + (len(frames) - 1) * slot
    end_style = (
        f' style="opacity:0;animation:gv-step-hold 0.01s '
        f'steps(1, end) {t_end:.3f}s 1 forwards;"'
    )
    parts.append(f"<g{end_style}>{frames[-1]}</g>")
    return "".join(parts)


def _shadow_text(x: float, y: float, value: str, size: float, fill: str,
                 shadow: str = RUST, anchor: str = "start",
                 tracking: float = -0.015) -> str:
    """Display text with a chunky offset copy behind it."""
    extra = f' letter-spacing="{tracking * size:.2f}"'
    return (
        _text(x + SHADOW, y + SHADOW, value, size, shadow, anchor=anchor,
              extra=extra)
        + _text(x, y, value, size, fill, anchor=anchor, extra=extra)
    )


def _header(icons_dir: Path, text: SlideText, index: int, fonts: PosterFonts,
            light: bool) -> list[str]:
    """Chocolate pill (MWG logo + "Recap 2026") top left, "0n/05" right."""
    label = f"Recap {text.fill(text.year)}"
    label_w = _text_width(label, fonts.semibold, 26)
    logo_w, h = 116, 66
    w = 26 + logo_w + 14 + label_w + 30
    x, y = 56, 56
    page = f"{index + 1:02d}/{SLIDE_COUNT:02d}"
    color = CHOCOLATE if light else CREAM
    return [
        f'  <g class="in"{_anim("rc-drop", 0.5, 0.1)}>'
        f'<rect x="{x}" y="{y}" width="{w:.1f}" height="{h}" '
        f'rx="{h / 2}" fill="{CHOCOLATE}" />'
        + _image_centered(icons_dir / "mwg_logo.png", x + 26 + logo_w / 2,
                          y + h / 2, logo_w)
        + _text(x + 26 + logo_w + 14, y + h / 2 + 9, label, 26, CREAM, 600)
        + "</g>",
        f'  <g{_anim("rc-fade", 0.5, 0.2, "linear")}>'
        + _text(CANVAS_W - 56, y + h / 2 + 10, page, 30, color,
                anchor="end", extra=' letter-spacing="2"')
        + "</g>",
    ]


def _rainbow(cx: float, cy: float, outer: float, width: float,
             bands: Sequence[str], delay: float) -> list[str]:
    """Stacked rounded half arcs (upper half), drawing themselves."""
    parts = []
    for i, color in enumerate(bands):
        r = outer - width / 2 - i * width
        if r <= 0:
            break
        parts.append(
            f'  <path class="rainbow" d="M{cx - r:.1f} {cy} '
            f'A{r:.1f} {r:.1f} 0 0 1 {cx + r:.1f} {cy}" fill="none" '
            f'stroke="{color}" stroke-width="{width + 1:g}" '
            'stroke-linecap="round" pathLength="100" stroke-dasharray="100" '
            'stroke-dashoffset="100"'
            f'{_anim("rc-draw", 0.9, delay + i * 0.12, "ease-out")} />'
        )
    return parts


def _sunburst(cx: float, cy: float, inner: float, outer: float,
              color: str, rays: int = 18, width: float = 26,
              opacity: float = 1.0, delay: float = 0.0) -> str:
    """Rounded rays around a centre, turning slowly."""
    lines = []
    for k in range(rays):
        a = math.radians(k * 360 / rays)
        lines.append(
            f'<path d="M{cx + inner * math.cos(a):.1f} '
            f'{cy + inner * math.sin(a):.1f} L{cx + outer * math.cos(a):.1f} '
            f'{cy + outer * math.sin(a):.1f}" />'
        )
    return (
        f'  <g class="in"{_anim("rc-pop", 0.8, delay)}>'
        f'<g class="in"{_loop("gv-spin", 60, 0, "linear")}>'
        f'<g stroke="{color}" stroke-width="{width}" stroke-linecap="round" '
        f'opacity="{opacity}">'
        # an invisible disc keeps the spin centred on (cx, cy)
        f'<circle cx="{cx}" cy="{cy}" r="{outer + width / 2}" '
        'fill="none" stroke="none" />'
        + "".join(lines)
        + "</g></g></g>"
    )


def _daisy(cx: float, cy: float, r: float, petal: str = CREAM,
           center: str = MUSTARD, delay: float = 0.0) -> str:
    """Flat 8-petal daisy, spinning gently."""
    petals = "".join(
        f'<ellipse cx="{cx}" cy="{cy - r * 0.55:.1f}" rx="{r * 0.27:.1f}" '
        f'ry="{r * 0.45:.1f}" fill="{petal}" '
        f'transform="rotate({k * 45} {cx} {cy})" />'
        for k in range(8)
    )
    return (
        f'  <g class="in"{_anim("rc-pop", 0.5, delay)}>'
        f'<g class="in"{_loop("gv-spin", 14, delay, "linear")}>'
        f'{petals}<circle cx="{cx}" cy="{cy}" r="{r * 0.32:.1f}" '
        f'fill="{center}" /></g></g>'
    )


def _wave_path(y: float) -> str:
    x0 = -2 * WAVE_LEN
    parts = [
        f"M{x0} {y} Q{x0 + WAVE_LEN / 4:g} {y - 2 * WAVE_AMP:g} "
        f"{x0 + WAVE_LEN / 2:g} {y}"
    ]
    x = x0 + WAVE_LEN / 2
    while x < CANVAS_W + 2 * WAVE_LEN:
        x += WAVE_LEN / 2
        parts.append(f"T{x:g} {y}")
    return " ".join(parts)


def _ribbon(top: float, colors: Sequence[str] = STRIPES,
            delay: float = 0.6) -> str:
    """Wavy multi-stripe ribbon across the slide: slides in, then flows."""
    stripes = "".join(
        f'<path d="{_wave_path(top + i * STRIPE_W)}" fill="none" '
        f'stroke="{color}" stroke-width="{STRIPE_W + 1}" />'
        for i, color in enumerate(colors)
    )
    return (
        f'  <g{_anim("gv-slide", 0.9, delay)}>'
        f'<g{_loop("gv-flow", 6, 0, "linear")}>{stripes}</g></g>'
    )


def _panel(x: float, y: float, w: float, h: float, border: str = RUST,
           fill: str = CREAM, rx: float = 34) -> str:
    return (
        f'<rect x="{x + 4}" y="{y + 4}" width="{w - 8}" height="{h - 8}" '
        f'rx="{rx}" fill="{fill}" stroke="{border}" stroke-width="8" />'
    )


def _check(cx: float, cy: float, r: float = 26, delay: float = 0.0) -> str:
    return (
        f'<g class="in"{_anim("rc-pop", 0.42, delay)}>'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{OLIVE}" '
        f'stroke="{CREAM}" stroke-width="5" />'
        f'<path d="M{cx - r * 0.42:.1f} {cy + 1} l{r * 0.3:.1f} {r * 0.3:.1f}'
        f' l{r * 0.58:.1f} {-r * 0.62:.1f}" fill="none" stroke="{CREAM}" '
        'stroke-width="6" stroke-linecap="round" stroke-linejoin="round" '
        'pathLength="100" stroke-dasharray="100" stroke-dashoffset="100"'
        f'{_anim("rc-draw", 0.38, delay + 0.12, "ease-out")} /></g>'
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
    """Slide 1: cream, the title, a rainbow over a sunburst, the year, a
    flowing stripe ribbon and the start pill."""
    body, defs = _background(CREAM, glow="#f7c86a", cy="46%")
    body += _header(icons_dir, text, 0, fonts, light=True)
    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.black, 90, TEXT_W - 20) for line in lines)
    for i, line in enumerate(lines):
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.55, 0.3 + i * 0.12)}>'
            + _shadow_text(450, 262 + i * size * 1.05, line, size, CHOCOLATE,
                           anchor="middle")
            + "</g>"
        )
    body.append(_sunburst(450, 800, 330, 396, MUSTARD, delay=0.4,
                          opacity=0.62))
    body += _rainbow(450, 800, 310, 40, BANDS, 0.6)
    body.append(_daisy(450, 742, 70, ORANGE, CREAM, 1.4))
    for sx, sy, sr, sc, sd in (
        (132, 460, 26, ORANGE, 1.1), (772, 445, 22, MUSTARD, 1.3),
        (110, 815, 20, OLIVE, 1.5), (796, 795, 24, RUST, 1.7),
    ):
        body.append(_sparkle(sx, sy, sr, sc, sd))

    year = text.fill(text.year)
    year_px = _fit(year, fonts.black, 270, TEXT_W - 20, -0.03)
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.7, 1.0)}>'
        + _shadow_text(450, 862 + 0.76 * year_px, year, year_px, ORANGE,
                       CHOCOLATE, "middle", -0.03)
        + "</g>"
    )
    body.append(_ribbon(1185, delay=1.2))
    body += [
        _daisy(104, 1440, 50, ORANGE, CREAM, 1.6),
        _daisy(800, 1450, 40, OLIVE, CREAM, 1.8),
    ]

    # Start pill with a round arrow button
    label = text.fill(text.cover_ribbon)
    label_w = _text_width(label, fonts.black, 34, 2)
    h = 104
    w = 50 + label_w + 30 + 2 * 38 + 14
    x, y = 450 - w / 2, 1385
    bx = x + w - 14 - 38
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.6, 1.6)}>'
        f'<rect x="{x + SHADOW:.1f}" y="{y + SHADOW}" width="{w:.1f}" '
        f'height="{h}" rx="{h / 2}" fill="{RUST}" />'
        f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" '
        f'rx="{h / 2}" fill="{CHOCOLATE}" />'
        f'<rect x="{x + 6:.1f}" y="{y + 6}" width="{w - 12:.1f}" '
        f'height="{h - 12}" rx="{(h - 12) / 2}" fill="none" '
        f'stroke="{MUSTARD}" stroke-width="2" opacity="0.45" />'
        + _text(x + 50, y + h / 2 + 12, label, 34, CREAM,
                extra=' letter-spacing="2"')
        + f'<g{_loop("gv-nudge", 1.4, 2.2)}>'
        f'<circle cx="{bx:.1f}" cy="{y + h / 2}" r="38" fill="{MUSTARD}" />'
        f'<path d="M{bx - 13:.1f} {y + h / 2} h26 m-11 -11 l11 11 l-11 11" '
        f'fill="none" stroke="{CHOCOLATE}" stroke-width="6" '
        'stroke-linecap="round" stroke-linejoin="round" /></g>'
        "</g>"
    )
    return _svg(width, height, body, defs, css=_css(fonts, (600, 900)))


# ------------------------------------------------------------- image_2


def _stat_panel(y: float, icon_color: str, glyph: str, label: str,
                amount: int, value_color: str, fonts: PosterFonts,
                delay: float) -> str:
    x, w, h = 76, 748, 172
    final = format_money(amount)
    value_px = _fit(final, fonts.black, 72, w - 220, -0.02)
    vals = _countup_values(max(0, int(amount)), steps=6)
    frames = [
        _text(x + 166, y + 136, format_money(v), value_px, value_color,
              extra=f' letter-spacing="{-0.02 * value_px:.2f}"')
        for v in vals
    ]
    return (
        f'  <g class="in"{_anim("rc-rise", 0.55, delay)}>'
        f'<rect x="{x + SHADOW + 4}" y="{y + SHADOW + 4}" width="{w - 8}" '
        f'height="{h - 8}" rx="40" fill="{CHOCOLATE}" />'
        + _panel(x, y, w, h, RUST, CREAM, 40)
        + f'<circle cx="{x + 92}" cy="{y + h / 2}" r="50" '
        f'fill="{icon_color}" />'
        + f'<circle cx="{x + 92}" cy="{y + h / 2}" r="42" fill="none" '
        f'stroke="{CREAM}" stroke-width="2" opacity="0.45" />'
        + _text(x + 92, y + h / 2 + 17, glyph, 48, CREAM, anchor="middle")
        + _text(x + 170, y + 66, label, 26, CHOCOLATE, 600,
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
    """Slide 2: mustard, the order count in a cream arch, savings and total
    spend on rust-bordered panels, a stripe ribbon below."""
    body, defs = _background(MUSTARD, glow="#ffe08a", cy="34%")
    body.append(_sunburst(450, 520, 300, 470, "#f7bd4a", 22, 34, 1, 0.1))
    body += _header(icons_dir, text, 1, fonts, light=True)
    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 0.25)}>'
        + _text(450, 250, title, _fit(title, fonts.semibold, 46, TEXT_W),
                CHOCOLATE, 600, "middle")
        + "</g>"
    )
    # Cream arch with ease-out count-up
    ax, aw, top, bottom = 170, 560, 290, 700
    r = aw / 2
    count = format_count(data.order_count)
    count_px = _fit(count, fonts.black, 250, aw - 90, -0.03)
    count_y = min(bottom - 70, 560 + 0.36 * count_px)
    count_vals = _countup_values(max(0, int(data.order_count)), steps=8)
    count_frames = [
        _shadow_text(450, count_y, format_count(v), count_px,
                     CHOCOLATE, ORANGE, "middle", -0.03)
        for v in count_vals
    ]
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.7, 0.45)}>'
        f'<path d="M{ax + SHADOW + 4} {bottom + SHADOW} V{top + r + SHADOW} '
        f'A{r} {r} 0 0 1 {ax + aw + SHADOW + 4} {top + r + SHADOW} '
        f'V{bottom + SHADOW} Z" fill="{RUST}" />'
        f'<path d="M{ax} {bottom} V{top + r} A{r} {r} 0 0 1 {ax + aw} '
        f'{top + r} V{bottom} Z" fill="{CREAM}" stroke="{CHOCOLATE}" '
        'stroke-width="8" stroke-linejoin="round" />'
        f'<path d="M{ax + 16} {bottom - 16} V{top + r} '
        f'A{r - 16} {r - 16} 0 0 1 {ax + aw - 16} {top + r} '
        f'V{bottom - 16} Z" fill="none" stroke="{ORANGE}" '
        'stroke-width="3" opacity="0.35" />'
        + _stepped_frames(count_frames, 0.65, 0.9)
        + "</g>"
    )
    body.append(_sparkle(130, 390, 24, CREAM, 0.9))
    body.append(_sparkle(775, 420, 22, ORANGE, 1.1))
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 0.7)}>'
        + _text(450, 790, subtitle, _fit(subtitle, fonts.black, 52, TEXT_W),
                CHOCOLATE, anchor="middle", extra=' letter-spacing="-0.8"')
        + "</g>"
    )
    body.append(_stat_panel(
        860, OLIVE, "%", text.fill(text.savings_label),
        data.savings, OLIVE, fonts, 0.95,
    ))
    body.append(_stat_panel(
        1070, ORANGE, "đ", text.fill(text.spend_label),
        data.total_spend, RUST, fonts, 1.15,
    ))
    body.append(_ribbon(1340, (CHOCOLATE, RUST, ORANGE, CREAM), 1.3))
    body.append(_daisy(800, 1490, 46, CREAM, ORANGE, 1.6))
    body.append(_daisy(110, 1500, 36, CHOCOLATE, MUSTARD, 1.8))
    return _svg(width, height, body, defs, css=_css(fonts, (600, 900)))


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
    """Slide 3: cream, "n/6 chuỗi MWG" in an orange pill and the 6 chain
    panels; the visited ones bordered in rust with an olive check, the
    others dashed and grey. A rainbow rises at the bottom."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    body, bg_defs = _background(CREAM, glow="#f7c86a", cy="50%")
    body += _header(icons_dir, text, 2, fonts, light=True)
    lines = text.lines(text.network_title)[:2]
    size = min(_fit(line, fonts.black, 66, TEXT_W) for line in lines)
    for i, line in enumerate(lines):
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.5, 0.25 + i * 0.1)}>'
            + _shadow_text(450, 250 + i * size * 1.1, line, size, CHOCOLATE,
                           anchor="middle")
            + "</g>"
        )

    lit_count = len(visited_set)
    count = f"{lit_count}/{len(CHAINS)}"
    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    count_px, unit_px = 96, 40
    count_w = _text_width(count, fonts.black, count_px, -2)
    unit_w = _text_width(unit, fonts.black, unit_px) if unit else 0
    pill_w = 70 + count_w + (22 + unit_w if unit else 0)
    pill_h = 124
    px, py = 450 - pill_w / 2, 410
    count_frames = [
        _text(px + 35, py + 96, f"{k}/{len(CHAINS)}", count_px, CREAM,
              extra=' letter-spacing="-2"')
        for k in range(lit_count + 1)
    ]
    count_svg = (
        _stepped_frames(count_frames, 0.85, max(0.35, lit_count * 0.22))
        if lit_count > 0 else count_frames[0]
    )
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.6, 0.5)}>'
        f'<rect x="{px + SHADOW:.1f}" y="{py + SHADOW}" width="{pill_w:.1f}" '
        f'height="{pill_h}" rx="{pill_h / 2}" fill="{CHOCOLATE}" />'
        f'<rect x="{px:.1f}" y="{py}" width="{pill_w:.1f}" '
        f'height="{pill_h}" rx="{pill_h / 2}" fill="{ORANGE}" />'
        f'<rect x="{px + 6:.1f}" y="{py + 6}" width="{pill_w - 12:.1f}" '
        f'height="{pill_h - 12}" rx="{(pill_h - 12) / 2}" fill="none" '
        f'stroke="{CREAM}" stroke-width="2" opacity="0.38" />'
        + count_svg
        + (_text(px + 35 + count_w + 22, py + 88, unit, unit_px, CHOCOLATE)
           if unit else "")
        + "</g>"
    )

    lit_idx = 0
    for i, chain in enumerate(CHAINS):
        lit = chain in visited_set
        x, y = PANEL_X[i % 2], PANEL_Y[i // 2]
        logo = brands_dir / f"{chain}.png"
        ratio = _image_ratio(str(logo))
        logo_w = min(PANEL_W - 90, (PANEL_H - 66) / ratio)
        state = "lit" if lit else "dim"
        if lit:
            delay = 0.85 + lit_idx * 0.22
            lit_idx += 1
            panel = (
                f'<rect x="{x + SHADOW + 4}" y="{y + SHADOW + 4}" '
                f'width="{PANEL_W - 8}" height="{PANEL_H - 8}" rx="34" '
                f'fill="{CHOCOLATE}" />'
                + _panel(x, y, PANEL_W, PANEL_H)
                + _image_centered(logo, x + PANEL_W / 2, y + PANEL_H / 2,
                                  logo_w)
                + _check(x + PANEL_W - 14, y + 14, delay=delay + 0.14)
            )
        else:
            delay = 0.72 + i * 0.06
            panel = (
                f'<rect x="{x + 4}" y="{y + 4}" width="{PANEL_W - 8}" '
                f'height="{PANEL_H - 8}" rx="34" fill="none" '
                'stroke="rgba(74,38,24,0.3)" stroke-width="4" '
                'stroke-dasharray="12 10" />'
                + _image_centered(logo, x + PANEL_W / 2, y + PANEL_H / 2,
                                  logo_w,
                                  ' filter="url(#grey)" opacity="0.35"')
            )
        body.append(
            f'  <g class="in station {state}-{chain}"'
            f'{_anim("rc-pop", 0.5, delay)}>{panel}</g>'
        )
    body += _rainbow(450, 1640, 330, 34, BANDS, 1.4)
    body.append(_daisy(110, 1470, 44, ORANGE, CREAM, 1.9))
    body.append(_daisy(790, 1480, 38, OLIVE, CREAM, 2.0))
    defs = (
        bg_defs
        + '    <filter id="grey"><feColorMatrix type="matrix" values="'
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
    """Slide 4: burnt orange, the chain's logo on a cream panel over a
    turning sunburst, the "#1" badge, its name and the order count."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    body, defs = _background(ORANGE, glow="#f7b24b", cy="45%")
    body += _header(icons_dir, text, 3, fonts, light=False)
    for i, line in enumerate(_wrap(text.fill(text.top_chain_title),
                                   fonts.black, 56, TEXT_W)[:2]):
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.5, 0.25 + i * 0.1)}>'
            + _shadow_text(450, 250 + i * 70, line, 56, CREAM, CHOCOLATE,
                           "middle")
            + "</g>"
        )
    cy = 720
    body.append(_sunburst(450, cy, 200, 390, "#ee7a45", 20, 40, 1, 0.3))
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.6, 0.4)}>'
        f'<g class="in"{_loop("gv-pulse", 3.6, 1.0, "ease-in-out")}>'
        f'<circle cx="450" cy="{cy}" r="276" fill="none" '
        f'stroke="{CREAM}" stroke-width="5" opacity="0.4" /></g>'
        f'<circle cx="450" cy="{cy}" r="250" fill="{MUSTARD}" />'
        f'<circle cx="450" cy="{cy}" r="250" fill="none" '
        f'stroke="{CHOCOLATE}" stroke-width="8" /></g>'
    )
    w, h = 540, 230
    logo = brands_dir / f"{chain}.png"
    ratio = _image_ratio(str(logo))
    logo_w = min(w - 110, (h - 90) / ratio)
    body.append(
        f'  <g transform="rotate(-4 450 {cy})">'
        f'<g class="in"{_anim("rc-pop", 0.7, 0.7)}>'
        f'<g{_loop("rc-float", 3.4, 1.6)}>'
        f'<rect x="{450 - w / 2 + 2 * SHADOW}" y="{cy - h / 2 + 2 * SHADOW}" '
        f'width="{w}" height="{h}" rx="40" fill="{CHOCOLATE}" />'
        + _panel(450 - w / 2, cy - h / 2, w, h, RUST, CREAM, 40)
        + _image_centered(logo, 450, cy, logo_w)
        + "</g></g></g>"
    )
    body.append(
        f'  <g transform="translate(708 {cy - 150}) rotate(10)">'
        f'<g class="in"{_anim("rc-pop", 0.55, 1.1)}>'
        f'<circle r="80" fill="{CREAM}" stroke="{CHOCOLATE}" '
        'stroke-width="8" />'
        f'<circle r="68" fill="none" stroke="{MUSTARD}" '
        'stroke-width="3" opacity="0.7" />'
        + _text(0, 24, "#1", 68, RUST, anchor="middle",
                extra=' letter-spacing="-2"')
        + "</g></g>"
    )
    for sx, sy, sr, sc, sd in (
        (140, 520, 26, CREAM, 1.0), (770, 910, 24, MUSTARD, 1.2),
        (160, 960, 20, MUSTARD, 1.4), (760, 440, 20, CREAM, 1.6),
    ):
        body.append(_sparkle(sx, sy, sr, sc, sd))
    name_px = _fit(chain_label, fonts.black, 90, TEXT_W - 20, -0.02)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.55, 1.3)}>'
        + _shadow_text(450, 1100, chain_label, name_px, CREAM, CHOCOLATE,
                       "middle", -0.02)
        + "</g>"
    )
    label = text.fill(text.top_chain_orders, orders=orders)
    pill_px = _fit(label, fonts.black, 46, 680)
    pill_w = _text_width(label, fonts.black, pill_px) + 100
    pill_h = 100
    px = 450 - pill_w / 2
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.55)}>'
        f'<rect x="{px + SHADOW:.1f}" y="{1150 + SHADOW}" '
        f'width="{pill_w:.1f}" height="{pill_h}" rx="{pill_h / 2}" '
        f'fill="{CHOCOLATE}" />'
        f'<rect x="{px:.1f}" y="1150" width="{pill_w:.1f}" '
        f'height="{pill_h}" rx="{pill_h / 2}" fill="{MUSTARD}" />'
        + _text(450, 1150 + pill_h / 2 + 16, label, pill_px, CHOCOLATE,
                anchor="middle")
        + "</g>"
    )
    body.append(_ribbon(1360, (CHOCOLATE, RUST, MUSTARD, CREAM), 1.7))
    return _svg(width, height, body, defs, css=_css(fonts, (600, 900)))


# ------------------------------------------------------------- image_5


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 5: chocolate night, a sunset rainbow over a half sun, the
    greeting, the new year, the wish and daisies around."""
    body, defs = _background(CHOCOLATE, glow="#9e4822", cy="46%")
    body += _header(icons_dir, text, 4, fonts, light=False)
    cy = 780
    body.append(_sunburst(450, cy, 360, 420, "#6b3a22", 24, 22, 1, 0.2))
    body += _rainbow(450, cy, 340, 44, (OLIVE, MUSTARD, ORANGE, RUST), 0.3)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.8, 0.9)}>'
        f'<path d="M{450 - 150} {cy} A150 150 0 0 1 {450 + 150} {cy} Z" '
        f'fill="{MUSTARD}" /></g>'
    )
    body.append(
        f'  <path d="M80 {cy + 4} H820" stroke="{CREAM}" stroke-width="6" '
        'stroke-linecap="round" pathLength="100" stroke-dasharray="100" '
        'stroke-dashoffset="100"'
        f'{_anim("rc-draw", 0.8, 0.5, "ease-out")} />'
    )
    title = text.fill(text.outro_title)
    year = text.fill(text.next_year)
    wish = text.fill(text.outro_wish)
    title_px = _fit(title, fonts.black, 80, TEXT_W - 20, -0.02)
    year_px = _fit(year, fonts.black, 270, TEXT_W - 20, -0.03)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.55, 1.1)}>'
        + _shadow_text(450, 912, title, title_px, CREAM, RUST, "middle",
                       -0.02)
        + "</g>"
    )
    year_base = 945 + 0.76 * year_px
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.7, 1.3)}>'
        + _shadow_text(450, year_base, year, year_px, MUSTARD, RUST,
                       "middle", -0.03)
        + "</g>"
    )
    wish_px = _fit(wish, fonts.semibold, 36, TEXT_W, min_size=28)
    for i, line in enumerate(_wrap(wish, fonts.semibold, wish_px,
                                   TEXT_W)[:2]):
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.5, 1.6 + i * 0.1)}>'
            + _text(450, year_base + 84 + i * 50, line, wish_px, CREAM, 600,
                    "middle")
            + "</g>"
        )
    pw, ph = 250, 84
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.9)}>'
        f'<rect x="{450 - pw / 2 + SHADOW}" y="{1380 + SHADOW}" '
        f'width="{pw}" height="{ph}" rx="{ph / 2}" fill="{RUST}" />'
        f'<rect x="{450 - pw / 2}" y="1380" width="{pw}" height="{ph}" '
        f'rx="{ph / 2}" fill="{CREAM}" />'
        + _image_centered(icons_dir / "mwg_logo.png", 450, 1380 + ph / 2,
                          168)
        + "</g>"
    )
    for i, (x, y, r, petal, center) in enumerate((
        (110, 1460, 52, CREAM, ORANGE), (790, 1470, 46, MUSTARD, RUST),
        (120, 330, 38, ORANGE, CREAM), (790, 300, 42, CREAM, OLIVE),
    )):
        body.append(_daisy(x, y, r, petal, center, 1.8 + i * 0.15))
    for sx, sy, sr, sc, sd in (
        (225, 250, 22, MUSTARD, 1.1), (675, 240, 26, CREAM, 1.3),
        (105, 650, 20, ORANGE, 1.5), (795, 660, 22, MUSTARD, 1.7),
        (180, 1280, 18, CREAM, 1.9), (720, 1290, 20, ORANGE, 2.0),
    ):
        body.append(_sparkle(sx, sy, sr, sc, sd))
    return _svg(width, height, body, defs, css=_css(fonts, (600, 900)))
