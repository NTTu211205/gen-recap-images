# The 5 recap slides in a 1920s Art Deco style: ink black and midnight teal
# grounds with champagne gold and cream linework. Sunray fans, stepped
# (ziggurat) plaques, chevrons, thin double rules, geometric corner
# ornaments and strictly symmetric, centred compositions. No 3D artwork.
#   image_1  cover: "Cùng MWG nhìn lại", the year on a gold sunray fan and a
#            stepped "BẮT ĐẦU NÀO" plaque
#   image_2  the order count in a stepped gold plaque, savings and total
#            spend on cream cartouches
#   image_3  "n/6 chuỗi MWG" and the 6 chains as deco cartouches, the
#            visited ones cream with a gold check
#   image_4  the most bought chain: "#1" medallion, logo cartouche on a
#            turning sunburst, name and order count
#   image_5  the greeting over a rising gold fan
# Every slide has the double gold frame with stepped corners, the MWG
# cartouche + "RECAP <year>" header and a "0n — 05" footer.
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

INK = "#0d0d0f"
TEAL = "#0f3b3a"
GOLD = "#d4af6a"
CREAM = "#f3e6c8"
GOLD_DIM = "rgba(212,175,106,0.35)"

SLIDE_ICONS = ("mwg_logo.png",)
SLIDE_COUNT = 5
TEXT_W = 740  # widest line, centred inside the frame

# image_3 cartouches
CART_W, CART_H = 360, 150
CART_X = (75, 465)
CART_Y = (690, 870, 1050)

_DECO_DEFS = (
    '    <linearGradient id="dk-gold" x1="0" y1="0" x2="1" y2="1">'
    '<stop offset="0%" stop-color="#faebc2" />'
    '<stop offset="35%" stop-color="#d4af6a" />'
    '<stop offset="70%" stop-color="#a87e38" />'
    '<stop offset="100%" stop-color="#f6e2ad" /></linearGradient>\n'
    '    <linearGradient id="dk-foil" x1="0" y1="0" x2="1" y2="1">'
    '<stop offset="0%" stop-color="#fff4d2" stop-opacity="0" />'
    '<stop offset="50%" stop-color="#fff4d2" stop-opacity="0.22" />'
    '<stop offset="100%" stop-color="#fff4d2" stop-opacity="0" />'
    "</linearGradient>\n"
    '    <radialGradient id="dk-glow" cx="50%" cy="46%" r="58%">'
    '<stop offset="0%" stop-color="#d4af6a" stop-opacity="0.2" />'
    '<stop offset="100%" stop-color="#d4af6a" stop-opacity="0" />'
    "</radialGradient>"
)

_EXTRA_CSS = """
  .fan { transform-box: fill-box; transform-origin: center bottom; }
  @keyframes dk-fan {
    from { opacity: 0; transform: scale(0.2); }
    to { opacity: 1; transform: none; }
  }
  @keyframes dk-shimmer {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.72; }
  }
  @keyframes dk-spin { to { transform: rotate(360deg); } }
  @keyframes dk-sweep {
    0% { transform: translateX(-960px); }
    100% { transform: translateX(960px); }
  }
  @keyframes dk-twinkle {
    0%, 100% { opacity: 0.35; transform: scale(0.75); }
    50% { opacity: 1; transform: scale(1.15); }
  }
  @keyframes dk-step-on {
    0% { opacity: 1; }
    100% { opacity: 0; }
  }
  @keyframes dk-step-hold {
    from { opacity: 0; }
    to { opacity: 1; }
  }
"""


# ------------------------------------------------------------------ helpers


def _css(fonts: PosterFonts, weights: tuple[int, ...]) -> str:
    return _font_face_css(fonts, weights) + _EXTRA_CSS


def _draw(delay: float, duration: float = 1.4) -> str:
    """Attributes + animation for a line that draws itself."""
    return (
        ' pathLength="1000" stroke-dasharray="1000" stroke-dashoffset="1000"'
        + _anim("rc-draw", duration, delay, "ease-in-out")
    )


