# The 5 recap slides in a botanical line-art style: soft cream / sage
# paper, deep forest-green line drawings of leaves, ferns and eucalyptus
# framing the content, a few flat terracotta / butter flowers and berries.
#   image_1  cover: "Cùng MWG nhìn lại", the year, an outlined start pill
#   image_2  the order count, savings and total spend on cream cards
#   image_3  "n/6 chuỗi MWG" and the 6 chain logos on oval cards, the
#            visited ones outlined with a flower check
#   image_4  the most bought chain: logo under an arch between two laurel
#            sprigs, "#1" badge, name and order count
#   image_5  the greeting under an apricot blossom (mai) branch
# Every slide has the MWG logo pill and "RECAP <year> · 0n / 05" at the top.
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

CREAM = "#f6f2e9"
SAGE = "#dfe7d6"
FOREST = "#234133"
TERRA = "#d0805f"
BUTTER = "#f1d48a"
PAPER = "#fbf8f1"
LEAF_ON_SAGE = "#eef2e6"
MUTED = "rgba(35,65,51,0.6)"

SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
TEXT_W = 740

# image_3 oval chain cards
CARD_W, CARD_H = 360, 170
CARD_X = (70, 470)
CARD_Y = (575, 770, 965)

_EXTRA_CSS = """
  @keyframes bo-sway {
    0%, 100% { transform: rotate(-2deg); }
    50% { transform: rotate(2deg); }
  }
"""


# ------------------------------------------------------------------ helpers


def _css(fonts: PosterFonts, weights: tuple[int, ...]) -> str:
    return _font_face_css(fonts, weights) + _EXTRA_CSS


def _leaf(size: float, fill: str, kind: str = "leaf") -> str:
    """One leaf pointing up from (0, 0): a pointed leaf with a midrib, or
    a round eucalyptus leaf."""
    s = size
    if kind == "round":
        return (
            f'<ellipse cx="0" cy="{-s * 0.55:.1f}" rx="{s * 0.42:.1f}" '
            f'ry="{s * 0.5:.1f}" fill="{fill}" stroke="{FOREST}" '
            'stroke-width="2" />'
        )
    return (
        f'<path d="M0 0 C{s * 0.6:.1f} {-s * 0.3:.1f} {s * 0.5:.1f} '
        f'{-s * 0.85:.1f} 0 {-s:.1f} C{-s * 0.5:.1f} {-s * 0.85:.1f} '
        f'{-s * 0.6:.1f} {-s * 0.3:.1f} 0 0 Z" fill="{fill}" '
        f'stroke="{FOREST}" stroke-width="2.2" stroke-linejoin="round" />'
        f'<path d="M0 {-s * 0.08:.1f} L0 {-s * 0.78:.1f}" stroke="{FOREST}" '
        'stroke-width="1.6" stroke-linecap="round" />'
    )


def _sprig(x: float, y: float, length: float, angle: float, leaves: int,
           delay: float, fill: str = CREAM, kind: str = "leaf",
           bend: float = 1.0, leaf_size: float = 58) -> str:
    """A stem growing from (x, y) at `angle` (0 = up, clockwise) with
    alternating leaves; the stem draws itself, leaves pop in, then the
    whole sprig sways gently around its base."""
    ctrl = 0.18 * length * bend
    stem = (
        f'<path d="M0 0 Q{ctrl:.1f} {-length / 2:.1f} 0 {-length:.1f}" '
        f'fill="none" stroke="{FOREST}" stroke-width="2.6" '
        'stroke-linecap="round" pathLength="100" stroke-dasharray="100" '
        f'stroke-dashoffset="100"{_anim("rc-draw", 0.9, delay, "ease-out")}'
        " />"
    )
    parts = [stem]
    for i in range(leaves):
        t = (i + 1) / (leaves + 1)
        lx = 2 * (1 - t) * t * ctrl
        ly = -t * length
        side = 1 if i % 2 == 0 else -1
        size = leaf_size * (1.0 - 0.35 * t)
        parts.append(
            f'<g transform="translate({lx:.1f} {ly:.1f}) '
            f'rotate({side * 52})"><g class="in"'
            f'{_anim("rc-pop", 0.45, delay + 0.25 + t * 0.6)}>'
            f'{_leaf(size, fill, kind)}</g></g>'
        )
    parts.append(
        f'<g transform="translate(0 {-length:.1f})"><g class="in"'
        f'{_anim("rc-pop", 0.45, delay + 0.9)}>'
        f'{_leaf(leaf_size * 0.6, fill, kind)}</g></g>'
    )
    return (
        f'  <g transform="translate({x} {y}) rotate({angle})">'
        f'<g{_loop("bo-sway", 5.0 + (x % 3), delay + 1.2)}>'
        + "".join(parts) + "</g></g>"
    )


