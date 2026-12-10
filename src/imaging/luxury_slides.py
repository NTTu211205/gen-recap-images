# The 5 recap slides in a "Luxury emerald" style: a private-membership
# look. Deep emerald backgrounds with a faint diagonal guilloché, champagne
# and ivory accents, 1-1.5px hairlines, small tracked uppercase labels and
# large, light-weight numbers. No 3D artwork.
#   image_1  cover: a membership card with champagne foil linework and a
#            sweeping sheen, "Cùng MWG nhìn lại" and a hairline start pill
#   image_2  the order count in a hairline frame with a seal, then savings
#            and total spend as statement lines
#   image_3  "n/6 chuỗi MWG", 6 ivory logo plaques (visited ones sealed)
#            and a row of 6 markers
#   image_4  the most bought chain on a framed ivory plaque with a "#1"
#            seal, its name and the order count
#   image_5  the greeting, the new year, and next year's member card
# Every slide has the MWG logo plaque, "RECAP <year>" and a hairline footer
# "0n / 05". Same data, copy (SlideText) and builder signatures as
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

EMERALD = "#0b3d2e"
EMERALD_DEEP = "#062419"
CHAMPAGNE = "#e8d3a2"
IVORY = "#f6f1e4"
IVORY_MUTED = "rgba(246,241,228,0.72)"
HAIR = "rgba(232,211,162,0.55)"
HAIR_SOFT = "rgba(232,211,162,0.28)"

SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
MARGIN = 64
TEXT_W = CANVAS_W - 2 * MARGIN

# image_3 plaques
PLAQUE_W, PLAQUE_H = 370, 160
PLAQUE_X = (70, 460)
PLAQUE_Y = (650, 832, 1014)

_EXTRA_CSS = """
  @keyframes lx-sheen {
    0% { transform: translateX(-900px); }
    55%, 100% { transform: translateX(900px); }
  }
  @keyframes lx-breathe {
    0%, 100% { opacity: 0.55; }
    50% { opacity: 1; }
  }
"""


# ------------------------------------------------------------------ helpers


def _css(fonts: PosterFonts, weights: tuple[int, ...]) -> str:
    return _font_face_css(fonts, weights) + _EXTRA_CSS


def _defs(extra: str = "") -> str:
    """Emerald gradient, the guilloché pattern and the sheen band."""
    return (
        f'    <linearGradient id="bg" x1="0" y1="0" x2="0.35" y2="1">'
        f'<stop offset="0" stop-color="{EMERALD}" />'
        f'<stop offset="1" stop-color="{EMERALD_DEEP}" /></linearGradient>\n'
        '    <pattern id="guilloche" width="28" height="28" '
        'patternUnits="userSpaceOnUse" patternTransform="rotate(35)">'
        f'<path d="M0 14 Q7 6 14 14 T28 14" fill="none" '
        f'stroke="{CHAMPAGNE}" stroke-width="1" stroke-opacity="0.07" />'
        "</pattern>\n"
        '    <linearGradient id="sheen" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0" stop-color="#ffffff" stop-opacity="0" />'
        '<stop offset="0.5" stop-color="#ffffff" stop-opacity="0.32" />'
        '<stop offset="1" stop-color="#ffffff" stop-opacity="0" />'
        "</linearGradient>"
        + ("\n" + extra if extra else "")
    )