def _plaque_points(cx: float, cy: float, w: float, h: float,
                   s: float) -> str:
    """Rectangle with 2-step (ziggurat) notched corners."""
    x, y = cx - w / 2, cy - h / 2
    pts = (
        (x + 2 * s, y), (x + w - 2 * s, y), (x + w - 2 * s, y + s),
        (x + w - s, y + s), (x + w - s, y + 2 * s), (x + w, y + 2 * s),
        (x + w, y + h - 2 * s), (x + w - s, y + h - 2 * s),
        (x + w - s, y + h - s), (x + w - 2 * s, y + h - s),
        (x + w - 2 * s, y + h), (x + 2 * s, y + h), (x + 2 * s, y + h - s),
        (x + s, y + h - s), (x + s, y + h - 2 * s), (x, y + h - 2 * s),
        (x, y + 2 * s), (x + s, y + 2 * s), (x + s, y + s),
        (x + 2 * s, y + s),
    )
    return " ".join(f"{px:.1f} {py:.1f}" for px, py in pts)


def _plaque(cx: float, cy: float, w: float, h: float, s: float = 14,
            fill: str = "none", stroke: str = GOLD, width: float = 3,
            extra: str = "") -> str:
    stroke_attr = (
        f' stroke="{stroke}" stroke-width="{width:g}" '
        'stroke-linejoin="miter"' if stroke != "none" else ""
    )
    return (
        f'<polygon points="{_plaque_points(cx, cy, w, h, s)}" '
        f'fill="{fill}"{stroke_attr}{extra} />'
    )


def _fan(cx: float, cy: float, r: float, rays: int, start: float,
         end: float, color: str, opacity: float) -> str:
    """Alternating sunray wedges from (cx, cy) between two angles
    (degrees, 0 = right, counter-clockwise up = negative)."""
    step = (end - start) / rays
    wedges = []
    for i in range(0, rays, 2):
        a0 = math.radians(start + i * step)
        a1 = math.radians(start + (i + 1) * step)
        wedges.append(
            f"M{cx:g} {cy:g} L{cx + r * math.cos(a0):.1f} "
            f"{cy + r * math.sin(a0):.1f} L{cx + r * math.cos(a1):.1f} "
            f"{cy + r * math.sin(a1):.1f} Z"
        )
    return (
        f'<path d="{" ".join(wedges)}" fill="{color}" '
        f'opacity="{opacity:g}" />'
    )


def _arcs(cx: float, cy: float, radii: Sequence[float], color: str,
          delay: float) -> str:
    """Concentric upper half circles, drawing themselves."""
    return "".join(
        f'<path d="M{cx - r:g} {cy:g} A{r:g} {r:g} 0 0 1 {cx + r:g} {cy:g}" '
        f'fill="none" stroke="{color}" stroke-width="2"'
        f'{_draw(delay + i * 0.15, 1.2)} />'
        for i, r in enumerate(radii)
    )


def _chevrons(cx: float, y: float, count: int = 5, color: str = GOLD,
              delay: float = 0.0) -> str:
    """A row of small chevrons centred on cx."""
    gap = 26
    left = cx - (count - 1) * gap / 2
    parts = "".join(
        f'<path d="M{left + i * gap - 9:.1f} {y - 7} L{left + i * gap:.1f} '
        f'{y + 5} L{left + i * gap + 9:.1f} {y - 7}" fill="none" '
        f'stroke="{color}" stroke-width="3" stroke-linejoin="miter" />'
        for i in range(count)
    )
    return f'  <g{_anim("rc-fade", 0.5, delay, "linear")}>{parts}</g>'


def _double_rule(x0: float, x1: float, y: float, delay: float) -> str:
    return (
        f'  <path d="M{x0:g} {y:g} H{x1:g}" stroke="{GOLD}" '
        f'stroke-width="2"{_draw(delay, 0.9)} />\n'
        f'  <path d="M{x0 + 30:g} {y + 9:g} H{x1 - 30:g}" stroke="{GOLD}" '
        f'stroke-width="1"{_draw(delay + 0.15, 0.9)} />'
    )


def _diamond(cx: float, cy: float, r: float, fill: str = GOLD) -> str:
    return (
        f'<polygon points="{cx:g} {cy - r:g} {cx + r:g} {cy:g} {cx:g} '
        f'{cy + r:g} {cx - r:g} {cy:g}" fill="{fill}" />'
    )


