# The 5 recap slides in a Swiss editorial / magazine style: off-white
# paper, black ink and a single red accent, a strict grid of hairline
# rules, registration marks, tracked uppercase labels, huge tightly
# tracked numerals, left-aligned asymmetric layouts and pure-CSS motion.
# No 3D artwork, no gradients.
#   image_1  cover: red disc with registration rings, "Cùng MWG nhìn lại",
#            the year set huge with typographic depth
#   image_2  ease-out count-up order count, savings and total spend in
#            a ruled table with proportion bars
#   image_3  (inverted, ink) stepped "0/6 -> n/6" in red and a ruled index
#            of the 6 chains, visited ones highlighted with drawn ticks
#   image_4  a giant red "#1" with editorial depth, framed brand logo,
#            name and order count
#   image_5  a rising red sun with solar rings over the greeting & new year
# Every slide carries the same masthead (MWG — RECAP <year> · 0n / 05) and
# footer (MWG logo, year). Same data, copy (SlideText) and builder
# signatures as wrapped_slides; recap_slides provides the shared helpers.

from __future__ import annotations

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

PAPER = "#f4f1ea"
INK = "#111111"
RED = "#e8341c"
RED_DEEP = "#b82310"
HAIR = "rgba(17,17,17,0.85)"
GRID_LIGHT = "rgba(17,17,17,0.065)"
GRID_DARK = "rgba(244,241,234,0.075)"

SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
LEFT, RIGHT = 48, 852
WIDTH = RIGHT - LEFT

# image_3 index rows
ROW_TOP, ROW_H = 790, 108

# Ease-out fractions for pure-CSS stepped count-ups
_EASE_STEPS = (0.0, 0.24, 0.48, 0.68, 0.83, 0.93, 1.0)

_EXTRA_CSS = """
  .cu { opacity: 0; }
  .vrule { transform-box: fill-box; transform-origin: top center; }
  .bar { transform-box: fill-box; transform-origin: left center; }
  @keyframes sw-rule { from { transform: scaleX(0); } to { transform: none; } }
  @keyframes sw-vrule {
    from { transform: scaleY(0); } to { transform: none; }
  }
  @keyframes sw-drop {
    from { transform: scale(0); } to { transform: none; }
  }
  @keyframes sw-sweep {
    0% { transform: translateX(-260px); opacity: 0; }
    18% { opacity: 0.95; }
    82% { opacity: 0.95; }
    100% { transform: translateX(920px); opacity: 0; }
  }
  @keyframes sw-sheen {
    0% { transform: translateX(-420px) skewX(-18deg); opacity: 0; }
    25% { opacity: 0.22; }
    75% { opacity: 0.22; }
    100% { transform: translateX(1100px) skewX(-18deg); opacity: 0; }
  }
  @keyframes sw-ring {
    0% { transform: scale(0.84); opacity: 0; }
    50% { opacity: 0.55; }
    100% { transform: scale(1); opacity: 0.28; }
  }
  @keyframes sw-pulse {
    0%, 100% { transform: scale(1); opacity: 0.5; }
    50% { transform: scale(1.12); opacity: 0.18; }
  }
  @keyframes sw-nudge {
    0%, 100% { transform: translateX(0); }
    50% { transform: translateX(10px); }
  }
  @keyframes sw-tick {
    0% { opacity: 1; }
    100% { opacity: 0; }
  }
  @keyframes sw-hold {
    0% { opacity: 1; }
    100% { opacity: 1; }
  }
  @keyframes sw-draw {
    from { stroke-dashoffset: 36; }
    to { stroke-dashoffset: 0; }
  }
  @keyframes sw-hilite {
    0% { transform: scaleX(0); opacity: 0; }
    35% { transform: scaleX(1); opacity: 0.16; }
    100% { transform: scaleX(1); opacity: 0.07; }
  }
  @keyframes sw-reg {
    from { opacity: 0; transform: scale(0.6) rotate(-45deg); }
    to { opacity: 0.55; transform: none; }
  }
"""


# ------------------------------------------------------------------ helpers


def _css(fonts: PosterFonts, weights: tuple[int, ...]) -> str:
    return _font_face_css(fonts, weights) + _EXTRA_CSS


