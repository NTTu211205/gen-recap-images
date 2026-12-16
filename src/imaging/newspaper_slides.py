# The 5 recap slides as the front pages of a special-edition newspaper:
# newsprint paper, black ink and one spot red. Every page has the same
# masthead ("MWG RECAP", "Số đặc biệt · <year>", page number, dateline),
# column rules, grey "body copy" lines and halftone picture boxes made of
# dot patterns (no photos, no 3D).
#   image_1  front page: "Cùng MWG nhìn lại", the year in a halftone box and
#            a red "BẮT ĐẦU NÀO" stamp
#   image_2  finance page: the order count headline and a spending table
#   image_3  classifieds: "n/6 chuỗi MWG" and the 6 chains as ads, the ones
#            the customer bought at stamped in red
#   image_4  headline story: the most bought chain's logo as the "photo",
#            a red "#1" stamp, its name and order count
#   image_5  Tết edition: the greeting, the new year and the wish
# Same data, copy (SlideText) and builder signatures as wrapped_slides;
# recap_slides provides the shared helpers.

from __future__ import annotations

import hashlib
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

PAPER = "#f1ede4"
INK = "#141414"
RED = "#c1121f"
GREY = "rgba(20,20,20,0.18)"
MUTED = "rgba(20,20,20,0.6)"

SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
LEFT, RIGHT = 40, 860
WIDTH = RIGHT - LEFT

# image_3 classified ad boxes
AD_W, AD_H = 400, 190
AD_X = (40, 460)
AD_Y = (650, 862, 1074)

_EXTRA_CSS = """
  @keyframes np-slam {
    0% { opacity: 0; transform: scale(1.38) translateY(-12px); }
    64% { opacity: 1; transform: scale(0.97) translateY(2px); }
    100% { opacity: 1; transform: scale(1) translateY(0); }
  }
  @keyframes np-stamp {
    0% { opacity: 0; transform: scale(2.35) rotate(-14deg); }
    58% { opacity: 1; transform: scale(0.92) rotate(3deg); }
    100% { opacity: 0.94; transform: scale(1) rotate(0deg); }
  }
  @keyframes np-pulse {
    0%, 100% { transform: scale(1); }
    50% { transform: scale(1.05); }
  }
  @keyframes np-slot {
    0%, 100% { opacity: 1; }
  }
  /* count-up frames: hidden unless their own animation runs, so a
     finished frame never stays visible in <img> SVGs */
  [style*="np-slot "] { opacity: 0; animation-fill-mode: none !important; }
  [style*="np-hold "] { opacity: 0; }
  @keyframes np-hold {
    0%, 100% { opacity: 1; }
  }
"""

_HALFTONE = (
    '    <radialGradient id="np-paper" cx="50%" cy="40%" r="75%">'
    '<stop offset="0%" stop-color="#f7f4ec" />'
    '<stop offset="100%" stop-color="#e8e2d5" /></radialGradient>\n'
    '    <pattern id="ht" width="12" height="12" '
    'patternUnits="userSpaceOnUse">'
    f'<circle cx="6" cy="6" r="2.6" fill="{INK}" /></pattern>'
    '\n    <pattern id="ht-red" width="12" height="12" '
    'patternUnits="userSpaceOnUse">'
    f'<circle cx="6" cy="6" r="3.2" fill="{RED}" /></pattern>'
)


# ------------------------------------------------------------------ helpers


def _css(fonts: PosterFonts, weights: tuple[int, ...]) -> str:
    return _font_face_css(fonts, weights) + _EXTRA_CSS


def _rule(x0: float, x1: float, y: float, width: float = 2,
          color: str = INK) -> str:
    return (
        f'<rect x="{x0:g}" y="{y - width / 2:g}" width="{x1 - x0:g}" '
        f'height="{width:g}" fill="{color}" />'
    )


def _vrule(x: float, y0: float, y1: float) -> str:
    return (
        f'<rect x="{x - 1:g}" y="{y0:g}" width="2" height="{y1 - y0:g}" '
        f'fill="{INK}" />'
    )