def _corner() -> str:
    """Stepped ornament for the top left corner (mirrored for the rest)."""
    lines = []
    for k in range(3):
        a = 52 + k * 13
        length = 92 - k * 26
        lines.append(
            f'<path d="M{a} {a + length} V{a} H{a + length}" fill="none" '
            f'stroke="{GOLD}" stroke-width="{3 - k * 0.8:.1f}" />'
        )
    return "".join(lines) + _diamond(98, 98, 7)


def _frame(index: int, icons_dir: Path, text: SlideText) -> list[str]:
    """Double gold frame, corner ornaments, header cartouche, footer."""
    corner = _corner()
    corners = "".join(
        f'<g transform="{t}">{corner}</g>'
        for t in ("", f"translate({CANVAS_W} 0) scale(-1 1)",
                  f"translate(0 {CANVAS_H}) scale(1 -1)",
                  f"translate({CANVAS_W} {CANVAS_H}) scale(-1 -1)")
    )
    label = f"RECAP {text.fill(text.year)}"
    page = f"0{index + 1} — 0{SLIDE_COUNT}"
    return [
        f'  <rect x="24" y="24" width="{CANVAS_W - 48}" '
        f'height="{CANVAS_H - 48}" fill="none" stroke="{GOLD}" '
        f'stroke-width="2"{_draw(0.0, 1.6)} />',
        f'  <rect x="36" y="36" width="{CANVAS_W - 72}" '
        f'height="{CANVAS_H - 72}" fill="none" stroke="{GOLD_DIM}" '
        f'stroke-width="1"{_draw(0.2, 1.6)} />',
        f'  <g{_anim("rc-fade", 0.6, 0.4, "linear")}>{corners}</g>',
        f'  <g class="in"{_anim("rc-drop", 0.5, 0.1)}>'
        + _plaque(450, 104, 236, 80, 8, CREAM, GOLD, 3)
        + _image_centered(icons_dir / "mwg_logo.png", 450, 104, 160)
        + "</g>",
        f'  <g{_anim("rc-fade", 0.5, 0.3, "linear")}>'
        + _diamond(450 - 118, 180, 5) + _diamond(450 + 118, 180, 5)
        + _text(450, 188, label, 22, GOLD, 600, "middle",
                ' letter-spacing="6"')
        + "</g>",
        f'  <g{_anim("rc-fade", 0.5, 0.5, "linear")}>'
        f'<path d="M300 1518 H392 M508 1518 H600" stroke="{GOLD}" '
        'stroke-width="2" />'
        + _text(450, 1526, page, 22, GOLD, 600, "middle",
                ' letter-spacing="4"')
        + "</g>",
    ]


def _background(color: str) -> list[str]:
    return [
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" fill="{color}" />',
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
        'fill="url(#dk-glow)" />',
    ]


def _foil_sweep(delay: float = 1.4) -> str:
    """Diagonal metallic champagne foil sheen sweeping across the slide."""
    return (
        f'  <g{_loop("dk-sweep", 6.2, delay, "ease-in-out")}>'
        '<polygon points="-240,0 120,0 -220,1600 -580,1600" '
        'fill="url(#dk-foil)" /></g>'
    )


def _starburst(cx: float, cy: float, r: float, delay: float = 0.0) -> str:
    """Radiant 8-point Art Deco diamond starburst."""
    pts = []
    for i in range(16):
        rad = r if i % 4 == 0 else (r * 0.52 if i % 2 == 0 else r * 0.16)
        a = math.radians(-90 + i * 22.5)
        pts.append(
            f"{cx + rad * math.cos(a):.1f} {cy + rad * math.sin(a):.1f}"
        )
    return (
        f'  <g class="in"{_anim("rc-pop", 0.5, delay)}>'
        f'<g class="in"{_loop("dk-twinkle", 2.8, delay, "ease-in-out")}>'
        f'<polygon points="{" ".join(pts)}" fill="url(#dk-gold)" /></g></g>'
    )


def _countup_values(target: int, steps: int = 8) -> list[int]:
    """Ease-out integer progression ending at target."""
    if target <= 0:
        return [0]
    vals: list[int] = [0]
    for i in range(1, steps):
        frac = 1 - (1 - i / steps) ** 2
        v = int(round(target * frac))
        if v > vals[-1] and v < target:
            vals.append(v)
    vals.append(target)
    return vals


