# The 5 recap slides as an original smartphone UI: soft gradient
# wallpapers, a frosted lock screen, stacked notification cards, chat
# bubbles, home-screen widgets and an app grid. No 3D artwork.
#   image_1  lock screen: "Cùng MWG nhìn lại", the year as the big clock,
#            two stacked notifications, a "BẮT ĐẦU NÀO" slide-to-start pill
#   image_2  a chat with MWG Recap: "Bạn đã chốt", the order count bubble,
#            savings / total spend widgets with tiny bar charts
#   image_3  a home screen: title widget with "n/6 chuỗi MWG", one app icon
#            per chain (visited ones with a green badge), a progress dock
#   image_4  the most bought chain's "app" card: logo, "#1" badge, name,
#            order count, rating stars and a thank-you notification
#   image_5  an expanded celebration notification with the greeting, the
#            new year and the wish, falling confetti
# Every slide has a status bar, page dots and a home indicator. Same data,
# copy (SlideText) and builder signatures as wrapped_slides; recap_slides
# provides the shared helpers.

from __future__ import annotations

import hashlib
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
INK = "#1c1b3a"
MUTED = "rgba(28,27,58,0.55)"
VIOLET = "#6d28d9"
GREEN = "#16a34a"
PINK = "#db2777"
AMBER = "#f59e0b"
CARD = "rgba(255,255,255,0.86)"
GLASS = "rgba(40,20,110,0.32)"

SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
MARGIN = 56
CARD_X, CARD_W = 50, 800

# image_3 app grid: 3 columns x 2 rows
APP = 220
APP_X = (70, 340, 610)
APP_Y = (500, 800)

_EXTRA_CSS = """
  @keyframes ph-drop {
    from { opacity: 0; transform: translateY(-70px) scale(0.96); }
    to { opacity: 1; transform: none; }
  }
  @keyframes ph-bounce {
    0%, 100% { transform: translateY(0); }
    50% { transform: translateY(-10px); }
  }
  @keyframes ph-type {
    0%, 100% { opacity: 0.25; }
    50% { opacity: 1; }
  }
  @keyframes ph-nudge {
    0%, 100% { transform: translateX(0); }
    50% { transform: translateX(22px); }
  }
  @keyframes ph-fall {
    from { transform: translateY(-200px) rotate(0deg); }
    to { transform: translateY(1850px) rotate(600deg); }
  }
"""


# ------------------------------------------------------------------ helpers


def _css(fonts: PosterFonts, weights: tuple[int, ...]) -> str:
    return _font_face_css(fonts, weights) + _EXTRA_CSS


def _wallpaper(stops: Sequence[tuple[float, str]],
               blobs: Sequence[tuple[float, float, float, str]]
               ) -> tuple[list[str], str]:
    """Gradient wallpaper (id "bg") with soft radial blobs."""
    defs = [
        '    <linearGradient id="bg" x1="0" y1="0" x2="0.6" y2="1">'
        + "".join(f'<stop offset="{o:g}" stop-color="{c}" />'
                  for o, c in stops)
        + "</linearGradient>"
    ]
    body = [f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
            'fill="url(#bg)" />']
    for i, (cx, cy, r, color) in enumerate(blobs):
        defs.append(
            f'    <radialGradient id="blob-{i}">'
            f'<stop offset="0" stop-color="{color}" stop-opacity="0.7" />'
            f'<stop offset="1" stop-color="{color}" stop-opacity="0" />'
            "</radialGradient>"
        )
        body.append(
            f'  <circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#blob-{i})" />'
        )
    return body, "\n".join(defs)


def _status_bar(text: SlideText, dark: bool) -> str:
    """Carrier-style label left, signal bars and battery right."""
    color = WHITE if dark else INK
    bars = "".join(
        f'<rect x="{744 + i * 12}" y="{52 - h}" width="8" height="{h}" '
        f'rx="2" fill="{color}" />'
        for i, h in enumerate((8, 13, 18, 23))
    )
    return (
        f'  <g{_anim("rc-fade", 0.4, 0.0, "linear")}>'
        + _text(MARGIN, 52, f"MWG · Recap {text.fill(text.year)}", 26,
                color, 600)
        + bars
        + f'<rect x="{800}" y="31" width="44" height="22" rx="6" '
        f'fill="none" stroke="{color}" stroke-width="2.5" />'
        f'<rect x="804" y="35" width="30" height="14" rx="3" '
        f'fill="{color}" />'
        f'<rect x="846" y="38" width="3" height="8" rx="1.5" '
        f'fill="{color}" />'
        "</g>"
    )