def _flower(cx: float, cy: float, r: float, petal: str, delay: float,
            center: str = TERRA) -> str:
    """Flat 5-petal flower with a thin green outline."""
    petals = "".join(
        f'<ellipse cx="0" cy="{-r * 0.62:.1f}" rx="{r * 0.42:.1f}" '
        f'ry="{r * 0.62:.1f}" fill="{petal}" stroke="{FOREST}" '
        f'stroke-width="1.8" transform="rotate({k * 72})" />'
        for k in range(5)
    )
    return (
        f'  <g transform="translate({cx} {cy})"><g class="in"'
        f'{_anim("rc-pop", 0.5, delay)}>{petals}'
        f'<circle r="{r * 0.28:.1f}" fill="{center}" stroke="{FOREST}" '
        'stroke-width="1.6" /></g></g>'
    )


def _berries(cx: float, cy: float, delay: float) -> str:
    """Three terracotta berries on thin stalks."""
    stalks, dots = [], []
    for dx, dy in ((-14, -6), (8, -14), (16, 8)):
        stalks.append(f"M0 22 L{dx} {dy}")
        dots.append(
            f'<circle cx="{dx}" cy="{dy}" r="7" fill="{TERRA}" '
            f'stroke="{FOREST}" stroke-width="1.6" />'
        )
    return (
        f'  <g transform="translate({cx} {cy})"><g class="in"'
        f'{_anim("rc-pop", 0.45, delay)}>'
        f'<path d="{" ".join(stalks)}" fill="none" stroke="{FOREST}" '
        'stroke-width="1.8" stroke-linecap="round" />'
        + "".join(dots) + "</g></g>"
    )


def _divider(cx: float, y: float, width: float, delay: float) -> str:
    """Thin rule with a pair of small leaves in the middle."""
    half = width / 2
    return (
        f'  <g{_anim("rc-fade", 0.6, delay, "linear")}>'
        f'<path d="M{cx - half:g} {y:g} H{cx - 34:g} M{cx + 34:g} {y:g} '
        f'H{cx + half:g}" stroke="{FOREST}" stroke-width="1.8" '
        'stroke-linecap="round" />'
        f'<g transform="translate({cx:g} {y + 4:g}) rotate(-62)">'
        f'{_leaf(26, BUTTER)}</g>'
        f'<g transform="translate({cx:g} {y + 4:g}) rotate(62)">'
        f'{_leaf(26, BUTTER)}</g>'
        f'<circle cx="{cx:g}" cy="{y + 4:g}" r="4" fill="{TERRA}" />'
        "</g>"
    )


def _header(icons_dir: Path, text: SlideText, index: int) -> str:
    """MWG logo on a paper pill and "RECAP 2026 · 0n / 05", centred."""
    w, h, y = 210, 68, 56
    x = 450 - w / 2
    label = (
        f"RECAP {text.fill(text.year)} · "
        f"{index + 1:02d} / {SLIDE_COUNT:02d}"
    )
    return (
        f'  <g class="in"{_anim("rc-drop", 0.5, 0.1)}>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h / 2}" '
        f'fill="{PAPER}" stroke="{FOREST}" stroke-width="2" />'
        + _image_centered(icons_dir / "mwg_logo.png", 450, y + h / 2, 150)
        + _text(450, y + h + 44, label, 20, MUTED, 600, "middle",
                ' letter-spacing="4"')
        + "</g>"
    )


def _background(color: str) -> list[str]:
    return [f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
            f'fill="{color}" />']


def _centered(y: float, value: str, size: float, color: str, delay: float,
              weight: int = 900, tracking: float = -0.015) -> str:
    return (
        f'  <g class="in"{_anim("rc-rise", 0.6, delay)}>'
        + _text(450, y, value, size, color, weight, "middle",
                f' letter-spacing="{tracking * size:.2f}"')
        + "</g>"
    )


