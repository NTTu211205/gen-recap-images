# The 5 recap slides as kinetic typography posters: type only, two colours
# per slide, giant words edge to edge, solid / outlined alternation and
# marquee bands scrolling in opposite directions. No illustrations.
#   image_1  black + orange: "Cùng MWG nhìn lại", the year as the hero, a
#            "BẮT ĐẦU NÀO" line with a growing bar
#   image_2  cream + black: the order count as the hero, savings (solid) and
#            total spend (outlined)
#   image_3  orange + black: "n/6" as the hero and one band per chain, the
#            visited ones solid with a check
#   image_4  black + cream: a giant "#1", the logo on a band, the chain name
#            and the order count
#   image_5  red + cream: the greeting, the new year as the hero, the wish
# Every slide has a solid top band with the MWG logo and "RECAP <year> ·
# 0n/05". Same data, copy (SlideText) and builder signatures as
# wrapped_slides; recap_slides provides the shared helpers.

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

BLACK = "#0a0a0a"
ORANGE = "#ff5a1f"
CREAM = "#f4efe6"
RED = "#e11d2e"

SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
MARGIN = 48
EDGE = 24  # hero numbers run this close to the canvas edge
FULL_W = CANVAS_W - 2 * EDGE
TEXT_W = CANVAS_W - 2 * MARGIN

# image_3 chain bands
ROW_TOP, ROW_H, ROW_GAP = 912, 80, 14

_EXTRA_CSS = """
  @keyframes kn-mq-l {
    from { transform: translateX(0); }
    to { transform: translateX(calc(-1 * var(--p))); }
  }
  @keyframes kn-mq-r {
    from { transform: translateX(calc(-1 * var(--p))); }
    to { transform: translateX(0); }
  }
  @keyframes kn-count {
    0% { opacity: 0; transform: scale(1.35); }
    70% { opacity: 1; transform: scale(0.97); }
    100% { opacity: 1; transform: scale(1); }
  }
  @keyframes kn-slide {
    from { opacity: 0; transform: translateX(-90px); }
    to { opacity: 1; transform: none; }
  }
  @keyframes kn-grow { from { transform: scaleX(0); } to { transform: none; } }
  @keyframes kn-nudge {
    0%, 100% { transform: translateX(0); }
    50% { transform: translateX(10px); }
  }
"""


# ------------------------------------------------------------------ helpers


def _css(fonts: PosterFonts) -> str:
    return _font_face_css(fonts, (600, 900)) + _EXTRA_CSS


def _bg(color: str) -> str:
    return f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" fill="{color}" />'


def _band(index: int, band: str, ink: str, icons_dir: Path,
          text: SlideText) -> str:
    """Solid top band: the MWG logo on a black chip and the slide label."""
    y, h = 40, 76
    label = (
        f"RECAP {text.fill(text.year)} · {index + 1:02d}/{SLIDE_COUNT:02d}"
    )
    return (
        f'  <g{_anim("rc-fade", 0.4, 0.05, "linear")}>'
        f'<rect x="0" y="{y}" width="{CANVAS_W}" height="{h}" fill="{band}" />'
        f'<rect x="{MARGIN - 12}" y="{y + 10}" width="164" height="{h - 20}" '
        f'rx="10" fill="{BLACK}" />'
        + _image_centered(icons_dir / "mwg_logo.png", MARGIN + 70,
                          y + h / 2, 132)
        + _text(CANVAS_W - MARGIN, y + h / 2 + 9, label, 24, ink, 600,
                "end", ' letter-spacing="3"')
        + "</g>"
    )


def _word(x: float, y: float, value: str, size: float, color: str,
          outline: bool = False, anchor: str = "start",
          tracking: float = -0.035) -> str:
    """Display word, solid or outlined, with tight tracking."""
    paint = (
        f' letter-spacing="{tracking * size:.2f}"'
        + (f' style="fill: none; stroke: {color}; stroke-width: 3px;"'
           if outline else "")
    )
    return _text(x, y, value, size, color, anchor=anchor, extra=paint)