def _bottom(index: int, dark: bool) -> str:
    """Page dots and the home indicator."""
    on = WHITE if dark else INK
    off = "rgba(255,255,255,0.45)" if dark else "rgba(28,27,58,0.22)"
    dots = "".join(
        f'<circle cx="{450 + (i - 2) * 26}" cy="1508" r="6" '
        f'fill="{on if i == index else off}" />'
        for i in range(SLIDE_COUNT)
    )
    return (
        f'  <g{_anim("rc-fade", 0.4, 0.2, "linear")}>{dots}'
        f'<rect x="300" y="1556" width="300" height="10" rx="5" '
        f'fill="{on}" opacity="0.8" /></g>'
    )


def _app_icon(icons_dir: Path, x: float, y: float, size: float) -> str:
    """MWG logo on a white rounded app-icon square."""
    return (
        f'<rect x="{x}" y="{y}" width="{size}" height="{size}" '
        f'rx="{size * 0.26:.1f}" fill="{WHITE}" '
        'stroke="rgba(28,27,58,0.08)" stroke-width="2" />'
        + _image_centered(icons_dir / "mwg_logo.png", x + size / 2,
                          y + size / 2, size * 0.86)
    )


def _notification(icons_dir: Path, y: float, h: float, title: str,
                  body: Sequence[str], delay: float, fonts: PosterFonts,
                  opacity: float = 1.0) -> str:
    """Rounded notification card: icon, title, "vừa xong", body lines."""
    x, w = CARD_X, CARD_W
    rows = "".join(
        _text(x + 136, y + 100 + i * 40, line,
              _fit(line, fonts.medium, 30, w - 170), INK, 500)
        for i, line in enumerate(body)
    )
    return (
        f'  <g class="in"{_anim("ph-drop", 0.55, delay)}>'
        f'<g opacity="{opacity:g}">'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="38" '
        f'fill="{CARD}" />'
        + _app_icon(icons_dir, x + 28, y + 30, 84)
        + _text(x + 136, y + 60, title, 28, INK, 900)
        + _text(x + w - 32, y + 60, "vừa xong", 22, MUTED, 600, "end")
        + rows
        + "</g></g>"
    )


def _check_badge(cx: float, cy: float, r: float = 30) -> str:
    return (
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{GREEN}" '
        f'stroke="{WHITE}" stroke-width="5" />'
        f'<path d="M{cx - r * 0.4:.1f} {cy + r * 0.02:.1f} '
        f'l{r * 0.28:.1f} {r * 0.28:.1f} l{r * 0.52:.1f} {-r * 0.56:.1f}" '
        f'fill="none" stroke="{WHITE}" stroke-width="{r * 0.2:.1f}" '
        'stroke-linecap="round" stroke-linejoin="round" />'
    )


def _mini_bars(x: float, y: float, color: str, seed: str) -> str:
    """Tiny 7-bar chart (decorative), bottoms aligned at y."""
    digest = hashlib.sha256(seed.encode("utf-8")).digest()
    bars = []
    for i in range(7):
        h = 24 + digest[i] % 56
        if i == 6:
            h = 86
        bars.append(
            f'<rect x="{x + i * 22}" y="{y - h}" width="14" height="{h}" '
            f'rx="5" fill="{color}" opacity="{0.35 + i * 0.1:.2f}" />'
        )
    return "".join(bars)


# ------------------------------------------------------------- image_1