def _background() -> list[str]:
    return [
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" fill="url(#bg)" />',
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
        'fill="url(#guilloche)" />',
        f'  <g{_anim("rc-fade", 0.8, 0.0, "linear")}>'
        f'<rect x="32" y="32" width="{CANVAS_W - 64}" '
        f'height="{CANVAS_H - 64}" rx="22" fill="none" stroke="{HAIR_SOFT}" '
        'stroke-width="1.2" /></g>',
    ]


def _hairline(x0: float, x1: float, y: float, delay: float,
              color: str = HAIR, width: float = 1.2) -> str:
    """Hairline that draws from the left."""
    return (
        f'  <g class="left"{_anim("rc-wipe", 0.8, delay)}>'
        f'<rect x="{x0:g}" y="{y - width / 2:g}" width="{x1 - x0:g}" '
        f'height="{width:g}" fill="{color}" /></g>'
    )


def _label(x: float, y: float, value: str, size: float = 22,
           color: str = CHAMPAGNE, anchor: str = "start") -> str:
    """Small uppercase tracked label."""
    return _text(x, y, value.upper(), size, color, 600, anchor,
                 f' letter-spacing="{size * 0.22:.1f}"')


def _chrome(index: int, icons_dir: Path, text: SlideText) -> list[str]:
    """Logo plaque and "RECAP 2026" on top, hairline footer below."""
    year = text.fill(text.year)
    px, py, pw, ph = MARGIN, 72, 156, 58
    return [
        f'  <g{_anim("rc-fade", 0.6, 0.1, "linear")}>'
        f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="12" '
        f'fill="{IVORY}" />'
        + _image_centered(icons_dir / "mwg_logo.png", px + pw / 2,
                          py + ph / 2, 112)
        + _label(CANVAS_W - MARGIN, py + ph / 2 + 8, f"Recap {year}",
                 anchor="end")
        + "</g>",
        _hairline(MARGIN, CANVAS_W - MARGIN, 1500, 0.3, HAIR_SOFT, 1),
        f'  <g{_anim("rc-fade", 0.6, 0.5, "linear")}>'
        + _label(MARGIN, 1544, f"{index + 1:02d} / {SLIDE_COUNT:02d}", 20,
                 IVORY_MUTED)
        + _label(CANVAS_W - MARGIN, 1544, f"MWG · {year}", 20, IVORY_MUTED,
                 "end")
        + "</g>",
    ]


def _seal(cx: float, cy: float, r: float, inner: str) -> str:
    """Champagne seal: solid disc, two hairline rings."""
    return (
        f'<circle cx="{cx:g}" cy="{cy:g}" r="{r + 10:g}" fill="none" '
        f'stroke="{HAIR}" stroke-width="1.2" />'
        f'<circle cx="{cx:g}" cy="{cy:g}" r="{r:g}" fill="{CHAMPAGNE}" />'
        f'<circle cx="{cx:g}" cy="{cy:g}" r="{r - 6:g}" fill="none" '
        f'stroke="{EMERALD}" stroke-width="1.2" stroke-opacity="0.5" />'
        + inner
    )


def _check(cx: float, cy: float, r: float) -> str:
    return _seal(cx, cy, r, (
        f'<path d="M{cx - r * 0.38:.1f} {cy + r * 0.02:.1f} '
        f'l{r * 0.26:.1f} {r * 0.26:.1f} l{r * 0.5:.1f} {-r * 0.52:.1f}" '
        f'fill="none" stroke="{EMERALD}" stroke-width="{r * 0.16:.1f}" '
        'stroke-linecap="round" stroke-linejoin="round" />'
    ))


def _corner_frame(x: float, y: float, w: float, h: float) -> str:
    """Hairline frame with short champagne corner ticks."""
    t = 26
    ticks = "".join(
        f'<path d="M{cx:g} {cy + sy * t:g} V{cy:g} H{cx + sx * t:g}" '
        f'fill="none" stroke="{CHAMPAGNE}" stroke-width="2.2" />'
        for cx, cy, sx, sy in (
            (x, y, 1, 1), (x + w, y, -1, 1), (x, y + h, 1, -1),
            (x + w, y + h, -1, -1),
        )
    )
    return (
        f'<rect x="{x + 8:g}" y="{y + 8:g}" width="{w - 16:g}" '
        f'height="{h - 16:g}" fill="none" stroke="{HAIR_SOFT}" '
        'stroke-width="1" />' + ticks
    )


def _member_card(cx: float, cy: float, w: float, h: float, rotation: float,
                 year: str, icons_dir: Path, clip_id: str,
                 delay: float) -> str:
    """Membership card: emerald-to-black gradient, foil linework, a chip,
    "MWG MEMBER", the year and a sheen sweeping across on a loop."""
    x, y = -w / 2, -h / 2
    waves = "".join(
        f'<path d="M{x:g} {y + h * (0.42 + i * 0.07):.1f} '
        f'C{x + w * 0.3:.1f} {y + h * (0.22 + i * 0.07):.1f} '
        f'{x + w * 0.62:.1f} {y + h * (0.72 + i * 0.07):.1f} '
        f'{x + w:g} {y + h * (0.48 + i * 0.07):.1f}" fill="none" '
        f'stroke="{CHAMPAGNE}" stroke-width="1" stroke-opacity="0.22" />'
        for i in range(5)
    )
    chip_x, chip_y = x + 52, y + h * 0.36
    chip = (
        f'<rect x="{chip_x:.1f}" y="{chip_y:.1f}" width="78" height="58" '
        f'rx="11" fill="{CHAMPAGNE}" />'
        f'<path d="M{chip_x + 26:.1f} {chip_y:.1f} V{chip_y + 58:.1f} '
        f'M{chip_x + 52:.1f} {chip_y:.1f} V{chip_y + 58:.1f} '
        f'M{chip_x:.1f} {chip_y + 29:.1f} H{chip_x + 78:.1f}" '
        f'stroke="{EMERALD}" stroke-width="1.4" stroke-opacity="0.55" />'
    )
    wireless = "".join(
        f'<path d="M{chip_x + 112 + k * 12:.1f} {chip_y + 29 - 9 - k * 7:.1f} '
        f'q{8 + k * 4} {9 + k * 7} 0 {18 + k * 14}" fill="none" '
        f'stroke="{CHAMPAGNE}" stroke-width="2" stroke-linecap="round" '
        'stroke-opacity="0.7" />'
        for k in range(3)
    )
    year_px = h * 0.2
    return (
        f'  <g transform="translate({cx:g} {cy:g}) rotate({rotation:g})">'
        f'<g class="in"{_anim("rc-rise", 0.9, delay)}>'
        f'<rect x="{x + 6:g}" y="{y + 22:g}" width="{w:g}" height="{h:g}" '
        'rx="30" fill="#000000" fill-opacity="0.35" />'
        f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="30" '
        'fill="url(#card-grad)" />'
        f'<rect x="{x + 16:g}" y="{y + 16:g}" width="{w - 32:g}" '
        f'height="{h - 32:g}" rx="20" fill="none" stroke="{HAIR}" '
        'stroke-width="1.2" />'
        + waves + chip + wireless
        + _label(x + 52, y + 74, "MWG Member", 22)
        + f'<rect x="{x + w - 52 - 150:g}" y="{y + 46:g}" width="150" '
        f'height="52" rx="10" fill="{IVORY}" />'
        + _image_centered(icons_dir / "mwg_logo.png", x + w - 52 - 75,
                          y + 72, 106)
        + (_label(x + 52, y + h - 56, "Thành viên thân thiết", 18,
                  IVORY_MUTED) if w >= 600 else "")
        + _text(x + w - 52, y + h - 48, year, year_px, CHAMPAGNE, 500,
                "end", f' letter-spacing="{year_px * 0.04:.1f}"')
        + f'<g clip-path="url(#{clip_id})">'
        f'<g{_loop("lx-sheen", 5.0, delay + 1.0, "ease-in-out")}>'
        f'<rect x="-120" y="{y - 40:g}" width="240" height="{h + 80:g}" '
        'fill="url(#sheen)" transform="skewX(-18)" /></g></g>'
        "</g></g>"
    )


def _card_defs(clip_id: str, w: float, h: float) -> str:
    return (
        f'    <clipPath id="{clip_id}"><rect x="{-w / 2:g}" y="{-h / 2:g}" '
        f'width="{w:g}" height="{h:g}" rx="30" /></clipPath>\n'
        '    <linearGradient id="card-grad" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#17634a" />'
        '<stop offset="0.55" stop-color="#0a2c21" />'
        '<stop offset="1" stop-color="#030d09" /></linearGradient>'
    )


def _centered(lines: Sequence[str], top: float, size: float, color: str,
              delay: float, weight: int = 600, step: float = 1.16
              ) -> list[str]:
    return [
        f'  <g class="in"{_anim("rc-rise", 0.6, delay + i * 0.12)}>'
        + _text(450, top + i * size * step, line, size, color, weight,
                "middle", f' letter-spacing="{-0.01 * size:.2f}"')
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
    """Slide 1: the member card with its foil sheen, the title and a
    hairline start pill."""
    year = text.fill(text.year)
    cw, ch = 700, 430
    body = _background() + _chrome(0, icons_dir, text)
    body.append(_member_card(450, 600, cw, ch, -4, year, icons_dir,
                             "card-clip", 0.3))

    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.semibold, 82, TEXT_W) for line in lines)
    body.append(_hairline(330, 570, 920, 1.0))
    body += _centered(lines, 1030, size, IVORY, 1.1)

    label = text.fill(text.cover_ribbon).upper()
    label_px = 26
    tracking = label_px * 0.22
    label_w = _text_width(label, fonts.semibold, label_px, tracking)
    h = 84
    w = 56 + label_w + 24 + 46 + 40
    x, y = 450 - w / 2, 1300
    ax = x + w - 40 - 46
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.6, 1.6)}>'
        f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" '
        f'rx="{h / 2}" fill="none" stroke="{CHAMPAGNE}" '
        'stroke-width="1.5" />'
        + _text(x + 56, y + h / 2 + 9, label, label_px, CHAMPAGNE, 600,
                extra=f' letter-spacing="{tracking:.1f}"')
        + f'<path d="M{ax:.1f} {y + h / 2} h46 m-10 -8 l10 8 l-10 8" '
        f'fill="none" stroke="{CHAMPAGNE}" stroke-width="1.5" '
        'stroke-linecap="round" stroke-linejoin="round" /></g>'
    )
    defs = _defs(_card_defs("card-clip", cw, ch))
    return _svg(width, height, body, defs, _css(fonts, (500, 600)))