def _wipe(content: str, delay: float, duration: float = 0.6) -> str:
    """Reveal left to right, like a column being set."""
    return (
        f'  <g class="left"{_anim("rc-wipe", duration, delay)}>'
        f"{content}</g>"
    )


def _slam(content: str, delay: float) -> str:
    return f'  <g class="in"{_anim("np-slam", 0.45, delay)}>{content}</g>'


def _fade(content: str, delay: float) -> str:
    return f'  <g{_anim("rc-fade", 0.4, delay, "linear")}>{content}</g>'


def _copy_lines(x: float, y: float, w: float, count: int, seed: str,
                step: float = 22, last_short: bool = True) -> str:
    """Grey bars standing in for body copy in a column."""
    digest = hashlib.sha256(seed.encode("utf-8")).digest()
    bars = []
    for i in range(count):
        frac = 0.82 + (digest[i % len(digest)] % 18) / 100
        if last_short and i == count - 1:
            frac = 0.45
        bars.append(
            f'<rect x="{x:g}" y="{y + i * step:g}" '
            f'width="{w * min(1.0, frac):.1f}" height="8" rx="2" '
            f'fill="{GREY}" />'
        )
    return "".join(bars)


def _kicker(x: float, y: float, label: str, fonts: PosterFonts,
            color: str = RED) -> str:
    """Section label on a solid bar."""
    w = _text_width(label, fonts.black, 22, 3) + 28
    return (
        f'<rect x="{x:g}" y="{y - 26:g}" width="{w:.1f}" height="36" '
        f'fill="{color}" />'
        + _text(x + 14, y, label, 22, PAPER, extra=' letter-spacing="3"')
    )


def _ease_out_values(target: int, steps: int = 8) -> list[int]:
    if target <= 0:
        return [0]
    vals: list[int] = []
    for i in range(steps):
        p = i / (steps - 1)
        v = target if i == steps - 1 else round(target * (1 - (1 - p) ** 2))
        if not vals or v > vals[-1]:
            vals.append(v)
    if vals[-1] != target:
        vals.append(target)
    return vals


def _step_css(name: str, dur: float, delay: float) -> str:
    return (
        f' style="animation: {name} {dur:.2f}s steps(1, end) '
        f'{delay:.2f}s 1 both;"'
    )


def _count_up(x: float, y: float, target: int, fmt, size: float, color: str,
              delay: float, duration: float = 0.85, anchor: str = "start",
              extra: str = "") -> str:
    """Pure-CSS ease-out count-up via steps(1, end)."""
    vals = _ease_out_values(target, 8)
    if len(vals) <= 1:
        return _text(x, y, fmt(target), size, color, 900, anchor, extra)
    parts: list[str] = []
    m = len(vals)
    times = [delay + duration * ((i / (m - 1)) ** 1.35) for i in range(m)]
    for i, val in enumerate(vals):
        node = _text(x, y, fmt(val), size, color, 900, anchor, extra)
        if i < m - 1:
            dur = max(0.04, times[i + 1] - times[i])
            parts.append(
                f'<g{_step_css("np-slot", dur, times[i])}>{node}</g>'
            )
        else:
            parts.append(
                f'<g{_step_css("np-hold", 0.01, times[i])}>{node}</g>'
            )
    return "".join(parts)


