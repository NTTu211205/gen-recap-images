# The 5 recap slides in a playful tactile "sticker & doodle" style:
# bright pastel notebook-dot backgrounds (mint, sky, peach, lilac, butter),
# die-cut stickers with lively peel/pop/wiggle entrances, sparkling doodle
# bursts, hand-drawn ink doodles, pure-CSS count-ups, and festive confetti.
# No 3D artwork.
#   image_1  cover: sticker-letter title, big yellow year sticker,
#            wiggling heart / star / bag stickers, sparkle bursts & bubble
#   image_2  pure-CSS count-up order count blue sticker, savings and total
#            spend count-up on price-tag stickers
#   image_3  stepped "0/6 -> n/6 chuỗi MWG" circled in ink; sequential
#            sticker pop-in with drawn checkmarks, uncut dashed outlines
#   image_4  top chain logo sticker under a bobbing ink crown, "#1"
#            rosette, sparkle bursts, name and order-count tag
#   image_5  festive confetti burst, blossom stickers, doodle fireworks,
#            greeting, coral new-year sticker and speech-bubble wish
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
    _star_path,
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

INK = "#222222"
WHITE = "#ffffff"
SHADOW = "rgba(34,34,34,0.18)"
MINT = "#b8f2d6"
SKY = "#bfe3ff"
PEACH = "#ffd8b8"
LILAC = "#e2d4ff"
BUTTER = "#fff0a8"
CORAL = "#ff6b6b"
YELLOW = "#ffd23f"
BLUE = "#4d7cff"
PURPLE = "#8a5cf6"
GREEN = "#22b573"
PINK = "#ff8fab"

SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
TEXT_W = 760
SHADOW_DX, SHADOW_DY = 8, 11

_EASE_STEPS = (0.0, 0.24, 0.48, 0.68, 0.83, 0.93, 1.0)

_DOT_PATTERN = (
    '    <pattern id="st-dots" width="36" height="36" '
    'patternUnits="userSpaceOnUse">'
    '<circle cx="18" cy="18" r="2.2" fill="rgba(34,34,34,0.08)" />'
    "</pattern>"
)

_EXTRA_CSS = """
  .cu { opacity: 0; }
  @keyframes st-peel {
    0% { opacity: 0; transform: rotate(-16deg) scale(0.36); }
    58% { opacity: 1; transform: rotate(5deg) scale(1.12); }
    78% { transform: rotate(-2.5deg) scale(0.96); }
    100% { opacity: 1; transform: none; }
  }
  @keyframes st-wiggle {
    0%, 100% { transform: rotate(-3.5deg); }
    50% { transform: rotate(3.5deg); }
  }
  @keyframes st-bob {
    0%, 100% { transform: translateY(0); }
    50% { transform: translateY(-10px); }
  }
  @keyframes st-twinkle {
    0%, 100% { transform: scale(0.75) rotate(0deg); opacity: 0.55; }
    50% { transform: scale(1.18) rotate(18deg); opacity: 1; }
  }
  @keyframes st-check {
    from { stroke-dashoffset: 42; }
    to { stroke-dashoffset: 0; }
  }
  @keyframes st-confetti {
    0% { opacity: 0; transform: translateY(36px) scale(0.4) rotate(-25deg); }
    25% { opacity: 1; transform: translateY(-6px) scale(1.08) rotate(10deg); }
    75% { opacity: 1; transform: translateY(8px) scale(1) rotate(-8deg); }
    100% { opacity: 0.85; transform: translateY(-4px) scale(1) rotate(6deg); }
  }
  @keyframes st-tick {
    0% { opacity: 1; }
    100% { opacity: 0; }
  }
  @keyframes st-hold {
    0% { opacity: 1; }
    100% { opacity: 1; }
  }
"""


# ------------------------------------------------------------------ helpers


def _css(fonts: PosterFonts, weights: tuple[int, ...]) -> str:
    return _font_face_css(fonts, weights) + _EXTRA_CSS


def _peel(delay: float, duration: float = 0.6) -> str:
    return _anim("st-peel", duration, delay, "cubic-bezier(.3,1.4,.5,1)")


def _count_up_values(target: int) -> list[int]:
    if target <= 0:
        return [0]
    vals: list[int] = []
    for frac in _EASE_STEPS:
        v = int(round(target * frac))
        if not vals or v != vals[-1]:
            vals.append(v)
    if vals[-1] != target:
        vals[-1] = target
    return vals


def _step_layers(
    labels: Sequence[str],
    render: Callable[[str], str],
    start: float,
    total_dur: float,
) -> list[str]:
    if len(labels) <= 1:
        return [f'  <g class="in"{_peel(start)}>'
                + render(labels[0]) + "</g>"]
    n_mid = len(labels) - 1
    weights = [1.0 + 0.35 * i for i in range(n_mid)]
    w_sum = sum(weights)
    t = start
    out: list[str] = []
    for i, lbl in enumerate(labels[:-1]):
        dt = total_dur * weights[i] / w_sum
        out.append(
            f'  <g class="cu" style="animation:st-tick {dt:.2f}s '
            f'steps(1,end) {t:.2f}s 1 forwards">'
            + render(lbl) + "</g>"
        )
        t += dt
    out.append(
        f'  <g class="cu" style="animation:st-hold 0.10s '
        f'steps(1,end) {t:.2f}s 1 forwards">'
        + render(labels[-1]) + "</g>"
    )
    return out