# ------------------------------------------------------------- image_2


def _statement(y: float, label: str, value: str, color: str,
               fonts: PosterFonts, delay: float) -> list[str]:
    value_px = _fit(value, fonts.medium, 84, TEXT_W, -0.01)
    return [
        _hairline(MARGIN, CANVAS_W - MARGIN, y, delay),
        f'  <g class="in"{_anim("rc-rise", 0.6, delay + 0.15)}>'
        + _label(MARGIN, y + 50, label)
        + _text(MARGIN - 3, y + 150, value, value_px, color, 500,
                extra=f' letter-spacing="{-0.01 * value_px:.2f}"')
        + "</g>",
    ]


def build_spending_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    data: SpendingData,
    text: SlideText = SlideText(),
) -> str:
    """Slide 2: the order count in a hairline frame with a seal, savings
    and total spend as statement lines."""
    body = _background() + _chrome(1, icons_dir, text)
    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    count = format_count(data.order_count)

    fx, fy, fw, fh = 110, 330, 680, 360
    count_px = _fit(count, fonts.medium, 250, fw - 90, -0.02)
    body += _centered([title], 270, _fit(title, fonts.semibold, 40,
                                         TEXT_W), IVORY_MUTED, 0.2)
    body.append(
        f'  <g{_anim("rc-fade", 0.8, 0.4, "linear")}>'
        + _corner_frame(fx, fy, fw, fh) + "</g>"
    )
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.8, 0.55)}>'
        + _text(450, fy + fh / 2 + 0.36 * count_px, count, count_px,
                CHAMPAGNE, 500, "middle",
                f' letter-spacing="{-0.02 * count_px:.2f}"')
        + "</g>"
    )
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.6, 0.9)}>'
        + _seal(fx + fw - 10, fy + 10, 40, _text(
            fx + fw - 10, fy + 18, "MWG", 20, EMERALD, 600, "middle",
            ' letter-spacing="1.5"'))
        + "</g>"
    )
    body += _centered([subtitle], fy + fh + 90,
                      _fit(subtitle, fonts.semibold, 46, TEXT_W), IVORY,
                      0.8)
    body += _statement(900, text.fill(text.savings_label),
                       format_money(data.savings), CHAMPAGNE, fonts, 1.1)
    body += _statement(1150, text.fill(text.spend_label),
                       format_money(data.total_spend), IVORY, fonts, 1.35)
    return _svg(width, height, body, _defs(), _css(fonts, (500, 600)))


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
    """Slide 3: "n/6 chuỗi MWG", 6 ivory logo plaques (the visited ones
    sealed) and a row of 6 markers."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    body = _background() + _chrome(2, icons_dir, text)
    lines = text.lines(text.network_title)[:2]
    size = min(_fit(line, fonts.semibold, 60, TEXT_W) for line in lines)
    body += _centered(lines, 250, size, IVORY, 0.2)

    count = f"{len(visited_set)}/{len(CHAINS)}"
    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.7, 0.5)}>'
        + _text(450, 530, count, 150, CHAMPAGNE, 500, "middle",
                ' letter-spacing="2"')
        + (_label(450, 590, unit, 24, IVORY_MUTED, "middle") if unit
           else "")
        + "</g>"
    )

    for i, chain in enumerate(CHAINS):
        lit = chain in visited_set
        x, y = PLAQUE_X[i % 2], PLAQUE_Y[i // 2]
        logo = brands_dir / f"{chain}.png"
        ratio = _image_ratio(str(logo))
        logo_w = min(PLAQUE_W - 100, (PLAQUE_H - 70) / ratio)
        state = "lit" if lit else "dim"
        if lit:
            plaque = (
                f'<rect x="{x}" y="{y}" width="{PLAQUE_W}" '
                f'height="{PLAQUE_H}" rx="16" fill="{IVORY}" />'
                f'<rect x="{x + 9}" y="{y + 9}" width="{PLAQUE_W - 18}" '
                f'height="{PLAQUE_H - 18}" rx="10" fill="none" '
                f'stroke="{CHAMPAGNE}" stroke-width="1.4" />'
                + _image_centered(logo, x + PLAQUE_W / 2, y + PLAQUE_H / 2,
                                  logo_w)
                + _check(x + PLAQUE_W - 6, y + 6, 20)
            )
        else:
            plaque = (
                f'<rect x="{x + 0.75}" y="{y + 0.75}" '
                f'width="{PLAQUE_W - 1.5}" height="{PLAQUE_H - 1.5}" '
                f'rx="16" fill="none" stroke="{HAIR_SOFT}" '
                'stroke-width="1.5" stroke-dasharray="6 7" />'
                + _image_centered(logo, x + PLAQUE_W / 2, y + PLAQUE_H / 2,
                                  logo_w,
                                  ' filter="url(#grey)" opacity="0.3"')
            )
        body.append(
            f'  <g class="in station {state}-{chain}"'
            f'{_anim("rc-rise", 0.6, 0.8 + i * 0.1)}>{plaque}</g>'
        )

    # markers: one diamond per chain, filled when visited
    markers = []
    for i, chain in enumerate(CHAINS):
        mx = 450 + (i - 2.5) * 54
        fill = CHAMPAGNE if chain in visited_set else "none"
        markers.append(
            f'<rect x="{mx - 8:.1f}" y="1300" width="16" height="16" '
            f'fill="{fill}" stroke="{CHAMPAGNE}" stroke-width="1.4" '
            f'transform="rotate(45 {mx:.1f} 1308)" />'
        )
    body.append(
        f'  <g{_anim("rc-fade", 0.6, 1.5, "linear")}>' + "".join(markers)
        + "</g>"
    )
    body.append(_hairline(260, 640, 1380, 1.6, HAIR_SOFT, 1))
    defs = _defs(
        '    <filter id="grey"><feColorMatrix type="matrix" values="'
        '.2 .5 .1 0 0  .2 .5 .1 0 0  .2 .5 .1 0 0  0 0 0 1 0" />'
        "</filter>"
    )
    return _svg(width, height, body, defs, _css(fonts, (500, 600)))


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
    """Slide 4: the chain's logo on a framed ivory plaque with a sheen and
    a "#1" seal, its name and the order count."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    body = _background() + _chrome(3, icons_dir, text)
    lines = _wrap(text.fill(text.top_chain_title), fonts.semibold, 50,
                  TEXT_W)[:2]
    body += _centered(lines, 250, 50, IVORY, 0.2, step=1.3)

    w, h = 620, 300
    cx, cy = 450, 720
    logo = brands_dir / f"{chain}.png"
    ratio = _image_ratio(str(logo))
    logo_w = min(w - 160, (h - 130) / ratio)
    body.append(
        f'  <g transform="translate({cx} {cy})">'
        f'<g class="in"{_anim("rc-rise", 0.8, 0.5)}>'
        f'<rect x="{-w / 2 + 6}" y="{-h / 2 + 22}" width="{w}" '
        f'height="{h}" rx="22" fill="#000000" fill-opacity="0.3" />'
        f'<rect x="{-w / 2}" y="{-h / 2}" width="{w}" height="{h}" rx="22" '
        f'fill="{IVORY}" />'
        f'<rect x="{-w / 2 + 14}" y="{-h / 2 + 14}" width="{w - 28}" '
        f'height="{h - 28}" rx="14" fill="none" stroke="{CHAMPAGNE}" '
        'stroke-width="1.5" />'
        f'<rect x="{-w / 2 + 22}" y="{-h / 2 + 22}" width="{w - 44}" '
        f'height="{h - 44}" rx="10" fill="none" stroke="{CHAMPAGNE}" '
        'stroke-width="1" stroke-opacity="0.6" />'
        + _image_centered(logo, 0, 0, logo_w)
        + '<g clip-path="url(#plaque-clip)">'
        f'<g{_loop("lx-sheen", 5.0, 1.6, "ease-in-out")}>'
        f'<rect x="-120" y="{-h / 2 - 40}" width="240" height="{h + 80}" '
        'fill="url(#sheen)" transform="skewX(-18)" /></g></g>'
        "</g></g>"
    )
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.6, 1.1)}>'
        + _seal(cx + w / 2 - 20, cy - h / 2 - 10, 62, _text(
            cx + w / 2 - 20, cy - h / 2 + 10, "#1", 54, EMERALD, 900,
            "middle", ' letter-spacing="-1"'))
        + "</g>"
    )
    body.append(_hairline(330, 570, 950, 1.2))
    name_px = _fit(chain_label, fonts.semibold, 84, TEXT_W, -0.01)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.6, 1.3)}>'
        + _text(450, 1070, chain_label, name_px, IVORY, 600, "middle",
                f' letter-spacing="{-0.01 * name_px:.2f}"')
        + "</g>"
    )
    label = text.fill(text.top_chain_orders, orders=orders)
    label_px = _fit(label, fonts.medium, 50, TEXT_W - 120)
    lw = _text_width(label, fonts.medium, label_px) + 120
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.6, 1.5)}>'
        f'<rect x="{450 - lw / 2:.1f}" y="1130" width="{lw:.1f}" '
        f'height="104" fill="none" stroke="{HAIR}" stroke-width="1.2" />'
        + _corner_frame(450 - lw / 2, 1130, lw, 104)
        + _text(450, 1182 + 0.36 * label_px, label, label_px, CHAMPAGNE,
                500, "middle")
        + "</g>"
    )
    defs = _defs(
        f'    <clipPath id="plaque-clip"><rect x="{-w / 2}" y="{-h / 2}" '
        f'width="{w}" height="{h}" rx="22" /></clipPath>'
    )
    return _svg(width, height, body, defs, _css(fonts, (500, 600, 900)))