def _bottom_garden(fill: str, delay: float) -> list[str]:
    """Ferns and eucalyptus rising from the bottom edge."""
    return [
        _sprig(110, 1640, 380, 28, 7, delay, fill, bend=-1.0),
        _sprig(300, 1640, 260, 8, 5, delay + 0.2, fill, "round", 1.0, 40),
        _sprig(620, 1640, 250, -10, 5, delay + 0.3, fill, "round", -1.0,
               40),
        _sprig(800, 1640, 390, -28, 7, delay + 0.1, fill, bend=1.0),
        _flower(210, 1395, 20, BUTTER, delay + 1.0),
        _berries(700, 1405, delay + 1.1),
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
    """Slide 1: cream paper framed by sprigs, the title, the year and an
    outlined start pill."""
    body = _background(CREAM)
    body += [
        _sprig(-10, 470, 340, 32, 7, 0.2, PAPER, bend=-1.0),
        _sprig(910, 470, 340, -32, 7, 0.3, PAPER, bend=1.0),
        _sprig(-10, 1420, 330, 42, 6, 0.4, PAPER, "round", 1.0, 42),
        _sprig(910, 1440, 360, -44, 7, 0.5, PAPER, bend=-1.0),
        _flower(205, 300, 18, BUTTER, 1.3),
        _berries(705, 300, 1.4),
        _flower(745, 1215, 20, TERRA, 1.5, BUTTER),
        _header(icons_dir, text, 0),
    ]
    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.black, 86, TEXT_W - 40) for line in lines)
    for i, line in enumerate(lines):
        body.append(_centered(600 + i * size * 1.08, line, size, FOREST,
                              0.4 + i * 0.12))
    title_end = 600 + (len(lines) - 1) * size * 1.08
    body.append(_divider(450, title_end + 66, 360, 0.8))
    year = text.fill(text.year)
    year_px = _fit(year, fonts.black, 270, TEXT_W, -0.03)
    year_base = title_end + 110 + 0.72 * year_px
    body.append(_centered(year_base, year, year_px, FOREST, 0.9,
                          tracking=-0.03))

    label = text.fill(text.cover_ribbon)
    label_w = _text_width(label, fonts.semibold, 30, 4)
    h = 88
    w = label_w + 36 + 30 + 34 + 34
    x, y = 450 - w / 2, year_base + 90
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.6, 1.4)}>'
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" '
        f'rx="{h / 2}" fill="{PAPER}" stroke="{FOREST}" stroke-width="2.5" />'
        + _text(x + 36, y + h / 2 + 11, label, 30, FOREST, 600,
                extra=' letter-spacing="4"')
        + f'<path d="M{x + w - 66:.1f} {y + h / 2:.1f} h30 m-10 -10 l10 10 '
        f'l-10 10" fill="none" stroke="{FOREST}" stroke-width="2.6" '
        'stroke-linecap="round" stroke-linejoin="round" />'
        "</g>"
    )
    return _svg(width, height, body, css=_css(fonts, (600, 900)))


# ------------------------------------------------------------- image_2