def _sparkle_burst(x: float, y: float, r: float, color: str,
                   delay: float) -> str:
    """Twinkling 4-point comic sparkle sticker with white die-cut rim."""
    d = (
        f"M0 {-r:g} Q{r * 0.22:.1f} {-r * 0.22:.1f} {r:g} 0 "
        f"Q{r * 0.22:.1f} {r * 0.22:.1f} 0 {r:g} "
        f"Q{-r * 0.22:.1f} {r * 0.22:.1f} {-r:g} 0 "
        f"Q{-r * 0.22:.1f} {-r * 0.22:.1f} 0 {-r:g} Z"
    )
    return (
        f'  <g transform="translate({x:g} {y:g})">'
        f'<g class="in"{_peel(delay, 0.45)}>'
        f'<g{_loop("st-twinkle", 2.4, delay + 0.5)}>'
        f'<path d="{d}" fill="{WHITE}" stroke="{WHITE}" stroke-width="10" '
        'stroke-linejoin="round" />'
        f'<path d="{d}" fill="{color}" /></g></g></g>'
    )


def _doodle(d: str, delay: float, width: float = 6, color: str = INK,
            duration: float = 0.6, extra: str = "") -> str:
    """Ink stroke that draws itself."""
    return (
        f'  <path d="{d}" fill="none" stroke="{color}" '
        f'stroke-width="{width:g}" stroke-linecap="round" '
        'stroke-linejoin="round" pathLength="100" stroke-dasharray="100" '
        f'stroke-dashoffset="100"{extra}'
        f'{_anim("rc-draw", duration, delay, "ease-out")} />'
    )


def _wobble(x0: float, x1: float, y: float, amp: float = 7,
            waves: int = 4) -> str:
    """Hand-drawn wavy underline path."""
    step = (x1 - x0) / (2 * waves)
    d = f"M{x0:.1f} {y:.1f}"
    for i in range(2 * waves):
        sign = -1 if i % 2 == 0 else 1
        cx = x0 + step * (i + 0.5)
        nx = x0 + step * (i + 1)
        d += f" Q{cx:.1f} {y + sign * amp:.1f} {nx:.1f} {y:.1f}"
    return d


def _loop_arrow(x: float, y: float, rotation: float, scale: float,
                delay: float) -> str:
    """Curly loop arrow."""
    tf = f' transform="translate({x} {y}) rotate({rotation}) scale({scale})"'
    return (
        _doodle("M0 0 C40 -34 92 -14 82 20 C72 52 30 42 46 10 "
                "C62 -22 112 -28 150 -4", delay, 6, extra=tf, duration=0.8)
        + "\n"
        + _doodle("M128 -14 L150 -4 L136 16", delay + 0.7, 6, extra=tf,
                  duration=0.3)
    )


def _sparks(x: float, y: float, rotation: float, delay: float,
            size: float = 1) -> str:
    """Three emphasis strokes fanning out from (x, y)."""
    d = ""
    for angle in (-50, -90, -130):
        a = math.radians(angle)
        r0, r1 = 14 * size, 40 * size
        d += (f"M{math.cos(a) * r0:.1f} {math.sin(a) * r0:.1f} "
              f"L{math.cos(a) * r1:.1f} {math.sin(a) * r1:.1f} ")
    return _doodle(d.strip(), delay, 6,
                   extra=f' transform="translate({x} {y}) rotate({rotation})"',
                   duration=0.4)


def _doodle_star(x: float, y: float, r: float, delay: float) -> str:
    pts = _star_path(0, 0, r, 0.45).split()
    coords = [f"{pts[i]} {pts[i + 1]}" for i in range(0, len(pts), 2)]
    d = "M" + " L".join(coords) + " Z"
    return _doodle(d, delay, 5,
                   extra=f' transform="translate({x} {y}) rotate(-8)"')


def _sticker_text_inner(x: float, y: float, value: str, size: float,
                        fill: str, border: float, weight: int = 900,
                        anchor: str = "middle", tracking: float = 0.0) -> str:
    track = f' letter-spacing="{tracking:.2f}"' if tracking else ""
    outline = (f' stroke-width="{border:g}" stroke-linejoin="round" '
               f'paint-order="stroke"{track}')
    return (
        _text(x + SHADOW_DX, y + SHADOW_DY, value, size, SHADOW, weight,
              anchor, f' stroke="{SHADOW}"' + outline)
        + _text(x, y, value, size, fill, weight, anchor,
                f' stroke="{WHITE}"' + outline)
    )


