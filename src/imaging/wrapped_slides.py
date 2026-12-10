# The 5 recap slides in a "Wrapped" carousel style: smooth diagonal
# gradients (royal blue -> violet, pastel breathers, a sunrise), soft glow
# blobs, centred sentence-case type, huge stat numbers, white rounded cards
# with soft shadows and twinkling 4-point sparkles. No 3D artwork.
#   image_1  cover: "Cùng MWG nhìn lại", the year in yellow, a start pill
#   image_2  the order count, then savings and total spend on tilted cards
#   image_3  "n/6 chuỗi MWG" and one pill row per chain, visited ones white
#            with a check
#   image_4  the most bought chain: logo card in a yellow glow, "#1" badge,
#            name and order count
#   image_5  the greeting over a sunrise
# Every slide has the MWG "Recap <year>" header pill and carousel dots.
# Same data, copy (SlideText) and builder signatures as minimal_slides;
# recap_slides provides the shared helpers.

from __future__ import annotations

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
INK = "#2a0f4f"
VIOLET = "#5b21d6"
YELLOW = "#ffd23f"
GREEN = "#0f9d63"
PINK = "#ff5fa2"
MUTED = "rgba(42,15,79,0.55)"

SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
TEXT_W = 780  # widest line, centred

# image_3 chain rows
ROW_X, ROW_W, ROW_H, ROW_GAP, ROW_TOP = 70, 760, 118, 14, 572

_EXTRA_CSS = """
  @keyframes wr-twinkle {
    0%, 100% { opacity: 0.45; transform: scale(0.6) rotate(0deg); }
    50% { opacity: 1; transform: scale(1) rotate(45deg); }
  }
  @keyframes wr-drift {
    0%, 100% { transform: translate(0, 0); }
    50% { transform: translate(36px, -44px); }
  }
  @keyframes wr-pulse {
    0%, 100% { transform: scale(0.92); }
    50% { transform: scale(1.06); }
  }
  @keyframes wr-rise-sun {
    from { transform: translateY(240px); }
    to { transform: none; }
  }
  @keyframes wr-nudge {
    0%, 100% { transform: translateX(0); }
    50% { transform: translateX(7px); }
  }
"""

_SOFT_SHADOW = (
    '    <filter id="soft" x="-20%" y="-30%" width="140%" height="170%">'
    '<feDropShadow dx="0" dy="18" stdDeviation="22" flood-color="#2a0f4f" '
    'flood-opacity="0.2" /></filter>'
)


# ------------------------------------------------------------------ helpers


def _css(fonts: PosterFonts, weights: tuple[int, ...]) -> str:
    return _font_face_css(fonts, weights) + _EXTRA_CSS


def _gradient(stops: Sequence[tuple[float, str]],
              x2: float = 1, y2: float = 1) -> str:
    """Background gradient (id "bg"), top left to (x2, y2)."""
    return (
        f'    <linearGradient id="bg" x1="0" y1="0" x2="{x2:g}" '
        f'y2="{y2:g}">'
        + "".join(f'<stop offset="{o:g}" stop-color="{c}" />'
                  for o, c in stops)
        + "</linearGradient>"
    )


def _glow_defs(colors: Sequence[str]) -> str:
    """Radial fades (ids glow-0, glow-1, ...) from colour to transparent."""
    return "\n".join(
        f'    <radialGradient id="glow-{i}">'
        f'<stop offset="0" stop-color="{c}" stop-opacity="1" />'
        f'<stop offset="1" stop-color="{c}" stop-opacity="0" />'
        "</radialGradient>"
        for i, c in enumerate(colors)
    )


def _glow(index: int, cx: float, cy: float, r: float, opacity: float,
          delay: float) -> str:
    """Soft blob drifting slowly."""
    return (
        f'  <g class="in"{_loop("wr-drift", 9, delay)}>'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#glow-{index})" '
        f'opacity="{opacity}" /></g>'
    )