def _amount_card(y: float, glyph: str, label: str, value: str, color: str,
                 fonts: PosterFonts, delay: float) -> str:
    x, w, h = 90, 720, 160
    cy = y + h / 2
    value_px = _fit(value, fonts.black, 62, w - 190, -0.02)
    return (
        f'  <g class="in"{_anim("rc-rise", 0.6, delay)}>'
        f'<rect x="{x}" y="{y:.1f}" width="{w}" height="{h}" rx="40" '
        f'fill="{PAPER}" stroke="{FOREST}" stroke-width="2" />'
        f'<circle cx="{x + 78}" cy="{cy:.1f}" r="44" fill="{SAGE}" '
        f'stroke="{FOREST}" stroke-width="2" />'
        + _text(x + 78, cy + 14, glyph, 40, FOREST, anchor="middle")
        + _text(x + 146, cy - 22, label, 22, MUTED, 600,
                extra=' letter-spacing="3"')
        + _text(x + 144, cy + 44, value, value_px, color,
                extra=f' letter-spacing="{-0.02 * value_px:.2f}"')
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
    """Slide 2: sage paper, the order count big in forest green, savings
    and total spend on cream cards, a garden along the bottom."""
    body = _background(SAGE)
    body += [
        _sprig(-10, 360, 240, 48, 5, 0.2, LEAF_ON_SAGE, bend=-1.0),
        _sprig(910, 360, 240, -48, 5, 0.3, LEAF_ON_SAGE, "round", 1.0, 40),
        _header(icons_dir, text, 1),
    ]
    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    count = format_count(data.order_count)
    count_px = _fit(count, fonts.black, 250, TEXT_W, -0.04)
    count_base = 300 + 40 + 0.74 * count_px
    body += [
        _centered(305, title, _fit(title, fonts.semibold, 44, TEXT_W),
                  FOREST, 0.3, 600, 0),
        f'  <g class="in"{_anim("rc-pop", 0.7, 0.5)}>'
        + _text(450, count_base, count, count_px, FOREST, anchor="middle",
                extra=f' letter-spacing="{-0.04 * count_px:.2f}"')
        + "</g>",
        _centered(count_base + 80, subtitle,
                  _fit(subtitle, fonts.black, 50, TEXT_W), FOREST, 0.75),
    ]
    cards_top = count_base + 140
    body.append(_amount_card(cards_top, "%", text.fill(text.savings_label),
                             format_money(data.savings), FOREST, fonts,
                             1.0))
    body.append(_amount_card(cards_top + 190, "đ",
                             text.fill(text.spend_label),
                             format_money(data.total_spend), TERRA, fonts,
                             1.2))
    body += _bottom_garden(LEAF_ON_SAGE, 1.3)
    return _svg(width, height, body, css=_css(fonts, (600, 900)))


# ------------------------------------------------------------- image_3


def _flower_check(cx: float, cy: float, delay: float) -> str:
    """Butter disc with a forest check, the "visited" mark."""
    return (
        f'  <g transform="translate({cx} {cy})"><g class="in"'
        f'{_anim("rc-pop", 0.45, delay)}>'
        f'<circle r="24" fill="{BUTTER}" stroke="{FOREST}" '
        'stroke-width="2" />'
        f'<path d="M-10 1 l7 7 l13 -14" fill="none" stroke="{FOREST}" '
        'stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round" />'
        "</g></g>"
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
    """Slide 3: cream paper, "n/6 chuỗi MWG" and the 6 chain logos on oval
    cards; visited ones outlined in green with a flower check."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    body = _background(CREAM)
    body.append(_header(icons_dir, text, 2))
    lines = text.lines(text.network_title)[:2]
    size = min(_fit(line, fonts.black, 62, TEXT_W) for line in lines)
    for i, line in enumerate(lines):
        body.append(_centered(272 + i * size * 1.12, line, size, FOREST,
                              0.25 + i * 0.1))

    count = f"{len(visited_set)}/{len(CHAINS)}"
    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    count_px, unit_px = 104, 38
    count_w = _text_width(count, fonts.black, count_px, -3)
    unit_w = _text_width(unit, fonts.semibold, unit_px) if unit else 0
    left = 450 - (count_w + (20 + unit_w if unit else 0)) / 2
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.6, 0.5)}>'
        + _text(left, 478, count, count_px, TERRA,
                extra=' letter-spacing="-3"')
        + (_text(left + count_w + 20, 470, unit, unit_px, FOREST, 600)
           if unit else "")
        + "</g>"
    )
    body.append(_divider(450, 522, 420, 0.7))

    checks = []
    for i, chain in enumerate(CHAINS):
        lit = chain in visited_set
        x, y = CARD_X[i % 2], CARD_Y[i // 2]
        logo = brands_dir / f"{chain}.png"
        ratio = _image_ratio(str(logo))
        logo_w = min(CARD_W - 110, (CARD_H - 80) / ratio)
        state = "lit" if lit else "dim"
        if lit:
            card = (
                f'<rect x="{x}" y="{y}" width="{CARD_W}" height="{CARD_H}" '
                f'rx="{CARD_H / 2}" fill="{PAPER}" stroke="{FOREST}" '
                'stroke-width="2.5" />'
                + _image_centered(logo, x + CARD_W / 2, y + CARD_H / 2,
                                  logo_w)
            )
            checks.append(_flower_check(x + CARD_W - 40, y + 26,
                                        1.3 + i * 0.12))
        else:
            card = (
                f'<rect x="{x + 1}" y="{y + 1}" width="{CARD_W - 2}" '
                f'height="{CARD_H - 2}" rx="{CARD_H / 2 - 1}" fill="none" '
                f'stroke="{MUTED}" stroke-width="2" '
                'stroke-dasharray="8 8" />'
                + _image_centered(logo, x + CARD_W / 2, y + CARD_H / 2,
                                  logo_w,
                                  ' filter="url(#grey)" opacity="0.35"')
            )
        body.append(
            f'  <g class="in station {state}-{chain}"'
            f'{_anim("rc-rise", 0.55, 0.8 + i * 0.1)}>{card}</g>'
        )
    body += checks
    body += [
        _sprig(120, 1640, 340, 26, 6, 1.4, PAPER, bend=-1.0),
        _sprig(450, 1640, 250, 0, 5, 1.5, PAPER, "round", 1.0, 40),
        _sprig(780, 1640, 340, -26, 6, 1.6, PAPER, bend=1.0),
        _flower(300, 1400, 18, BUTTER, 2.2),
        _flower(610, 1385, 16, TERRA, 2.3, BUTTER),
    ]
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
    """Slide 4: sage paper, the chain's logo under a cream arch between
    two laurel sprigs, the "#1" badge, its name and the order count."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    body = _background(SAGE)
    body.append(_header(icons_dir, text, 3))
    lines = _wrap(text.fill(text.top_chain_title), fonts.black, 54,
                  TEXT_W)[:2]
    for i, line in enumerate(lines):
        body.append(_centered(268 + i * 64, line, 54, FOREST,
                              0.25 + i * 0.1))

    # laurels behind the arch
    body += [
        _sprig(240, 1000, 420, -16, 8, 0.5, LEAF_ON_SAGE, bend=-1.4,
               leaf_size=50),
        _sprig(660, 1000, 420, 16, 8, 0.55, LEAF_ON_SAGE, bend=1.4,
               leaf_size=50),
    ]
    x0, x1, top, bottom = 220, 680, 450, 960
    r = (x1 - x0) / 2
    arch = (
        f"M{x0} {bottom} V{top + r} A{r} {r} 0 0 1 {x1} {top + r} "
        f"V{bottom} Z"
    )
    inner = (
        f"M{x0 + 16} {bottom - 16} V{top + r} A{r - 16} {r - 16} 0 0 1 "
        f"{x1 - 16} {top + r} V{bottom - 16} Z"
    )
    logo = brands_dir / f"{chain}.png"
    ratio = _image_ratio(str(logo))
    logo_w = min(x1 - x0 - 100, 150 / ratio)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.7, 0.7)}>'
        f'<path d="{arch}" fill="{PAPER}" stroke="{FOREST}" '
        'stroke-width="2.5" />'
        f'<path d="{inner}" fill="none" stroke="rgba(35,65,51,0.35)" '
        'stroke-width="1.5" />'
        + _image_centered(logo, 450, top + r + 70, logo_w)
        + "</g>"
    )
    body.append(
        f'  <g transform="translate(450 {top})"><g class="in"'
        f'{_anim("rc-pop", 0.55, 1.1)}>'
        f'<circle r="58" fill="{TERRA}" stroke="{FOREST}" '
        'stroke-width="2.5" />'
        f'<circle r="48" fill="none" stroke="{PAPER}" stroke-width="1.5" />'
        + _text(0, 17, "#1", 48, PAPER, anchor="middle",
                extra=' letter-spacing="-1"')
        + "</g></g>"
    )
    name_px = _fit(chain_label, fonts.black, 84, TEXT_W, -0.02)
    body.append(_centered(1080, chain_label, name_px, FOREST, 1.3,
                          tracking=-0.02))
    label = text.fill(text.top_chain_orders, orders=orders)
    pill_px = _fit(label, fonts.black, 42, 640)
    pill_w = _text_width(label, fonts.black, pill_px) + 96
    pill_h = 90
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.55, 1.55)}>'
        f'<rect x="{450 - pill_w / 2:.1f}" y="1122" width="{pill_w:.1f}" '
        f'height="{pill_h}" rx="{pill_h / 2}" fill="{BUTTER}" '
        f'stroke="{FOREST}" stroke-width="2.5" />'
        + _text(450, 1122 + pill_h / 2 + 15, label, pill_px, FOREST,
                anchor="middle")
        + "</g>"
    )
    body += [
        _sprig(90, 1650, 300, 30, 6, 1.6, LEAF_ON_SAGE, bend=-1.0),
        _sprig(810, 1650, 300, -30, 6, 1.7, LEAF_ON_SAGE, "round", 1.0,
               40),
        _flower(250, 1440, 18, BUTTER, 2.2),
        _berries(660, 1440, 2.3),
    ]
    return _svg(width, height, body, css=_css(fonts, (600, 900)))


