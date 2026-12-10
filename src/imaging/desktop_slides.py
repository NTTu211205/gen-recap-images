# The 5 recap slides as an original late-90s desktop computer: a dithered
# teal desktop, grey bevelled windows with gradient title bars, sunken
# fields, block progress bars, folders, checkboxes, a moving mouse cursor
# and a taskbar whose clock shows the year. No 3D artwork.
#   image_1  "recap_2026.exe": "Cùng MWG nhìn lại", the year, a loading bar
#            and a "BẮT ĐẦU NÀO" button the cursor clicks
#   image_2  the order count in a window, savings and total spend in a
#            dialog with sunken fields
#   image_3  an explorer window: "n/6 chuỗi MWG" and one folder per chain,
#            the visited ones checked
#   image_4  the most bought chain: logo in a sunken frame, "#1" badge,
#            name and order count
#   image_5  the greeting in a window over a desktop full of sparkles
# Same data, copy (SlideText) and builder signatures as wrapped_slides;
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

DESKTOP = "#3a8f8f"
FACE = "#c9c9c9"
LIGHT = "#ffffff"
SHADE = "#808080"
DARK = "#262626"
INK = "#111111"
BLUE = "#1036a8"
FIELD = "#ffffff"
GREEN = "#0a7d32"
RED = "#b01e1e"
FOLDER = "#f2c94c"
FOLDER_DARK = "#c99a1e"
GOLD = "#ffd400"

SLIDE_ICONS = ("mwg_logo.png",)
TITLE_H = 46
TASKBAR_Y = 1516

_EXTRA_CSS = """
  .left { transform-box: fill-box; transform-origin: left center; }
  @keyframes ds-open {
    0% { opacity: 0; transform: translateY(22px) scale(0.84); }
    72% { opacity: 1; transform: translateY(-3px) scale(1.015); }
    100% { opacity: 1; transform: none; }
  }
  @keyframes ds-cursor {
    from { transform: translate(var(--dx), var(--dy)); }
    to { transform: none; }
  }
  @keyframes ds-click {
    0%, 82%, 100% { transform: scale(1); }
    90% { transform: scale(0.82); }
  }
  @keyframes ds-blink {
    0%, 49% { opacity: 1; }
    50%, 100% { opacity: 0; }
  }
  @keyframes ds-block {
    from { opacity: 0; transform: scaleY(0.4); }
    to { opacity: 1; transform: none; }
  }
  @keyframes ds-twinkle {
    0%, 100% { opacity: 0.25; transform: scale(0.85); }
    50% { opacity: 1; transform: scale(1.15); }
  }
  @keyframes ds-pulse {
    0%, 100% { transform: scale(1); }
    50% { transform: scale(1.06); }
  }
  @keyframes ds-slot {
    0%, 100% { opacity: 0; }
    0.5%, 99.5% { opacity: 1; }
  }
  @keyframes ds-hold {
    0% { opacity: 0; }
    100% { opacity: 1; }
  }
"""

_DEFS = (
    '    <pattern id="dither" width="4" height="4" '
    'patternUnits="userSpaceOnUse">'
    '<rect width="2" height="2" fill="#000" opacity="0.07" />'
    '<rect x="2" y="2" width="2" height="2" fill="#000" opacity="0.07" />'
    "</pattern>\n"
    '    <pattern id="crt" width="4" height="6" '
    'patternUnits="userSpaceOnUse">'
    '<rect width="4" height="2" fill="#000" opacity="0.06" /></pattern>\n'
    '    <linearGradient id="titlebar" x1="0" y1="0" x2="1" y2="0">'
    '<stop offset="0" stop-color="#0a1f7a" />'
    '<stop offset="1" stop-color="#3f86d8" /></linearGradient>\n'
    '    <linearGradient id="titlebar-dim" x1="0" y1="0" x2="1" y2="0">'
    '<stop offset="0" stop-color="#6b7280" />'
    '<stop offset="1" stop-color="#9ca3af" /></linearGradient>\n'
    '    <filter id="grey"><feColorMatrix type="matrix" values="'
    '.2 .5 .1 0 0  .2 .5 .1 0 0  .2 .5 .1 0 0  0 0 0 1 0" /></filter>'
)