def _stepped_frames(
    frames: Sequence[str], start: float, dur: float,
) -> str:
    """Pure-CSS steps(1, end) sequence holding the final frame."""
    if len(frames) <= 1:
        return frames[0] if frames else ""
    slot = dur / (len(frames) - 1)
    parts = []
    for i, content in enumerate(frames[:-1]):
        t = start + i * slot
        style = (
            f' style="opacity:0;animation:dk-step-on {slot:.3f}s '
            f'steps(1, end) {t:.3f}s 1;"'
        )
        parts.append(f"<g{style}>{content}</g>")
    t_end = start + (len(frames) - 1) * slot
    end_style = (
        f' style="opacity:0;animation:dk-step-hold 0.01s '
        f'steps(1, end) {t_end:.3f}s 1 forwards;"'
    )
    parts.append(f"<g{end_style}>{frames[-1]}</g>")
    return "".join(parts)


def _centered(lines: Sequence[str], top: float, size: float, color: str,
              delay: float, step: float = 1.1, weight: int = 900,
              tracking: float = -0.01) -> list[str]:
    return [
        f'  <g class="in"{_anim("rc-rise", 0.55, delay + i * 0.12)}>'
        + _text(450, top + i * size * step, line, size, color, weight,
                "middle", f' letter-spacing="{tracking * size:.2f}"')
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
    """Slide 1: ink ground, the title, the year in gold on a sunray fan,
    chevrons and the stepped start plaque."""
    body = _background(INK)
    body += _frame(0, icons_dir, text)

    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.black, 86, TEXT_W) for line in lines)
    body += _centered(lines, 400, size, CREAM, 0.4)

    # Fan rising from the year's base line
    base = 980
    body.append(
        f'  <g class="fan"{_anim("dk-fan", 1.0, 0.6)}>'
        + _fan(450, base, 400, 24, 180, 360, GOLD, 0.16)
        + "</g>"
    )
    body.append(f"  <g>{_arcs(450, base, (150, 210, 270), GOLD_DIM, 0.8)}"
                "</g>")
    year = text.fill(text.year)
    year_px = _fit(year, fonts.black, 270, TEXT_W, -0.02)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.7, 1.0)}>'
        f'<g{_loop("dk-shimmer", 3.2, 2.0)}>'
        + _text(450, base - 26, year, year_px, "url(#dk-gold)",
                anchor="middle",
                extra=f' letter-spacing="{-0.02 * year_px:.2f}"')
        + "</g></g>"
    )
    body += [
        _starburst(148, 560, 26, 1.1),
        _starburst(752, 560, 26, 1.3),
    ]
    body.append(_double_rule(130, 770, base + 10, 1.2))
    body.append(_chevrons(450, base + 90, 7, GOLD, 1.5))

    # Start plaque
    label = text.fill(text.cover_ribbon)
    label_w = _text_width(label, fonts.semibold, 34, 5)
    w = max(420, label_w + 170)
    cy = 1250
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.6, 1.7)}>'
        + _plaque(450, cy, w, 104, 12, "none", "url(#dk-gold)", 3)
        + _plaque(450, cy, w - 24, 80, 8, "none", GOLD_DIM, 1.5)
        + _text(450 - 22, cy + 12, label, 34, GOLD, 600, "middle",
                ' letter-spacing="5"')
        + f'<path d="M{450 + label_w / 2 + 2:.1f} {cy - 10} l10 10 l-10 10 '
        f'M{450 + label_w / 2 + 18:.1f} {cy - 10} l10 10 l-10 10" '
        f'fill="none" stroke="{GOLD}" stroke-width="3" />'
        + "</g>"
    )
    body.append(_foil_sweep(1.8))
    return _svg(width, height, body, _DECO_DEFS, css=_css(fonts, (600, 900)))


# ------------------------------------------------------------- image_2