# ------------------------------------------------------------- image_5


_MAI_BRANCH = (
    ("M940 170 C820 230 700 300 600 380 C520 445 430 500 320 540", 4.0),
    ("M700 300 C690 240 660 205 615 185", 3.0),
    ("M600 380 C620 450 610 520 575 585", 3.0),
    ("M455 480 C410 430 380 395 350 340", 3.0),
)
_MAI_FLOWERS = (
    (815, 238, 26), (640, 345, 30), (615, 185, 22), (500, 455, 26),
    (575, 585, 26), (350, 340, 22), (320, 540, 28), (755, 270, 16),
    (590, 500, 18), (400, 505, 16),
)


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 5: an apricot blossom branch in line art with butter petals,
    the greeting, the new year in terracotta and the MWG pill."""
    body = _background(CREAM)
    body.append(_header(icons_dir, text, 4))
    body.append('  <g transform="translate(0 70)">')
    for i, (d, stroke) in enumerate(_MAI_BRANCH):
        body.append(
            f'  <path d="{d}" fill="none" stroke="{FOREST}" '
            f'stroke-width="{stroke:g}" stroke-linecap="round" '
            'pathLength="100" stroke-dasharray="100" '
            'stroke-dashoffset="100"'
            f'{_anim("rc-draw", 1.0, 0.3 + i * 0.25, "ease-out")} />'
        )
    for i, (x, y, r) in enumerate(_MAI_FLOWERS):
        body.append(_flower(x, y, r, BUTTER, 1.0 + i * 0.1))
    for i, (x, y) in enumerate(((870, 205), (668, 220), (530, 610),
                                (300, 395))):
        a = math.radians(i * 70)
        body.append(
            f'  <g class="in"{_anim("rc-pop", 0.4, 1.9 + i * 0.1)}>'
            f'<circle cx="{x}" cy="{y}" r="7" fill="{TERRA}" '
            f'stroke="{FOREST}" stroke-width="1.6" />'
            f'<path d="M{x} {y} l{8 * math.cos(a):.1f} '
            f'{8 * math.sin(a):.1f}" stroke="{FOREST}" stroke-width="1.6" />'
            "</g>"
        )
    body.append("  </g>")

    title = text.fill(text.outro_title)
    year = text.fill(text.next_year)
    wish = text.fill(text.outro_wish)
    title_px = _fit(title, fonts.black, 76, TEXT_W, -0.02)
    year_px = _fit(year, fonts.black, 250, TEXT_W, -0.03)
    wish_px = _fit(wish, fonts.semibold, 34, TEXT_W + 40, min_size=26)
    body += [
        _centered(880, title, title_px, FOREST, 1.2, tracking=-0.02),
        _divider(450, 930, 360, 1.4),
        _centered(970 + 0.72 * year_px, year, year_px, TERRA, 1.5,
                  tracking=-0.03),
        _centered(970 + 0.72 * year_px + 80, wish, wish_px, FOREST, 1.8,
                  600, 0),
    ]
    pw, ph = 220, 72
    py = 970 + 0.72 * year_px + 140
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 2.0)}>'
        f'<rect x="{450 - pw / 2}" y="{py:.1f}" width="{pw}" height="{ph}" '
        f'rx="{ph / 2}" fill="{PAPER}" stroke="{FOREST}" stroke-width="2" />'
        + _image_centered(icons_dir / "mwg_logo.png", 450, py + ph / 2, 156)
        + "</g>"
    )
    body += [
        _sprig(80, 1660, 260, 34, 5, 2.0, PAPER, bend=-1.0),
        _sprig(820, 1660, 260, -34, 5, 2.1, PAPER, "round", 1.0, 40),
    ]
    return _svg(width, height, body, css=_css(fonts, (600, 900)))