def _sparkle(cx: float, cy: float, r: float, fill: str,
             delay: float) -> str:
    """4-point sparkle, twinkling."""
    k = r * 0.16
    path = (
        f"M{cx:g} {cy - r:g} Q{cx + k:g} {cy - k:g} {cx + r:g} {cy:g} "
        f"Q{cx + k:g} {cy + k:g} {cx:g} {cy + r:g} Q{cx - k:g} {cy + k:g} "
        f"{cx - r:g} {cy:g} Q{cx - k:g} {cy - k:g} {cx:g} {cy - r:g} Z"
    )
    return (
        f'  <g class="in"{_loop("wr-twinkle", 2.4, delay)}>'
        f'<path d="{path}" fill="{fill}" /></g>'
    )


def _header(icons_dir: Path, text: SlideText, dark: bool,
            fonts: PosterFonts) -> str:
    """Centred pill: MWG logo + "Recap 2026"."""
    label = f"Recap {text.fill(text.year)}"
    label_w = _text_width(label, fonts.semibold, 26)
    logo_w, h = 120, 68
    w = 28 + logo_w + 16 + label_w + 32
    x, y = 450 - w / 2, 56
    fill = "rgba(255,255,255,0.16)" if dark else WHITE
    color = WHITE if dark else INK
    return (
        f'  <g class="in"{_anim("rc-drop", 0.5, 0.1)}>'
        f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" '
        f'rx="{h / 2}" fill="{fill}" />'
        + _image_centered(icons_dir / "mwg_logo.png", x + 28 + logo_w / 2,
                          y + h / 2, logo_w)
        + _text(x + 28 + logo_w + 16, y + h / 2 + 9, label, 26, color, 600)
        + "</g>"
    )


def _dots(index: int, dark: bool, y: float = 1508) -> str:
    """Carousel dots: the current one is a pill."""
    on = WHITE if dark else INK
    off = "rgba(255,255,255,0.35)" if dark else "rgba(42,15,79,0.2)"
    widths = [44 if i == index else 12 for i in range(SLIDE_COUNT)]
    total = sum(widths) + 12 * (SLIDE_COUNT - 1)
    x = 450 - total / 2
    parts = []
    for i, w in enumerate(widths):
        parts.append(
            f'<rect x="{x:.1f}" y="{y}" width="{w}" height="12" rx="6" '
            f'fill="{on if i == index else off}" />'
        )
        x += w + 12
    return (
        f'  <g{_anim("rc-fade", 0.5, 0.3, "linear")}>' + "".join(parts)
        + "</g>"
    )


def _background(stops: Sequence[tuple[float, str]],
                x2: float = 1, y2: float = 1) -> tuple[list[str], str]:
    body = [f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
            'fill="url(#bg)" />']
    return body, _gradient(stops, x2, y2)