def _sticker_text(x: float, y: float, value: str, size: float, fill: str,
                  border: float, rotation: float, delay: float,
                  pivot: tuple[float, float] | None = None,
                  anim: str = "pop", weight: int = 900,
                  anchor: str = "middle", tracking: float = 0.0) -> str:
    """Text cut out as a sticker: white border, flat shadow, rotated."""
    px, py = pivot or (x, y - size * 0.35)
    entrance = _peel(delay) if anim == "peel" else _anim(
        "rc-pop", 0.6, delay, "cubic-bezier(.3,1.4,.5,1)")
    return (
        f'  <g transform="rotate({rotation} {px:.1f} {py:.1f})">'
        f'<g class="in"{entrance}>'
        + _sticker_text_inner(x, y, value, size, fill, border, weight,
                              anchor, tracking)
        + "</g></g>"
    )


def _shape_sticker(d: str, face: str, x: float, y: float, rotation: float,
                   delay: float, border: float = 14, details: str = "",
                   wiggle: float | None = None) -> str:
    """A path cut out as a sticker (shadow, white border, face)."""
    inner = (
        f'<path d="{d}" fill="{SHADOW}" stroke="{SHADOW}" '
        f'stroke-width="{border * 2:g}" stroke-linejoin="round" '
        f'transform="translate({SHADOW_DX} {SHADOW_DY})" />'
        f'<path d="{d}" fill="{WHITE}" stroke="{WHITE}" '
        f'stroke-width="{border * 2:g}" stroke-linejoin="round" />'
        f'<path d="{d}" fill="{face}" />' + details
    )
    if wiggle is not None:
        inner = f'<g class="in"{_loop("st-wiggle", 2.6, wiggle)}>{inner}</g>'
    return (
        f'  <g transform="translate({x} {y}) rotate({rotation})">'
        f'<g class="in"{_peel(delay)}>{inner}</g></g>'
    )


_HEART = ("M0 40 C-30 20 -52 2 -52 -20 C-52 -38 -38 -48 -24 -48 "
          "C-12 -48 -4 -40 0 -32 C4 -40 12 -48 24 -48 C38 -48 52 -38 "
          "52 -20 C52 2 30 20 0 40 Z")
_BAG = ("M-44 -24 H44 L52 52 Q53 62 43 62 H-43 Q-53 62 -52 52 Z")


def _star_d(r: float) -> str:
    pts = _star_path(0, 0, r, 0.5).split()
    return "M" + " L".join(
        f"{pts[i]} {pts[i + 1]}" for i in range(0, len(pts), 2)
    ) + " Z"


def _rosette_d(r: float, bumps: int = 16) -> str:
    """Scalloped badge outline."""
    d = ""
    for i in range(bumps * 2):
        a = math.pi * 2 * i / (bumps * 2) - math.pi / 2
        rr = r if i % 2 == 0 else r * 0.88
        d += ("M" if i == 0 else " L") + (
            f"{math.cos(a) * rr:.1f} {math.sin(a) * rr:.1f}"
        )
    return d + " Z"


def _bubble_d(w: float, h: float, tail_left: bool = True) -> str:
    """Speech bubble centred on (0, 0) with a tail at the bottom."""
    x0, y0, x1, y1, r = -w / 2, -h / 2, w / 2, h / 2, h / 2
    tx = x0 + w * 0.22 if tail_left else x1 - w * 0.22
    tail = (f" L{tx + 26:.1f} {y1:.1f} L{tx - 8:.1f} {y1 + 34:.1f} "
            f"L{tx - 4:.1f} {y1:.1f}") if tail_left else (
        f" L{tx + 4:.1f} {y1:.1f} L{tx + 8:.1f} {y1 + 34:.1f} "
        f"L{tx - 26:.1f} {y1:.1f}")
    return (
        f"M{x0 + r:.1f} {y0:.1f} H{x1 - r:.1f} "
        f"A{r:.1f} {r:.1f} 0 0 1 {x1 - r:.1f} {y1:.1f}"
        + (f" H{tx + 26:.1f}" if tail_left else f" H{tx + 4:.1f}")
        + tail
        + f" H{x0 + r:.1f} A{r:.1f} {r:.1f} 0 0 1 {x0 + r:.1f} {y0:.1f} Z"
    )


def _tag_d(w: float, h: float) -> str:
    """Price tag centred on (0, 0), pointed on the left."""
    x0, y0, x1, y1 = -w / 2, -h / 2, w / 2, h / 2
    r = 28
    return (
        f"M{x0 + 60:.1f} {y0:.1f} H{x1 - r:.1f} Q{x1:.1f} {y0:.1f} "
        f"{x1:.1f} {y0 + r:.1f} V{y1 - r:.1f} Q{x1:.1f} {y1:.1f} "
        f"{x1 - r:.1f} {y1:.1f} H{x0 + 60:.1f} L{x0:.1f} 0 Z"
    )


