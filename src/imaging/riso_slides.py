# The 5 recap slides as a two-colour risograph print: warm paper with a
# fine grain, fluorescent pink and medium blue spot inks that overprint to
# purple (mix-blend-mode: multiply), halftone dot fields filling big plain
# shapes, and type printed twice, slightly out of register. No 3D artwork.
#   image_1  cover: halftone sun and half moon, "Cùng MWG nhìn lại", the
#            year in pink over blue, a "BẮT ĐẦU NÀO →" button
#   image_2  the order count, then savings and total spend on ink blocks
#   image_3  "n/6 chuỗi MWG" and the 6 chain logos on paper tags, visited
#            ones with a halftone shadow and a check
#   image_4  a giant "#1", the chain's logo tag, its name and order count
#   image_5  the greeting under a halftone sun and pink rays
# Every slide carries the MWG logo tag and "RECAP <year> · 0n/05".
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

PAPER = "#f3eee3"
WHITE = "#fffdf8"
PINK = "#ff48b0"
BLUE = "#0078bf"

SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
MARGIN = 60
TEXT_W = CANVAS_W - 2 * MARGIN
# Misregistration of the second ink
REG_DX, REG_DY = 7, 6

# image_3 chain tags
TAG_W, TAG_H, TAG_GAP_X, TAG_GAP_Y, TAG_TOP = 370, 170, 40, 34, 610

_EXTRA_CSS = """
  .ink { mix-blend-mode: multiply; }
  @keyframes rs-reg {
    from { transform: translate(22px, -16px); opacity: 0; }
    to { transform: none; opacity: 1; }
  }
  @keyframes rs-jitter {
    0%, 100% { transform: translate(0, 0) rotate(0deg); }
    25% { transform: translate(2px, -1px) rotate(1.5deg); }
    50% { transform: translate(-1px, 2px) rotate(-1deg); }
    75% { transform: translate(1px, 1px) rotate(1deg); }
  }
  @keyframes rs-spin { to { transform: rotate(360deg); } }
"""


# ------------------------------------------------------------------ helpers


def _css(fonts: PosterFonts, weights: tuple[int, ...]) -> str:
    return _font_face_css(fonts, weights) + _EXTRA_CSS


def _base_defs() -> str:
    """Paper grain and the halftone dot patterns of both inks."""
    def dots(pid: str, ink: str, pitch: int, r: float) -> str:
        return (
            f'    <pattern id="{pid}" width="{pitch}" height="{pitch}" '
            'patternUnits="userSpaceOnUse" '
            f'patternTransform="rotate(15)">'
            f'<circle cx="{pitch / 2}" cy="{pitch / 2}" r="{r}" '
            f'fill="{ink}" /></pattern>'
        )
    return "\n".join((
        '    <pattern id="grain" width="9" height="9" '
        'patternUnits="userSpaceOnUse">'
        '<circle cx="2" cy="3" r="0.8" fill="rgba(60,40,20,0.10)" />'
        '<circle cx="6.5" cy="7" r="0.6" fill="rgba(60,40,20,0.08)" />'
        "</pattern>",
        dots("ht-pink", PINK, 14, 5.2),
        dots("ht-blue", BLUE, 14, 5.2),
        dots("ht-pink-fine", PINK, 10, 2.6),
        dots("ht-blue-fine", BLUE, 10, 2.6),
    ))


def _paper() -> list[str]:
    return [
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" fill="{PAPER}" />',
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
        'fill="url(#grain)" />',
    ]


def _shape(kind: str, cx: float, cy: float, r: float) -> str:
    """Path data of a big plain shape centred on (cx, cy)."""
    if kind == "circle":
        return (
            f"M{cx - r:.1f} {cy:.1f} A{r} {r} 0 1 0 {cx + r:.1f} {cy:.1f} "
            f"A{r} {r} 0 1 0 {cx - r:.1f} {cy:.1f} Z"
        )
    if kind == "half":  # flat side down
        return (
            f"M{cx - r:.1f} {cy:.1f} A{r} {r} 0 0 1 {cx + r:.1f} {cy:.1f} Z"
        )
    if kind == "star":
        pts = []
        for i in range(16):
            rad = r if i % 2 == 0 else r * 0.62
            a = math.radians(-90 + i * 22.5)
            pts.append(f"{cx + rad * math.cos(a):.1f} "
                       f"{cy + rad * math.sin(a):.1f}")
        return "M" + " L".join(pts) + " Z"
    raise ValueError(kind)