def _cartouche(cy: float, label: str, amount: int, value_color: str,
               fonts: PosterFonts, delay: float) -> str:
    """Cream stepped plaque with a small label and ease-out count-up."""
    w, h = 720, 180
    final = format_money(amount)
    value_px = _fit(final, fonts.black, 70, w - 140, -0.01)
    vals = _countup_values(max(0, int(amount)), steps=6)
    frames = [
        _text(450, cy + 48, format_money(v), value_px, value_color,
              anchor="middle",
              extra=f' letter-spacing="{-0.01 * value_px:.2f}"')
        for v in vals
    ]
    return (
        f'  <g class="in"{_anim("rc-rise", 0.6, delay)}>'
        + _plaque(450, cy, w, h, 16, CREAM, "url(#dk-gold)", 4)
        + _plaque(450, cy, w - 28, h - 28, 10, "none", TEAL, 1.5)
        + _diamond(450 - w / 2, cy, 12) + _diamond(450 + w / 2, cy, 12)
        + _text(450, cy - 26, label, 24, TEAL, 600, "middle",
                ' letter-spacing="6"')
        + _stepped_frames(frames, delay + 0.25, 0.7)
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
    """Slide 2: teal ground, the order count in a stepped gold plaque,
    savings and total spend on cream cartouches."""
    body = _background(TEAL)
    body += _frame(1, icons_dir, text)

    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    count = format_count(data.order_count)
    body += _centered([title], 300, _fit(title, fonts.semibold, 44, TEXT_W),
                      CREAM, 0.3, weight=600, tracking=0.02)
    count_px = _fit(count, fonts.black, 210, 560, -0.02)
    pcy = 480
    count_vals = _countup_values(max(0, int(data.order_count)), steps=8)
    count_frames = [
        _text(450, pcy + 0.36 * count_px, format_count(v), count_px, GOLD,
              anchor="middle",
              extra=f' letter-spacing="{-0.02 * count_px:.2f}"')
        for v in count_vals
    ]
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.7, 0.5)}>'
        + _plaque(450, pcy, 660, 270, 18, "none", "url(#dk-gold)", 4)
        + _plaque(450, pcy, 630, 240, 12, "none", GOLD_DIM, 1.5)
        + f'<g{_loop("dk-shimmer", 3.2, 2.0)}>'
        + _stepped_frames(count_frames, 0.65, 0.85)
        + "</g></g>"
    )
    body += _centered([subtitle], 690,
                      _fit(subtitle, fonts.black, 50, TEXT_W), CREAM, 0.8)
    body.append(_chevrons(450, 760, 5, GOLD, 1.0))
    body.append(_cartouche(900, text.fill(text.savings_label),
                           data.savings, TEAL, fonts, 1.1))
    body.append(_cartouche(1120, text.fill(text.spend_label),
                           data.total_spend, INK, fonts, 1.3))
    body.append(
        f'  <g class="fan"{_anim("dk-fan", 1.0, 1.5)}>'
        + _fan(450, 1450, 230, 16, 180, 360, GOLD, 0.2)
        + "</g>"
    )
    body.append(f"  <g>{_arcs(450, 1450, (90, 130), GOLD_DIM, 1.6)}</g>")
    body.append(_foil_sweep(1.9))
    return _svg(width, height, body, _DECO_DEFS, css=_css(fonts, (600, 900)))


# ------------------------------------------------------------- image_3