def _masthead(icons_dir: Path, index: int, text: SlideText,
              fonts: PosterFonts, edition: str) -> list[str]:
    """Top of every page: edition / page row, the "MWG RECAP" nameplate,
    double rule, dateline."""
    year = text.fill(text.year)
    nameplate = "MWG RECAP"
    name_px = _fit(nameplate, fonts.black, 112, WIDTH - 200, -0.02)
    page = f"TRANG {index + 1:02d}/{SLIDE_COUNT:02d}"
    return [
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
        'fill="url(#np-paper)" />',
        _fade(
            _text(LEFT, 70, f"SỐ ĐẶC BIỆT · {year}", 20, INK, 600,
                  extra=' letter-spacing="3"')
            + _text(RIGHT, 70, page, 20, INK, 600, "end",
                    ' letter-spacing="3"')
            + _rule(LEFT, RIGHT, 88, 2), 0.05,
        ),
        _slam(
            _image_centered(icons_dir / "mwg_logo.png", LEFT + 70, 150, 132)
            + _text(450 + 50, 184, nameplate, name_px, INK, anchor="middle",
                    extra=f' letter-spacing="{-0.02 * name_px:.2f}"'),
            0.1,
        ),
        _wipe(
            _rule(LEFT, RIGHT, 212, 7) + _rule(LEFT, RIGHT, 224, 2)
            + _text(LEFT, 254, f"Năm {year}", 20, INK, 600,
                    extra=' letter-spacing="2"')
            + _text(450, 254, edition, 20, RED, 900, "middle",
                    ' letter-spacing="4"')
            + _text(RIGHT, 254, "Phát hành: MWG", 20, INK, 600, "end",
                    ' letter-spacing="2"')
            + _rule(LEFT, RIGHT, 270, 2), 0.2,
        ),
    ]


def _footer(text: SlideText, last: bool = False) -> str:
    year = text.fill(text.year)
    more = "Hết · Hẹn gặp lại" if last else "Tiếp theo ở trang sau →"
    return _fade(
        _rule(LEFT, RIGHT, 1520, 2)
        + _text(LEFT, 1552, f"MWG RECAP · {year}", 20, MUTED, 600,
                extra=' letter-spacing="3"')
        + _text(RIGHT, 1552, more, 20, MUTED, 600,
                "end", ' letter-spacing="1"'),
        0.3,
    )


def _stamp(cx: float, cy: float, label: str, fonts: PosterFonts,
           rotation: float, delay: float, size: float = 40) -> str:
    """Red rubber stamp: double border, the label inside."""
    w = _text_width(label, fonts.black, size, 3) + 60
    h = size * 2.1
    return (
        f'  <g transform="rotate({rotation} {cx} {cy})">'
        f'<g class="in"{_anim("np-stamp", 0.5, delay)}>'
        f'<rect x="{cx - w / 2:.1f}" y="{cy - h / 2:.1f}" width="{w:.1f}" '
        f'height="{h:.1f}" rx="10" fill="none" stroke="{RED}" '
        'stroke-width="6" />'
        f'<rect x="{cx - w / 2 + 9:.1f}" y="{cy - h / 2 + 9:.1f}" '
        f'width="{w - 18:.1f}" height="{h - 18:.1f}" rx="5" fill="none" '
        f'stroke="{RED}" stroke-width="2" />'
        + _text(cx, cy + size * 0.36, label, size, RED, anchor="middle",
                extra=' letter-spacing="3"')
        + "</g></g>"
    )


def _round_stamp(cx: float, cy: float, r: float, label: str,
                 delay: float, rotation: float = -12) -> str:
    return (
        f'  <g transform="rotate({rotation} {cx} {cy})">'
        f'<g class="in"{_anim("np-stamp", 0.5, delay)}>'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{RED}" />'
        f'<circle cx="{cx}" cy="{cy}" r="{r - 8}" fill="none" '
        f'stroke="{PAPER}" stroke-width="2" />'
        + _text(cx, cy + r * 0.3, label, r * 0.86, PAPER, anchor="middle",
                extra=' letter-spacing="-1"')
        + "</g></g>"
    )


def _halftone_box(x: float, y: float, w: float, h: float,
                  red: bool = False, opacity: float = 0.35) -> str:
    fill = "url(#ht-red)" if red else "url(#ht)"
    return (
        f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" '
        f'fill="{fill}" opacity="{opacity}" />'
        f'<rect x="{x + 1:g}" y="{y + 1:g}" width="{w - 2:g}" '
        f'height="{h - 2:g}" fill="none" stroke="{INK}" stroke-width="2" />'
    )