def _halftone(kind: str, cx: float, cy: float, r: float, ink: str,
              delay: float, fine: bool = False, solid: bool = False) -> str:
    """A big shape filled with halftone dots (or solid ink), overprinting."""
    pattern = f"ht-{'pink' if ink == PINK else 'blue'}"
    fill = ink if solid else f"url(#{pattern}{'-fine' if fine else ''})"
    return (
        f'  <g class="in ink"{_anim("rc-zoom", 0.8, delay)}>'
        f'<path d="{_shape(kind, cx, cy, r)}" fill="{fill}" />'
        "</g>"
    )


def _riso_text(x: float, y: float, value: str, size: float, front: str,
               back: str, delay: float, anchor: str = "start",
               weight: int = 900, tracking: float = -0.02,
               shift: float = 1.0) -> str:
    """Type printed in two inks: the back ink lands out of register."""
    extra = f' letter-spacing="{tracking * size:.2f}"'
    dx, dy = REG_DX * shift, REG_DY * shift
    # the second ink prints as a fine halftone, so overlaps stay light
    back = f"url(#ht-{'blue' if back == BLUE else 'pink'}-fine)"
    return (
        f'  <g class="ink"{_anim("rs-reg", 0.7, delay)}>'
        + _text(x + dx, y + dy, value, size, back, weight, anchor, extra)
        + "</g>"
        f'  <g class="in ink"{_anim("rc-rise", 0.5, delay)}>'
        + _text(x, y, value, size, front, weight, anchor, extra)
        + "</g>"
    )


def _header(icons_dir: Path, text: SlideText, index: int) -> list[str]:
    """MWG logo on a paper tag (top left), "RECAP 2026 · 0n/05" (right)."""
    x, y, w, h = MARGIN, 56, 196, 72
    label = f"RECAP {text.fill(text.year)}"
    page = f"{index + 1:02d}/{SLIDE_COUNT:02d}"
    return [
        f'  <g class="in"{_anim("rc-drop", 0.5, 0.1)}>'
        f'<rect class="ink" x="{x + 6}" y="{y + 6}" width="{w}" '
        f'height="{h}" rx="16" fill="url(#ht-blue-fine)" />'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" '
        f'fill="{WHITE}" />'
        + _image_centered(icons_dir / "mwg_logo.png", x + w / 2, y + h / 2,
                          140)
        + "</g>",
        f'  <g{_anim("rc-fade", 0.5, 0.2, "linear")}>'
        + _text(CANVAS_W - MARGIN - 104, y + h / 2 + 9, label, 24, BLUE,
                600, "end", ' letter-spacing="3"')
        + _text(CANVAS_W - MARGIN, y + h / 2 + 9, page, 24, PINK, 900,
                "end", ' letter-spacing="1"')
        + "</g>",
    ]