def _logo_sticker(path: Path, x: float, y: float, logo_w: float,
                  rotation: float, delay: float, border: float = 14,
                  cls: str = "in") -> str:
    """Brand logo cut out as a sticker."""
    logo_h = logo_w * _image_ratio(str(path))
    w, h = logo_w + 2 * border, logo_h + 2 * border
    return (
        f'  <g transform="translate({x} {y}) rotate({rotation})">'
        f'<g class="{cls}"{_peel(delay)}>'
        f'<rect x="{-w / 2 + SHADOW_DX:.1f}" y="{-h / 2 + SHADOW_DY:.1f}" '
        f'width="{w:.1f}" height="{h:.1f}" rx="{border + 16:g}" '
        f'fill="{SHADOW}" />'
        f'<rect x="{-w / 2:.1f}" y="{-h / 2:.1f}" width="{w:.1f}" '
        f'height="{h:.1f}" rx="{border + 16:g}" fill="{WHITE}" />'
        + _image_centered(path, 0, 0, logo_w)
        + "</g></g>"
    )


def _chrome(icons_dir: Path, text: SlideText, index: int,
            fonts: PosterFonts) -> list[str]:
    """MWG logo sticker (top left), "Recap 2026" with a doodle underline
    (top right) and the page sticker (bottom right)."""
    label = f"Recap {text.fill(text.year)}"
    label_w = _text_width(label, fonts.semibold, 30)
    page = f"{index + 1}/{SLIDE_COUNT}"
    return [
        _logo_sticker(icons_dir / "mwg_logo.png", 172, 104, 170, -5, 0.05,
                      12),
        f'  <g{_anim("rc-fade", 0.4, 0.2, "linear")}>'
        + _text(840, 112, label, 30, INK, 600, "end") + "</g>",
        _doodle(_wobble(840 - label_w, 840, 130, 4, 3), 0.4, 4),
        f'  <g transform="translate(820 1510) rotate(8)">'
        f'<g class="in"{_peel(0.3)}>'
        f'<circle cx="{SHADOW_DX / 2}" cy="{SHADOW_DY / 2}" r="44" '
        f'fill="{SHADOW}" />'
        f'<circle r="44" fill="{WHITE}" />'
        + _text(0, 11, page, 30, INK, anchor="middle")
        + "</g></g>",
    ]


def _bg(color: str) -> list[str]:
    return [
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" fill="{color}" />',
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
        'fill="url(#st-dots)" />',
    ]


# ------------------------------------------------------------- image_1