def _marquee(y: float, h: float, label: str, size: float, band: str | None,
             ink: str, fonts: PosterFonts, direction: str = "l",
             outline: bool = False, speed: float = 90) -> str:
    """Band of `label` repeated with a dot between copies, scrolling."""
    tracking = -0.02 * size
    gap = 0.45 * size
    label_w = _text_width(label, fonts.black, size, tracking)
    period = label_w + 2 * gap
    copies = int((CANVAS_W + period) // period) + 2
    base = y + h / 2 + 0.36 * size
    items = []
    for i in range(copies):
        x = i * period
        items.append(
            _word(x, base, label, size, ink, outline, tracking=-0.02)
            + f'<circle cx="{x + label_w + gap:.1f}" cy="{y + h / 2:.1f}" '
            f'r="{size * 0.09:.1f}" fill="{ink}" />'
        )
    band_rect = (
        f'<rect x="0" y="{y}" width="{CANVAS_W}" height="{h}" '
        f'fill="{band}" />' if band else ""
    )
    return (
        f'  <g{_anim("rc-fade", 0.5, 0.2, "linear")}>{band_rect}'
        f'<g style="--p: {period:.1f}px; animation: kn-mq-{direction} '
        f'{period / speed:.2f}s linear 0s infinite both;">'
        + "".join(items) + "</g></g>"
    )


def _hero(x: float, baseline: float, value: str, size: float, color: str,
          delay: float, anchor: str = "start", outline: bool = False) -> str:
    return (
        f'  <g class="in"{_anim("kn-count", 0.7, delay)}>'
        + _word(x, baseline, value, size, color, outline, anchor, -0.05)
        + "</g>"
    )


def _rise(content: str, delay: float, name: str = "rc-rise") -> str:
    return f'  <g class="in"{_anim(name, 0.55, delay)}>{content}</g>'


def _arrow(x: float, y: float, length: float, color: str,
           width: float = 9) -> str:
    return (
        f'<path d="M{x:.1f} {y:.1f} h{length:.1f} m-22 -20 l22 20 l-22 20" '
        f'fill="none" stroke="{color}" stroke-width="{width:g}" '
        'stroke-linecap="square" stroke-linejoin="miter" />'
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
    """Slide 1: black and orange. An outlined title marquee, the title,
    the year as the hero, a solid marquee and the start line."""
    body = [_bg(BLACK), _band(0, ORANGE, BLACK, icons_dir, text)]
    lines = text.lines(text.cover_title)[:2]
    year = text.fill(text.year)
    body.append(_marquee(150, 130, " ".join(lines).upper(), 104, None,
                         ORANGE, fonts, "l", outline=True))
    size = min(_fit(line, fonts.black, 136, TEXT_W, -0.035)
               for line in lines)
    for i, line in enumerate(lines):
        body.append(_rise(
            _word(MARGIN - 4, 420 + i * size * 0.98, line, size, ORANGE),
            0.3 + i * 0.12, "kn-slide",
        ))
    year_px = _fit(year, fonts.black, 470, FULL_W, -0.05)
    year_base = 420 + size * 0.98 * (len(lines) - 1) + 40 + 0.74 * year_px
    body.append(_hero(EDGE - 6, year_base, year, year_px, ORANGE, 0.6))
    body.append(_marquee(year_base + 70, 104, f"MWG RECAP {year}", 64,
                         ORANGE, BLACK, fonts, "r"))

    body.append(_marquee(year_base + 220, 200, year, 190, None, ORANGE,
                         fonts, "l", outline=True, speed=70))

    # Start line with a growing bar and a nudging arrow
    label = text.fill(text.cover_ribbon)
    label_px = _fit(label, fonts.black, 72, TEXT_W - 150, -0.02)
    label_w = _text_width(label, fonts.black, label_px, -0.02 * label_px)
    ly = 1430
    body.append(_rise(
        _word(MARGIN, ly, label, label_px, ORANGE, tracking=-0.02)
        + f'<g{_loop("kn-nudge", 1.2, 1.8)}>'
        + _arrow(MARGIN + label_w + 30, ly - 0.36 * label_px, 90, ORANGE)
        + "</g>",
        1.1,
    ))
    body.append(
        f'  <rect class="left" x="{MARGIN}" y="{ly + 34}" '
        f'width="{TEXT_W}" height="10" fill="{ORANGE}"'
        f'{_anim("kn-grow", 0.9, 1.3)} />'
    )
    body.append(
        f'  <g transform="rotate(-90 {CANVAS_W - 22} 1160)">'
        + _text(CANVAS_W - 22, 1160, f"{year} · {year} · {year}", 20,
                ORANGE, 600, "middle", ' letter-spacing="6"')
        + "</g>"
    )
    return _svg(width, height, body, css=_css(fonts))


# ------------------------------------------------------------- image_2


def build_spending_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    data: SpendingData,
    text: SlideText = SlideText(),
) -> str:
    """Slide 2: cream and black. The order count as the hero, a marquee,
    savings solid and total spend outlined."""
    body = [_bg(CREAM), _band(1, BLACK, CREAM, icons_dir, text)]
    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    count = format_count(data.order_count)
    title_px = _fit(title, fonts.black, 76, TEXT_W, -0.035)
    body.append(_rise(_word(MARGIN, 250, title, title_px, BLACK), 0.25,
                      "kn-slide"))
    count_px = _fit(count, fonts.black, 560, FULL_W, -0.05)
    count_base = 290 + 0.74 * count_px
    body.append(_hero(EDGE - 8, count_base, count, count_px, BLACK, 0.45))
    body.append(_rise(
        _word(MARGIN, count_base + 96,
              subtitle, _fit(subtitle, fonts.black, 68, TEXT_W, -0.035),
              BLACK),
        0.7, "kn-slide",
    ))
    savings_label = text.fill(text.savings_label)
    spend_label = text.fill(text.spend_label)
    body.append(_marquee(count_base + 140, 96,
                         f"{savings_label}  {spend_label}".upper(), 52,
                         BLACK, CREAM, fonts, "l"))
    rows = (
        (savings_label, format_money(data.savings), False),
        (spend_label, format_money(data.total_spend), True),
    )
    top = count_base + 300
    for i, (label, value, outline) in enumerate(rows):
        y = top + i * 230
        value_px = _fit(value, fonts.black, 116, TEXT_W, -0.035)
        body.append(_rise(
            _text(MARGIN, y, label, 28, BLACK, 600,
                  extra=' letter-spacing="5"')
            + _word(MARGIN - 4, y + 18 + 0.74 * value_px, value, value_px,
                    BLACK, outline),
            1.0 + i * 0.2, "kn-slide",
        ))
        if i == 0:
            body.append(
                f'  <rect class="left" x="{MARGIN}" '
                f'y="{y + 52 + 0.74 * value_px:.1f}" width="{TEXT_W}" '
                f'height="4" fill="{BLACK}"{_anim("kn-grow", 0.7, 1.2)} />'
            )
    body.append(_marquee(1440, 110, subtitle.upper(), 76, None, BLACK,
                         fonts, "r", outline=True))
    return _svg(width, height, body, css=_css(fonts))


# ------------------------------------------------------------- image_3


def _check(x: float, y: float, color: str) -> str:
    return (
        f'<path class="kn-check" d="M{x - 16} {y} l11 11 l22 -24" '
        f'fill="none" stroke="{color}" stroke-width="8" '
        'stroke-linecap="square" stroke-linejoin="miter" />'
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
    """Slide 3: orange and black. "n/6" as the hero and one band per
    chain: visited chains solid black with a check, the rest outlined."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    body = [_bg(ORANGE), _band(2, BLACK, ORANGE, icons_dir, text)]
    lines = text.lines(text.network_title)[:2]
    size = min(_fit(line, fonts.black, 92, TEXT_W, -0.035)
               for line in lines)
    for i, line in enumerate(lines):
        body.append(_rise(
            _word(MARGIN, 236 + i * size * 1.0, line, size, BLACK),
            0.25 + i * 0.1, "kn-slide",
        ))
    count = f"{len(visited_set)}/{len(CHAINS)}"
    count_px = _fit(count, fonts.black, 400, 560, -0.05)
    count_base = 236 + size * (len(lines) - 1) + 80 + 0.74 * count_px
    body.append(_hero(EDGE - 6, count_base, count, count_px, BLACK, 0.5))
    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    if unit:
        count_w = _text_width(count, fonts.black, count_px, -0.05 * count_px)
        unit_px = _fit(unit, fonts.black, 64,
                       CANVAS_W - EDGE - count_w - 30 - MARGIN, -0.035)
        body.append(_rise(
            _word(EDGE + count_w + 30, count_base, unit, unit_px, BLACK),
            0.8, "kn-slide",
        ))

    ordered = [c for c in CHAINS if c in visited_set] + [
        c for c in CHAINS if c not in visited_set
    ]
    for i, chain in enumerate(ordered):
        lit = chain in visited_set
        y = ROW_TOP + i * (ROW_H + ROW_GAP)
        logo = brands_dir / f"{chain}.png"
        ratio = _image_ratio(str(logo))
        logo_w = min(300, (ROW_H - 22) / ratio)
        number = f"{i + 1:02d}"
        if lit:
            row = (
                f'<rect x="{MARGIN}" y="{y}" width="{TEXT_W}" '
                f'height="{ROW_H}" fill="{BLACK}" />'
                + _word(MARGIN + 24, y + ROW_H / 2 + 15, number, 42, ORANGE,
                        tracking=-0.02)
                + _image_centered(logo, MARGIN + 130 + logo_w / 2,
                                  y + ROW_H / 2, logo_w)
                + _check(CANVAS_W - MARGIN - 44, y + ROW_H / 2 + 2, ORANGE)
            )
            state = "lit"
        else:
            row = (
                f'<rect x="{MARGIN + 1.5}" y="{y + 1.5}" '
                f'width="{TEXT_W - 3}" height="{ROW_H - 3}" fill="none" '
                f'stroke="{BLACK}" stroke-width="3" '
                'stroke-dasharray="12 10" />'
                + _word(MARGIN + 24, y + ROW_H / 2 + 15, number, 42, BLACK,
                        outline=True, tracking=-0.02)
                + _image_centered(logo, MARGIN + 130 + logo_w / 2,
                                  y + ROW_H / 2, logo_w,
                                  ' filter="url(#grey)" opacity="0.4"')
                + f'<rect x="{CANVAS_W - MARGIN - 62}" '
                f'y="{y + ROW_H / 2 - 4}" width="36" height="8" '
                f'fill="{BLACK}" />'
            )
            state = "dim"
        body.append(
            f'  <g class="in station {state}-{chain}"'
            f'{_anim("kn-slide", 0.5, 1.0 + i * 0.1)}>{row}</g>'
        )
    defs = (
        '    <filter id="grey"><feColorMatrix type="matrix" values="'
        '.2 .5 .1 0 0  .2 .5 .1 0 0  .2 .5 .1 0 0  0 0 0 1 0" />'
        "</filter>"
    )
    return _svg(width, height, body, defs, _css(fonts))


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
    """Slide 4: black and cream. The title, a giant "#1", the logo on a
    cream band, the chain name, an outlined marquee of the order count and
    the order count solid."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    body = [_bg(BLACK), _band(3, CREAM, BLACK, icons_dir, text)]
    title_lines = _wrap(text.fill(text.top_chain_title), fonts.black, 60,
                        TEXT_W)[:2]
    for i, line in enumerate(title_lines):
        body.append(_rise(_word(MARGIN, 220 + i * 66, line, 60, CREAM),
                          0.25 + i * 0.1, "kn-slide"))
    hash_px = 500
    hash_base = 220 + 66 * (len(title_lines) - 1) + 90 + 0.74 * hash_px
    body.append(_hero(EDGE - 10, hash_base, "#1", hash_px, CREAM, 0.5))
    body.append(_hero(CANVAS_W - EDGE, hash_base, "#1", hash_px * 0.42,
                      CREAM, 0.7, "end", outline=True))

    by, bh = hash_base + 50, 150
    logo = brands_dir / f"{chain}.png"
    ratio = _image_ratio(str(logo))
    logo_w = min(TEXT_W - 120, (bh - 40) / ratio)
    body.append(
        f'  <g{_anim("kn-slide", 0.6, 0.9)}>'
        f'<rect x="0" y="{by:.1f}" width="{CANVAS_W}" height="{bh}" '
        f'fill="{CREAM}" />'
        + _image_centered(logo, CANVAS_W / 2, by + bh / 2, logo_w)
        + "</g>"
    )
    name_px = _fit(chain_label, fonts.black, 120, TEXT_W, -0.035)
    name_base = by + bh + 30 + 0.74 * name_px
    body.append(_rise(_word(MARGIN - 4, name_base, chain_label, name_px,
                            CREAM), 1.15, "kn-slide"))
    label = text.fill(text.top_chain_orders, orders=orders)
    body.append(_marquee(name_base + 40, 120, label, 84, None, CREAM, fonts,
                         "r", outline=True))
    label_px = _fit(label, fonts.black, 96, TEXT_W, -0.035)
    body.append(_rise(_word(MARGIN - 4, name_base + 190 + 0.74 * label_px,
                            label, label_px, CREAM), 1.4))
    body.append(_marquee(1420, 120, chain_label.upper(), 84, CREAM, BLACK,
                         fonts, "l"))
    return _svg(width, height, body, css=_css(fonts))


# ------------------------------------------------------------- image_5


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 5: red and cream. An outlined greeting marquee, the greeting,
    the new year as the hero, the wish and a year marquee."""
    body = [_bg(RED), _band(4, CREAM, RED, icons_dir, text)]
    title = text.fill(text.outro_title)
    year = text.fill(text.next_year)
    wish = text.fill(text.outro_wish)
    body.append(_marquee(150, 130, title.upper(), 96, None, CREAM, fonts,
                         "l", outline=True))
    title_px = _fit(title, fonts.black, 110, TEXT_W, -0.035)
    body.append(_rise(_word(MARGIN - 2, 400, title, title_px, CREAM), 0.3,
                      "kn-slide"))
    year_px = _fit(year, fonts.black, 480, FULL_W, -0.05)
    year_base = 440 + 0.74 * year_px
    body.append(_hero(EDGE - 6, year_base, year, year_px, CREAM, 0.55))
    wish_px = _fit(wish, fonts.semibold, 40, TEXT_W, min_size=26)
    body.append(_rise(_text(MARGIN, year_base + 92, wish, wish_px, CREAM,
                            600), 0.9))
    body.append(_marquee(year_base + 150, 110, f"{year}  MWG", 72, CREAM,
                         RED, fonts, "r"))
    body.append(_marquee(year_base + 300, 170, year, 160, None, CREAM, fonts,
                         "l", outline=True, speed=70))
    # closing logo band
    ly = 1410
    body.append(
        f'  <g{_anim("rc-fade", 0.5, 1.2, "linear")}>'
        f'<rect x="{MARGIN}" y="{ly}" width="{TEXT_W}" height="10" '
        f'fill="{CREAM}" />'
        f'<rect x="{CANVAS_W / 2 - 120}" y="{ly + 40}" width="240" '
        f'height="84" rx="12" fill="{BLACK}" />'
        + _image_centered(icons_dir / "mwg_logo.png", CANVAS_W / 2,
                          ly + 82, 176)
        + "</g>"
    )
    return _svg(width, height, body, css=_css(fonts))