def _arrow(x: float, y: float, color: str) -> str:
    return (
        f'<path d="M{x - 18} {y} h34 m-14 -14 l14 14 l-14 14" fill="none" '
        f'stroke="{color}" stroke-width="7" stroke-linecap="round" '
        'stroke-linejoin="round" />'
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
    """Slide 1: halftone pink sun over a blue half moon, the title, the year
    in pink over blue and the start button."""
    body = _paper()
    body += [
        _halftone("circle", 600, 520, 290, PINK, 0.2),
        _halftone("half", 260, 820, 210, BLUE, 0.45, solid=True),
        _halftone("circle", 170, 330, 70, PINK, 0.6, solid=True),
        f'  <g transform="translate(760 840)"><g class="in ink"'
        f'{_loop("rs-jitter", 1.6, 1.4, "steps(4)")}>'
        f'<path d="{_shape("star", 0, 0, 74)}" '
        f'fill="{BLUE}" /></g></g>',
    ]
    body += _header(icons_dir, text, 0)

    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.black, 96, TEXT_W) for line in lines)
    for i, line in enumerate(lines):
        body.append(_riso_text(MARGIN, 960 + i * size * 1.04, line, size,
                               BLUE, PINK, 0.6 + i * 0.12))
    year = text.fill(text.year)
    year_px = _fit(year, fonts.black, 290, TEXT_W - 20, -0.04)
    body.append(_riso_text(MARGIN - 6, 960 + size * 1.04 + 70
                           + 0.74 * year_px, year, year_px, PINK, BLUE, 0.9,
                           tracking=-0.04, shift=1.6))

    label = text.fill(text.cover_ribbon)
    label_w = _text_width(label, fonts.black, 34, 3)
    h = 96
    w = 44 + label_w + 30 + 60 + 20
    x, y = MARGIN, 1420
    body.append(
        f'  <g class="in ink"{_anim("rc-rise", 0.5, 1.3)}>'
        f'<rect class="ink" x="{x + 8}" y="{y + 8}" width="{w:.1f}" '
        f'height="{h}" rx="{h / 2}" fill="url(#ht-pink)" />'
        f'<rect class="ink" x="{x}" y="{y}" width="{w:.1f}" height="{h}" '
        f'rx="{h / 2}" fill="{BLUE}" />'
        + _text(x + 44, y + h / 2 + 12, label, 34, WHITE,
                extra=' letter-spacing="3"')
        + f'<g{_loop("rs-jitter", 1.2, 2.0, "steps(3)")}>'
        + _arrow(x + w - 54, y + h / 2, WHITE)
        + "</g></g>"
    )
    return _svg(width, height, body, _base_defs(), _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_2


def _ink_block(y: float, rotation: float, ink: str, label: str, value: str,
               fonts: PosterFonts, delay: float) -> str:
    """Solid ink block with paper-white label and amount."""
    w, h = TEXT_W, 190
    value_px = _fit(value, fonts.black, 84, w - 80, -0.02)
    dots = "ht-blue-fine" if ink == PINK else "ht-pink-fine"
    return (
        f'  <g transform="rotate({rotation} 450 {y + h / 2})">'
        f'<g class="in ink"{_anim("rc-left", 0.6, delay)}>'
        f'<rect class="ink" x="{MARGIN + 10}" y="{y + 10}" width="{w}" '
        f'height="{h}" rx="20" fill="url(#{dots})" />'
        f'<rect class="ink" x="{MARGIN}" y="{y}" width="{w}" height="{h}" '
        f'rx="20" fill="{ink}" />'
        + _text(MARGIN + 40, y + 60, label, 26, WHITE, 600,
                extra=' letter-spacing="4"')
        + _text(MARGIN + 36, y + 150, value, value_px, WHITE,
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
    """Slide 2: the order count in pink over blue on a halftone moon,
    savings and total spend on overprinting ink blocks."""
    body = _paper()
    body += [
        _halftone("circle", 760, 390, 220, BLUE, 0.2),
        _halftone("circle", 830, 1420, 160, PINK, 0.4, fine=True),
    ]
    body += _header(icons_dir, text, 1)
    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    count = format_count(data.order_count)
    count_px = _fit(count, fonts.black, 300, TEXT_W - 20, -0.04)
    count_base = 330 + 0.74 * count_px
    body += [
        f'  <g class="in"{_anim("rc-rise", 0.5, 0.25)}>'
        + _text(MARGIN, 280, title, _fit(title, fonts.semibold, 46, TEXT_W),
                BLUE, 600)
        + "</g>",
        _riso_text(MARGIN - 6, count_base, count, count_px, PINK, BLUE, 0.45,
                   tracking=-0.04, shift=1.6),
        f'  <g class="in ink"{_anim("rc-rise", 0.5, 0.75)}>'
        + _text(MARGIN, count_base + 86, subtitle,
                _fit(subtitle, fonts.black, 56, TEXT_W), BLUE,
                extra=' letter-spacing="-1"')
        + "</g>",
    ]
    body.append(_ink_block(
        960, -2, PINK, text.fill(text.savings_label),
        format_money(data.savings), fonts, 1.0,
    ))
    body.append(_ink_block(
        1200, 1.5, BLUE, text.fill(text.spend_label),
        format_money(data.total_spend), fonts, 1.25,
    ))
    return _svg(width, height, body, _base_defs(), _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_3


def _check(cx: float, cy: float) -> str:
    return (
        f'<circle class="ink" cx="{cx}" cy="{cy}" r="26" fill="{BLUE}" />'
        f'<path d="M{cx - 11} {cy + 1} l7 7 l15 -16" fill="none" '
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
    """Slide 3: "n/6 chuỗi MWG" and the chain logos on paper tags; visited
    tags cast a pink halftone shadow and carry a blue check."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    body = _paper()
    body += [
        _halftone("half", 450, 1600, 420, BLUE, 0.2),
        _halftone("circle", 790, 330, 120, PINK, 0.3, fine=True),
    ]
    body += _header(icons_dir, text, 2)
    lines = text.lines(text.network_title)[:2]
    size = min(_fit(line, fonts.black, 68, TEXT_W) for line in lines)
    for i, line in enumerate(lines):
        body.append(
            f'  <g class="in ink"{_anim("rc-rise", 0.5, 0.25 + i * 0.1)}>'
            + _text(MARGIN, 250 + i * size * 1.1, line, size, BLUE,
                    extra=f' letter-spacing="{-0.02 * size:.2f}"')
            + "</g>"
        )
    count = f"{len(visited_set)}/{len(CHAINS)}"
    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    count_px = 150
    count_w = _text_width(count, fonts.black, count_px, -0.03 * count_px)
    body.append(_riso_text(MARGIN - 4, 530, count, count_px, PINK, BLUE,
                           0.5, tracking=-0.03, shift=1.3))
    if unit:
        body.append(
            f'  <g class="in ink"{_anim("rc-rise", 0.5, 0.65)}>'
            + _text(MARGIN + count_w + 26, 520, unit,
                    _fit(unit, fonts.black, 46, TEXT_W - count_w - 30),
                    BLUE)
            + "</g>"
        )

    for i, chain in enumerate(CHAINS):
        lit = chain in visited_set
        x = MARGIN + (i % 2) * (TAG_W + TAG_GAP_X)
        y = TAG_TOP + (i // 2) * (TAG_H + TAG_GAP_Y)
        logo = brands_dir / f"{chain}.png"
        ratio = _image_ratio(str(logo))
        logo_w = min(TAG_W - 90, (TAG_H - 76) / ratio)
        state = "lit" if lit else "dim"
        if lit:
            tag = (
                f'<rect class="ink" x="{x + 12}" y="{y + 12}" '
                f'width="{TAG_W}" height="{TAG_H}" rx="24" '
                'fill="url(#ht-pink)" />'
                f'<rect x="{x}" y="{y}" width="{TAG_W}" height="{TAG_H}" '
                f'rx="24" fill="{WHITE}" />'
                + _image_centered(logo, x + TAG_W / 2 - 10, y + TAG_H / 2,
                                  logo_w)
                + _check(x + TAG_W - 30, y + 30)
            )
        else:
            tag = (
                f'<rect x="{x + 2}" y="{y + 2}" width="{TAG_W - 4}" '
                f'height="{TAG_H - 4}" rx="22" fill="none" stroke="{BLUE}" '
                'stroke-width="4" stroke-dasharray="3 11" '
                'stroke-linecap="round" />'
                + _image_centered(logo, x + TAG_W / 2, y + TAG_H / 2,
                                  logo_w,
                                  ' filter="url(#grey)" opacity="0.3"')
            )
        body.append(
            f'  <g class="in station {state}-{chain}"'
            f'{_anim("rc-pop", 0.5, 0.8 + i * 0.12)}>{tag}</g>'
        )
    defs = _base_defs() + (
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
    """Slide 4: a giant pink "#1" over a halftone star, the chain's logo
    tag across it, its name and the order count."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    body = _paper()
    body += [
        f'  <g transform="translate(560 720)"><g class="in ink"'
        f'{_loop("rs-spin", 60, 0, "linear")}>'
        f'<path d="{_shape("star", 0, 0, 330)}" '
        'fill="url(#ht-blue)" /></g></g>',
    ]
    body += _header(icons_dir, text, 3)
    for i, line in enumerate(_wrap(text.fill(text.top_chain_title),
                                   fonts.black, 56, TEXT_W)[:2]):
        body.append(
            f'  <g class="in ink"{_anim("rc-rise", 0.5, 0.25 + i * 0.1)}>'
            + _text(MARGIN, 250 + i * 68, line, 56, BLUE,
                    extra=' letter-spacing="-1"')
            + "</g>"
        )
    body.append(_riso_text(MARGIN - 10, 830, "#1", 420, PINK, BLUE, 0.5,
                           tracking=-0.05, shift=2.0))

    w, h = 560, 240
    logo = brands_dir / f"{chain}.png"
    ratio = _image_ratio(str(logo))
    logo_w = min(w - 110, (h - 90) / ratio)
    body.append(
        '  <g transform="translate(540 900) rotate(-4)">'
        f'<g class="in"{_anim("rc-pop", 0.6, 1.0)}>'
        f'<rect class="ink" x="{-w / 2 + 14}" y="{-h / 2 + 14}" '
        f'width="{w}" height="{h}" rx="30" fill="url(#ht-pink)" />'
        f'<rect x="{-w / 2}" y="{-h / 2}" width="{w}" height="{h}" rx="30" '
        f'fill="{WHITE}" />'
        + _image_centered(logo, 0, 0, logo_w)
        + "</g></g>"
    )
    name_px = _fit(chain_label, fonts.black, 92, TEXT_W, -0.02)
    body.append(_riso_text(450, 1180, chain_label, name_px, BLUE, PINK, 1.3,
                           anchor="middle"))
    label = text.fill(text.top_chain_orders, orders=orders)
    pill_px = _fit(label, fonts.black, 48, 680)
    pill_w = _text_width(label, fonts.black, pill_px) + 100
    pill_h = 100
    body.append(
        f'  <g class="in ink"{_anim("rc-rise", 0.5, 1.6)}>'
        f'<rect class="ink" x="{450 - pill_w / 2 + 8:.1f}" y="1248" '
        f'width="{pill_w:.1f}" height="{pill_h}" rx="{pill_h / 2}" '
        'fill="url(#ht-blue)" />'
        f'<rect class="ink" x="{450 - pill_w / 2:.1f}" y="1240" '
        f'width="{pill_w:.1f}" height="{pill_h}" rx="{pill_h / 2}" '
        f'fill="{PINK}" /></g>'
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.6)}>'
        + _text(450, 1240 + pill_h / 2 + 17, label, pill_px, WHITE,
                anchor="middle")
        + "</g>"
    )
    return _svg(width, height, body, _base_defs(), _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_5


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 5: a halftone blue sun with pink rays, the greeting, the new
    year in pink over blue, the wish and the MWG tag."""
    body = _paper()
    rays = "".join(
        f'<path d="M{450 + 300 * math.cos(math.radians(a)):.1f} '
        f'{540 + 300 * math.sin(math.radians(a)):.1f} '
        f'L{450 + 400 * math.cos(math.radians(a)):.1f} '
        f'{540 + 400 * math.sin(math.radians(a)):.1f}" stroke="{PINK}" '
        'stroke-width="16" stroke-linecap="round" />'
        for a in range(0, 360, 20)
    )
    body += [
        f'  <g transform="translate(450 540)"><g class="in ink"'
        f'{_loop("rs-spin", 50, 0, "linear")}>'
        f'<g transform="translate(-450 -540)">{rays}</g>'
        "</g></g>",
        _halftone("circle", 450, 540, 260, BLUE, 0.2),
        _halftone("circle", 500, 590, 150, PINK, 0.5, solid=True),
        _halftone("half", 450, 1600, 150, PINK, 0.4, fine=True),
    ]
    body += _header(icons_dir, text, 4)
    title = text.fill(text.outro_title)
    year = text.fill(text.next_year)
    wish = text.fill(text.outro_wish)
    title_px = _fit(title, fonts.black, 82, TEXT_W, -0.02)
    year_px = _fit(year, fonts.black, 300, TEXT_W, -0.04)
    year_base = 1110 + 0.74 * year_px
    body += [
        _riso_text(450, 1030, title, title_px, BLUE, PINK, 0.8,
                   anchor="middle"),
        _riso_text(450, year_base, year, year_px, PINK, BLUE, 1.0,
                   anchor="middle", tracking=-0.04, shift=1.6),
    ]
    wish_px = _fit(wish, fonts.semibold, 36, TEXT_W, min_size=28)
    body.append(
        f'  <g class="in ink"{_anim("rc-rise", 0.5, 1.4)}>'
        + _text(450, year_base + 80, wish, wish_px, BLUE, 600, "middle")
        + "</g>"
    )
    return _svg(width, height, body, _base_defs(), _css(fonts, (600, 900)))