def _caption(x: float, y: float, value: str, w: float,
             fonts: PosterFonts) -> str:
    size = _fit(value, fonts.semibold, 19, w, min_size=14)
    return _text(x, y, value, size, MUTED, 600)


# ------------------------------------------------------------- image_1


def build_cover_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 1: the front page: headline, the year in a halftone picture
    box, two columns of copy and the start stamp."""
    year = text.fill(text.year)
    body = _masthead(icons_dir, 0, text, fonts, "ẤN BẢN CUỐI NĂM")
    body.append(_fade(_kicker(LEFT, 330, "TIN NÓNG", fonts), 0.35))
    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.black, 132, WIDTH, -0.03) for line in lines)
    for i, line in enumerate(lines):
        body.append(_slam(
            _text(LEFT - 4, 460 + i * size * 1.0, line, size, INK,
                  extra=f' letter-spacing="{-0.03 * size:.2f}"'),
            0.45 + i * 0.15,
        ))
    top = 460 + size * 1.0 + 50
    body.append(_wipe(
        _rule(LEFT, LEFT + 180, top - 8, 6, RED)
        + _rule(LEFT, RIGHT, top, 3), 0.8,
    ))

    # Picture box with the year, caption; side column
    bx, bw, bh = LEFT, 520, 440
    by = top + 24
    year_px = _fit(year, fonts.black, 230, bw - 40, -0.04)
    body.append(_fade(
        _halftone_box(bx, by, bw, bh)
        + f'<circle cx="{bx + bw - 90}" cy="{by + 100}" r="62" '
        'fill="url(#ht-red)" />'
        + _text(bx + bw / 2, by + bh / 2 + 0.36 * year_px, year, year_px,
                INK, anchor="middle",
                extra=f' letter-spacing="{-0.04 * year_px:.2f}"')
        + _caption(bx, by + bh + 32,
                   f"Ảnh: một năm mua sắm cùng MWG, {year}.", bw, fonts),
        0.95,
    ))
    cx = bx + bw + 30
    cw = RIGHT - cx
    body.append(_fade(_vrule(cx - 15, by, by + bh + 40), 1.0))
    sub = _wrap("Hành trình mua sắm của bạn", fonts.black, 32, cw)[:3]
    body.append(_wipe(
        "".join(_text(cx, by + 30 + i * 38, line, 32, INK)
                for i, line in enumerate(sub))
        + _copy_lines(cx, by + 30 + len(sub) * 38, cw, 12, "cover-a"),
        1.1, 0.8,
    ))

    # Lower band: three columns of copy, the stamp over them
    ly = by + bh + 80
    body.append(_wipe(_rule(LEFT, RIGHT, ly, 2), 1.3))
    col_w = (WIDTH - 60) / 3
    cols = []
    for c in range(3):
        x = LEFT + c * (col_w + 30)
        if c:
            cols.append(_vrule(x - 15, ly + 20, 1490))
        cols.append(_copy_lines(x, ly + 30, col_w,
                                int((1490 - ly - 40) // 22), f"cover-{c}"))
    body.append(_wipe("".join(cols), 1.4, 0.9))
    label = text.fill(text.cover_ribbon)
    body.append(_stamp(450, ly + (1490 - ly) / 2 + 10, label, fonts, -7,
                       2.0, _fit(label, fonts.black, 52, 560)))
    body.append(_footer(text))
    return _svg(width, height, body, _HALFTONE, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_2


def _table_row(y: float, label: str, raw_val: int, color: str,
               fonts: PosterFonts, delay: float,
               max_px: float = 70) -> str:
    x0, x1 = LEFT + 30, RIGHT - 30
    label_w = _text_width(label, fonts.black, 26, 3)
    value = format_money(raw_val)
    value_px = _fit(value, fonts.black, max_px, x1 - x0, -0.02)
    extra = f' letter-spacing="{-0.02 * value_px:.2f}"'
    return (
        _text(x0, y, label, 26, INK, extra=' letter-spacing="3"')
        + f'<path d="M{x0 + label_w + 14:.1f} {y - 7} H{x1}" stroke="{INK}" '
        'stroke-width="3" stroke-dasharray="2 8" stroke-linecap="round" />'
        + _count_up(x1, y + 12 + value_px, raw_val, format_money, value_px,
                    color, delay, 0.75, anchor="end", extra=extra)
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
    """Slide 2: the finance page: "Bạn đã chốt <count> giao dịch" as the
    headline, the total spend in a boxed table."""
    body = _masthead(icons_dir, 1, text, fonts, "TÀI CHÍNH")
    body.append(_fade(_kicker(LEFT, 330, "CHI TIÊU", fonts), 0.35))
    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    count = format_count(data.order_count)
    count_px = _fit(count, fonts.black, 300, WIDTH, -0.04)
    count_base = 470 + 0.74 * count_px
    body += [
        _slam(_text(LEFT, 420, title, _fit(title, fonts.black, 70, WIDTH),
                    INK, extra=' letter-spacing="-1"'), 0.45),
        _slam(_count_up(LEFT - 8, count_base, data.order_count, format_count,
                        count_px, INK, 0.6, 0.85,
                        extra=f' letter-spacing="{-0.04 * count_px:.2f}"'),
              0.6),
        _slam(_text(LEFT, count_base + 80, subtitle,
                    _fit(subtitle, fonts.black, 62, WIDTH), RED,
                    extra=' letter-spacing="-1"'), 0.85),
    ]

    # Boxed table
    ty = count_base + 150
    th = 340
    head = "BẢNG CHI TIÊU"
    table = (
        f'<rect x="{LEFT + 1}" y="{ty + 1}" width="{WIDTH - 2}" '
        f'height="{th - 2}" fill="none" stroke="{INK}" stroke-width="3" />'
        f'<rect x="{LEFT}" y="{ty}" width="8" height="{th}" fill="{RED}" />'
        f'<rect x="{LEFT}" y="{ty}" width="{WIDTH}" height="56" '
        f'fill="{INK}" />'
        + _text(LEFT + 30, ty + 38, head, 24, PAPER,
                extra=' letter-spacing="4"')
        + _text(RIGHT - 30, ty + 38, "ĐƠN VỊ: ĐỒNG", 20, PAPER, 600, "end",
                ' letter-spacing="3"')
        + _table_row(ty + 140, text.fill(text.spend_label),
                     data.total_spend, INK, fonts, 1.2, max_px=120)
    )
    body.append(_wipe(table, 1.0, 0.8))
    cy = ty + th + 34
    if cy < 1490:
        col_w = (WIDTH - 30) / 2
        lines = int((1490 - cy) // 22)
        body.append(_wipe(
            _copy_lines(LEFT, cy, col_w, lines, "spend-a")
            + _vrule(LEFT + col_w + 15, cy - 6, 1490)
            + _copy_lines(LEFT + col_w + 30, cy, col_w, lines, "spend-b"),
            1.5, 0.8,
        ))
    body.append(_footer(text))
    return _svg(width, height, body, _HALFTONE, _css(fonts, (600, 900)))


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
    """Slide 3: the classifieds: "n/6 chuỗi MWG" and one ad box per chain;
    the visited ones carry the logo and a red stamp, the others are
    greyed with a dashed border."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    body = _masthead(icons_dir, 2, text, fonts, "RAO VẶT")
    lines = text.lines(text.network_title)[:2]
    size = min(_fit(line, fonts.black, 76, 500, -0.02) for line in lines)
    for i, line in enumerate(lines):
        body.append(_slam(
            _text(LEFT, 350 + i * size * 1.02, line, size, INK,
                  extra=f' letter-spacing="{-0.02 * size:.2f}"'),
            0.4 + i * 0.12,
        ))
    # count box on the right
    count = f"{len(visited_set)}/{len(CHAINS)}"
    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    bx, bw = 600, RIGHT - 600
    count_px = _fit(count, fonts.black, 120, bw - 30, -0.03)
    hit_times = [
        1.55 + i * 0.14 for i, c in enumerate(CHAINS) if c in visited_set
    ]
    if not hit_times:
        ratio_svg = _text(bx + bw / 2, 292 + 40 + 0.72 * count_px,
                          f"0/{len(CHAINS)}", count_px, PAPER,
                          anchor="middle",
                          extra=f' letter-spacing="{-0.03 * count_px:.2f}"')
    else:
        times = [0.6] + hit_times
        rparts: list[str] = []
        for k in range(len(hit_times) + 1):
            node = _text(bx + bw / 2, 292 + 40 + 0.72 * count_px,
                         f"{k}/{len(CHAINS)}", count_px, PAPER,
                         anchor="middle",
                         extra=f' letter-spacing="{-0.03 * count_px:.2f}"')
            if k < len(hit_times):
                dur = max(0.05, times[k + 1] - times[k])
                rparts.append(
                    f'<g{_step_css("np-slot", dur, times[k])}>{node}</g>'
                )
            else:
                rparts.append(
                    f'<g{_step_css("np-hold", 0.01, times[k])}>{node}</g>'
                )
        ratio_svg = "".join(rparts)
    body.append(_slam(
        f'<rect x="{bx}" y="292" width="{bw}" height="{230 if unit else 190}"'
        f' fill="{RED}" />'
        + ratio_svg
        + (_text(bx + bw / 2, 292 + 200, unit,
                 _fit(unit, fonts.black, 34, bw - 30), PAPER,
                 anchor="middle") if unit else ""),
        0.6,
    ))
    body.append(_wipe(
        _rule(LEFT, RIGHT, 560, 7) + _rule(LEFT, RIGHT, 572, 2)
        + _text(LEFT, 610, "CÁC CHUỖI MWG", 24, INK,
                extra=' letter-spacing="4"')
        + _text(RIGHT, 610, "● đã mua   ○ chưa mua", 20, MUTED, 600, "end"),
        0.8,
    ))

    for i, chain in enumerate(CHAINS):
        lit = chain in visited_set
        x, y = AD_X[i % 2], AD_Y[i // 2]
        logo = brands_dir / f"{chain}.png"
        ratio = _image_ratio(str(logo))
        logo_w = min(AD_W - 110, (AD_H - 90) / ratio)
        state = "lit" if lit else "dim"
        number = _text(x + 18, y + 34, f"Mục {i + 1:02d}", 18, MUTED, 600,
                       extra=' letter-spacing="2"')
        if lit:
            ad = (
                f'<rect x="{x + 1.5}" y="{y + 1.5}" width="{AD_W - 3}" '
                f'height="{AD_H - 3}" fill="none" stroke="{INK}" '
                'stroke-width="3" />'
                f'<rect x="{x + 1.5}" y="{y + 1.5}" width="7" '
                f'height="{AD_H - 3}" fill="{RED}" />'
                + number
                + _image_centered(logo, x + AD_W / 2, y + AD_H / 2 + 16,
                                  logo_w)
            )
        else:
            ad = (
                f'<rect x="{x + 1.5}" y="{y + 1.5}" width="{AD_W - 3}" '
                f'height="{AD_H - 3}" fill="none" stroke="{MUTED}" '
                'stroke-width="2" stroke-dasharray="8 7" />'
                + number
                + _image_centered(logo, x + AD_W / 2, y + AD_H / 2 + 16,
                                  logo_w,
                                  ' filter="url(#grey)" opacity="0.3"')
            )
        body.append(
            f'  <g class="in station {state}-{chain}"'
            f'{_anim("rc-fade", 0.4, 1.0 + i * 0.12, "linear")}>{ad}</g>'
        )
        if lit:
            body.append(_round_stamp(x + AD_W - 46, y + 44, 34, "✓",
                                     1.5 + i * 0.14))
    cy = AD_Y[-1] + AD_H + 40
    lines_n = int((1490 - cy) // 22)
    if lines_n > 0:
        col_w = (WIDTH - 60) / 3
        body.append(_wipe("".join(
            _copy_lines(LEFT + c * (col_w + 30), cy, col_w, lines_n,
                        f"net-{c}")
            for c in range(3)
        ), 1.8, 0.8))
    body.append(_footer(text))
    defs = _HALFTONE + (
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
    """Slide 4: the lead story: the title as headline, the chain's logo as
    the front-page photo with a red "#1" stamp, its name and orders."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    body = _masthead(icons_dir, 3, text, fonts, "TIÊU ĐIỂM")
    body.append(_fade(_kicker(LEFT, 330, "ĐỘC QUYỀN", fonts), 0.35))
    lines = _wrap(text.fill(text.top_chain_title), fonts.black, 60,
                  WIDTH)[:2]
    for i, line in enumerate(lines):
        body.append(_slam(
            _text(LEFT, 410 + i * 66, line, 60, INK,
                  extra=' letter-spacing="-1"'),
            0.45 + i * 0.12,
        ))
    py = 410 + len(lines) * 66 - 20
    ph = 420
    logo = brands_dir / f"{chain}.png"
    ratio = _image_ratio(str(logo))
    cw, ch = 560, 240
    logo_w = min(cw - 100, (ch - 80) / ratio)
    body.append(_fade(
        _halftone_box(LEFT, py, WIDTH, ph, opacity=0.3)
        + f'<path d="M{LEFT} {py + 36} V{py} H{LEFT + 36} '
        f'M{RIGHT - 36} {py + ph} H{RIGHT} V{py + ph - 36}" fill="none" '
        f'stroke="{RED}" stroke-width="6" />'
        + f'<rect x="{450 - cw / 2 + 12}" y="{py + ph / 2 - ch / 2 + 12}" '
        f'width="{cw}" height="{ch}" fill="{INK}" />'
        f'<rect x="{450 - cw / 2}" y="{py + ph / 2 - ch / 2}" width="{cw}" '
        f'height="{ch}" fill="{PAPER}" stroke="{INK}" stroke-width="3" />'
        + _image_centered(logo, 450, py + ph / 2, logo_w)
        + _caption(LEFT, py + ph + 32,
                   f"Ảnh: {chain_label}, chuỗi được bạn ghé nhiều nhất.",
                   WIDTH, fonts),
        0.8,
    ))
    body.append(_round_stamp(RIGHT - 90, py + 80, 72, "#1", 1.3, 10))
    name_px = _fit(chain_label, fonts.black, 108, WIDTH, -0.03)
    ny = py + ph + 64 + 0.74 * name_px
    body.append(_slam(
        _text(LEFT - 4, ny, chain_label, name_px, INK,
              extra=f' letter-spacing="{-0.03 * name_px:.2f}"'),
        1.5,
    ))
    body.append(_wipe(_rule(LEFT, LEFT + 220, ny + 18, 6, RED), 1.65))
    label = text.fill(text.top_chain_orders, orders=orders)
    label_px = _fit(label, fonts.black, 52, WIDTH - 60)
    lw = _text_width(label, fonts.black, label_px) + 60
    body.append(_slam(
        f'<rect x="{LEFT}" y="{ny + 36}" width="{lw:.1f}" height="'
        f'{label_px + 44:.1f}" fill="{RED}" />'
        + _text(LEFT + 30, ny + 36 + label_px * 0.86 + 18, label, label_px,
                PAPER),
        1.75,
    ))
    cy = ny + 36 + label_px + 44 + 40
    lines_n = int((1490 - cy) // 22)
    if lines_n > 0:
        col_w = (WIDTH - 60) / 3
        body.append(_wipe("".join(
            _copy_lines(LEFT + c * (col_w + 30), cy, col_w, lines_n,
                        f"top-{c}")
            for c in range(3)
        ), 1.9, 0.8))
    body.append(_footer(text))
    return _svg(width, height, body, _HALFTONE, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_5


def _firework(cx: float, cy: float, r: float, color: str,
              delay: float = 1.2) -> str:
    rays = []
    for k in range(16):
        a = math.radians(k * 22.5)
        r0 = r * (0.3 if k % 2 else 0.2)
        r1 = r * (1.0 if k % 2 else 0.78)
        rays.append(
            f'<path d="M{cx + math.cos(a) * r0:.1f} '
            f'{cy + math.sin(a) * r0:.1f} L{cx + math.cos(a) * r1:.1f} '
            f'{cy + math.sin(a) * r1:.1f}" stroke="{color}" '
            'stroke-width="6" stroke-linecap="round" pathLength="100" '
            'stroke-dasharray="100" stroke-dashoffset="100"'
            f'{_anim("rc-draw", 0.55, delay + (k % 4) * 0.05)} />'
        )
    return "".join(rays)


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 5: the Tết edition: fireworks in a halftone box, the greeting
    as headline, the new year huge in red and the wish."""
    year = text.fill(text.next_year)
    body = _masthead(icons_dir, 4, text, fonts, "ẤN BẢN TẾT")
    body.append(_fade(_kicker(LEFT, 330, "XUÂN " + year, fonts), 0.35))
    title = text.fill(text.outro_title)
    title_px = _fit(title, fonts.black, 92, WIDTH, -0.03)
    body.append(_slam(
        _text(LEFT - 4, 440, title, title_px, INK,
              extra=f' letter-spacing="{-0.03 * title_px:.2f}"'),
        0.45,
    ))
    year_px = _fit(year, fonts.black, 330, WIDTH, -0.05)
    yb = 470 + 0.74 * year_px
    body.append(_slam(
        _text(450, yb, year, year_px, RED, anchor="middle",
              extra=f' letter-spacing="{-0.05 * year_px:.2f}"'),
        0.7,
    ))
    wish = text.fill(text.outro_wish)
    wish_px = _fit(wish, fonts.semibold, 36, WIDTH, min_size=24)
    body.append(_wipe(
        _rule(LEFT, RIGHT, yb + 44, 4, RED)
        + _text(450, yb + 102, wish, wish_px, INK, 600, "middle")
        + _rule(LEFT, RIGHT, yb + 136, 4, RED),
        1.0,
    ))
    # picture box with fireworks, side column with the logo
    py = yb + 170
    ph = 1490 - py - 50
    bw = 520
    body.append(_fade(
        _halftone_box(LEFT, py, bw, ph, opacity=0.22)
        + f'<path d="M{LEFT} {py + 30} V{py} H{LEFT + 30} '
        f'M{LEFT + bw - 30} {py + ph} H{LEFT + bw} V{py + ph - 30}" '
        f'fill="none" stroke="{RED}" stroke-width="5" />'
        + _firework(LEFT + 170, py + ph * 0.42, min(130, ph * 0.36), RED, 1.2)
        + _firework(LEFT + 380, py + ph * 0.62, min(90, ph * 0.26), INK, 1.45)
        + _firework(LEFT + 370, py + ph * 0.26, min(58, ph * 0.18), RED, 1.65)
        + _caption(LEFT, py + ph + 32, f"Ảnh: pháo hoa đón năm {year}.",
                   bw, fonts),
        1.15,
    ))
    cx = LEFT + bw + 30
    cw = RIGHT - cx
    body.append(_fade(_vrule(cx - 15, py, py + ph + 40), 1.3))
    body.append(_wipe(
        f'<rect x="{cx}" y="{py}" width="{cw}" height="120" fill="{INK}" />'
        + _image_centered(icons_dir / "mwg_logo.png", cx + cw / 2,
                          py + 60, min(220, cw - 60))
        + _copy_lines(cx, py + 150, cw, max(1, int((ph - 150) // 22)),
                      "outro"),
        1.4, 0.8,
    ))
    body.append(_footer(text, last=True))
    return _svg(width, height, body, _HALFTONE, _css(fonts, (600, 900)))