# ------------------------------------------------------------------ helpers


def _css(fonts: PosterFonts, weights: tuple[int, ...]) -> str:
    return _font_face_css(fonts, weights) + _EXTRA_CSS


def _bevel(x: float, y: float, w: float, h: float, raised: bool = True,
           fill: str = FACE) -> str:
    """Box with a 2-step bevel: light top/left, dark bottom/right (or the
    reverse when sunken)."""
    hi, lo = (LIGHT, DARK) if raised else (SHADE, LIGHT)
    hi2, lo2 = ("#e6e6e6", SHADE) if raised else (DARK, "#dcdcdc")
    return (
        f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" '
        f'fill="{fill}" />'
        f'<path d="M{x:g} {y + h:g} V{y:g} H{x + w:g}" fill="none" '
        f'stroke="{hi}" stroke-width="3" />'
        f'<path d="M{x + w:g} {y:g} V{y + h:g} H{x:g}" fill="none" '
        f'stroke="{lo}" stroke-width="3" />'
        f'<path d="M{x + 3:g} {y + h - 3:g} V{y + 3:g} H{x + w - 3:g}" '
        f'fill="none" stroke="{hi2}" stroke-width="2" />'
        f'<path d="M{x + w - 3:g} {y + 3:g} V{y + h - 3:g} H{x + 3:g}" '
        f'fill="none" stroke="{lo2}" stroke-width="2" />'
    )


def _title_buttons(right: float, top: float) -> str:
    """Minimise / maximise / close buttons, drawn (no font glyphs)."""
    out = []
    for i, kind in enumerate(("min", "max", "close")):
        bx = right - (3 - i) * 40 + (6 if kind == "close" else 0)
        by = top + 8
        out.append(_bevel(bx, by, 34, 30))
        if kind == "min":
            out.append(f'<path d="M{bx + 9} {by + 21} H{bx + 23}" '
                       f'stroke="{INK}" stroke-width="4" />')
        elif kind == "max":
            out.append(f'<rect x="{bx + 9}" y="{by + 7}" width="16" '
                       f'height="14" fill="none" stroke="{INK}" '
                       'stroke-width="3" />')
        else:
            out.append(f'<path d="M{bx + 10} {by + 8} l14 14 m0 -14 '
                       f'l-14 14" stroke="{INK}" stroke-width="4" />')
    return "".join(out)