def _loop(name: str, dur: float, delay: float,
          easing: str = "ease-in-out") -> str:
    return (
        f' style="animation:{name} {dur:.2f}s {easing} '
        f'{delay:.2f}s infinite"'
    )


def _rule(x0: float, x1: float, y: float, color: str, delay: float,
          width: float = 2) -> str:
    """Hairline that draws itself left to right."""
    return (
        f'  <rect class="left" x="{x0:g}" y="{y - width / 2:g}" '
        f'width="{x1 - x0:g}" height="{width:g}" fill="{color}"'
        f'{_anim("sw-rule", 0.7, delay, "cubic-bezier(.6,0,.2,1)")} />'
    )


def _grid_backdrop(dark: bool = False) -> list[str]:
    """Subtle 4-column Swiss grid lines and corner registration marks."""
    grid = GRID_DARK if dark else GRID_LIGHT
    reg = "rgba(244,241,234,0.45)" if dark else "rgba(17,17,17,0.4)"
    cols = (LEFT, LEFT + WIDTH / 3, LEFT + 2 * WIDTH / 3, RIGHT)
    out = [
        f'  <rect class="vrule" x="{cx:g}" y="112" width="1" height="1376" '
        f'fill="{grid}"'
        f'{_anim("sw-vrule", 0.9, 0.08 + i * 0.06, "ease-out")} />'
        for i, cx in enumerate(cols)
    ]
    for i, (rx, ry) in enumerate(((24, 24), (876, 24), (24, 1576),
                                  (876, 1576))):
        out.append(
            f'  <g class="in"{_anim("sw-reg", 0.45, 0.15 + i * 0.05)}>'
            f'<circle cx="{rx}" cy="{ry}" r="7" fill="none" stroke="{reg}" '
            f'stroke-width="1.2" />'
            f'<path d="M{rx - 12} {ry} h24 M{rx} {ry - 12} v24" '
            f'stroke="{reg}" stroke-width="1.2" /></g>'
        )
    return out


def _red_sweep(y: float, delay: float, clip_id: str) -> list[str]:
    """Crisp editorial red accent bar sweeping across a horizontal rule."""
    return [
        f'  <clipPath id="{clip_id}"><rect x="{LEFT}" y="{y - 5:g}" '
        f'width="{WIDTH}" height="10" /></clipPath>',
        f'  <g clip-path="url(#{clip_id})">'
        f'<rect x="{LEFT}" y="{y - 3:g}" width="210" height="6" '
        f'fill="{RED}" opacity="0.92"'
        f'{_anim("sw-sweep", 1.15, delay, "cubic-bezier(.4,0,.2,1)")} /></g>',
    ]


def _sheen(x: float, y: float, w: float, h: float, delay: float,
           clip_id: str, color: str = "#ffffff") -> list[str]:
    """Subtle solid diagonal typographic sheen clipped to a band."""
    return [
        f'  <clipPath id="{clip_id}"><rect x="{x:g}" y="{y:g}" '
        f'width="{w:g}" height="{h:g}" /></clipPath>',
        f'  <g clip-path="url(#{clip_id})">'
        f'<rect x="{x:g}" y="{y:g}" width="160" height="{h:g}" '
        f'fill="{color}" opacity="0"'
        f'{_anim("sw-sheen", 1.1, delay, "ease-in-out")} /></g>',
    ]


def _label(x: float, y: float, value: str, color: str, anchor: str = "start",
           size: float = 20) -> str:
    """Tiny tracked uppercase label."""
    return _text(x, y, value.upper(), size, color, 600, anchor,
                 ' letter-spacing="4"')


def _rise(content: str, delay: float, duration: float = 0.55) -> str:
    return f'  <g class="in"{_anim("rc-rise", duration, delay)}>{content}</g>'