def _check(cx: float, cy: float, delay: float = 0.0) -> str:
    return (
        f'<g class="in"{_anim("rc-pop", 0.42, delay)}>'
        + _diamond(cx, cy, 26, "url(#dk-gold)")
        + f'<path d="M{cx - 9} {cy} l6 6 l12 -13" fill="none" stroke="{INK}" '
        'stroke-width="4" stroke-linecap="square" pathLength="100" '
        'stroke-dasharray="100" stroke-dashoffset="100"'
        f'{_anim("rc-draw", 0.36, delay + 0.12, "ease-out")} /></g>'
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
    """Slide 3: ink ground, "n/6 chuỗi MWG" on a small fan and the 6 chain
    cartouches; the visited ones cream with a gold diamond check."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    body = _background(INK)
    body += _frame(2, icons_dir, text)
    lines = text.lines(text.network_title)[:2]
    size = min(_fit(line, fonts.black, 60, TEXT_W) for line in lines)
    body += _centered(lines, 290, size, CREAM, 0.3)

    body.append(
        f'  <g class="fan"{_anim("dk-fan", 0.9, 0.5)}>'
        + _fan(450, 560, 190, 14, 180, 360, GOLD, 0.16)
        + "</g>"
    )
    lit_count = len(visited_set)
    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    count_frames = [
        _text(450, 552, f"{k}/{len(CHAINS)}", 120, GOLD, anchor="middle",
              extra=' letter-spacing="-2"')
        for k in range(lit_count + 1)
    ]
    count_svg = (
        _stepped_frames(count_frames, 1.0, max(0.35, lit_count * 0.22))
        if lit_count > 0 else count_frames[0]
    )
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.6, 0.7)}>'
        + count_svg
        + "</g>"
    )
    body.append(_double_rule(170, 730, 572, 0.8))
    if unit:
        body.append(
            f'  <g class="in"{_anim("rc-rise", 0.5, 0.9)}>'
            + _text(450, 628, unit, _fit(unit, fonts.semibold, 32, 500),
                    CREAM, 600, "middle", ' letter-spacing="4"')
            + "</g>"
        )

    defs = _DECO_DEFS + (
        '\n    <filter id="grey"><feColorMatrix type="matrix" values="'
        '.2 .5 .1 0 0  .2 .5 .1 0 0  .2 .5 .1 0 0  0 0 0 1 0" />'
        "</filter>"
    )
    lit_idx = 0
    for i, chain in enumerate(CHAINS):
        lit = chain in visited_set
        cx = CART_X[i % 2] + CART_W / 2
        cy = CART_Y[i // 2] + CART_H / 2
        logo = brands_dir / f"{chain}.png"
        logo_w = min(CART_W - 90, (CART_H - 66) / _image_ratio(str(logo)))
        state = "lit" if lit else "dim"
        if lit:
            delay = 1.0 + lit_idx * 0.22
            lit_idx += 1
            card = (
                _plaque(cx, cy, CART_W, CART_H, 12, CREAM, "url(#dk-gold)", 3)
                + _plaque(cx, cy, CART_W - 22, CART_H - 22, 7, "none",
                          GOLD, 1)
                + _image_centered(logo, cx, cy, logo_w)
                + _check(cx + CART_W / 2 - 4, cy - CART_H / 2 + 4,
                         delay=delay + 0.16)
            )
        else:
            delay = 0.85 + i * 0.06
            card = (
                _plaque(cx, cy, CART_W, CART_H, 12, "none", GOLD_DIM, 2,
                        ' stroke-dasharray="8 8"')
                + _image_centered(logo, cx, cy, logo_w,
                                  ' filter="url(#grey)" opacity="0.3"')
            )
        body.append(
            f'  <g class="in station {state}-{chain}"'
            f'{_anim("rc-rise", 0.5, delay)}>{card}</g>'
        )
    body.append(_chevrons(450, 1290, 7, GOLD, 1.8))
    body.append(
        f'  <g class="fan"{_anim("dk-fan", 1.0, 1.9)}>'
        + _fan(450, 1450, 180, 12, 180, 360, GOLD, 0.14)
        + "</g>"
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
    """Slide 4: teal ground, a turning sunburst behind the logo cartouche,
    the "#1" medallion, the chain name and the order count."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    body = _background(TEAL)
    body += _frame(3, icons_dir, text)
    lines = _wrap(text.fill(text.top_chain_title), fonts.black, 52,
                  TEXT_W)[:2]
    body += _centered(lines, 296, 52, CREAM, 0.3, step=1.25)

    cx, cy = 450, 820
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.9, 0.5)}>'
        f'<g class="in"{_loop("dk-spin", 60, 0, "linear")}>'
        + _fan(cx, cy, 380, 36, 0, 360, GOLD, 0.13)
        + "</g></g>"
    )
    body.append(
        f'  <g{_anim("rc-fade", 0.6, 0.6, "linear")}>'
        f'<circle cx="{cx}" cy="{cy}" r="250" fill="none" stroke="{GOLD_DIM}" '
        'stroke-width="2" />'
        f'<circle cx="{cx}" cy="{cy}" r="262" fill="none" stroke="{GOLD_DIM}" '
        'stroke-width="1" /></g>'
    )
    w, h = 560, 230
    logo = brands_dir / f"{chain}.png"
    logo_w = min(w - 130, (h - 100) / _image_ratio(str(logo)))
    body.append(
        f'  <g class="in"{_anim("rc-drop", 0.7, 0.9)}>'
        + _plaque(cx, cy, w, h, 18, CREAM, "url(#dk-gold)", 4)
        + _plaque(cx, cy, w - 30, h - 30, 11, "none", TEAL, 1.5)
        + _image_centered(logo, cx, cy + 8, logo_w)
        + "</g>"
    )
    # "#1" medallion on the cartouche's top edge
    my = cy - h / 2 - 12
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.55, 1.3)}>'
        f'<circle cx="{cx}" cy="{my}" r="64" fill="url(#dk-gold)" />'
        f'<circle cx="{cx}" cy="{my}" r="54" fill="none" stroke="{INK}" '
        'stroke-width="2" />'
        + _text(cx, my + 20, "#1", 56, INK, anchor="middle",
                extra=' letter-spacing="-1"')
        + "</g>"
    )
    body += [
        _starburst(145, 620, 28, 1.1),
        _starburst(755, 620, 26, 1.3),
        _starburst(150, 1020, 20, 1.5),
        _starburst(750, 1020, 20, 1.7),
    ]
    name_px = _fit(chain_label, fonts.black, 84, TEXT_W, -0.01)
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.55, 1.5)}>'
        f'<g{_loop("dk-shimmer", 3.2, 2.4)}>'
        + _text(450, 1150, chain_label, name_px, "url(#dk-gold)",
                anchor="middle",
                extra=f' letter-spacing="{-0.01 * name_px:.2f}"')
        + "</g></g>"
    )
    body.append(_double_rule(170, 730, 1185, 1.6))
    label = text.fill(text.top_chain_orders, orders=orders)
    pill_px = _fit(label, fonts.black, 44, 620)
    pill_w = _text_width(label, fonts.black, pill_px) + 110
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.5, 1.8)}>'
        + _plaque(450, 1290, pill_w, 96, 10, "none", "url(#dk-gold)", 3)
        + _text(450, 1290 + 15, label, pill_px, CREAM, anchor="middle")
        + "</g>"
    )
    body.append(_chevrons(450, 1400, 5, GOLD, 2.0))
    body.append(_foil_sweep(1.7))
    return _svg(width, height, body, _DECO_DEFS, css=_css(fonts, (600, 900)))