def _window(x: float, y: float, w: float, h: float, title: str,
            content: str, delay: float, fonts: PosterFonts,
            active: bool = True) -> str:
    """Bevelled window with a gradient title bar, opening (scale in)."""
    title_px = _fit(title, fonts.semibold, 24, w - 190)
    bar = "url(#titlebar)" if active else "url(#titlebar-dim)"
    return (
        f'  <g class="in"{_anim("ds-open", 0.45, delay)}>'
        f'<rect x="{x + 12}" y="{y + 14}" width="{w}" height="{h}" '
        'fill="#000" opacity="0.28" />'
        + _bevel(x, y, w, h)
        + f'<rect x="{x + 7}" y="{y + 7}" width="{w - 14}" '
        f'height="{TITLE_H}" fill="{bar}" />'
        + f'<rect x="{x + 18}" y="{y + 19}" width="22" height="22" '
        f'fill="{GOLD}" stroke="{INK}" stroke-width="2" />'
        + _text(x + 52, y + 7 + TITLE_H / 2 + 9, title, title_px, LIGHT,
                600)
        + _title_buttons(x + w - 10, y + 7)
        + content
        + "</g>"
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


def _count_up(x: float, baseline: float, target: int, fmt, size: float,
              color: str, delay: float, duration: float = 0.8,
              anchor: str = "start", extra: str = "") -> str:
    """Pure-CSS ease-out count-up via steps(1, end)."""
    vals = _ease_out_values(target, 8)
    if len(vals) <= 1:
        return _text(x, baseline, fmt(target), size, color,
                     anchor=anchor, extra=extra)
    parts: list[str] = []
    m = len(vals)
    times = [delay + duration * ((i / (m - 1)) ** 1.35) for i in range(m)]
    for i, val in enumerate(vals):
        node = _text(x, baseline, fmt(val), size, color,
                     anchor=anchor, extra=extra)
        if i < m - 1:
            dur = max(0.04, times[i + 1] - times[i])
            parts.append(
                f'<g{_step_css("ds-slot", dur, times[i])}>{node}</g>'
            )
        else:
            parts.append(
                f'<g{_step_css("ds-hold", 0.01, times[i])}>{node}</g>'
            )
    return "".join(parts)


def _crt_overlay() -> str:
    return (
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
        'fill="url(#crt)" pointer-events="none" />'
    )


def _desktop(icons_dir: Path, year: str, task: str,
             fonts: PosterFonts) -> list[str]:
    """Dithered teal desktop and the taskbar (MWG button, task, clock)."""
    body = [
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" fill="{DESKTOP}" />',
        f'  <rect width="{CANVAS_W}" height="{CANVAS_H}" '
        'fill="url(#dither)" />',
    ]
    ty = TASKBAR_Y
    clock_w = 150
    task_x, task_w = 250, CANVAS_W - 250 - clock_w - 30
    task_px = _fit(task, fonts.semibold, 24, task_w - 40)
    body.append(
        '  <g>'
        f'<rect x="0" y="{ty}" width="{CANVAS_W}" height="{CANVAS_H - ty}" '
        f'fill="{FACE}" />'
        f'<path d="M0 {ty + 2} H{CANVAS_W}" stroke="{LIGHT}" '
        'stroke-width="3" />'
        + _bevel(12, ty + 14, 214, 58, fill="#0a1f7a")
        + _image_centered(icons_dir / "mwg_logo.png", 119, ty + 43, 132)
        + _bevel(task_x, ty + 14, task_w, 58, raised=False,
                 fill="#e3e3e3")
        + _text(task_x + 20, ty + 52, task, task_px, INK, 600)
        + _bevel(CANVAS_W - clock_w - 14, ty + 14, clock_w, 58,
                 raised=False)
        + _text(CANVAS_W - 14 - clock_w / 2, ty + 54, year, 30, INK, 900,
                "middle")
        + "</g>"
    )
    return body


def _cursor(x: float, y: float, dx: float, dy: float, delay: float,
            click: bool = True) -> str:
    """Arrow cursor gliding in from (x+dx, y+dy), then clicking."""
    arrow = (
        f'<path d="M{x} {y} v44 l11 -10 l8 19 l8 -4 l-8 -18 h15 Z" '
        f'fill="{LIGHT}" stroke="{INK}" stroke-width="3" '
        'stroke-linejoin="round" />'
    )
    inner = (
        f'<g class="in"{_loop("ds-click", 1.6, delay + 1.0)}>{arrow}</g>'
        if click else arrow
    )
    return (
        f'  <g style="--dx: {dx}px; --dy: {dy}px; animation: ds-cursor '
        f'1.0s cubic-bezier(.3,.7,.3,1) {delay:.2f}s 1 both;">'
        f'{inner}</g>'
    )


def _progress(x: float, y: float, w: float, h: float, delay: float,
              blocks: int = 16, color: str = BLUE) -> str:
    """Sunken bar filling block by block."""
    gap = 5
    bw = (w - 12 - gap * (blocks - 1)) / blocks
    out = [_bevel(x, y, w, h, raised=False, fill=FIELD)]
    for i in range(blocks):
        out.append(
            f'<rect x="{x + 6 + i * (bw + gap):.1f}" y="{y + 6}" '
            f'width="{bw:.1f}" height="{h - 12}" fill="{color}"'
            f'{_anim("ds-block", 0.05, delay + i * 0.08, "linear")} />'
        )
    return "".join(out)


def _button(cx: float, cy: float, label: str, fonts: PosterFonts,
            size: float = 34, focus: bool = True) -> str:
    w = _text_width(label, fonts.black, size, 2) + 90
    h = size + 52
    x, y = cx - w / 2, cy - h / 2
    out = (
        f'<rect x="{x - 4:.1f}" y="{y - 4:.1f}" width="{w + 8:.1f}" '
        f'height="{h + 8:.1f}" fill="{INK}" />'
        + _bevel(x, y, w, h)
    )
    if focus:
        out += (
            f'<rect x="{x + 10:.1f}" y="{y + 10:.1f}" width="{w - 20:.1f}" '
            f'height="{h - 20:.1f}" fill="none" stroke="{INK}" '
            'stroke-width="2" stroke-dasharray="3 4" />'
        )
    return out + _text(cx, cy + size * 0.36, label, size, INK,
                       extra=' letter-spacing="2"', anchor="middle")


def _pixel_star(cx: float, cy: float, s: float, color: str,
                delay: float) -> str:
    """Plus-shaped pixel sparkle."""
    return (
        f'  <g class="in"{_loop("ds-twinkle", 1.8, delay, "steps(2)")}>'
        f'<rect x="{cx - s / 2}" y="{cy - 2.5 * s}" width="{s}" '
        f'height="{5 * s}" fill="{color}" />'
        f'<rect x="{cx - 2.5 * s}" y="{cy - s / 2}" width="{5 * s}" '
        f'height="{s}" fill="{color}" /></g>'
    )


def _desktop_icon(x: float, y: float, label: str, folder: bool,
                  fonts: PosterFonts, delay: float) -> str:
    """Desktop shortcut: a folder or a document with a label under it."""
    if folder:
        icon = _folder(x + 60, y, True)
    else:
        icon = (
            f'<path d="M{x + 22} {y + 8} h56 l20 20 v84 h-76 Z" '
            f'fill="{LIGHT}" stroke="{INK}" stroke-width="3" '
            'stroke-linejoin="round" />'
            f'<path d="M{x + 36} {y + 52} h48 M{x + 36} {y + 70} h48 '
            f'M{x + 36} {y + 88} h30" stroke="{SHADE}" stroke-width="4" />'
        )
    label_px = _fit(label, fonts.semibold, 22, 140)
    lw = _text_width(label, fonts.semibold, label_px) + 14
    return (
        f'  <g{_anim("rc-fade", 0.3, delay, "linear")}>{icon}'
        f'<rect x="{x + 60 - lw / 2:.1f}" y="{y + 120}" width="{lw:.1f}" '
        f'height="32" fill="#0a1f7a" />'
        + _text(x + 60, y + 144, label, label_px, LIGHT, 600, "middle")
        + "</g>"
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
    """Slide 1: the recap program window: title, year, loading bar and the
    start button the cursor clicks."""
    year = text.fill(text.year)
    exe = f"recap_{year}.exe"
    body = _desktop(icons_dir, year, exe, fonts)
    body += [
        _desktop_icon(60, 60, "Recap", True, fonts, 0.1),
        _desktop_icon(240, 60, "Đơn hàng", True, fonts, 0.2),
        _desktop_icon(420, 60, "Quà Tết", False, fonts, 0.3),
        _pixel_star(790, 120, 6, LIGHT, 0.2),
        _pixel_star(700, 210, 5, GOLD, 0.9),
    ]
    x, y, w, h = 60, 300, 780, 1010
    px, pw = x + 34, w - 68
    lines = text.lines(text.cover_title)[:2]
    size = min(_fit(line, fonts.black, 88, pw - 60) for line in lines)
    year_px = _fit(year, fonts.black, 250, pw - 60, -0.03)
    panel_top = y + TITLE_H + 30
    content = [
        _bevel(px, panel_top, pw, 600, raised=False, fill=FIELD),
    ]
    for i, line in enumerate(lines):
        content.append(_text(450, panel_top + 120 + i * size * 1.08, line,
                             size, INK, anchor="middle",
                             extra=f' letter-spacing="{-0.015 * size:.2f}"'))
    year_base = panel_top + 120 + size * 1.08 + 40 + 0.74 * year_px
    content.append(_text(450, year_base, year, year_px, BLUE,
                         anchor="middle",
                         extra=f' letter-spacing="{-0.03 * year_px:.2f}"'))
    # blinking caret after the year
    year_w = _text_width(year, fonts.black, year_px, -0.03 * year_px)
    content.append(
        f'<rect x="{450 + year_w / 2 + 14:.1f}" '
        f'y="{year_base - 0.7 * year_px:.1f}" width="14" '
        f'height="{0.72 * year_px:.1f}" fill="{INK}"'
        f'{_loop("ds-blink", 1.0, 0, "linear")} />'
    )
    content.append(_progress(px, panel_top + 640, pw, 56, 0.9))
    btn_y = panel_top + 790
    content.append(_button(450, btn_y, text.fill(text.cover_ribbon),
                           fonts))
    body.append(_window(x - 24, y - 34, w, h, f"mwg_{year}.sys", "", 0.05,
                        fonts, active=False))
    content.append(
        _bevel(px, y + h - 54, pw, 36, raised=False, fill="#dcdcdc")
        + _text(px + 14, y + h - 29, f"MWG OS 98 · RECAP {year} · READY",
                18, INK, 600)
    )
    body.append(_window(x, y, w, h, exe, "".join(content), 0.2, fonts))
    body.append(_cursor(560, btn_y + 6, 260, 330, 2.1))
    return _svg(width, height, body, _DEFS, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_2


def _field(x: float, y: float, w: float, label: str, raw_value: int,
           color: str, fonts: PosterFonts, delay: float) -> str:
    """Label above a sunken field holding the right-aligned amount."""
    value = format_money(raw_value)
    value_px = _fit(value, fonts.black, 62, w - 48, -0.02)
    extra = f' letter-spacing="{-0.02 * value_px:.2f}"'
    return (
        _text(x, y, label, 26, INK, 600, extra=' letter-spacing="2"')
        + _bevel(x, y + 18, w, 96, raised=False, fill=FIELD)
        + _count_up(x + w - 24, y + 18 + 48 + value_px * 0.36, raw_value,
                    format_money, value_px, color, delay, 0.75,
                    anchor="end", extra=extra)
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
    """Slide 2: the order count in one window, savings and total spend in
    a dialog with sunken fields."""
    year = text.fill(text.year)
    body = _desktop(icons_dir, year, f"don_hang_{year}.xls", fonts)
    body += [
        _pixel_star(820, 130, 6, LIGHT, 0.5),
        _pixel_star(80, 770, 5, GOLD, 1.0),
    ]

    title = text.fill(text.orders_title)
    subtitle = text.fill(text.orders_subtitle)
    count = format_count(data.order_count)
    x, y, w, h = 50, 130, 760, 600
    px, pw = x + 30, w - 60
    count_px = _fit(count, fonts.black, 270, pw - 60, -0.04)
    top = y + TITLE_H + 30
    content = (
        _bevel(px, top, pw, h - TITLE_H - 118, raised=False, fill=FIELD)
        + _text(450 - 20, top + 74, title,
                _fit(title, fonts.semibold, 44, pw - 60), INK, 600,
                "middle")
        + _count_up(450 - 20, top + 104 + 0.74 * count_px,
                    data.order_count, format_count, count_px, BLUE,
                    0.35, 0.85, anchor="middle",
                    extra=f' letter-spacing="{-0.04 * count_px:.2f}"')
        + _text(450 - 20, top + 182 + 0.74 * count_px, subtitle,
                _fit(subtitle, fonts.black, 52, pw - 60), INK,
                anchor="middle")
        + _progress(px, y + h - 68, pw, 44, 0.4, blocks=14, color=BLUE)
    )
    body.append(_window(x, y, w, h, f"don_hang_{year}.xls", content, 0.15,
                        fonts))

    dx, dy, dw, dh = 90, 820, 760, 600
    fx, fw = dx + 40, dw - 80
    # info icon + two fields + OK-style button
    dialog = (
        f'<circle cx="{fx + 34}" cy="{dy + TITLE_H + 70}" r="30" '
        f'fill="{BLUE}" />'
        + _text(fx + 34, dy + TITLE_H + 84, "i", 40, LIGHT,
                anchor="middle")
        + _field(fx + 90, dy + TITLE_H + 66, fw - 90,
                 text.fill(text.savings_label), data.savings,
                 GREEN, fonts, 1.1)
        + _field(fx + 90, dy + TITLE_H + 246, fw - 90,
                 text.fill(text.spend_label), data.total_spend,
                 RED, fonts, 1.35)
        + _button(dx + dw / 2, dy + dh - 70, "OK", fonts, 30)
    )
    body.append(_window(dx, dy, dw, dh, "so_tien.dat", dialog, 0.85, fonts))
    body.append(_cursor(dx + dw / 2 + 20, dy + dh - 66, 200, 120, 2.0))
    return _svg(width, height, body, _DEFS, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_3


def _folder(cx: float, top: float, lit: bool) -> str:
    """Flat folder icon, 150 wide."""
    body, dark = (FOLDER, FOLDER_DARK) if lit else ("#bdbdbd", "#8f8f8f")
    x = cx - 75
    return (
        f'<path d="M{x} {top + 14} h52 l12 12 h86 v84 h-150 Z" '
        f'fill="{dark}" stroke="{INK}" stroke-width="3" '
        'stroke-linejoin="round" />'
        f'<path d="M{x} {top + 40} h150 v70 h-150 Z" fill="{body}" '
        f'stroke="{INK}" stroke-width="3" stroke-linejoin="round" />'
    )


def _checkbox(x: float, y: float, checked: bool,
              delay: float = 0.0) -> str:
    out = _bevel(x, y, 40, 40, raised=False, fill=FIELD)
    if checked:
        out += (
            f'<path d="M{x + 9} {y + 21} l8 8 l15 -17" fill="none" '
            f'stroke="{GREEN}" stroke-width="6" stroke-linecap="square" '
            'stroke-dasharray="40" stroke-dashoffset="40"'
            f'{_anim("rc-draw", 0.32, delay)} />'
        )
    return out


def _stepped_ratio(x: float, baseline: float, total: int,
                   hit_times: Sequence[float], base_delay: float) -> str:
    n = len(hit_times)
    if n == 0:
        return _text(x, baseline, f"0/{total}", 96, BLUE,
                     extra=' letter-spacing="-2"')
    times = [base_delay] + list(hit_times)
    parts: list[str] = []
    for k in range(n + 1):
        node = _text(x, baseline, f"{k}/{total}", 96, BLUE,
                     extra=' letter-spacing="-2"')
        if k < n:
            dur = max(0.05, times[k + 1] - times[k])
            parts.append(
                f'<g{_step_css("ds-slot", dur, times[k])}>{node}</g>'
            )
        else:
            parts.append(
                f'<g{_step_css("ds-hold", 0.01, times[k])}>{node}</g>'
            )
    return "".join(parts)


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
    """Slide 3: an explorer window, "n/6 chuỗi MWG" and one folder per
    chain; the visited ones are yellow and checked."""
    unknown = set(visited) - set(CHAINS)
    if unknown:
        raise ValueError(f"Unknown chains: {sorted(unknown)}")
    visited_set = set(visited)
    year = text.fill(text.year)
    body = _desktop(icons_dir, year, "mang_luoi_mwg", fonts)

    x, y, w, h = 40, 70, 820, 1410
    px, pw = x + 24, w - 48
    top = y + TITLE_H + 20
    # address bar
    content = [
        _bevel(px, top, pw, 56, raised=False, fill=FIELD),
        _text(px + 20, top + 38, "mwg://chuoi-cua-hang/", 24, INK, 600),
    ]
    lines = text.lines(text.network_title)[:2]
    size = min(_fit(line, fonts.black, 58, pw - 40) for line in lines)
    for i, line in enumerate(lines):
        content.append(_text(px + 10, top + 140 + i * size * 1.1, line,
                             size, INK,
                             extra=f' letter-spacing="{-0.015 * size:.2f}"'))
    count = f"{len(visited_set)}/{len(CHAINS)}"
    unit = " ".join(
        part for part in (text.fill(text.network_unit),
                          text.fill(text.network_footer)) if part
    )
    count_top = top + 140 + size * 1.1 + 40
    count_w = _text_width(count, fonts.black, 96, -2)
    hit_times = [
        0.95 + i * 0.14 for i, c in enumerate(CHAINS) if c in visited_set
    ]
    content.append(
        _bevel(px, count_top, pw, 130, raised=False, fill=FIELD)
        + _stepped_ratio(px + 30, count_top + 102, len(CHAINS), hit_times,
                         0.35)
        + (_text(px + 30 + count_w + 24, count_top + 90, unit,
                 _fit(unit, fonts.semibold, 42, pw - count_w - 90), INK,
                 600) if unit else "")
    )
    body.append(_window(x, y, w, h, "mang_luoi_mwg", "".join(content),
                        0.15, fonts))

    grid_top = count_top + 160
    cell_w, cell_h, gap = (pw - 20) / 2, 280, 16
    for i, chain in enumerate(CHAINS):
        lit = chain in visited_set
        cx0 = px + (i % 2) * (cell_w + 20)
        cy0 = grid_top + (i // 2) * (cell_h + gap)
        logo = brands_dir / f"{chain}.png"
        ratio = _image_ratio(str(logo))
        logo_w = min(cell_w - 70, 64 / ratio)
        center = cx0 + cell_w / 2
        state = "lit" if lit else "dim"
        card_delay = 0.8 + i * 0.14
        tile = (
            _bevel(cx0, cy0, cell_w, cell_h, raised=lit,
                   fill=FIELD if lit else "#dedede")
            + _checkbox(cx0 + 18, cy0 + 18, lit, card_delay + 0.18)
            + _folder(center, cy0 + 24, lit)
            + _image_centered(
                logo, center, cy0 + 210, logo_w,
                "" if lit else ' filter="url(#grey)" opacity="0.35"',
            )
        )
        body.append(
            f'  <g class="in station {state}-{chain}"'
            f'{_anim("ds-open", 0.35, card_delay)}>{tile}</g>'
        )
    return _svg(width, height, body, _DEFS, _css(fonts, (600, 900)))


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
    """Slide 4: a properties window for the most bought chain: logo in a
    sunken frame, "#1" badge, name, order count and a full rating bar."""
    if chain not in CHAINS:
        raise ValueError(f"Unknown chain: {chain!r}")
    year = text.fill(text.year)
    body = _desktop(icons_dir, year, "chuoi_so_1.exe", fonts)
    body += [
        _pixel_star(80, 1430, 6, GOLD, 0.3),
        _pixel_star(830, 90, 5, LIGHT, 1.1),
        _pixel_star(120, 120, 6, "#7affd4", 0.7),
        _pixel_star(820, 1390, 6, "#ff7ab6", 1.5),
    ]
    x, y, w, h = 60, 230, 780, 1060
    px, pw = x + 34, w - 68
    top = y + TITLE_H + 40
    lines = _wrap(text.fill(text.top_chain_title), fonts.black, 52,
                  pw - 20)[:2]
    content = []
    for i, line in enumerate(lines):
        content.append(_text(450, top + 50 + i * 64, line, 52, INK,
                             anchor="middle",
                             extra=' letter-spacing="-0.6"'))
    frame_top = top + 50 + len(lines) * 64 + 20
    fh = 330
    logo = brands_dir / f"{chain}.png"
    ratio = _image_ratio(str(logo))
    logo_w = min(pw - 160, (fh - 120) / ratio)
    content.append(
        _bevel(px, frame_top, pw, fh, raised=False, fill=FIELD)
        + f'<g class="in"{_loop("rc-float", 3.2, 0.8)}>'
        + _image_centered(logo, 450, frame_top + fh / 2, logo_w)
        + "</g>"
    )
    name_px = _fit(chain_label, fonts.black, 84, pw - 20, -0.02)
    name_y = frame_top + fh + 130
    content.append(_text(450, name_y, chain_label, name_px, BLUE,
                         anchor="middle",
                         extra=f' letter-spacing="{-0.02 * name_px:.2f}"'))
    label = text.fill(text.top_chain_orders, orders=orders)
    label_px = _fit(label, fonts.black, 48, pw - 120)
    lw = _text_width(label, fonts.black, label_px) + 80
    content.append(
        _bevel(450 - lw / 2, name_y + 50, lw, 96, raised=False, fill=FIELD)
        + _text(450, name_y + 50 + 48 + label_px * 0.36, label, label_px,
                INK, anchor="middle")
    )
    content.append(_progress(px, name_y + 200, pw, 56, 1.4, color=GREEN))
    body.append(_window(x, y, w, h, "chuoi_so_1.exe", "".join(content),
                        0.15, fonts))
    # "#1" badge on the frame corner
    bx, by = x + w - 176, frame_top - 26
    body.append(
        f'  <g class="in"{_anim("rc-pop", 0.5, 1.0)}>'
        f'<g class="in"{_loop("ds-pulse", 2.2, 1.6)}>'
        f'<rect x="{bx - 6}" y="{by - 6}" width="152" height="122" '
        f'fill="{INK}" />'
        + _bevel(bx, by, 140, 110, fill=GOLD)
        + _text(bx + 70, by + 80, "#1", 66, INK, anchor="middle",
                extra=' letter-spacing="-1"')
        + "</g></g>"
    )
    body.append(_cursor(bx + 100, by + 80, -240, 420, 1.6))
    body.append(_crt_overlay())
    return _svg(width, height, body, _DEFS, _css(fonts, (600, 900)))


# ------------------------------------------------------------- image_5


_SPARKS = (
    (90, 140, 7, GOLD), (300, 90, 5, LIGHT), (520, 130, 6, "#ff7ab6"),
    (780, 100, 7, LIGHT), (150, 1360, 6, LIGHT), (420, 1420, 5, GOLD),
    (760, 1380, 7, "#7affd4"), (840, 760, 5, GOLD), (60, 820, 5, LIGHT),
    (210, 190, 5, "#7affd4"), (650, 170, 6, GOLD), (270, 1430, 6, "#ff7ab6"),
    (610, 1410, 5, LIGHT),
)


def build_outro_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    fonts: PosterFonts,
    text: SlideText = SlideText(),
) -> str:
    """Slide 5: a greeting window on a sparkling desktop; the taskbar clock
    turns to the new year."""
    year = text.fill(text.next_year)
    body = _desktop(icons_dir, year, f"chuc_mung_{year}.txt", fonts)
    for i, (sx, sy, s, c) in enumerate(_SPARKS):
        body.append(_pixel_star(sx, sy, s, c, i * 0.25))

    title = text.fill(text.outro_title)
    wish = text.fill(text.outro_wish)
    x, y, w, h = 50, 250, 800, 1060
    px, pw = x + 34, w - 68
    top = y + TITLE_H + 30
    title_px = _fit(title, fonts.black, 76, pw - 60, -0.02)
    year_px = _fit(year, fonts.black, 290, pw - 60, -0.04)
    wish_px = _fit(wish, fonts.semibold, 32, pw - 50, min_size=22)
    year_base = top + 150 + 30 + 0.74 * year_px
    content = (
        _bevel(px, top, pw, 640, raised=False, fill=FIELD)
        + _text(450, top + 130, title, title_px, INK, anchor="middle",
                extra=f' letter-spacing="{-0.02 * title_px:.2f}"')
        + _text(450, year_base, year, year_px, RED, anchor="middle",
                extra=f' letter-spacing="{-0.04 * year_px:.2f}"')
        + _text(450, year_base + 110, wish, wish_px, INK, 600, "middle")
        + _progress(px, top + 680, pw, 56, 1.0, color=RED)
        + _button(450, top + 830, "OK", fonts, 34)
    )
    body.append(_window(x - 22, y - 34, w, h, f"mwg_{year}.sys", "", 0.05,
                        fonts, active=False))
    body.append(_window(x, y, w, h, f"chuc_mung_{year}.txt", content, 0.2,
                        fonts))
    body.append(_cursor(470, top + 836, 260, 260, 2.2))
    body.append(_crt_overlay())
    return _svg(width, height, body, _DEFS, _css(fonts, (600, 900)))