def _count_up_values(target: int) -> list[int]:
    """Generate distinct ease-out integer frames ending at target."""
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
    """Pure-CSS stepped count-up using steps(1, end) keyframes."""
    if len(labels) <= 1:
        return [f'  <g class="in"{_anim("rc-pop", 0.6, start)}>'
                + render(labels[0]) + "</g>"]
    n_mid = len(labels) - 1
    weights = [1.0 + 0.35 * i for i in range(n_mid)]
    w_sum = sum(weights)
    t = start
    out: list[str] = []
    for i, lbl in enumerate(labels[:-1]):
        dt = total_dur * weights[i] / w_sum
        out.append(
            f'  <g class="cu" style="animation:sw-tick {dt:.2f}s '
            f'steps(1,end) {t:.2f}s 1 forwards">'
            + render(lbl) + "</g>"
        )
        t += dt
    out.append(
        f'  <g class="cu" style="animation:sw-hold 0.10s '
        f'steps(1,end) {t:.2f}s 1 forwards">'
        + render(labels[-1]) + "</g>"
    )
    return out


def _chrome(index: int, icons_dir: Path, text: SlideText,
            dark: bool = False) -> list[str]:
    """Masthead (label, section number, rule) and footer (rule, MWG logo,
    year)."""
    ink = PAPER if dark else INK
    year = text.fill(text.year)
    return [
        *_grid_backdrop(dark),
        f'  <g{_anim("rc-fade", 0.5, 0.05, "linear")}>'
        + _label(LEFT, 86, f"MWG — Recap {year}", ink)
        + _label(RIGHT, 86, f"{index + 1:02d} / {SLIDE_COUNT:02d}", ink,
                 "end")
        + "</g>",
        _rule(LEFT, RIGHT, 112, ink, 0.1),
        *_red_sweep(112, 0.35, f"sw-mast-{index}"),
        _rule(LEFT, RIGHT, 1488, ink, 0.2),
        f'  <g{_anim("rc-fade", 0.5, 0.3, "linear")}>'
        + _image_centered(icons_dir / "mwg_logo.png", LEFT + 60, 1538, 120)
        + _label(RIGHT, 1546, f"Năm {year}", ink, "end")
        + "</g>",
    ]


def _paper(color: str = PAPER) -> list[str]:
    return [f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
            f'fill="{color}" />']


def _tight(size: float, em: float = -0.05) -> str:
    return f' letter-spacing="{em * size:.2f}"'


# ------------------------------------------------------------- image_1