# ------------------------------------------------------------- image_5


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 5: ink ground, the greeting and the new year in gold over a
    great rising sunray fan, the MWG cartouche."""
    body = _background(INK)
    body += _frame(4, icons_dir, text)
    base = 1240
    body.append(
        f'  <g class="fan"{_anim("dk-fan", 1.2, 0.4)}>'
        + _fan(450, base, 560, 30, 180, 360, GOLD, 0.14)
        + "</g>"
    )
    body.append(
        f"  <g>{_arcs(450, base, (180, 260, 340, 420), GOLD_DIM, 0.6)}</g>"
    )
    title = text.fill(text.outro_title)
    year = text.fill(text.next_year)
    wish = text.fill(text.outro_wish)
    title_px = _fit(title, fonts.black, 76, TEXT_W, -0.01)
    body += _centered([title], 470, title_px, CREAM, 0.6)
    body.append(_double_rule(170, 730, 510, 0.9))
    year_px = _fit(year, fonts.black, 290, TEXT_W, -0.02)
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.8, 1.0)}>'
        f'<g{_loop("dk-shimmer", 3.2, 2.2)}>'
        + _text(450, 540 + 0.76 * year_px, year, year_px, "url(#dk-gold)",
                anchor="middle",
                extra=f' letter-spacing="{-0.02 * year_px:.2f}"')
        + "</g></g>"
    )
    body += [
        _starburst(145, 390, 26, 0.9),
        _starburst(755, 390, 26, 1.1),
        _starburst(140, 1120, 22, 1.4),
        _starburst(760, 1120, 22, 1.6),
    ]
    wish_px = _fit(wish, fonts.semibold, 34, TEXT_W, min_size=26)
    body += _centered([wish], 540 + 0.76 * year_px + 90, wish_px, CREAM,
                      1.3, weight=600, tracking=0.0)
    body.append(_chevrons(450, 540 + 0.76 * year_px + 150, 7, GOLD, 1.5))
    body.append(
        f'  <g class="in"{_anim("rc-rise", 0.6, 1.7)}>'
        + _plaque(450, base + 70, 330, 110, 12, CREAM, "url(#dk-gold)", 4)
        + _plaque(450, base + 70, 304, 84, 8, "none", TEAL, 1.5)
        + _image_centered(icons_dir / "mwg_logo.png", 450, base + 70, 200)
        + "</g>"
    )
    body.append(_foil_sweep(1.8))
    return _svg(width, height, body, _DECO_DEFS, css=_css(fonts, (600, 900)))