# ------------------------------------------------------------- image_5


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 5: the greeting, the new year between hairline ornaments, the
    wish and next year's member card."""
    body = _background() + _chrome(4, icons_dir, text)
    title = text.fill(text.outro_title)
    year = text.fill(text.next_year)
    wish = text.fill(text.outro_wish)
    title_px = _fit(title, fonts.semibold, 70, TEXT_W, -0.01)
    year_px = _fit(year, fonts.medium, 280, TEXT_W, -0.02)
    wish_px = _fit(wish, fonts.semibold, 32, TEXT_W, min_size=24)

    def ornament(y: float, delay: float) -> list[str]:
        return [
            _hairline(220, 420, y, delay),
            f'  <g class="in"{_anim("rc-pop", 0.5, delay + 0.3)}>'
            f'<rect x="442" y="{y - 8}" width="16" height="16" '
            f'fill="{CHAMPAGNE}" transform="rotate(45 450 {y})" /></g>',
            _hairline(480, 680, y, delay),
        ]

    body += _centered([title], 330, title_px, IVORY, 0.3)
    body += ornament(390, 0.5)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.9, 0.7)}>'
        f'<g{_loop("lx-breathe", 4.0, 2.0)}>'
        + _text(450, 420 + 0.78 * year_px, year, year_px, CHAMPAGNE, 500,
                "middle", f' letter-spacing="{-0.02 * year_px:.2f}"')
        + "</g></g>"
    )
    body += ornament(420 + 0.78 * year_px + 50, 0.9)
    body += _centered([wish], 420 + 0.78 * year_px + 125, wish_px,
                      IVORY_MUTED, 1.1)
    cw, ch = 520, 316
    body.append(_member_card(450, 1210, cw, ch, 3, year, icons_dir,
                             "card-clip", 1.3))
    defs = _defs(_card_defs("card-clip", cw, ch))
    return _svg(width, height, body, defs, _css(fonts, (500, 600)))