def build_cover_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 1: a red disc top right with registration rings, the title
    and the year set huge."""
    body = _paper()
    body += _chrome(0, icons_dir, text)
    # Concentric registration rings around the red disc
    body += [
        '  <g class="in"'
        f'{_anim("sw-ring", 0.95, 0.55, "ease-out")}>'
        f'<circle cx="676" cy="400" r="206" fill="none" stroke="{RED}" '
        f'stroke-width="1.5" stroke-dasharray="10 8" /></g>',
        '  <g class="in"'
        f'{_anim("sw-drop", 0.9, 0.25, "cubic-bezier(.2,.8,.2,1)")}>'
        f'<circle cx="676" cy="400" r="176" fill="{RED}" /></g>',
        '  <g class="in"'
        f'{_loop("sw-pulse", 3.6, 1.2)}>'
        f'<circle cx="676" cy="400" r="192" fill="none" stroke="{RED}" '
        f'stroke-width="2" /></g>',
        '  <g class="in"'
        f'{_anim("rc-fade", 0.5, 0.75, "linear")}>'
        f'<path d="M676 198 v28 M676 574 v28 M474 400 h28 M850 400 h28" '
        f'stroke="{INK}" stroke-width="1.5" opacity="0.35" /></g>',
    ]
    body += [
        _rise(_text(LEFT, 262, "01", 120, INK, extra=_tight(120, -0.04)),
              0.2),
        _rise(_label(LEFT, 304, "EDITION — ANNUAL RECAP", RED_DEEP, size=18),
              0.32),
        _rule(LEFT, 420, 640, INK, 0.5),
    ]
    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.black, 112, WIDTH, -0.04) for line in lines)
    for i, line in enumerate(lines):
        body.append(_rise(
            _text(LEFT - 4, 770 + i * size * 0.98, line, size, INK,
                  extra=_tight(size, -0.04)),
            0.55 + i * 0.12,
        ))
    year = text.fill(text.year)
    year_px = _fit(year, fonts.black, 420, WIDTH + 20, -0.06)
    year_base = 770 + size * 0.98 + 60 + 0.73 * year_px
    # Subtle typographic depth echo behind the giant year
    body.append(
        f'  <g class="in"{_anim("rc-fade", 0.6, 1.05, "linear")}>'
        + _text(LEFT - 4, year_base + 12, year, year_px, INK,
                extra=_tight(year_px, -0.06) + ' opacity="0.07"')
        + "</g>"
    )
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.7, 0.9)}>'
        + _text(LEFT - 14, year_base, year, year_px, INK,
                extra=_tight(year_px, -0.06))
        + "</g>"
    )
    body += _sheen(LEFT - 14, year_base - year_px * 0.82, WIDTH + 28,
                   year_px * 0.95, 1.35, "sw-yr-sheen")
    body.append(_rule(LEFT, RIGHT, year_base + 70, INK, 1.2))

    # Start line: label and an animated red arrow
    label = text.fill(text.cover_ribbon)
    label_w = _text_width(label, fonts.semibold, 30, 5)
    y = year_base + 140
    body.append(_rise(
        _text(LEFT, y, label, 30, INK, 600, extra=' letter-spacing="5"')
        + f'<g{_loop("sw-nudge", 1.8, 1.9)}>'
        f'<path d="M{LEFT + label_w + 28:.1f} {y - 10} h70 m-18 -16 '
        f'l18 16 l-18 16" fill="none" stroke="{RED}" stroke-width="5" '
        'stroke-linecap="square" /></g>',
        1.4,
    ))
    return _svg(width, height, body, css=_css(fonts, (600, 900)))


# ------------------------------------------------------------- image_2


def _table_row(y: float, label: str, amount: int, color: str,
               fonts: PosterFonts, delay: float, ratio: float) -> list[str]:
    final_str = format_money(amount)
    value_px = _fit(final_str, fonts.black, 84, WIDTH - 40, -0.03)
    steps = [format_money(v) for v in _count_up_values(amount)]
    bar_w = max(48.0, WIDTH * min(1.0, max(0.08, ratio)))
    out = [
        _rise(
            f'<rect x="{LEFT}" y="{y - 34}" width="18" height="18" '
            f'fill="{color}" />'
            + _label(LEFT + 32, y - 18, label, INK, size=22),
            delay,
        ),
        *_step_layers(
            steps,
            lambda s: _text(RIGHT + 4, y + 86, s, value_px, color,
                            anchor="end", extra=_tight(value_px, -0.03)),
            delay + 0.1,
            0.75,
        ),
        f'  <rect x="{LEFT}" y="{y + 106}" width="{WIDTH}" height="6" '
        f'fill="rgba(17,17,17,0.08)" />',
        f'  <rect class="bar" x="{LEFT}" y="{y + 106}" width="{bar_w:.1f}" '
        f'height="6" fill="{color}"'
        f'{_anim("sw-rule", 0.85, delay + 0.25, "cubic-bezier(.2,.8,.2,1)")}'
        ' />',
    ]
    return out


def build_spending_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    data: SpendingData,
    text: SlideText = SlideText(),
) -> str:
    """Slide 2: pure-CSS ease-out count-up order count, then savings and
    total spend in a ruled table with proportion bars."""
    body = _paper()
    body += _chrome(1, icons_dir, text)
    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    count = format_count(data.order_count)
    count_px = _fit(count, fonts.black, 440, WIDTH + 20, -0.06)
    count_base = 250 + 0.74 * count_px
    count_steps = [format_count(v) for v in _count_up_values(data.order_count)]
    body += [
        f'  <rect class="vrule" x="{LEFT - 18}" y="180" width="6" '
        f'height="{count_base - 170:.1f}" fill="{RED}"'
        f'{_anim("sw-vrule", 0.7, 0.2, "cubic-bezier(.2,.8,.2,1)")} />',
        _rise(_text(LEFT, 220, title, _fit(title, fonts.semibold, 48, 600),
                    INK, 600), 0.25),
        # Ghost typographic depth under the giant order count
        f'  <g class="in"{_anim("rc-fade", 0.5, 1.15, "linear")}>'
        + _text(LEFT - 2, count_base + 12, count, count_px, INK,
                extra=_tight(count_px, -0.06) + ' opacity="0.06"')
        + "</g>",
        *_step_layers(
            count_steps,
            lambda s: _text(LEFT - 12, count_base, s, count_px, INK,
                            extra=_tight(count_px, -0.06)),
            0.4,
            0.85,
        ),
        _rise(_text(LEFT, count_base + 86, subtitle,
                    _fit(subtitle, fonts.black, 60, WIDTH), RED,
                    extra=_tight(60, -0.02)), 0.8),
    ]
    top = max(980, count_base + 200)
    spend_base = max(1, data.total_spend)
    sav_ratio = min(1.0, max(0.18, data.savings / spend_base * 3.0))
    body += [
        _rule(LEFT, RIGHT, top, INK, 1.0),
        *_red_sweep(top, 1.05, "sw-sp-rule"),
        *_table_row(top + 70, text.fill(text.savings_label),
                    data.savings, RED, fonts, 1.15, sav_ratio),
        _rule(LEFT, RIGHT, top + 200, HAIR, 1.35),
        *_table_row(top + 270, text.fill(text.spend_label),
                    data.total_spend, INK, fonts, 1.5, 1.0),
    ]
    return _svg(width, height, body, css=_css(fonts, (600, 900)))


# ------------------------------------------------------------- image_3


def _network_counter(
    visited_indices: list[int],
    total: int,
    count_px: float,
) -> list[str]:
    """Stepped 0/6 -> n/6 counter synced to visited station timings."""
    def render(s: str) -> str:
        return _text(LEFT - 10, 650, s, count_px, RED,
                     extra=_tight(count_px, -0.06))
    if not visited_indices:
        return [f'  <g class="in"{_anim("rc-pop", 0.7, 0.5)}>'
                + render(f"0/{total}") + "</g>"]
    # Build (label, start_time) pairs: 0/6 at 0.5s, then k/6 at each hit
    frames = [(f"0/{total}", 0.5)]
    for k, idx in enumerate(visited_indices, start=1):
        frames.append((f"{k}/{total}", 0.92 + idx * 0.14))
    out: list[str] = []
    for j, (lbl, t0) in enumerate(frames[:-1]):
        dt = max(0.08, frames[j + 1][1] - t0)
        out.append(
            f'  <g class="cu" style="animation:sw-tick {dt:.2f}s '
            f'steps(1,end) {t0:.2f}s 1 forwards">'
            + render(lbl) + "</g>"
        )
    last_lbl, last_t = frames[-1]
    out.append(
        f'  <g class="cu" style="animation:sw-hold 0.10s '
        f'steps(1,end) {last_t:.2f}s 1 forwards">'
        + render(last_lbl) + "</g>"
    )
    return out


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
    """Slide 3 (inverted): stepped "0/6 -> n/6" in red and a ruled index
    of the chains; visited rows highlight with drawn checkmarks."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    visited_indices = [i for i, c in enumerate(CHAINS) if c in visited_set]
    body = _paper(INK)
    body += _chrome(2, icons_dir, text, dark=True)
    lines = text.lines(text.network_title)[:2]
    size = min(_fit(line, fonts.black, 76, WIDTH, -0.03) for line in lines)
    for i, line in enumerate(lines):
        body.append(_rise(
            _text(LEFT - 2, 236 + i * size * 1.02, line, size, PAPER,
                  extra=_tight(size, -0.03)),
            0.25 + i * 0.1,
        ))
    count = f"{len(visited_set)}/{len(CHAINS)}"
    count_px = 250
    count_w = _text_width(count, fonts.black, count_px, -0.06 * count_px)
    unit = text.fill(text.network_unit)
    footer = text.fill(text.network_footer)
    body += _network_counter(visited_indices, len(CHAINS), count_px)
    side = [part for part in (unit, footer) if part]
    for i, part in enumerate(side):
        body.append(_rise(
            _text(LEFT + count_w + 30, 560 + i * 62, part,
                  _fit(part, fonts.black, 56, RIGHT - LEFT - count_w - 40),
                  PAPER),
            0.7 + i * 0.1,
        ))

    for i, chain in enumerate(CHAINS):
        lit = chain in visited_set
        y = ROW_TOP + i * ROW_H
        cy = y + ROW_H / 2
        row_t = 0.9 + i * 0.14
        logo = brands_dir / f"{chain}.png"
        ratio = _image_ratio(str(logo))
        logo_w = min(250, 62 / ratio)
        state = "lit" if lit else "dim"
        if lit:
            body.append(
                f'  <rect class="left" x="{LEFT}" y="{y + 2}" '
                f'width="{WIDTH}" height="{ROW_H - 4}" fill="{RED}"'
                f'{_anim("sw-hilite", 0.55, row_t, "ease-out")} />'
            )
            mark = (
                f'<circle cx="{RIGHT - 22}" cy="{cy}" r="24" fill="none" '
                f'stroke="{RED}" stroke-width="1.5" opacity="0.45"'
                f'{_loop("sw-pulse", 2.8, row_t + 0.3)}'
                ' />'
                f'<circle cx="{RIGHT - 22}" cy="{cy}" r="18" '
                f'fill="{RED}" />'
                f'<path d="M{RIGHT - 30} {cy} l6 6 l11 -12" fill="none" '
                f'stroke="{PAPER}" stroke-width="3.2" stroke-linecap="round" '
                f'stroke-linejoin="round" stroke-dasharray="36" '
                f'stroke-dashoffset="36"'
                f'{_anim("sw-draw", 0.38, row_t + 0.15, "ease-out")} />'
            )
            accent = (
                f'<rect x="{LEFT}" y="{y + 18}" width="5" '
                f'height="{ROW_H - 36}" fill="{RED}" />'
            )
        else:
            mark = (
                f'<circle cx="{RIGHT - 22}" cy="{cy}" r="17" '
                'fill="none" stroke="rgba(244,241,234,0.35)" '
                'stroke-width="2" />'
            )
            accent = ""
        logo_attr = "" if lit else ' filter="url(#grey)" opacity="0.3"'
        body.append(
            f'  <g class="in station {state}-{chain}"'
            f'{_anim("rc-fade", 0.4, row_t, "linear")}>'
            + accent
            + _label(LEFT + (16 if lit else 0), cy + 8, f"{i + 1:02d}",
                     PAPER if lit else "rgba(244,241,234,0.35)", size=22)
            + _image_centered(logo, LEFT + 116 + logo_w / 2, cy,
                              logo_w, logo_attr)
            + mark + "</g>"
        )
        body.append(_rule(LEFT, RIGHT, y + ROW_H,
                          "rgba(244,241,234,0.3)", 0.85 + i * 0.1))
    body.append(_rule(LEFT, RIGHT, ROW_TOP, PAPER, 0.8))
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
    """Slide 4: a giant red "#1" with editorial depth, framed brand logo,
    name and the order count."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    body = _paper()
    body += _chrome(3, icons_dir, text)
    lines = _wrap(text.fill(text.top_chain_title), fonts.black, 50,
                  WIDTH)[:2]
    for i, line in enumerate(lines):
        body.append(_rise(
            _text(LEFT, 206 + i * 60, line, 50, INK, extra=_tight(50, -0.02)),
            0.25 + i * 0.1,
        ))
    # Editorial typographic depth behind #1
    body.append(
        f'  <g class="in"{_anim("rc-fade", 0.6, 0.7, "linear")}>'
        + _text(LEFT - 4, 774, "#1", 460, INK,
                extra=_tight(460, -0.06) + ' opacity="0.08"')
        + "</g>"
    )
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.8, 0.5)}>'
        + _text(LEFT - 20, 760, "#1", 460, RED, extra=_tight(460, -0.06))
        + "</g>"
    )
    body += _sheen(LEFT - 20, 380, 620, 410, 1.0, "sw-top-sheen")
    body.append(_rule(LEFT, RIGHT, 860, INK, 0.9))
    body += _red_sweep(860, 0.95, "sw-top-rule")
    logo = brands_dir / f"{chain}.png"
    ratio = _image_ratio(str(logo))
    logo_w = min(WIDTH * 0.6, 120 / ratio)
    logo_h = logo_w * ratio
    # Crisp Swiss corner brackets framing the logo
    bx0, by0 = LEFT - 8, 906
    bx1, by1 = LEFT + logo_w + 16, 934 + logo_h
    body.append(
        f'  <g class="in"{_anim("rc-fade", 0.5, 1.05, "linear")}>'
        f'<path d="M{bx0} {by0 + 18} v-18 h18 '
        f'M{bx1 - 18:.1f} {by0} h18 v18 '
        f'M{bx0} {by1 - 18:.1f} v18 h18 '
        f'M{bx1 - 18:.1f} {by1:.1f} h18 v-18" '
        f'fill="none" stroke="{RED}" stroke-width="2.5" />'
        + _image_centered(logo, LEFT + logo_w / 2, 920 + logo_h / 2, logo_w)
        + "</g>"
    )
    name_px = _fit(chain_label, fonts.black, 104, WIDTH, -0.04)
    name_y = 920 + logo_h + 40 + 0.74 * name_px
    body.append(_rise(
        _text(LEFT - 4, name_y, chain_label, name_px, INK,
              extra=_tight(name_px, -0.04)),
        1.25,
    ))
    body.append(_rule(LEFT, RIGHT, name_y + 60, HAIR, 1.4))
    label = text.fill(text.top_chain_orders, orders=orders)
    label_px = _fit(label, fonts.black, 64, WIDTH, -0.02)
    body.append(_rise(
        f'<rect x="{LEFT}" y="{name_y + 112}" width="18" height="18" '
        f'fill="{RED}" />'
        + _text(LEFT + 40, name_y + 140, label, label_px, INK,
                extra=_tight(label_px, -0.02)),
        1.55,
    ))
    return _svg(width, height, body, css=_css(fonts, (600, 900)))


# ------------------------------------------------------------- image_5


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 5: a big red sun with concentric solar rings cut by a rule,
    the greeting, the new year set huge and the wish."""
    body = _paper()
    body += _chrome(4, icons_dir, text)
    body += [
        '  <clipPath id="horizon"><rect x="0" y="0" width="900" '
        'height="720" /></clipPath>',
        '  <g clip-path="url(#horizon)">'
        '<g class="in"'
        f'{_anim("sw-ring", 1.1, 0.55, "ease-out")}>'
        f'<circle cx="560" cy="720" r="375" fill="none" stroke="{RED}" '
        'stroke-width="1.5" stroke-dasharray="12 10" />'
        f'<circle cx="560" cy="720" r="340" fill="none" stroke="{INK}" '
        'stroke-width="1" opacity="0.22" /></g>'
        '<g class="in"'
        f'{_anim("rc-rise", 1.2, 0.3, "cubic-bezier(.2,.8,.2,1)")}>'
        f'<circle cx="560" cy="720" r="300" fill="{RED}" /></g>'
        '<g class="in"'
        f'{_loop("sw-pulse", 4.0, 1.3)}>'
        f'<circle cx="560" cy="720" r="318" fill="none" stroke="{RED}" '
        'stroke-width="2.5" /></g></g>',
        _rule(LEFT, RIGHT, 720, INK, 0.2, 3),
        *_red_sweep(720, 0.65, "sw-hor-sweep"),
    ]
    title = text.fill(text.outro_title)
    title_px = _fit(title, fonts.black, 84, WIDTH, -0.03)
    body.append(_rise(
        _text(LEFT - 2, 830, title, title_px, INK,
              extra=_tight(title_px, -0.03)),
        0.8,
    ))
    year = text.fill(text.next_year)
    year_px = _fit(year, fonts.black, 400, WIDTH + 20, -0.06)
    year_base = 860 + 0.74 * year_px
    body.append(
        f'  <g class="in"{_anim("rc-fade", 0.6, 1.15, "linear")}>'
        + _text(LEFT - 4, year_base + 12, year, year_px, INK,
                extra=_tight(year_px, -0.06) + ' opacity="0.07"')
        + "</g>"
    )
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.7, 1.0)}>'
        + _text(LEFT - 14, year_base, year, year_px, INK,
                extra=_tight(year_px, -0.06))
        + "</g>"
    )
    body += _sheen(LEFT - 14, year_base - year_px * 0.82, WIDTH + 28,
                   year_px * 0.95, 1.4, "sw-out-sheen")
    body.append(_rule(LEFT, RIGHT, year_base + 64, HAIR, 1.3))
    wish = text.fill(text.outro_wish)
    wish_px = _fit(wish, fonts.semibold, 34, WIDTH, min_size=24)
    body.append(_rise(_text(LEFT, year_base + 130, wish, wish_px, INK, 600),
                      1.5))
    return _svg(width, height, body, css=_css(fonts, (600, 900)))
