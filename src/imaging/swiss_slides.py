# The 5 recap slides in a Swiss editorial / magazine style: off-white
# paper, black ink and a single red accent, a strict grid of 2px hairline
# rules, small section numbers and tracked uppercase labels, huge tightly
# tracked numerals, left-aligned asymmetric layouts and a lot of negative
# space. No 3D artwork, no gradients.
#   image_1  cover: red disc, "Cùng MWG nhìn lại", the year set huge
#   image_2  the order count as a giant numeral, savings and total spend in
#            a ruled table
#   image_3  (inverted, ink) "n/6" in red and a ruled index of the 6 chains,
#            visited ones marked with a red dot
#   image_4  a giant red "#1", the chain's logo, name and order count
#   image_5  a red sun over the greeting and the new year
# Every slide carries the same masthead (MWG — RECAP <year> · 0n / 05) and
# footer (MWG logo, year). Same data, copy (SlideText) and builder
# signatures as wrapped_slides; recap_slides provides the shared helpers.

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
HAIR = "rgba(17,17,17,0.85)"

SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
LEFT, RIGHT = 48, 852
WIDTH = RIGHT - LEFT

# image_3 index rows
ROW_TOP, ROW_H = 790, 108

_EXTRA_CSS = """
  @keyframes sw-rule { from { transform: scaleX(0); } to { transform: none; } }
  @keyframes sw-drop {
    from { transform: scale(0); } to { transform: none; }
  }
"""


# ------------------------------------------------------------------ helpers


def _css(fonts: PosterFonts, weights: tuple[int, ...]) -> str:
    return _font_face_css(fonts, weights) + _EXTRA_CSS


def _rule(x0: float, x1: float, y: float, color: str, delay: float,
          width: float = 2) -> str:
    """Hairline that draws itself left to right."""
    return (
        f'  <rect class="left" x="{x0:g}" y="{y - width / 2:g}" '
        f'width="{x1 - x0:g}" height="{width:g}" fill="{color}"'
        f'{_anim("sw-rule", 0.7, delay, "cubic-bezier(.6,0,.2,1)")} />'
    )


def _label(x: float, y: float, value: str, color: str, anchor: str = "start",
           size: float = 20) -> str:
    """Tiny tracked uppercase label."""
    return _text(x, y, value.upper(), size, color, 600, anchor,
                 ' letter-spacing="4"')


def _rise(content: str, delay: float, duration: float = 0.55) -> str:
    return f'  <g class="in"{_anim("rc-rise", duration, delay)}>{content}</g>'


def _chrome(index: int, icons_dir: Path, text: SlideText,
            dark: bool = False) -> list[str]:
    """Masthead (label, section number, rule) and footer (rule, MWG logo,
    year)."""
    ink = PAPER if dark else INK
    year = text.fill(text.year)
    return [
        f'  <g{_anim("rc-fade", 0.5, 0.05, "linear")}>'
        + _label(LEFT, 86, f"MWG — Recap {year}", ink)
        + _label(RIGHT, 86, f"{index + 1:02d} / {SLIDE_COUNT:02d}", ink,
                 "end")
        + "</g>",
        _rule(LEFT, RIGHT, 112, ink, 0.1),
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
    """Slide 1: a red disc top right, the title and the year set huge."""
    body = _paper()
    body += _chrome(0, icons_dir, text)
    body.append(
        '  <g class="in"'
        f'{_anim("sw-drop", 0.9, 0.25, "cubic-bezier(.2,.8,.2,1)")}>'
        f'<circle cx="676" cy="400" r="176" fill="{RED}" /></g>'
    )
    body += [
        _rise(_text(LEFT, 262, "01", 120, INK, extra=_tight(120, -0.04)),
              0.2),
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
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.7, 0.9)}>'
        + _text(LEFT - 14, year_base, year, year_px, INK,
                extra=_tight(year_px, -0.06))
        + "</g>"
    )
    body.append(_rule(LEFT, RIGHT, year_base + 70, INK, 1.2))

    # Start line: label and a red arrow
    label = text.fill(text.cover_ribbon)
    label_w = _text_width(label, fonts.semibold, 30, 5)
    y = year_base + 140
    body.append(_rise(
        _text(LEFT, y, label, 30, INK, 600, extra=' letter-spacing="5"')
        + f'<path d="M{LEFT + label_w + 28:.1f} {y - 10} h70 m-18 -16 '
        f'l18 16 l-18 16" fill="none" stroke="{RED}" stroke-width="5" '
        'stroke-linecap="square" />',
        1.4,
    ))
    return _svg(width, height, body, css=_css(fonts, (600, 900)))


# ------------------------------------------------------------- image_2