def _centered_lines(lines: Sequence[str], top: float, size: float,
                    color: str, delay: float, step: float = 1.08,
                    weight: int = 900) -> list[str]:
    return [
        f'  <g class="in"{_anim("rc-rise", 0.55, delay + i * 0.12)}>'
        + _text(450, top + i * size * step, line, size, color, weight,
                "middle", f' letter-spacing="{-0.015 * size:.2f}"')
        + "</g>"
        for i, line in enumerate(lines)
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
    """Slide 1: royal blue to violet, the title, the year in yellow and
    the start pill."""
    body, bg = _background(((0, "#2d4bff"), (0.55, "#6a1fd1"),
                            (1, "#3a0ca3")))
    defs = bg + "\n" + _glow_defs((PINK, "#3ad1ff"))
    body += [
        _glow(0, 790, 340, 400, 0.6, 0),
        _glow(1, 110, 1280, 440, 0.5, -4),
        _header(icons_dir, text, True, fonts),
    ]
    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.black, 92, TEXT_W) for line in lines)
    body += _centered_lines(lines, 560, size, WHITE, 0.3)
    year = text.fill(text.year)
    year_px = _fit(year, fonts.black, 330, TEXT_W, -0.04)
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.8, 0.7)}>'
        + _text(450, 560 + size * 1.08 + 50 + 0.74 * year_px, year, year_px,
                YELLOW, anchor="middle",
                extra=f' letter-spacing="{-0.04 * year_px:.2f}"')
        + "</g>"
    )
    body += [
        _sparkle(120, 1000, 44, WHITE, 1.0),
        _sparkle(770, 330, 26, YELLOW, 1.6),
        _sparkle(780, 1010, 34, WHITE, 2.1),
        _sparkle(190, 1080, 20, YELLOW, 0.4),
    ]

    # Start pill with the round arrow button
    label = text.fill(text.cover_ribbon)
    label_w = _text_width(label, fonts.semibold, 34, 3)
    h = 104
    w = 48 + label_w + 28 + 2 * 38 + 14
    x, y = 450 - w / 2, 1250
    bx = x + w - 14 - 38
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.6, 1.3)}>'
        f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" '
        f'rx="{h / 2}" fill="rgba(255,255,255,0.18)" />'
        + _text(x + 48, y + h / 2 + 12, label, 34, WHITE, 600,
                extra=' letter-spacing="3"')
        + f'<g{_loop("wr-nudge", 1.4, 2.0)}>'
        f'<circle cx="{bx:.1f}" cy="{y + h / 2}" r="38" fill="{WHITE}" />'
        f'<path d="M{bx - 13:.1f} {y + h / 2} h26 m-11 -11 l11 11 l-11 11" '
        f'fill="none" stroke="{VIOLET}" stroke-width="6" '
        'stroke-linecap="round" stroke-linejoin="round" /></g>'
        "</g>"
    )
    body.append(_dots(0, True))
    return _svg(width, height, body, defs, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_2


def _stat_card(cy: float, rotation: float, tint: str, glyph: str,
               glyph_color: str, label: str, value: str, value_color: str,
               fonts: PosterFonts, delay: float) -> str:
    w, h = 740, 196
    value_px = _fit(value, fonts.black, 74, w - 250, -0.02)
    return (
        f'  <g transform="translate(450 {cy}) rotate({rotation})">'
        f'<g class="in"{_anim("rc-pop", 0.6, delay)}>'
        f'<rect x="{-w / 2}" y="{-h / 2}" width="{w}" height="{h}" rx="44" '
        f'fill="{WHITE}" filter="url(#soft)" />'
        f'<circle cx="{-w / 2 + 104}" cy="0" r="58" fill="{tint}" />'
        + _text(-w / 2 + 104, 18, glyph, 52, glyph_color, anchor="middle")
        + _text(-w / 2 + 196, -26, label, 26, MUTED, 600,
                extra=' letter-spacing="2"')
        + _text(-w / 2 + 192, 52, value, value_px, value_color,
                extra=f' letter-spacing="{-0.02 * value_px:.2f}"')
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
    """Slide 2: pastel cream to pink, the order count huge in violet,
    savings and total spend on tilted white cards."""
    body, bg = _background(((0, "#fff3e0"), (1, "#ffd1e3")))
    defs = "\n".join((bg, _glow_defs(("#b9a4ff", YELLOW)), _SOFT_SHADOW))
    body += [
        _glow(0, 800, 260, 380, 0.55, 0),
        _glow(1, 90, 1460, 400, 0.5, -3),
        _header(icons_dir, text, False, fonts),
    ]
    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    count = format_count(data.order_count)
    count_px = _fit(count, fonts.black, 300, TEXT_W, -0.04)
    count_base = 350 + 0.74 * count_px
    body += _centered_lines([title], 300,
                            _fit(title, fonts.semibold, 46, TEXT_W), INK,
                            0.25, weight=600)
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.7, 0.45)}>'
        + _text(450, count_base, count, count_px, VIOLET, anchor="middle",
                extra=f' letter-spacing="{-0.04 * count_px:.2f}"')
        + "</g>"
    )
    body += _centered_lines([subtitle], count_base + 84,
                            _fit(subtitle, fonts.black, 54, TEXT_W), INK,
                            0.7)
    body.append(_stat_card(
        1010, -3, "#d4f7e5", "%", GREEN, text.fill(text.savings_label),
        format_money(data.savings), GREEN, fonts, 1.0,
    ))
    body.append(_stat_card(
        1250, 3, "#e6dcff", "đ", VIOLET, text.fill(text.spend_label),
        format_money(data.total_spend), INK, fonts, 1.25,
    ))
    body += [
        _sparkle(120, 560, 30, VIOLET, 0.8),
        _sparkle(790, 860, 24, PINK, 1.7),
        _dots(1, False),
    ]
    return _svg(width, height, body, defs, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_3


def _check(cx: float, cy: float) -> str:
    return (
        f'<circle cx="{cx}" cy="{cy}" r="30" fill="{VIOLET}" />'
        f'<path d="M{cx - 12} {cy + 1} l8 8 l16 -17" fill="none" '
        f'stroke="{WHITE}" stroke-width="6" stroke-linecap="round" '
        'stroke-linejoin="round" />'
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
    """Slide 3: pastel lavender / mint / blue, "n/6 chuỗi MWG" and a pill
    row per chain, the visited ones first, white and checked."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    body, bg = _background(((0, "#e6dcff"), (0.5, "#d4f7ec"),
                            (1, "#cfe3ff")), 0.4, 1)
    defs = "\n".join((
        bg, _glow_defs((PINK,)), _SOFT_SHADOW,
        '    <filter id="grey"><feColorMatrix type="matrix" values="'
        '.2 .5 .1 0 0  .2 .5 .1 0 0  .2 .5 .1 0 0  0 0 0 1 0" />'
        "</filter>",
    ))
    body += [
        _glow(0, 830, 420, 300, 0.35, 0),
        _header(icons_dir, text, False, fonts),
    ]
    lines = text.lines(text.network_title)[:2]
    size = min(_fit(line, fonts.black, 64, TEXT_W) for line in lines)
    body += _centered_lines(lines, 250, size, INK, 0.25)

    count = f"{len(visited_set)}/{len(CHAINS)}"
    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    count_px, unit_px = 120, 42
    count_w = _text_width(count, fonts.black, count_px, -3)
    unit_w = _text_width(unit, fonts.semibold, unit_px) if unit else 0
    left = 450 - (count_w + (20 + unit_w if unit else 0)) / 2
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.6, 0.5)}>'
        + _text(left, 520, count, count_px, VIOLET,
                extra=' letter-spacing="-3"')
        + (_text(left + count_w + 20, 512, unit, unit_px, INK, 600)
           if unit else "")
        + "</g>"
    )

    ordered = [c for c in CHAINS if c in visited_set] + [
        c for c in CHAINS if c not in visited_set
    ]
    for i, chain in enumerate(ordered):
        lit = chain in visited_set
        y = ROW_TOP + i * (ROW_H + ROW_GAP)
        logo = brands_dir / f"{chain}.png"
        ratio = _image_ratio(str(logo))
        logo_w = min(280, 70 / ratio)
        logo_x = ROW_X + 44 + logo_w / 2
        state = "lit" if lit else "dim"
        if lit:
            row = (
                f'<rect x="{ROW_X}" y="{y}" width="{ROW_W}" '
                f'height="{ROW_H}" rx="{ROW_H / 2}" fill="{WHITE}" '
                'filter="url(#soft)" />'
                + _image_centered(logo, logo_x, y + ROW_H / 2, logo_w)
                + _check(ROW_X + ROW_W - 64, y + ROW_H / 2)
            )
        else:
            row = (
                f'<rect x="{ROW_X}" y="{y}" width="{ROW_W}" '
                f'height="{ROW_H}" rx="{ROW_H / 2}" '
                'fill="rgba(255,255,255,0.45)" />'
                + _image_centered(logo, logo_x, y + ROW_H / 2, logo_w,
                                  ' filter="url(#grey)" opacity="0.35"')
                + f'<circle cx="{ROW_X + ROW_W - 64}" cy="{y + ROW_H / 2}" '
                'r="28" fill="none" stroke="rgba(42,15,79,0.2)" '
                'stroke-width="4" />'
            )
        body.append(
            f'  <g class="in station {state}-{chain}"'
            f'{_anim("rc-right", 0.55, 0.8 + i * 0.12)}>{row}</g>'
        )
    body += [
        _sparkle(110, 430, 26, VIOLET, 1.2),
        _dots(2, False),
    ]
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
    """Slide 4: deep violet, the chain's logo on a white card in a yellow
    glow, the "#1" badge, its name and the order count."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    body, bg = _background(((0, "#1b0b4d"), (0.55, "#3a0ca3"),
                            (1, "#2d4bff")))
    defs = "\n".join((bg, _glow_defs((YELLOW, PINK)), (
        '    <filter id="deep" x="-20%" y="-30%" width="140%" '
        'height="170%"><feDropShadow dx="0" dy="24" stdDeviation="26" '
        'flood-color="#0b0420" flood-opacity="0.45" /></filter>'
    )))
    body += [
        f'  <g class="in"{_loop("wr-pulse", 3.2, 0)}>'
        '<circle cx="450" cy="780" r="400" fill="url(#glow-0)" '
        'opacity="0.42" /></g>',
        _glow(1, 820, 1380, 360, 0.45, -2),
        _header(icons_dir, text, True, fonts),
    ]
    lines = _wrap(text.fill(text.top_chain_title), fonts.black, 56,
                  TEXT_W)[:2]
    body += _centered_lines(lines, 260, 56, WHITE, 0.25, step=1.2)

    w, h = 600, 290
    logo = brands_dir / f"{chain}.png"
    ratio = _image_ratio(str(logo))
    logo_w = min(w - 120, (h - 120) / ratio)
    body.append(
        '  <g transform="translate(450 780) rotate(-4)">'
        f'<g class="in"{_anim("rc-pop", 0.7, 0.6)}>'
        f'<g{_loop("rc-float", 3.4, 1.6)}>'
        f'<rect x="{-w / 2}" y="{-h / 2}" width="{w}" height="{h}" rx="48" '
        f'fill="{WHITE}" filter="url(#deep)" />'
        + _image_centered(logo, 0, 0, logo_w)
        + "</g></g></g>"
    )
    body.append(
        '  <g transform="translate(712 628) rotate(10)">'
        f'<g class="in"{_anim("rc-pop", 0.55, 1.1)}>'
        f'<circle r="82" fill="{YELLOW}" />'
        + _text(0, 24, "#1", 70, INK, anchor="middle",
                extra=' letter-spacing="-2"')
        + "</g></g>"
    )
    name_px = _fit(chain_label, fonts.black, 92, TEXT_W, -0.02)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.55, 1.35)}>'
        + _text(450, 1100, chain_label, name_px, WHITE, anchor="middle",
                extra=f' letter-spacing="{-0.02 * name_px:.2f}"')
        + "</g>"
    )
    label = text.fill(text.top_chain_orders, orders=orders)
    pill_px = _fit(label, fonts.black, 46, 680)
    pill_w = _text_width(label, fonts.black, pill_px) + 100
    pill_h = 100
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.6)}>'
        f'<rect x="{450 - pill_w / 2:.1f}" y="1160" width="{pill_w:.1f}" '
        f'height="{pill_h}" rx="{pill_h / 2}" fill="{YELLOW}" />'
        + _text(450, 1160 + pill_h / 2 + 16, label, pill_px, INK,
                anchor="middle")
        + "</g>"
    )
    body += [
        _sparkle(140, 560, 36, WHITE, 0.9),
        _sparkle(790, 980, 26, YELLOW, 1.5),
        _sparkle(170, 990, 18, WHITE, 2.2),
        _dots(3, True),
    ]
    return _svg(width, height, body, defs, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_5


_STARS = (
    (90, 230, 3), (230, 170, 2.5), (380, 250, 2), (560, 190, 3),
    (720, 260, 2.5), (830, 180, 2), (140, 380, 2), (680, 360, 2),
)


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 5: a sunrise from violet night to warm orange, the greeting
    and the new year, the sun rising behind the MWG pill."""
    body, bg = _background(((0, "#2a0f6e"), (0.45, "#a5179e"),
                            (0.75, "#ff6b6b"), (1, "#ffb347")), 0, 1)
    defs = "\n".join((bg, (
        '    <radialGradient id="sun" cx="0.5" cy="0.35" r="0.65">'
        '<stop offset="0" stop-color="#fff3b0" />'
        f'<stop offset="0.6" stop-color="{YELLOW}" />'
        '<stop offset="1" stop-color="#ff9f43" /></radialGradient>'
    )))
    body.append(_header(icons_dir, text, True, fonts))
    for i, (x, y, r) in enumerate(_STARS):
        body.append(
            '  <g class="in"'
            f'{_loop("wr-twinkle", 2.0 + i % 3 * 0.6, i * 0.3)}>'
            f'<circle cx="{x}" cy="{y}" r="{r * 2}" fill="{WHITE}" /></g>'
        )
    body += [
        _sparkle(780, 420, 30, WHITE, 0.6),
        _sparkle(120, 560, 22, YELLOW, 1.4),
    ]
    title = text.fill(text.outro_title)
    year = text.fill(text.next_year)
    wish = text.fill(text.outro_wish)
    title_px = _fit(title, fonts.black, 84, TEXT_W, -0.02)
    year_px = _fit(year, fonts.black, 320, TEXT_W, -0.04)
    body += _centered_lines([title], 600, title_px, WHITE, 0.4)
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.8, 0.7)}>'
        + _text(450, 630 + 0.78 * year_px, year, year_px, YELLOW,
                anchor="middle",
                extra=f' letter-spacing="{-0.04 * year_px:.2f}"')
        + "</g>"
    )
    wish_px = _fit(wish, fonts.semibold, 38, TEXT_W, min_size=28)
    wish_lines = _wrap(wish, fonts.semibold, wish_px, TEXT_W)[:2]
    body += _centered_lines(wish_lines, 630 + 0.78 * year_px + 100,
                            wish_px, WHITE, 1.1, step=1.35, weight=600)

    # Sun with soft rings, rising
    rings = "".join(
        f'<circle cx="450" cy="1620" r="{r}" fill="none" '
        f'stroke="rgba(255,255,255,{a})" stroke-width="3" />'
        for r, a in ((380, 0.35), (450, 0.22), (520, 0.12))
    )
    body.append(
        f'  <g{_anim("wr-rise-sun", 1.4, 0.3, "cubic-bezier(.2,.8,.2,1)")}>'
        + rings
        + '<circle cx="450" cy="1620" r="320" fill="url(#sun)" /></g>'
    )
    pw, ph = 250, 84
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.5)}>'
        f'<rect x="{450 - pw / 2}" y="1390" width="{pw}" height="{ph}" '
        f'rx="{ph / 2}" fill="{WHITE}" />'
        + _image_centered(icons_dir / "mwg_logo.png", 450, 1390 + ph / 2,
                          168)
        + "</g>"
    )
    body.append(_dots(4, False, 1520))
    return _svg(width, height, body, defs, _css(fonts, (600, 900)))