def build_cover_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 1: a lock screen; the year is the clock, notifications stack
    in, a slide-to-start pill at the bottom."""
    body, defs = _wallpaper(
        ((0, "#4f6bff"), (0.55, "#8b5cf6"), (1, "#f0abfc")),
        ((760, 260, 380, "#7dd3fc"), (140, 1320, 420, "#f9a8d4")),
    )
    body.append(_status_bar(text, True))
    # padlock
    body.append(
        f'  <g class="in"{_anim("rc-drop", 0.5, 0.1)}>'
        f'<path d="M434 146 v-12 a16 16 0 0 1 32 0 v12" fill="none" '
        f'stroke="{WHITE}" stroke-width="5" stroke-linecap="round" />'
        f'<rect x="424" y="144" width="52" height="40" rx="10" '
        f'fill="{WHITE}" /></g>'
    )
    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.semibold, 44, 760) for line in lines)
    for i, line in enumerate(lines):
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.5, 0.25 + i * 0.1)}>'
            + _text(450, 250 + i * 56, line, size, WHITE, 600, "middle")
            + "</g>"
        )
    year = text.fill(text.year)
    year_px = _fit(year, fonts.black, 270, 780, -0.03)
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.7, 0.45)}>'
        + _text(450, 306 + 0.76 * year_px + 40, year, year_px, WHITE,
                anchor="middle",
                extra=f' letter-spacing="{-0.03 * year_px:.2f}"')
        + "</g>"
    )
    # stacked notifications (the back one peeks out)
    body.append(
        f'  <g class="in"{_anim("ph-drop", 0.55, 1.1)}>'
        f'<rect x="{CARD_X + 34}" y="1012" width="{CARD_W - 68}" '
        'height="60" rx="30" fill="rgba(255,255,255,0.5)" /></g>'
    )
    body.append(_notification(
        icons_dir, 840, 196, "MWG Recap",
        [f"Hành trình mua sắm năm {year} của bạn", "đã sẵn sàng. Mở ngay!"],
        0.9, fonts,
    ))
    body.append(_notification(
        icons_dir, 650, 170, "MWG", ["5 khoảnh khắc đang chờ bạn"], 0.7,
        fonts,
    ))

    # slide to start
    label = text.fill(text.cover_ribbon)
    pw, ph = 680, 112
    px, py = 450 - pw / 2, 1300
    label_px = _fit(label, fonts.semibold, 32, pw - 240)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.4)}>'
        f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" '
        f'rx="{ph / 2}" fill="{GLASS}" />'
        + _text(450 + 40, py + ph / 2 + 11, label, label_px, WHITE, 900,
                "middle", ' letter-spacing="3"')
        + f'<g{_loop("ph-nudge", 1.6, 2.0)}>'
        f'<circle cx="{px + 58}" cy="{py + ph / 2}" r="44" fill="{WHITE}" />'
        f'<path d="M{px + 44} {py + ph / 2} h28 m-12 -12 l12 12 l-12 12" '
        f'fill="none" stroke="{VIOLET}" stroke-width="6" '
        'stroke-linecap="round" stroke-linejoin="round" /></g></g>'
    )
    body.append(_bottom(0, True))
    return _svg(width, height, body, defs, _css(fonts, (500, 600, 900)))


# ------------------------------------------------------------- image_2


def _bubble(x: float, y: float, w: float, h: float, fill: str,
            delay: float, content: str, tail: str = "left") -> str:
    """Chat bubble with a small tail at the bottom corner."""
    if tail == "left":
        tail_path = (f'<path d="M{x + 8} {y + h - 30} q-6 30 -24 34 '
                     f'q34 4 54 -16 Z" fill="{fill}" />')
    else:
        tail_path = (f'<path d="M{x + w - 8} {y + h - 30} q6 30 24 34 '
                     f'q-34 4 -54 -16 Z" fill="{fill}" />')
    return (
        f'  <g class="in"{_anim("rc-pop", 0.45, delay)}>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="38" '
        f'fill="{fill}" />{tail_path}{content}</g>'
    )


def _widget(y: float, label: str, value: str, color: str, glyph: str,
            fonts: PosterFonts, delay: float, seed: str) -> str:
    x, w, h = CARD_X, CARD_W, 196
    value_px = _fit(value, fonts.black, 66, w - 300, -0.02)
    return (
        f'  <g class="in"{_anim("rc-rise", 0.55, delay)}>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="44" '
        f'fill="{CARD}" />'
        f'<circle cx="{x + 64}" cy="{y + 58}" r="26" fill="{color}" />'
        + _text(x + 64, y + 69, glyph, 30, WHITE, anchor="middle")
        + _text(x + 104, y + 68, label, 24, MUTED, 600,
                extra=' letter-spacing="2"')
        + _text(x + 38, y + 158, value, value_px, color,
                extra=f' letter-spacing="{-0.02 * value_px:.2f}"')
        + _mini_bars(x + w - 190, y + 162, color, seed)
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
    """Slide 2: a chat with MWG Recap: the order count in a bubble, then
    savings and total spend widgets."""
    body, defs = _wallpaper(
        ((0, "#e0f2fe"), (1, "#ede9fe")),
        ((800, 300, 360, "#c4b5fd"), (100, 1400, 380, "#a5f3fc")),
    )
    body.append(_status_bar(text, False))
    # chat header
    body.append(
        f'  <g class="in"{_anim("rc-drop", 0.5, 0.1)}>'
        f'<rect x="{CARD_X}" y="90" width="{CARD_W}" height="120" rx="40" '
        'fill="rgba(255,255,255,0.7)" />'
        + _app_icon(icons_dir, CARD_X + 24, 108, 84)
        + _text(CARD_X + 130, 146, "MWG Recap", 30, INK, 900)
        + f'<circle cx="{CARD_X + 140}" cy="178" r="7" fill="{GREEN}" />'
        + _text(CARD_X + 156, 186, "đang hoạt động", 22, MUTED, 600)
        + "</g>"
    )
    title = text.fill(text.orders_title)
    title_px = _fit(title, fonts.semibold, 36, 600)
    tw = _text_width(title, fonts.semibold, title_px) + 72
    body.append(_bubble(
        CARD_X, 250, tw, 84, WHITE, 0.4,
        _text(CARD_X + 36, 304, title, title_px, INK, 600),
    ))
    count = format_count(data.order_count)
    subtitle = text.fill(text.orders_subtitle)
    count_px = _fit(count, fonts.black, 210, CARD_W - 90, -0.03)
    sub_px = _fit(subtitle, fonts.black, 44, CARD_W - 90)
    bh = 0.74 * count_px + 150
    body.append(_bubble(
        CARD_X, 360, CARD_W, bh, WHITE, 0.65,
        _text(CARD_X + 40, 390 + 0.74 * count_px, count, count_px, VIOLET,
              extra=f' letter-spacing="{-0.03 * count_px:.2f}"')
        + _text(CARD_X + 44, 390 + 0.74 * count_px + 72, subtitle, sub_px,
                INK),
    ))
    wy = 360 + bh + 60
    body.append(_widget(wy, text.fill(text.savings_label),
                        format_money(data.savings), GREEN, "%", fonts, 1.0,
                        "save"))
    body.append(_widget(wy + 220, text.fill(text.spend_label),
                        format_money(data.total_spend), PINK, "đ", fonts,
                        1.2, "spend"))
    # typing indicator
    ty = min(wy + 460, 1270)
    dots = "".join(
        f'<g{_loop("ph-type", 1.2, 1.6 + i * 0.2)}>'
        f'<circle cx="{CARD_X + 46 + i * 34}" cy="{ty + 42}" r="10" '
        f'fill="{INK}" /></g>'
        for i in range(3)
    )
    body.append(_bubble(CARD_X, ty, 150, 84, WHITE, 1.5, dots))
    # message input bar
    body.append(
        f'  <g{_anim("rc-fade", 0.4, 0.3, "linear")}>'
        f'<rect x="{CARD_X}" y="1386" width="{CARD_W - 110}" height="92" '
        'rx="46" fill="rgba(255,255,255,0.75)" />'
        + _text(CARD_X + 40, 1443, "Nhắn tin…", 28, MUTED, 600)
        + f'<circle cx="{CARD_X + CARD_W - 46}" cy="1432" r="46" '
        f'fill="{VIOLET}" />'
        f'<path d="M{CARD_X + CARD_W - 66} 1432 h36 m-14 -14 l14 14 '
        f'l-14 14" fill="none" stroke="{WHITE}" stroke-width="6" '
        'stroke-linecap="round" stroke-linejoin="round" /></g>'
    )
    body.append(_bottom(1, False))
    return _svg(width, height, body, defs, _css(fonts, (600, 900)))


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
    """Slide 3: a home screen: the title widget with "n/6 chuỗi MWG", one
    app icon per chain (visited ones badged) and a progress dock."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    body, defs = _wallpaper(
        ((0, "#fef3c7"), (0.5, "#fce7f3"), (1, "#e0e7ff")),
        ((780, 520, 360, "#fbcfe8"), (120, 1200, 400, "#c7d2fe")),
    )
    defs += (
        '\n    <filter id="grey"><feColorMatrix type="matrix" values="'
        '.2 .5 .1 0 0  .2 .5 .1 0 0  .2 .5 .1 0 0  0 0 0 1 0" />'
        "</filter>"
    )
    body.append(_status_bar(text, False))

    # title widget
    lines = text.lines(text.network_title)[:2]
    size = min(_fit(line, fonts.black, 50, 470) for line in lines)
    count = f"{len(visited_set)}/{len(CHAINS)}"
    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    widget = [
        f'<rect x="{CARD_X}" y="100" width="{CARD_W}" height="300" rx="48" '
        f'fill="{CARD}" />',
    ]
    for i, line in enumerate(lines):
        widget.append(_text(CARD_X + 44, 178 + i * size * 1.15, line, size,
                            INK, extra=' letter-spacing="-0.8"'))
    widget.append(
        _text(CARD_X + CARD_W - 44, 250, count, 110, VIOLET, anchor="end",
              extra=' letter-spacing="-3"')
    )
    if unit:
        widget.append(_text(CARD_X + CARD_W - 44, 300, unit,
                            _fit(unit, fonts.semibold, 30, 260), MUTED, 600,
                            "end"))
    # 6-segment progress under the title
    seg_w = (CARD_W - 88 - 5 * 10) / 6
    for i in range(6):
        fill = VIOLET if i < len(visited_set) else "rgba(28,27,58,0.12)"
        widget.append(
            f'<rect x="{CARD_X + 44 + i * (seg_w + 10):.1f}" y="344" '
            f'width="{seg_w:.1f}" height="16" rx="8" fill="{fill}" />'
        )
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.55, 0.2)}>'
        + "".join(widget) + "</g>"
    )

    # app grid, visited chains first
    ordered = [c for c in CHAINS if c in visited_set] + [
        c for c in CHAINS if c not in visited_set
    ]
    for i, chain in enumerate(ordered):
        lit = chain in visited_set
        x, y = APP_X[i % 3], APP_Y[i // 3]
        logo = brands_dir / f"{chain}.png"
        ratio = _image_ratio(str(logo))
        logo_w = min(APP - 36, (APP - 100) / ratio)
        state = "lit" if lit else "dim"
        if lit:
            tile = (
                f'<rect x="{x}" y="{y}" width="{APP}" height="{APP}" '
                f'rx="58" fill="{WHITE}" />'
                + _image_centered(logo, x + APP / 2, y + APP / 2, logo_w)
                + f'<g{_loop("ph-bounce", 1.8, 2.0 + i * 0.15)}>'
                + _check_badge(x + APP - 18, y + 18)
                + "</g>"
            )
        else:
            tile = (
                f'<rect x="{x}" y="{y}" width="{APP}" height="{APP}" '
                'rx="58" fill="rgba(255,255,255,0.4)" '
                'stroke="rgba(28,27,58,0.18)" stroke-width="3" '
                'stroke-dasharray="12 10" />'
                + _image_centered(logo, x + APP / 2, y + APP / 2, logo_w,
                                  ' filter="url(#grey)" opacity="0.35"')
            )
        body.append(
            f'  <g class="in station {state}-{chain}"'
            f'{_anim("rc-pop", 0.45, 0.6 + i * 0.12)}>{tile}</g>'
        )

    # dock
    dy = 1110
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.4)}>'
        f'<rect x="{CARD_X}" y="{dy}" width="{CARD_W}" height="210" '
        'rx="56" fill="rgba(255,255,255,0.45)" />'
        + "".join(
            f'<rect x="{110 + i * 180}" y="{dy + 45}" width="120" '
            f'height="120" rx="34" fill="{color}" opacity="0.9" />'
            for i, color in enumerate((VIOLET, PINK, AMBER, GREEN))
        )
        + _dock_glyphs(dy)
        + "</g>"
    )
    body.append(_bottom(2, False))
    return _svg(width, height, body, defs, _css(fonts, (600, 900)))