def _table_row(y: float, label: str, value: str, color: str,
               fonts: PosterFonts, delay: float) -> str:
    value_px = _fit(value, fonts.black, 84, WIDTH - 40, -0.03)
    return _rise(
        f'<rect x="{LEFT}" y="{y - 34}" width="18" height="18" '
        f'fill="{color}" />'
        + _label(LEFT + 32, y - 18, label, INK, size=22)
        + _text(RIGHT + 4, y + 86, value, value_px, color, anchor="end",
                extra=_tight(value_px, -0.03)),
        delay,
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
    """Slide 2: the order count as a giant numeral, then savings and total
    spend in a ruled table."""
    body = _paper()
    body += _chrome(1, icons_dir, text)
    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    count = format_count(data.order_count)
    count_px = _fit(count, fonts.black, 440, WIDTH + 20, -0.06)
    count_base = 250 + 0.74 * count_px
    body += [
        _rise(_text(LEFT, 220, title, _fit(title, fonts.semibold, 48, 600),
                    INK, 600), 0.25),
        f'  <g class="in"{_anim("rc-pop", 0.7, 0.45)}>'
        + _text(LEFT - 12, count_base, count, count_px, INK,
                extra=_tight(count_px, -0.06))
        + "</g>",
        _rise(_text(LEFT, count_base + 86, subtitle,
                    _fit(subtitle, fonts.black, 60, WIDTH), RED,
                    extra=_tight(60, -0.02)), 0.75),
    ]
    top = max(980, count_base + 200)
    body += [
        _rule(LEFT, RIGHT, top, INK, 1.0),
        _table_row(top + 70, text.fill(text.savings_label),
                   format_money(data.savings), RED, fonts, 1.15),
        _rule(LEFT, RIGHT, top + 200, HAIR, 1.3),
        _table_row(top + 270, text.fill(text.spend_label),
                   format_money(data.total_spend), INK, fonts, 1.45),
    ]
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
    """Slide 3 (inverted): "n/6" in red and a ruled index of the chains;
    a red dot marks each one the customer bought at."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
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
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.7, 0.5)}>'
        + _text(LEFT - 10, 650, count, count_px, RED,
                extra=_tight(count_px, -0.06))
        + "</g>"
    )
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
        logo = brands_dir / f"{chain}.png"
        ratio = _image_ratio(str(logo))
        logo_w = min(250, 62 / ratio)
        state = "lit" if lit else "dim"
        mark = (
            f'<circle cx="{RIGHT - 22}" cy="{y + ROW_H / 2}" r="18" '
            f'fill="{RED}" />'
            if lit else
            f'<circle cx="{RIGHT - 22}" cy="{y + ROW_H / 2}" r="17" '
            'fill="none" stroke="rgba(244,241,234,0.35)" stroke-width="2" />'
        )
        logo_attr = "" if lit else ' filter="url(#grey)" opacity="0.3"'
        body.append(
            f'  <g class="in station {state}-{chain}"'
            f'{_anim("rc-fade", 0.4, 0.9 + i * 0.1, "linear")}>'
            + _label(LEFT, y + ROW_H / 2 + 8, f"{i + 1:02d}",
                     PAPER if lit else "rgba(244,241,234,0.35)", size=22)
            + _image_centered(logo, LEFT + 110 + logo_w / 2, y + ROW_H / 2,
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
    """Slide 4: a giant red "#1", then the chain's logo, name and the
    order count."""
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
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.8, 0.5)}>'
        + _text(LEFT - 20, 760, "#1", 460, RED, extra=_tight(460, -0.06))
        + "</g>"
    )
    body.append(_rule(LEFT, RIGHT, 860, INK, 0.9))
    logo = brands_dir / f"{chain}.png"
    ratio = _image_ratio(str(logo))
    logo_w = min(WIDTH * 0.6, 120 / ratio)
    logo_h = logo_w * ratio
    body.append(
        f'  <g class="in"{_anim("rc-fade", 0.5, 1.1, "linear")}>'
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
    """Slide 5: a big red sun cut by a rule, the greeting, the new year
    set huge and the wish."""
    body = _paper()
    body += _chrome(4, icons_dir, text)
    body += [
        '  <clipPath id="horizon"><rect x="0" y="0" width="900" '
        'height="720" /></clipPath>',
        '  <g clip-path="url(#horizon)">'
        '<g class="in"'
        f'{_anim("rc-rise", 1.2, 0.3, "cubic-bezier(.2,.8,.2,1)")}>'
        f'<circle cx="560" cy="720" r="300" fill="{RED}" /></g></g>',
        _rule(LEFT, RIGHT, 720, INK, 0.2, 3),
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
        f'  <g class="in"{_anim("rc-pop", 0.7, 1.0)}>'
        + _text(LEFT - 14, year_base, year, year_px, INK,
                extra=_tight(year_px, -0.06))
        + "</g>"
    )
    body.append(_rule(LEFT, RIGHT, year_base + 64, HAIR, 1.3))
    wish = text.fill(text.outro_wish)
    wish_px = _fit(wish, fonts.semibold, 34, WIDTH, min_size=24)
    body.append(_rise(_text(LEFT, year_base + 130, wish, wish_px, INK, 600),
                      1.5))
    return _svg(width, height, body, css=_css(fonts, (600, 900)))