def build_cover_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 1 (mint): sticker-letter title, the year as a big yellow
    sticker, sparkling doodle bursts, small stickers & speech bubble."""
    body = _bg(MINT) + _chrome(icons_dir, text, 0, fonts)

    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.black, 104, TEXT_W) for line in lines)
    for i, line in enumerate(lines):
        body.append(_sticker_text(450, 390 + i * size * 1.08, line, size,
                                  INK, 18, -3, 0.25 + i * 0.15,
                                  pivot=(450, 420), tracking=-0.015 * size))
    year = text.fill(text.year)
    year_px = _fit(year, fonts.black, 320, TEXT_W - 30, -0.03)
    year_y = 390 + size * 1.08 + 130 + 0.74 * year_px
    body.append(_sticker_text(450, year_y, year, year_px, YELLOW, 30, 4,
                              0.7, pivot=(450, year_y - 0.36 * year_px),
                              anim="peel", tracking=-0.03 * year_px))
    body += [
        _doodle(_wobble(200, 700, year_y + 62, 9, 5), 1.3, 8),
        _sparks(800, year_y - 0.7 * year_px, 35, 1.5),
        _loop_arrow(640, year_y + 120, -20, 0.7, 1.6),
        _doodle_star(800, 300, 26, 1.8),
        _sparkle_burst(118, 560, 24, CORAL, 1.0),
        _sparkle_burst(792, 860, 20, PURPLE, 1.35),
    ]
    star = _star_d(56)
    body += [
        _shape_sticker(_HEART, CORAL, 150, 1090, -12, 1.2, wiggle=2.2),
        _shape_sticker(
            _BAG, BLUE, 760, 1070, 10, 1.35,
            details=(
                '<path d="M-22 -24 V-38 Q-22 -60 0 -60 Q22 -60 22 -38 '
                f'V-24" fill="none" stroke="{WHITE}" stroke-width="9" '
                'stroke-linecap="round" />'
                f'<circle cx="0" cy="18" r="10" fill="{YELLOW}" />'
            ),
            wiggle=2.8,
        ),
        _shape_sticker(star, YELLOW, 455, 1095, -8, 1.5, border=12,
                       wiggle=3.4),
    ]

    # Start speech bubble with a doodle arrow & gentle wiggle
    label = text.fill(text.cover_ribbon)
    label_px = _fit(label, fonts.black, 44, 520)
    bw = _text_width(label, fonts.black, label_px, 1.5) + 110
    bh = 112
    body.append(_shape_sticker(
        _bubble_d(bw, bh), WHITE, 420, 1290, -2, 1.7, border=10,
        details=_text(0, label_px * 0.36, label, label_px, INK,
                      anchor="middle", extra=' letter-spacing="1.5"'),
        wiggle=2.5,
    ))
    ax = 420 + bw / 2 + 24
    body.append(_doodle(
        f"M{ax:.0f} 1290 C{ax + 30:.0f} 1270 {ax + 60:.0f} 1310 "
        f"{ax + 96:.0f} 1288 M{ax + 78:.0f} 1272 L{ax + 98:.0f} 1288 "
        f"L{ax + 76:.0f} 1304", 2.2, 6))
    return _svg(width, height, body, _DOT_PATTERN, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_2


def _amount_tag(cy: float, rotation: float, face: str, label: str,
                amount: int, fonts: PosterFonts, delay: float,
                bg: str) -> str:
    w, h = 720, 196
    final_str = format_money(amount)
    value_px = _fit(final_str, fonts.black, 72, w - 210, -0.02)
    steps = [format_money(v) for v in _count_up_values(amount)]
    value_layers = "".join(_step_layers(
        steps,
        lambda s: _text(
            -w / 2 + 116, 56, s, value_px, WHITE,
            extra=f' letter-spacing="{-0.02 * value_px:.2f}"',
        ),
        delay + 0.14,
        0.78,
    ))
    details = (
        f'<circle cx="{-w / 2 + 62}" cy="0" r="16" fill="{bg}" />'
        f'<circle cx="{-w / 2 + 62}" cy="0" r="16" fill="none" '
        f'stroke="{WHITE}" stroke-width="5" />'
        + _text(-w / 2 + 120, -30, label, 28, WHITE, 600,
                extra=' letter-spacing="2.5"')
        + value_layers
    )
    return _shape_sticker(_tag_d(w, h), face, 450, cy, rotation, delay,
                          border=12, details=details, wiggle=delay + 1.2)


def build_spending_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    data: SpendingData,
    text: SlideText = SlideText(),
) -> str:
    """Slide 2 (sky): pure-CSS count-up order count blue sticker, savings
    and total spend count-up on wiggling price-tag stickers."""
    body = _bg(SKY) + _chrome(icons_dir, text, 1, fonts)
    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    title_px = _fit(title, fonts.semibold, 50, TEXT_W)
    title_w = _text_width(title, fonts.semibold, title_px)
    body += [
        f'  <g class="in"{_anim("rc-rise", 0.5, 0.2)}>'
        + _text(450, 300, title, title_px, INK, 600, "middle") + "</g>",
        _doodle(_wobble(450 - title_w / 2, 450 + title_w / 2, 322, 5, 4),
                0.5, 5),
    ]
    count = format_count(data.order_count)
    count_px = _fit(count, fonts.black, 290, TEXT_W - 30, -0.03)
    count_base = 360 + 0.74 * count_px
    count_steps = [format_count(v) for v in _count_up_values(data.order_count)]
    px, py = 450, count_base - 0.36 * count_px
    body.append(
        f'  <g transform="rotate(-3 {px:.1f} {py:.1f})">'
        + "".join(_step_layers(
            count_steps,
            lambda s: _sticker_text_inner(
                450, count_base, s, count_px, BLUE, 28,
                tracking=-0.03 * count_px,
            ),
            0.42,
            0.85,
        ))
        + "</g>"
    )
    body += [
        _sparks(450 + min(380, _text_width(count, fonts.black, count_px)
                          / 2 + 50), count_base - 0.7 * count_px, 40, 1.0),
        _sparkle_burst(115, 500, 24, YELLOW, 0.9),
        f'  <g class="in"{_anim("rc-rise", 0.5, 0.8)}>'
        + _text(450, count_base + 96, subtitle,
                _fit(subtitle, fonts.black, 54, TEXT_W), INK,
                anchor="middle", extra=' letter-spacing="-0.6"')
        + "</g>",
        _loop_arrow(700, count_base + 130, 150, 0.7, 1.2),
    ]
    body.append(_amount_tag(1010, -4, GREEN, text.fill(text.savings_label),
                            data.savings, fonts, 1.1, SKY))
    body.append(_amount_tag(1250, 3, CORAL, text.fill(text.spend_label),
                            data.total_spend, fonts, 1.35, SKY))
    body += [
        _doodle_star(120, 860, 22, 1.7),
        _sparkle_burst(815, 1120, 20, CORAL, 1.6),
        _doodle(_wobble(250, 650, 1420, 8, 4), 1.9, 6),
    ]
    return _svg(width, height, body, _DOT_PATTERN, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_3


def _check_sticker(x: float, y: float, delay: float) -> str:
    return (
        f'  <g transform="translate({x} {y}) rotate(-8)">'
        f'<g class="in"{_peel(delay, 0.45)}>'
        f'<circle cx="{SHADOW_DX / 2}" cy="{SHADOW_DY / 2}" r="34" '
        f'fill="{SHADOW}" />'
        f'<circle r="34" fill="{WHITE}" /><circle r="25" fill="{GREEN}" />'
        f'<path d="M-11 1 l7 8 l15 -17" fill="none" stroke="{WHITE}" '
        'stroke-width="6" stroke-linecap="round" stroke-linejoin="round" '
        'stroke-dasharray="42" stroke-dashoffset="42"'
        f'{_anim("st-check", 0.36, delay + 0.16, "ease-out")} />'
        "</g></g>"
    )


def _network_counter(
    visited_count: int,
    total: int,
    left: float,
    ccx: float,
    count_px: float,
) -> str:
    def render(s: str) -> str:
        return _sticker_text_inner(left, 540, s, count_px, PURPLE, 22,
                                   anchor="start", tracking=-2)

    if visited_count == 0:
        return _sticker_text(left, 540, f"0/{total}", count_px, PURPLE, 22,
                             -4, 0.5, pivot=(ccx, 500), anchor="start",
                             tracking=-2)
    frames = [(f"0/{total}", 0.5)]
    for k in range(1, visited_count + 1):
        frames.append((f"{k}/{total}", 1.0 + (k - 1) * 0.16))
    parts: list[str] = []
    for j, (lbl, t0) in enumerate(frames[:-1]):
        dt = max(0.08, frames[j + 1][1] - t0)
        parts.append(
            f'<g class="cu" style="animation:st-tick {dt:.2f}s '
            f'steps(1,end) {t0:.2f}s 1 forwards">'
            + render(lbl) + "</g>"
        )
    last_lbl, last_t = frames[-1]
    parts.append(
        f'<g class="cu" style="animation:st-hold 0.10s '
        f'steps(1,end) {last_t:.2f}s 1 forwards">'
        + render(last_lbl) + "</g>"
    )
    return (
        f'  <g transform="rotate(-4 {ccx:.1f} 500)">'
        + "".join(parts) + "</g>"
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
    """Slide 3 (peach): stepped "0/6 -> n/6" circled in ink, sequential
    logo stickers with drawn checkmarks; unvisited stay uncut dashed."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    body = _bg(PEACH) + _chrome(icons_dir, text, 2, fonts)
    lines = text.lines(text.network_title)[:2]
    size = min(_fit(line, fonts.black, 66, TEXT_W) for line in lines)
    for i, line in enumerate(lines):
        body.append(_sticker_text(450, 270 + i * size * 1.1, line, size,
                                  INK, 12, -2, 0.2 + i * 0.12,
                                  pivot=(450, 290)))

    count = f"{len(visited_set)}/{len(CHAINS)}"
    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    count_px, unit_px = 120, 44
    count_w = _text_width(count, fonts.black, count_px, -2)
    unit_w = _text_width(unit, fonts.semibold, unit_px) if unit else 0
    left = 450 - (count_w + (70 + unit_w if unit else 0)) / 2
    ccx = left + count_w / 2
    body.append(_network_counter(len(visited_set), len(CHAINS), left, ccx,
                                 count_px))
    if unit:
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.5, 0.7)}>'
            + _text(left + count_w + 70, 530, unit, unit_px, INK, 600)
            + "</g>"
        )
    rx, ry = count_w / 2 + 30, 80
    body.append(_doodle(
        f"M{ccx + rx:.1f} {498 - 10:.1f} "
        f"A{rx:.1f} {ry} 0 1 1 {ccx + rx - 8:.1f} {498 - 34:.1f}",
        0.9, 6, duration=0.7))

    ordered = [c for c in CHAINS if c in visited_set] + [
        c for c in CHAINS if c not in visited_set
    ]
    slots = ((250, 760), (650, 760), (250, 990), (650, 990), (250, 1220),
             (650, 1220))
    tilts = (-6, 5, 4, -5, -3, 6)
    for i, chain in enumerate(ordered):
        lit = chain in visited_set
        x, y = slots[i]
        logo = brands_dir / f"{chain}.png"
        logo_w = min(300, 100 / _image_ratio(str(logo)))
        state = "lit" if lit else "dim"
        delay = 1.0 + i * 0.16
        if lit:
            body.append(_logo_sticker(
                logo, x, y, logo_w, tilts[i], delay,
                cls=f"in station {state}-{chain}",
            ))
            logo_h = logo_w * _image_ratio(str(logo))
            body.append(_check_sticker(x + logo_w / 2 + 4,
                                       y - logo_h / 2 - 4, delay + 0.3))
        else:
            logo_h = logo_w * _image_ratio(str(logo))
            w, h = logo_w + 28, logo_h + 28
            body.append(
                f'  <g transform="translate({x} {y}) rotate({tilts[i]})">'
                f'<g class="in station {state}-{chain}"'
                f'{_anim("rc-fade", 0.4, delay, "linear")}>'
                f'<rect x="{-w / 2:.1f}" y="{-h / 2:.1f}" width="{w:.1f}" '
                f'height="{h:.1f}" rx="30" fill="rgba(255,255,255,0.35)" '
                'stroke="rgba(34,34,34,0.4)" stroke-width="3" '
                'stroke-dasharray="12 10" />'
                + _image_centered(logo, 0, 0, logo_w,
                                  ' filter="url(#grey)" opacity="0.4"')
                + "</g></g>"
            )
    body += [
        _sparks(110, 500, -50, 1.2),
        _sparkle_burst(810, 510, 22, YELLOW, 1.3),
        _doodle(_wobble(300, 600, 1400, 7, 4), 2.0, 6),
    ]
    defs = _DOT_PATTERN + (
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
    """Slide 4 (lilac): the chain's logo as a big sticker under a bobbing
    ink crown, a "#1" rosette, sparkle bursts, name & order-count tag."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    body = _bg(LILAC) + _chrome(icons_dir, text, 3, fonts)
    for i, line in enumerate(_wrap(text.fill(text.top_chain_title),
                                   fonts.black, 56, TEXT_W)[:2]):
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.5, 0.2 + i * 0.12)}>'
            + _text(450, 270 + i * 68, line, 56, INK, anchor="middle",
                    extra=' letter-spacing="-0.8"')
            + "</g>"
        )
    # Bobbing ink crown over the logo
    body.append(
        f'  <g{_loop("st-bob", 2.8, 1.5)}>'
        + _doodle(
            "M-90 40 L-110 -40 L-50 0 L0 -60 L50 0 L110 -40 L90 40 Z "
            "M-90 40 H90", 0.5, 7, duration=0.8,
            extra=' transform="translate(450 540) rotate(-5)"')
        + _doodle(
            "M-110 -40 m0 -14 v0 M0 -60 m0 -16 v0 M110 -40 m0 -14 v0", 1.2,
            12, duration=0.2,
            extra=' transform="translate(450 540) rotate(-5)"')
        + "</g>"
    )

    logo = brands_dir / f"{chain}.png"
    ratio = _image_ratio(str(logo))
    logo_w = min(560, 180 / ratio)
    body.append(_logo_sticker(logo, 450, 760, logo_w, -5, 0.7, 20))
    logo_h = logo_w * ratio
    body.append(_shape_sticker(
        _rosette_d(84), YELLOW, min(790, 450 + logo_w / 2 + 30),
        760 - logo_h / 2 - 60, 12, 1.2, border=10,
        details=_text(0, 23, "#1", 66, INK, anchor="middle",
                      extra=' letter-spacing="-2"'),
        wiggle=2.0,
    ))
    body += [
        _sparks(450 - logo_w / 2 - 20, 760 - logo_h / 2, -45, 1.5),
        _doodle_star(130, 600, 24, 1.7),
        _doodle_star(800, 1330, 18, 1.9),
        _sparkle_burst(125, 920, 24, CORAL, 1.3),
        _sparkle_burst(790, 960, 22, BLUE, 1.5),
    ]
    name_px = _fit(chain_label, fonts.black, 92, TEXT_W - 20, -0.02)
    body.append(_sticker_text(450, 1080, chain_label, name_px, INK, 16, -2,
                              1.4, tracking=-0.02 * name_px))
    label = text.fill(text.top_chain_orders, orders=orders)
    label_px = _fit(label, fonts.black, 50, 600)
    tw = _text_width(label, fonts.black, label_px) + 150
    body.append(_shape_sticker(
        _tag_d(tw, 112), CORAL, 450, 1230, -3, 1.7, border=12,
        details=(
            f'<circle cx="{-tw / 2 + 52:.1f}" cy="0" r="12" fill="{LILAC}" />'
            + _text(30, label_px * 0.36, label, label_px, WHITE,
                    anchor="middle")
        ),
        wiggle=2.4,
    ))
    return _svg(width, height, body, _DOT_PATTERN, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_5


_FESTIVE_CONFETTI = (
    ("pill", 110, 420, CORAL, -24), ("star", 320, 280, BLUE, 12),
    ("pill", 560, 260, GREEN, 30), ("diamond", 790, 430, PURPLE, -15),
    ("pill", 140, 760, BLUE, 40), ("diamond", 770, 740, CORAL, 20),
    ("star", 260, 940, GREEN, -18), ("pill", 660, 960, PURPLE, 25),
    ("diamond", 290, 1260, BLUE, -12), ("pill", 630, 1260, CORAL, 18),
)


def _confetti_sticker(kind: str, x: float, y: float, color: str,
                      rot: float, delay: float) -> str:
    if kind == "pill":
        body = (
            f'<rect x="-14" y="-6" width="28" height="12" rx="6" '
            f'fill="{WHITE}" stroke="{WHITE}" stroke-width="6" />'
            f'<rect x="-14" y="-6" width="28" height="12" rx="6" '
            f'fill="{color}" />'
        )
    elif kind == "diamond":
        d = "M0 -13 L11 0 L0 13 L-11 0 Z"
        body = (
            f'<path d="{d}" fill="{WHITE}" stroke="{WHITE}" '
            'stroke-width="6" stroke-linejoin="round" />'
            f'<path d="{d}" fill="{color}" />'
        )
    else:
        d = _star_d(14)
        body = (
            f'<path d="{d}" fill="{WHITE}" stroke="{WHITE}" '
            'stroke-width="6" stroke-linejoin="round" />'
            f'<path d="{d}" fill="{color}" />'
        )
    return (
        f'  <g transform="translate({x} {y}) rotate({rot})">'
        f'<g class="in"{_anim("st-confetti", 0.7, delay)}>'
        f'<g{_loop("st-bob", 2.8 + (x % 3) * 0.4, delay + 0.7)}>'
        f'{body}</g></g></g>'
    )


def _blossom_sticker(x: float, y: float, scale: float, rotation: float,
                     delay: float) -> str:
    """Peach blossom (hoa đào) sticker: 5 petals, white border."""
    petals = [(math.cos(math.radians(-90 + k * 72)) * 26,
               math.sin(math.radians(-90 + k * 72)) * 26)
              for k in range(5)]

    def layer(fill: str, stroke: str, sw: float, dx: float = 0,
              dy: float = 0) -> str:
        return "".join(
            f'<circle cx="{px + dx:.1f}" cy="{py + dy:.1f}" r="24" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{sw:g}" />'
            for px, py in petals
        )
    return (
        f'  <g transform="translate({x} {y}) rotate({rotation}) '
        f'scale({scale})"><g class="in"{_peel(delay)}>'
        f'<g class="in"{_loop("st-wiggle", 3.0, delay + 0.6)}>'
        + layer(SHADOW, SHADOW, 20, 6, 8)
        + layer(WHITE, WHITE, 20)
        + layer(PINK, "none", 0)
        + f'<circle r="15" fill="{YELLOW}" />'
        + "".join(
            f'<circle cx="{math.cos(math.radians(k * 72)) * 9:.1f}" '
            f'cy="{math.sin(math.radians(k * 72)) * 9:.1f}" r="3" '
            f'fill="{CORAL}" />' for k in range(5)
        )
        + "</g></g></g>"
    )


def _doodle_firework(x: float, y: float, r: float, delay: float,
                     color: str = INK) -> str:
    d = ""
    for k in range(10):
        a = math.radians(k * 36)
        d += (f"M{math.cos(a) * r * 0.35:.1f} {math.sin(a) * r * 0.35:.1f} "
              f"L{math.cos(a) * r:.1f} {math.sin(a) * r:.1f} ")
    return _doodle(d.strip(), delay, 5, color, 0.5,
                   extra=f' transform="translate({x} {y})"')


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 5 (butter): festive confetti burst, blossom stickers, doodle
    fireworks, greeting, coral new-year sticker and speech-bubble wish."""
    body = _bg(BUTTER) + _chrome(icons_dir, text, 4, fonts)
    for i, piece in enumerate(_FESTIVE_CONFETTI):
        body.append(_confetti_sticker(*piece, 0.35 + i * 0.08))
    body += [
        _doodle_firework(210, 340, 62, 0.4, CORAL),
        _doodle_firework(700, 320, 48, 0.7),
        _doodle_firework(230, 1480, 36, 1.9, CORAL),
        _blossom_sticker(105, 990, 1.0, -10, 0.5),
        _blossom_sticker(805, 950, 0.85, 14, 0.7),
        _blossom_sticker(800, 1320, 1.0, 8, 1.6),
        _blossom_sticker(105, 1320, 0.8, -6, 1.75),
    ]
    title = text.fill(text.outro_title)
    year = text.fill(text.next_year)
    wish = text.fill(text.outro_wish)
    title_px = _fit(title, fonts.black, 86, TEXT_W - 40, -0.015)
    body.append(_sticker_text(450, 560, title, title_px, INK, 16, -2, 0.5,
                              tracking=-0.015 * title_px))
    year_px = _fit(year, fonts.black, 310, TEXT_W - 60, -0.03)
    year_y = 620 + 0.74 * year_px
    body.append(_sticker_text(450, year_y, year, year_px, CORAL, 30, 3, 0.8,
                              anim="peel",
                              pivot=(450, year_y - 0.36 * year_px),
                              tracking=-0.03 * year_px))
    body.append(_sparks(450 + _text_width(year, fonts.black, year_px) / 2
                        + 10, year_y - 0.72 * year_px, 40, 1.3))
    wish_px = _fit(wish, fonts.semibold, 34, 720, min_size=24)
    bw = _text_width(wish, fonts.semibold, wish_px) + 90
    body.append(_shape_sticker(
        _bubble_d(bw, 104, tail_left=False), WHITE, 450, 1130, -1.5, 1.3,
        border=10,
        details=_text(0, wish_px * 0.36, wish, wish_px, INK, 600, "middle"),
    ))
    body.append(_logo_sticker(icons_dir / "mwg_logo.png", 450, 1340, 220,
                              -4, 1.7, 16))
    return _svg(width, height, body, _DOT_PATTERN, _css(fonts, (600, 900)))