def _dock_glyphs(dy: float) -> str:
    """Simple white glyphs on the 4 dock icons: chat, cart, star, gift."""
    s = f'fill="none" stroke="{WHITE}" stroke-width="7" ' \
        'stroke-linecap="round" stroke-linejoin="round"'
    cy = dy + 105
    return (
        f'<path d="M140 {cy - 26} h60 a12 12 0 0 1 12 12 v28 a12 12 0 0 1 '
        f'-12 12 h-34 l-16 14 v-14 h-10 a12 12 0 0 1 -12 -12 v-28 '
        f'a12 12 0 0 1 12 -12 Z" {s} />'
        f'<path d="M318 {cy - 26} h12 l12 40 h40 l10 -30 h-58" {s} />'
        f'<circle cx="352" cy="{cy + 28}" r="5" fill="{WHITE}" />'
        f'<circle cx="382" cy="{cy + 28}" r="5" fill="{WHITE}" />'
        f'<path d="M530 {cy - 32} l10 20 22 3 -16 15 4 22 -20 -11 -20 11 '
        f'4 -22 -16 -15 22 -3 Z" {s} />'
        f'<path d="M686 {cy - 10} h68 v40 h-68 Z M680 {cy - 24} h80 v14 '
        f'h-80 Z M720 {cy - 24} v54" {s} />'
    )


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
    """Slide 4: the chain's "app" card: logo, "#1" badge, name, order
    count, rating stars, then a thank-you notification."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    body, defs = _wallpaper(
        ((0, "#ddd6fe"), (1, "#fbcfe8")),
        ((760, 360, 380, "#a5b4fc"), (120, 1300, 400, "#fda4af")),
    )
    body.append(_status_bar(text, False))
    lines = _wrap(text.fill(text.top_chain_title), fonts.black, 52,
                  CARD_W - 20)[:2]
    for i, line in enumerate(lines):
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.5, 0.2 + i * 0.1)}>'
            + _text(MARGIN + 4, 190 + i * 64, line, 52, INK,
                    extra=' letter-spacing="-0.8"')
            + "</g>"
        )

    # app card
    cy0, ch = 340, 700
    logo = brands_dir / f"{chain}.png"
    ratio = _image_ratio(str(logo))
    logo_w = min(420, 170 / ratio)
    name_px = _fit(chain_label, fonts.black, 76, CARD_W - 80, -0.02)
    label = text.fill(text.top_chain_orders, orders=orders)
    pill_px = _fit(label, fonts.black, 40, 560)
    pill_w = _text_width(label, fonts.black, pill_px) + 90
    stars = "".join(
        f'<path d="M{330 + i * 60} {cy0 + 600} l10 20 22 3 -16 15 4 22 '
        f'-20 -11 -20 11 4 -22 -16 -15 22 -3 Z" fill="{AMBER}" />'
        for i in range(5)
    )
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.6, 0.5)}>'
        f'<rect x="{CARD_X}" y="{cy0}" width="{CARD_W}" height="{ch}" '
        f'rx="56" fill="{CARD}" />'
        f'<rect x="{450 - 270}" y="{cy0 + 50}" width="540" height="260" '
        f'rx="64" fill="{WHITE}" stroke="rgba(28,27,58,0.08)" '
        'stroke-width="3" />'
        + _image_centered(logo, 450, cy0 + 180, logo_w)
        + _text(450, cy0 + 410, chain_label, name_px, INK, anchor="middle",
                extra=f' letter-spacing="{-0.02 * name_px:.2f}"')
        + f'<rect x="{450 - pill_w / 2:.1f}" y="{cy0 + 450}" '
        f'width="{pill_w:.1f}" height="92" rx="46" fill="{VIOLET}" />'
        + _text(450, cy0 + 510, label, pill_px, WHITE, anchor="middle")
        + stars
        + "</g>"
    )
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.5, 1.0)}>'
        f'<g{_loop("ph-bounce", 1.8, 1.6)}>'
        f'<circle cx="{450 + 262}" cy="{cy0 + 58}" r="62" fill="{PINK}" '
        f'stroke="{WHITE}" stroke-width="6" />'
        + _text(450 + 262, cy0 + 78, "#1", 56, WHITE, anchor="middle",
                extra=' letter-spacing="-1"')
        + "</g></g>"
    )
    body.append(_notification(
        icons_dir, 1100, 170, "MWG",
        ["Cảm ơn bạn đã đồng hành cùng chúng tôi"], 1.4, fonts,
    ))
    body.append(_bottom(3, False))
    return _svg(width, height, body, defs, _css(fonts, (500, 600, 900)))


# ------------------------------------------------------------- image_5


def _confetti(seed: str, count: int = 16) -> list[str]:
    digest = hashlib.sha256(seed.encode("utf-8")).digest()
    colors = (VIOLET, PINK, AMBER, GREEN, WHITE, "#38bdf8")
    pieces = []
    for i in range(count):
        b = digest[i]
        x = 40 + i * 820 / (count - 1) + (b % 24) - 12
        w, h = (12, 26) if b % 2 else (18, 18)
        pieces.append(
            f'  <g transform="translate({x:.0f} 0)"><g class="in"'
            f'{_loop("ph-fall", 6 + b % 4, -(b % 50) / 10, "linear")}>'
            f'<rect x="{-w / 2}" y="{-h / 2}" width="{w}" height="{h}" '
            f'rx="4" fill="{colors[i % len(colors)]}" /></g></g>'
        )
    return pieces


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 5: an expanded celebration notification with the greeting,
    the new year and the wish; confetti falls."""
    body, defs = _wallpaper(
        ((0, "#fbcfe8"), (0.5, "#fde68a"), (1, "#fdba74")),
        ((760, 300, 360, "#f9a8d4"), (120, 1300, 400, "#fcd34d")),
    )
    body += _confetti("outro")
    body.append(_status_bar(text, False))
    body.append(_notification(
        icons_dir, 160, 170, "MWG", ["Bạn có một lời chúc mới"], 0.2, fonts,
        0.75,
    ))

    # the expanded card, with two cards stacked behind it
    cy0, ch = 400, 760
    for k, (inset, op) in enumerate(((60, 0.35), (30, 0.55))):
        body.append(
            f'  <g class="in"{_anim("ph-drop", 0.5, 0.3 + k * 0.1)}>'
            f'<rect x="{CARD_X + inset}" y="{cy0 + ch - 40 + (2 - k) * 22}" '
            f'width="{CARD_W - 2 * inset}" height="80" rx="38" '
            f'fill="rgba(255,255,255,{op})" /></g>'
        )
    title = text.fill(text.outro_title)
    year = text.fill(text.next_year)
    wish = text.fill(text.outro_wish)
    title_px = _fit(title, fonts.black, 64, CARD_W - 90, -0.02)
    year_px = _fit(year, fonts.black, 250, CARD_W - 120, -0.03)
    wish_px = _fit(wish, fonts.medium, 32, CARD_W - 80, min_size=24)
    body.append(
        f'  <g class="in"{_anim("ph-drop", 0.6, 0.5)}>'
        f'<rect x="{CARD_X}" y="{cy0}" width="{CARD_W}" height="{ch}" '
        f'rx="56" fill="{CARD}" />'
        + _app_icon(icons_dir, CARD_X + 36, cy0 + 36, 84)
        + _text(CARD_X + 144, cy0 + 70, "MWG Recap", 28, INK, 900)
        + _text(CARD_X + 144, cy0 + 106, "Lời chúc năm mới", 24, MUTED, 600)
        + _text(CARD_X + CARD_W - 40, cy0 + 70, "vừa xong", 22, MUTED, 600,
                "end")
        + f'<path d="M{CARD_X + 40} {cy0 + 160} H{CARD_X + CARD_W - 40}" '
        'stroke="rgba(28,27,58,0.1)" stroke-width="3" />'
        + "</g>"
    )
    body += [
        f'  <g class="in"{_anim("rc-rise", 0.55, 0.9)}>'
        + _text(450, cy0 + 260, title, title_px, INK, anchor="middle",
                extra=f' letter-spacing="{-0.02 * title_px:.2f}"')
        + "</g>",
        f'  <g class="in"{_anim("rc-pop", 0.7, 1.1)}>'
        + _text(450, cy0 + 290 + 0.76 * year_px, year, year_px, PINK,
                anchor="middle",
                extra=f' letter-spacing="{-0.03 * year_px:.2f}"')
        + "</g>",
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.4)}>'
        + _text(450, cy0 + 290 + 0.76 * year_px + 90, wish, wish_px, INK,
                500, "middle")
        + "</g>",
    ]
    # action buttons
    bw = (CARD_W - 100) / 2
    by = cy0 + ch - 150
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.7)}>'
        f'<rect x="{CARD_X + 40}" y="{by}" width="{bw:.1f}" height="96" '
        f'rx="48" fill="{VIOLET}" />'
        + _text(CARD_X + 40 + bw / 2, by + 60, "Đón Tết", 32, WHITE, 600,
                "middle")
        + f'<rect x="{CARD_X + 60 + bw:.1f}" y="{by}" width="{bw:.1f}" '
        'height="96" rx="48" fill="rgba(28,27,58,0.08)" />'
        + _text(CARD_X + 60 + bw * 1.5, by + 60, "Chia sẻ", 32, INK, 600,
                "middle")
        + "</g>"
    )
    body.append(_bottom(4, False))
    return _svg(width, height, body, defs, _css(fonts, (500, 600, 900)))
