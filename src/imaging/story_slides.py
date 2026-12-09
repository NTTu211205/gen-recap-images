"""Personalised animated story slides on the 900 x 1600 reference canvas."""

import math
from collections.abc import Sequence
from html import escape
from pathlib import Path

from src.imaging.tet_slides import (
    CHAINS,
    PosterFonts,
    StatementData,
    _anim,
    _fit,
    _font_face_css,
    _image_centered,
    _loop,
    _png_uri,
    _svg,
    _text_width,
    format_count,
    format_money,
)

NAVY = "#112b40"
BANNER_NAVY = "#14324a"
GOLD_TEXT = "#ffd600"
CARD_H = 116
CARD_RX = 34
BADGE_SIZE = 80
BADGE_PAD = 18
BADGE_RX = 24
PILL_GAP = 30
MAP_PIN_R = 54

MAP_PINS: tuple[tuple[str, int, int], ...] = (
    ("dienmayxanh", 580, 500),
    ("thegioididong", 220, 600),
    ("bachhoaxanh", 760, 740),
    ("topzone", 400, 840),
    ("avakids", 160, 1040),
    ("erablue", 600, 1080),
    ("ankhang", 400, 1300),
)

# (kind, x, y, size, color, opacity, angle, delay)
_SPECKS: dict[int, tuple[tuple[object, ...], ...]] = {
    1: (
        ("c", 672, 34, 12, "#ffe566", 0.78, 0, 0.0),
        ("c", 348, 234, 12, "#ffffff", 0.24, 0, 0.6),
        ("r", 488, 214, 18, "#ffe566", 0.80, -20, 1.1),
        ("r", 528, 250, 14, "#ffe566", 0.82, 12, 0.4),
        ("r", 612, 486, 22, "#ffffff", 0.34, -18, 0.9),
        ("r", 482, 1094, 16, "#ffffff", 0.28, 8, 1.3),
        ("c", 154, 1148, 8, "#ffffff", 0.24, 0, 0.2),
        ("c", 120, 1248, 8, "#ffe566", 0.80, 0, 1.5),
        ("c", 848, 1264, 10, "#ffe566", 0.78, 0, 0.7),
        ("c", 650, 1336, 5, "#ffffff", 0.30, 0, 1.0),
        ("r", 656, 1372, 18, "#ffffff", 0.42, 16, 0.3),
        ("c", 126, 1502, 12, "#ffffff", 0.24, 0, 1.2),
    ),
    2: (
        ("c", 822, 386, 7, "#ffe566", 0.84, 0, 0.2),
        ("c", 542, 350, 9, "#ffe566", 0.82, 0, 0.8),
        ("r", 476, 992, 18, "#ffffff", 0.22, 40, 0.5),
        ("c", 98, 1118, 6, "#ffffff", 0.45, 0, 1.1),
        ("c", 174, 1290, 8, "#ffffff", 0.42, 0, 0.3),
        ("c", 476, 1282, 5, "#ffffff", 0.24, 0, 0.9),
        ("r", 342, 1384, 22, "#ffe566", 0.78, 30, 0.6),
        ("r", 322, 1412, 20, "#ffffff", 0.38, 10, 1.4),
    ),
    3: (
        ("c", 206, 434, 5, "#ffffff", 0.25, 0, 0.3),
        ("r", 576, 224, 18, "#ffffff", 0.26, 36, 0.8),
        ("c", 62, 912, 9, "#ffffff", 0.45, 0, 0.5),
        ("c", 96, 912, 11, "#ffffff", 0.34, 0, 1.1),
        ("c", 856, 970, 8, "#ffffff", 0.42, 0, 0.2),
        ("c", 482, 1128, 9, "#ffe566", 0.80, 0, 0.9),
        ("c", 692, 1304, 6, "#ffffff", 0.22, 0, 1.4),
        ("c", 274, 1334, 10, "#ffe566", 0.76, 0, 0.4),
        ("c", 790, 1396, 8, "#ffe566", 0.84, 0, 1.0),
    ),
    4: (
        ("c", 148, 38, 9, "#ffffff", 0.16, 0, 0.4),
        ("c", 38, 128, 11, "#ffffff", 0.22, 0, 0.9),
        ("r", 486, 378, 18, "#ffe566", 0.82, -10, 0.2),
        ("r", 716, 600, 20, "#ffffff", 0.36, 42, 0.7),
        ("c", 192, 876, 6, "#ffe566", 0.84, 0, 1.1),
        ("c", 716, 890, 6, "#ffffff", 0.28, 0, 0.5),
        ("c", 868, 868, 10, "#ffe566", 0.84, 0, 0.1),
        ("c", 450, 1148, 6, "#ffffff", 0.40, 0, 1.3),
        ("c", 648, 1134, 6, "#ffffff", 0.22, 0, 0.6),
        ("c", 756, 1352, 12, "#ffffff", 0.24, 0, 0.8),
        ("c", 840, 1430, 10, "#ffffff", 0.44, 0, 0.3),
        ("c", 678, 1530, 8, "#ffffff", 0.22, 0, 1.2),
        ("r", 178, 1572, 22, "#ffe566", 0.76, -15, 0.5),
    ),
    5: (
        ("r", 850, 44, 24, "#ffffff", 0.32, 56, 0.3),
        ("c", 794, 290, 10, "#ffffff", 0.34, 0, 0.9),
        ("c", 50, 322, 6, "#ffe566", 0.78, 0, 0.5),
        ("c", 494, 886, 10, "#ffffff", 0.14, 0, 1.1),
        ("r", 478, 1110, 24, "#ffe566", 0.66, 42, 0.2),
        ("c", 796, 1102, 10, "#ffffff", 0.26, 0, 0.8),
        ("c", 764, 1122, 6, "#ffffff", 0.24, 0, 1.4),
        ("c", 178, 1430, 10, "#ffffff", 0.24, 0, 0.6),
    ),
}

_STORY_CSS = """
  @keyframes st-drift {
    0%, 100% { transform: translateY(0px); }
    50% { transform: translateY(-8px); }
  }
  @keyframes st-stamp {
    0% { opacity: 0; transform: scale(1.45) rotate(-18deg); }
    68% { opacity: 1; transform: scale(0.95) rotate(2deg); }
    100% { opacity: 1; transform: none; }
  }
  @keyframes st-float {
    0%, 100% { transform: translateY(0px); }
    50% { transform: translateY(-9px); }
  }
  @keyframes st-flame {
    0%, 100% { transform: scaleY(1) scaleX(1); }
    50% { transform: scaleY(1.18) scaleX(0.92); }
  }
  @keyframes st-card-peek {
    0% { transform: translateY(28px); }
    100% { transform: translateY(0px); }
  }
  @keyframes st-pulse {
    0%, 100% { transform: scale(1); }
    50% { transform: scale(1.04); }
  }
  @keyframes st-step-end {
    0% { opacity: 0; }
    100% { opacity: 1; }
  }
  @keyframes st-hide {
    0% { opacity: 1; }
    100% { opacity: 0; }
  }
  @keyframes st-ring {
    0% { opacity: 0; transform: scale(0.9); }
    20% { opacity: 0.85; transform: scale(1.0); }
    100% { opacity: 0; transform: scale(1.52); }
  }
  @keyframes st-rocket-blast {
    0% { opacity: 1; transform: translateY(1120px) scale(2.45); }
    18% { opacity: 1; transform: translateY(520px) scale(2.58); }
    42% { opacity: 1; transform: translateY(60px) scale(2.55); }
    72% { opacity: 1; transform: translateY(-740px) scale(2.40); }
    96% { opacity: 1; transform: translateY(-1740px) scale(2.25); }
    100% { opacity: 0; transform: translateY(-1820px) scale(2.25); }
  }
  @keyframes st-smoke-l {
    0% { opacity: 0; transform: translate(0px, 60px) scale(0.35); }
    24% { opacity: 0.72; transform: translate(-55px, 10px) scale(1.0); }
    100% { opacity: 0; transform: translate(-210px, 95px) scale(1.95); }
  }
  @keyframes st-smoke-r {
    0% { opacity: 0; transform: translate(0px, 60px) scale(0.35); }
    24% { opacity: 0.72; transform: translate(55px, 10px) scale(1.0); }
    100% { opacity: 0; transform: translate(210px, 95px) scale(1.95); }
  }
  @keyframes st-smoke-c {
    0% { opacity: 0; transform: translateY(80px) scale(0.4); }
    26% { opacity: 0.78; transform: translateY(0px) scale(1.15); }
    100% { opacity: 0; transform: translateY(70px) scale(2.1); }
  }
  @keyframes st-streak {
    0% { opacity: 0; transform: translateY(-420px); }
    25% { opacity: 0.42; }
    80% { opacity: 0.34; }
    100% { opacity: 0; transform: translateY(1900px); }
  }
  @keyframes fw-rise {
    0% { opacity: 0; transform: translateY(360px); }
    5% { opacity: 1; transform: translateY(320px); }
    28% { opacity: 1; transform: translateY(0px); }
    32%, 100% { opacity: 0; transform: translateY(-6px); }
  }
  @keyframes fw-flash {
    0%, 27% { opacity: 0; transform: scale(0.1); }
    32% { opacity: 0.96; transform: scale(1.12); }
    50% { opacity: 0.25; transform: scale(1.42); }
    64%, 100% { opacity: 0; transform: scale(1.55); }
  }
  @keyframes fw-ray {
    0%, 28% { opacity: 0; stroke-dashoffset: 34; }
    32% { opacity: 1; stroke-dashoffset: 22; }
    66% { opacity: 0.95; stroke-dashoffset: -48; }
    88% { opacity: 0; stroke-dashoffset: -84; }
    100% { opacity: 0; stroke-dashoffset: -84; }
  }
  @keyframes fw-ray-in {
    0%, 31% { opacity: 0; stroke-dashoffset: 22; }
    36% { opacity: 0.95; stroke-dashoffset: 10; }
    68% { opacity: 0.85; stroke-dashoffset: -30; }
    88%, 100% { opacity: 0; stroke-dashoffset: -52; }
  }
  @keyframes fw-droop {
    0%, 28% { transform: translateY(0px); }
    90%, 100% { transform: translateY(28px); }
  }
  @keyframes fw-glitter {
    0%, 44% { opacity: 0; transform: scale(0.4); }
    56% { opacity: 1; transform: scale(1.15); }
    70% { opacity: 0.45; transform: scale(0.85); }
    80% { opacity: 0.95; transform: scale(1.1); }
    94%, 100% { opacity: 0; transform: scale(0.3); }
  }
"""


def _count_values(target: int, max_steps: int, money: bool) -> list[int]:
    """Ascending ease-out integers ending strictly at `target`."""
    target = max(0, int(target))
    if target == 0:
        return [0]
    if target <= max_steps:
        return list(range(target + 1))
    round_unit = 1000 if (money and target >= 100_000 and target % 1000 == 0) \
        else 1
    values = [0]
    for step in range(1, max_steps):
        eased = 1.0 - (1.0 - step / max_steps) ** 2.3
        raw = round(target * eased / round_unit) * round_unit
        if values[-1] < raw < target:
            values.append(raw)
    values.append(target)
    return values


def _stepped_text(
    prefix_id: str,
    labels: Sequence[str],
    switch_times: Sequence[float],
    x: float,
    y: float,
    size: float,
    color: str,
    weight: int = 900,
    anchor: str = "start",
) -> tuple[list[str], str]:
    """Render `labels` switching crisply at `switch_times` (len = n - 1)."""
    if len(labels) <= 1:
        return [], _txt(x, y, labels[0], size, color, weight, anchor)
    total = switch_times[-1]
    css: list[str] = []
    nodes: list[str] = []
    last = len(labels) - 1
    for i, text in enumerate(labels):
        if i == last:
            style = (
                f' style="animation: st-step-end {total:.3f}s '
                'steps(1, end) 0s 1 both;"'
            )
        else:
            name = f"{prefix_id}-{i}"
            p_end = switch_times[i] / total * 100.0
            if i == 0:
                css.append(
                    f"  @keyframes {name} {{ "
                    f"0% {{ opacity: 1; }} {p_end:.3f}% {{ opacity: 0; }} "
                    "100% { opacity: 0; } }"
                )
            else:
                p_start = switch_times[i - 1] / total * 100.0
                css.append(
                    f"  @keyframes {name} {{ "
                    f"0% {{ opacity: 0; }} {p_start:.3f}% {{ opacity: 1; }} "
                    f"{p_end:.3f}% {{ opacity: 0; }} 100% {{ opacity: 0; }} }}"
                )
            style = (
                f' style="animation: {name} {total:.3f}s '
                'steps(1, end) 0s 1 both;"'
            )
        nodes.append(_txt(x, y, text, size, color, weight, anchor, style))
    return css, "".join(nodes)


def _counter_text(
    prefix_id: str,
    target: int,
    *,
    money: bool,
    start: float,
    duration: float,
    max_steps: int,
    x: float,
    y: float,
    size: float,
    color: str,
) -> tuple[list[str], str]:
    fmt = format_money if money else format_count
    values = _count_values(target, max_steps, money)
    labels = [fmt(v) for v in values]
    steps = len(labels) - 1
    times = [
        start + duration * (i + 1) / steps for i in range(steps)
    ] if steps else []
    return _stepped_text(
        prefix_id, labels, times, x, y, size, color, 900, "start",
    )


def _txt(
    x: float,
    y: float,
    value: object,
    size: float,
    color: str = "#ffffff",
    weight: int = 900,
    anchor: str = "middle",
    extra: str = "",
) -> str:
    return (
        f'<text class="t" x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" '
        f'font-size="{size:.1f}" font-weight="{weight}" fill="{color}"'
        f'{extra}>{escape(str(value))}</text>'
    )


def _bg_defs(warm: bool) -> list[str]:
    stops = (
        (
            (0.0, "#ff9b4d"),
            (0.25, "#f97d59"),
            (0.50, "#f25a67"),
            (0.75, "#c54077"),
            (1.0, "#9f2f85"),
        )
        if warm
        else (
            (0.0, "#19c39f"),
            (0.25, "#14a797"),
            (0.50, "#0f848b"),
            (0.75, "#0a5574"),
            (1.0, "#0a385a"),
        )
    )
    inner = "".join(
        f'<stop offset="{int(pos * 100)}%" stop-color="{color}"/>'
        for pos, color in stops
    )
    return [
        f'    <linearGradient id="bg" x2="0" y2="1">{inner}</linearGradient>'
    ]


def _backdrop(index: int, icons_dir: Path) -> list[str]:
    parts = [
        '  <rect width="900" height="1600" fill="url(#bg)"/>',
        '  <circle cx="822" cy="52" r="268" fill="#ffffff" opacity="0.08"/>',
        '  <circle cx="130" cy="1512" r="392" fill="#ffffff" opacity="0.09"/>',
    ]
    for kind, x, y, size, color, opacity, angle, delay in _SPECKS[index]:
        if kind == "c":
            shape = (
                f'<circle cx="{x}" cy="{y}" r="{size}" '
                f'fill="{color}" opacity="{opacity}"/>'
            )
        else:
            half = size / 2
            rx = max(3, round(size * 0.25))
            shape = (
                f'<rect x="{-half:.1f}" y="{-half:.1f}" width="{size}" '
                f'height="{size}" rx="{rx}" fill="{color}" '
                f'opacity="{opacity}" '
                f'transform="translate({x} {y}) rotate({angle})"/>'
            )
        parts.append(f'  <g{_loop("st-drift", 3.6, delay)}>{shape}</g>')
    parts.append(
        '  <rect x="52" y="52" width="166" height="70" rx="20" '
        'fill="#ffffff"/>'
        + _image_centered(icons_dir / "mwg_logo.png", 135, 87, 138)
    )
    return parts


def _progress_pill() -> list[str]:
    return [
        '  <rect x="386" y="1489" width="128" height="56" rx="28" '
        'fill="#ffffff" opacity="0.24"/>',
        '  <rect x="403" y="1511" width="28" height="12" rx="6" '
        'fill="#ffffff"/>',
        '  <circle cx="448" cy="1517" r="5.5" fill="#ffffff" opacity="0.45"/>',
        '  <circle cx="470" cy="1517" r="5.5" fill="#ffffff" opacity="0.45"/>',
        '  <circle cx="491" cy="1517" r="5.5" fill="#ffffff" opacity="0.45"/>',
    ]


def _icon_receipt(cx: float, cy: float) -> str:
    return (
        f'<g transform="translate({cx:.1f} {cy:.1f}) scale(1.18)">'
        '<path d="M-16 -22 L16 -22 L16 20 L11 17 L6 21 L0 17 '
        'L-6 21 L-11 17 L-16 20 Z" fill="#000000" opacity="0.08" '
        'transform="translate(1.5 2)"/>'
        '<path d="M-16 -22 L-11 -19 L-6 -22 L0 -19 L6 -22 L11 -19 '
        'L16 -22 L16 20 L11 17 L6 21 L0 17 L-6 21 L-11 17 L-16 20 Z" '
        'fill="#ffffff" stroke="#d8dde3" stroke-width="1"/>'
        '<rect x="-10" y="-14" width="20" height="4" rx="1.2" fill="#2c3e50"/>'
        '<rect x="-11" y="-6.5" width="22" height="1.4" fill="#c7cfd8"/>'
        '<rect x="-11" y="-1.5" width="12" height="2.4" rx="1" '
        'fill="#97a3b0"/>'
        '<rect x="5" y="-1.5" width="6" height="2.4" rx="1" fill="#97a3b0"/>'
        '<rect x="-11" y="4" width="10" height="2.4" rx="1" fill="#97a3b0"/>'
        '<rect x="4" y="4" width="7" height="2.4" rx="1" fill="#97a3b0"/>'
        '<rect x="-11" y="9.5" width="13" height="2.4" rx="1" fill="#97a3b0"/>'
        '<rect x="5" y="9.5" width="6" height="2.4" rx="1" fill="#6b7785"/>'
        '<rect x="-11" y="14" width="22" height="1.2" fill="#c7cfd8"/>'
        "</g>"
    )


def _icon_pig(cx: float, cy: float) -> str:
    return (
        f'<g transform="translate({cx:.1f} {cy:.1f}) scale(1.18)">'
        '<path d="M-19 -6 C-24 -18 -14 -24 -5 -16 Z" fill="#f398ae"/>'
        '<path d="M-17 -7 C-20 -15 -14 -19 -8 -14 Z" fill="#e5728f"/>'
        '<path d="M19 -6 C24 -18 14 -24 5 -16 Z" fill="#f398ae"/>'
        '<path d="M17 -7 C20 -15 14 -19 8 -14 Z" fill="#e5728f"/>'
        '<ellipse cx="0" cy="2" rx="20" ry="18.5" fill="#f9b8c7"/>'
        '<path d="M-17 10 C-10 21 10 21 17 10 C12 16 -12 16 -17 10 Z" '
        'fill="#ee9bb0"/>'
        '<circle cx="-8.5" cy="-2" r="2.7" fill="#1e222b"/>'
        '<circle cx="-9.3" cy="-2.9" r="0.9" fill="#ffffff"/>'
        '<circle cx="8.5" cy="-2" r="2.7" fill="#1e222b"/>'
        '<circle cx="7.7" cy="-2.9" r="0.9" fill="#ffffff"/>'
        '<ellipse cx="-13" cy="5.5" rx="3.5" ry="2.1" '
        'fill="#f288a2" opacity="0.55"/>'
        '<ellipse cx="13" cy="5.5" rx="3.5" ry="2.1" '
        'fill="#f288a2" opacity="0.55"/>'
        '<ellipse cx="0" cy="6.5" rx="9.5" ry="6.8" fill="#f48ca6"/>'
        '<ellipse cx="-3.3" cy="6.6" rx="1.8" ry="2.7" fill="#4f202c"/>'
        '<ellipse cx="3.3" cy="6.6" rx="1.8" ry="2.7" fill="#4f202c"/>'
        "</g>"
    )


def _icon_bags(cx: float, cy: float) -> str:
    return (
        f'<g transform="translate({cx:.1f} {cy:.1f}) scale(1.18)">'
        '<path d="M1 -12 C1 -21 12 -21 12 -12" fill="none" '
        'stroke="#d98916" stroke-width="2.4" stroke-linecap="round"/>'
        '<polygon points="-3,-12 17,-12 20,16 -4,16" fill="#f9c83c"/>'
        '<polygon points="13,-12 17,-12 20,16 14.5,16" fill="#e59b1d"/>'
        '<path d="M-12 -8 C-12 -18 0 -18 0 -8" fill="none" '
        'stroke="#b5206f" stroke-width="2.6" stroke-linecap="round"/>'
        '<polygon points="-18,-8 5,-8 8,20 -20,20" fill="#ef3f9a"/>'
        '<polygon points="1.5,-8 5,-8 8,20 2.5,20" fill="#c72679"/>'
        '<path d="M-10 -8 C-10 -15.5 -2 -15.5 -2 -8" fill="none" '
        'stroke="#ff8ac6" stroke-width="1.4" stroke-linecap="round"/>'
        "</g>"
    )


def _metric_card(
    y: float,
    min_w: float,
    badge_bg: str,
    icon_fn,
    label: str,
    value: str,
    fonts: PosterFonts,
    shadow_color: str,
    delay: float,
    count_spec: tuple[str, int, bool, float, float, int] | None = None,
) -> tuple[list[str], str]:
    max_card_w = 812.0
    pad_right = 46.0
    text_left_off = BADGE_PAD + BADGE_SIZE + 28.0
    avail = max_card_w - text_left_off - pad_right
    size = 34.0
    gap = float(PILL_GAP)
    while size > 20.0:
        lw = _text_width(label, fonts.semibold, size)
        vw = _text_width(value, fonts.black, size)
        gap = min(float(PILL_GAP), max(16.0, size * 0.9))
        if lw + gap + vw <= avail:
            break
        size -= 0.5
    lw = _text_width(label, fonts.semibold, size)
    vw = _text_width(value, fonts.black, size)
    content_w = lw + gap + vw
    width = min(max_card_w, max(min_w, text_left_off + content_w + pad_right))
    x = (900.0 - width) / 2.0
    bx = x + BADGE_PAD
    by = y + BADGE_PAD
    area_left = bx + BADGE_SIZE + 14.0
    area_right = x + width - 22.0
    start_x = area_left + max(10.0, (area_right - area_left - content_w) / 2)
    baseline = y + CARD_H / 2 + size * 0.35
    val_x = start_x + lw + gap
    if count_spec is not None:
        cid, target, is_money, c_start, c_dur, c_steps = count_spec
        css, val_svg = _counter_text(
            cid, target, money=is_money, start=c_start, duration=c_dur,
            max_steps=c_steps, x=val_x, y=baseline, size=size, color=NAVY,
        )
    else:
        css = []
        val_svg = _txt(val_x, baseline, value, size, NAVY, 900, "start")
    lbl_extra = (
        f' stroke="{NAVY}" stroke-width="0.7" paint-order="stroke"'
    )
    node = (
        f'  <g class="in"{_anim("tt-rise", 0.55, delay)}>'
        f'<rect x="{x:.1f}" y="{y + 15:.1f}" width="{width:.1f}" '
        f'height="{CARD_H}" rx="{CARD_RX}" fill="{shadow_color}" '
        'opacity="0.20"/>'
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" '
        f'height="{CARD_H}" rx="{CARD_RX}" fill="#ffffff"/>'
        f'<rect x="{bx:.1f}" y="{by:.1f}" width="{BADGE_SIZE}" '
        f'height="{BADGE_SIZE}" rx="{BADGE_RX}" fill="{badge_bg}"/>'
        + icon_fn(bx + BADGE_SIZE / 2, by + BADGE_SIZE / 2)
        + _txt(start_x, baseline, label, size, NAVY, 600, "start", lbl_extra)
        + val_svg
        + "</g>"
    )
    return css, node


def _slide_intro(year: str, fonts: PosterFonts) -> tuple[list[str], list[str]]:
    defs = [
        '    <linearGradient id="yr-grad" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0%" stop-color="#fff4bf"/>'
        '<stop offset="48%" stop-color="#ffe572"/>'
        '<stop offset="100%" stop-color="#ffc857"/>'
        "</linearGradient>",
    ]
    year_size = _fit(year, fonts.black, 294.0, 730.0, min_size=120.0)
    line_size = _fit("đã sẵn sàng để", fonts.black, 73.0, 668.0)
    cta_size = _fit("Vuốt để bắt đầu ›", fonts.black, 25.5, 266.0)
    body = [
        f'  <g class="in"{_anim("tt-drop", 0.50, 0.06)}>'
        + _txt(450, 428, "Năm", 96, "#ffffff", 900)
        + "</g>",
        f'  <g class="in"{_anim("tt-pop", 0.62, 0.16)}>'
        + _txt(450, 732, year, year_size, "url(#yr-grad)", 900)
        + "</g>",
        '  <g transform="translate(727 357) rotate(-11)">'
        f'<g class="in"{_anim("st-stamp", 0.58, 0.34)}>'
        f'<g class="in"{_loop("st-pulse", 3.2, 1.1)}>'
        '<circle cx="4" cy="11" r="114" fill="#04263a" opacity="0.22"/>'
        '<circle cx="0" cy="0" r="114" fill="#fee066"/>'
        '<circle cx="0" cy="0" r="110" fill="none" stroke="#c8ae49" '
        'stroke-width="8" stroke-dasharray="16 10"/>'
        + _txt(0, -8, "RECAP", 31, NAVY, 900)
        + _txt(0, 32, "CỦA BẠN", 31, NAVY, 900)
        + "</g></g></g>",
        f'  <g class="in"{_anim("tt-rise", 0.52, 0.38)}>'
        + _txt(450, 908, "đã sẵn sàng để", line_size, "#ffffff", 900)
        + "</g>",
        f'  <g class="in"{_anim("tt-rise", 0.52, 0.48)}>'
        + _txt(450, 1004, "kể lại!", line_size, "#ffffff", 900)
        + "</g>",
        f'  <g class="in"{_anim("tt-rise", 0.52, 0.60)}>'
        '<rect x="287" y="1121" width="326" height="86" rx="43" '
        'fill="#ffffff" opacity="0.22"/>'
        + _txt(450, 1173, "Vuốt để bắt đầu ›", cta_size, "#ffffff", 900)
        + "</g>",
    ]
    return defs, body


def _slide_metrics(
    data: StatementData, fonts: PosterFonts,
) -> tuple[list[str], list[str], list[str]]:
    h_size = _fit("Bạn không chỉ mua —", fonts.black, 53.0, 680.0)
    prefix = "bạn mua thật "
    accent = "khéo."
    pw = _text_width(prefix, fonts.black, h_size)
    aw = _text_width(accent, fonts.black, h_size)
    hx = 450.0 - (pw + aw) / 2.0
    wallet = (
        f'  <g class="in"{_anim("tt-pop", 0.62, 0.66)}>'
        f'<g class="in"{_loop("st-float", 3.6, 1.4)}>'
        '<g transform="translate(425 1046) rotate(-4.5)">'
        f'<g{_anim("st-card-peek", 0.48, 0.92)}>'
        '<rect x="-112" y="-50" width="224" height="106" rx="19" '
        'fill="#fee066"/>'
        "</g></g>"
        '<rect x="300" y="1048" width="272" height="198" rx="40" '
        'fill="#17cca3"/>'
        '<rect x="300" y="1074" width="272" height="176" rx="38" '
        'fill="#0f8f90"/>'
        '<rect x="485" y="1130" width="120" height="72" rx="30" '
        'fill="#14324a"/>'
        '<circle cx="524" cy="1166" r="17" fill="#ffdf64"/>'
        "</g></g>"
    )
    c1_css, c1 = _metric_card(
        462, 514, "#ffe8a0", _icon_receipt, "Giao dịch:",
        format_count(data.order_count), fonts, "#04263a", 0.20,
        ("cnt-ord", data.order_count, False, 0.45, 0.95, 16),
    )
    c2_css, c2 = _metric_card(
        617, 534, "#c7f8e3", _icon_pig, "Tiết kiệm:",
        format_money(data.savings), fonts, "#04263a", 0.36,
        ("cnt-sav", data.savings, True, 0.85, 1.45, 20),
    )
    c3_css, c3 = _metric_card(
        773, 646, "#fed4d8", _icon_bags, "Tổng chi tiêu:",
        format_money(data.total_spend), fonts, "#04263a", 0.52,
        ("cnt-spd", data.total_spend, True, 1.30, 1.85, 24),
    )
    body = [
        f'  <g class="in"{_anim("tt-drop", 0.50, 0.06)}>'
        + _txt(450, 256, "Bạn không chỉ mua —", h_size, "#ffffff", 900)
        + _txt(hx, 330, prefix, h_size, "#ffffff", 900, "start")
        + f'<g transform="translate({hx + pw + 6:.1f} 330) skewX(-12)">'
        + _txt(0, 0, accent, h_size, "#ffffff", 900, "start")
        + "</g></g>",
        c1,
        c2,
        c3,
        wallet,
    ]
    return [], body, [*c1_css, *c2_css, *c3_css]


def _normalize_visited(
    visited_chains: Sequence[str], fallback: str,
) -> set[str]:
    valid = {key for key in visited_chains if key in CHAINS}
    if valid:
        return valid
    return {fallback} if fallback in CHAINS else set()


def _pin_pointer(cx: int, cy: int, fill: str, opacity: float = 1.0) -> str:
    op = f' opacity="{opacity:.2f}"' if opacity < 1.0 else ""
    d = (
        f"M{cx - 27} {cy - 118} L{cx + 27} {cy - 118} "
        f"L{cx + 27} {cy - 105} L{cx} {cy - 65} L{cx - 27} {cy - 105} Z"
    )
    return f'<path d="{d}" fill="{fill}"{op}/>'


def _slide_map(
    year: str,
    icons_dir: Path,
    fonts: PosterFonts,
    visited: set[str],
) -> tuple[list[str], list[str], list[str]]:
    defs = [
        '    <filter id="map-unvisited">'
        '<feColorMatrix type="saturate" values="0"/>'
        "<feComponentTransfer>"
        '<feFuncR type="linear" slope="0.42" intercept="0.02"/>'
        '<feFuncG type="linear" slope="0.50" intercept="0.05"/>'
        '<feFuncB type="linear" slope="0.56" intercept="0.07"/>'
        '<feFuncA type="linear" slope="0.72"/>'
        "</feComponentTransfer></filter>",
    ]
    grid = [f'  <g{_anim("tt-fade", 0.45, 0.06)}>']
    for gx in (40, 220, 400, 580, 760):
        grid.append(
            f'    <rect x="{gx}" y="400" width="36" height="1200" '
            'fill="#ffffff" opacity="0.11"/>'
        )
    for gy in (460, 640, 820, 1000, 1180, 1360, 1540):
        grid.append(
            f'    <rect x="0" y="{gy}" width="900" height="36" '
            'fill="#ffffff" opacity="0.11"/>'
        )
    grid.append("  </g>")

    h_size = _fit(f"của bạn năm {year}", fonts.black, 56.0, 640.0)
    body = grid + [
        f'  <g class="in"{_anim("tt-drop", 0.50, 0.06)}>'
        + _txt(450, 214, "Bản đồ mua sắm", h_size, "#ffffff", 900)
        + _txt(450, 294, f"của bạn năm {year}", h_size, "#ffffff", 900)
        + "</g>",
    ]
    start = 0.65
    step = min(0.68, 3.6 / max(1, len(visited)))
    visit_order = 0
    tick_times: list[float] = []
    for key, cx, cy in MAP_PINS:
        clip_id = f"pin-clip-{key}"
        defs.append(
            f'    <clipPath id="{clip_id}">'
            f'<circle cx="{cx}" cy="{cy}" r="{MAP_PIN_R - 5}"/></clipPath>'
        )
        store_path = icons_dir / f"store_{key}.png"
        muted = (
            _pin_pointer(cx, cy, "#d5ecef", 0.48)
            + f'<circle cx="{cx}" cy="{cy}" r="{MAP_PIN_R + 4}" '
            'fill="#d5ecef" opacity="0.46"/>'
            + f'<g clip-path="url(#{clip_id})">'
            + _image_centered(
                store_path, cx, cy + 1, 76,
                extra=' filter="url(#map-unvisited)"',
            )
            + "</g>"
        )
        if key not in visited:
            body.append(
                f'  <g class="in map-pin unvisited pin-{key}"'
                f'{_anim("tt-pop", 0.42, 0.16)}>{muted}</g>'
            )
            continue
        t_tick = start + visit_order * step
        visit_order += 1
        tick_times.append(t_tick + 0.16)
        hide = (
            f' style="animation: st-hide 0.12s ease-out '
            f'{t_tick + 0.16:.2f}s 1 both;"'
        )
        body.append(
            f'  <g class="in map-pin-base base-{key}"'
            f'{_anim("tt-pop", 0.42, 0.16)}><g{hide}>{muted}</g></g>'
        )
        bx, by = cx + 41, cy - 41
        ring = (
            f'<circle class="in" cx="{cx}" cy="{cy}" r="{MAP_PIN_R + 4}" '
            'fill="none" stroke="#ffe162" stroke-width="6"'
            f'{_anim("st-ring", 0.54, t_tick + 0.04, "ease-out")}/>'
        )
        chk = (
            f'<g class="in"{_anim("tt-pop", 0.28, t_tick + 0.14)}>'
            f'<circle cx="{bx}" cy="{by}" r="23" fill="#17bd95" '
            'stroke="#ffffff" stroke-width="4.5"/>'
            f'<path d="M{bx - 8.5} {by + 0.5} L{bx - 2} {by + 7} '
            f'L{bx + 9.5} {by - 6.5}" fill="none" stroke="#ffffff" '
            'stroke-width="5" stroke-linecap="round" '
            'stroke-linejoin="round" stroke-dasharray="32" '
            'stroke-dashoffset="32"'
            f'{_anim("tt-draw", 0.24, t_tick + 0.24, "ease-out")}/></g>'
        )
        lit = (
            f'<circle cx="{cx}" cy="{cy + 10}" r="58" '
            'fill="#04263a" opacity="0.24"/>'
            + _pin_pointer(cx, cy, "#f04c65")
            + f'<circle cx="{cx}" cy="{cy}" r="{MAP_PIN_R}" '
            'fill="#ffffff" stroke="#ffe162" stroke-width="9"/>'
            + f'<g clip-path="url(#{clip_id})">'
            + _image_centered(store_path, cx, cy + 1, 76)
            + "</g>"
        )
        body.append(
            f'  <g class="map-pin visited pin-{key}">'
            + ring
            + f'<g class="in"{_anim("tt-pop", 0.36, t_tick)}>{lit}</g>'
            + chk
            + "</g>"
        )

    labels = [f"{i}/7 chuỗi" for i in range(len(tick_times) + 1)]
    cnt_css, cnt_svg = _stepped_text(
        "cnt-map", labels, tick_times, 450, 1444, 64, "#ffffff", 900, "middle",
    )
    sub = "Chuỗi sáng màu = bạn đã ghé"
    body.append(
        f'  <g class="in"{_anim("tt-rise", 0.48, 0.24)}>'
        + cnt_svg
        + _txt(450, 1504, sub, 25, "#d8eef2", 600)
        + "</g>"
    )
    return defs, body, cnt_css


def _rocket_shapes(long_plume: bool = False) -> str:
    plume = ""
    if long_plume:
        plume = (
            '<path d="M-34 68 Q-44 220 0 365 Q44 220 34 68 Z" '
            'fill="url(#rk-plume)"/>'
            '<path d="M-19 68 Q-24 178 0 278 Q24 178 19 68 Z" '
            'fill="#fff8c6" opacity="0.92"/>'
        )
    flame = (
        '<g style="transform-origin: 0px 70px; '
        'animation: st-flame 0.22s ease-in-out infinite;">'
        + plume
        + '<path d="M-26 68 Q-22 108 0 122 Q22 108 26 68 Z" fill="#ffe165"/>'
        '<path d="M-16 68 Q-13 94 0 104 Q13 94 16 68 Z" fill="#f98b44"/>'
        "</g>"
    )
    return (
        '<path d="M-42 32 L-83 89 L-33 80 Z" fill="#e23b62" opacity="0.52"/>'
        '<path d="M42 32 L83 89 L33 80 Z" fill="#e23b62" opacity="0.52"/>'
        + flame
        + '<path d="M0 -132 C38 -95 55 -44 54 18 L49 44 L41 36 L38 72 '
        'L-38 72 L-41 36 L-49 44 L-54 18 C-55 -44 -38 -95 0 -132 Z" '
        'fill="#ffffff"/>'
        '<path d="M0 -127 C31 -98 46 -65 49 -34 L-49 -34 '
        'C-46 -65 -31 -98 0 -127 Z" fill="#ed4c66"/>'
        '<circle cx="0" cy="-4" r="29" fill="#112f47"/>'
        '<circle cx="0" cy="-4" r="19" fill="#1fc5a1"/>'
    )


def _rocket(delay: float) -> str:
    return (
        '  <g transform="translate(230 640)">'
        f'<g class="in"{_anim("tt-rise", 0.58, delay)}>'
        f'<g class="in"{_loop("st-float", 2.8, delay + 0.65)}>'
        + _rocket_shapes(long_plume=False)
        + "</g></g></g>"
    )


def _rocket_launch_intro() -> str:
    streaks = "".join(
        f'<rect x="{sx}" y="0" width="{sw}" height="{sh}" rx="{sw / 2:.1f}" '
        'fill="#ffffff" '
        f'style="animation: st-streak {dur:.2f}s linear {dly:.2f}s 1 both;"/>'
        for sx, sw, sh, dur, dly in (
            (116, 6, 220, 0.72, 0.24),
            (238, 8, 300, 0.66, 0.16),
            (654, 8, 280, 0.68, 0.20),
            (776, 6, 210, 0.74, 0.28),
            (446, 7, 260, 0.62, 0.34),
        )
    )
    puffs = "".join(
        f'<g transform="translate({px} {py})">'
        f'<circle cx="0" cy="0" r="{pr}" fill="{col}" '
        f'style="animation: {kf} {dur:.2f}s ease-out {dly:.2f}s 1 both;"/>'
        "</g>"
        for px, py, pr, col, kf, dur, dly in (
            (410, 1480, 110, "#fff4d2", "st-smoke-l", 1.18, 0.08),
            (490, 1480, 110, "#fff4d2", "st-smoke-r", 1.18, 0.08),
            (450, 1515, 130, "#ffffff", "st-smoke-c", 1.24, 0.04),
            (360, 1535, 96, "#ffffff", "st-smoke-l", 1.12, 0.18),
            (540, 1535, 96, "#ffffff", "st-smoke-r", 1.12, 0.18),
            (450, 1420, 92, "#ffe89e", "st-smoke-c", 0.96, 0.22),
        )
    )
    giant = (
        '<g transform="translate(450 800)">'
        '<g class="rocket-launch" style="animation: st-rocket-blast 1.38s '
        'cubic-bezier(.35,.04,.55,1) 0s 1 both;">'
        + _rocket_shapes(long_plume=True)
        + "</g></g>"
    )
    return f'  <g class="rocket-intro">{streaks}{puffs}{giant}</g>'


def _slide_top_chain(
    year: str,
    brands_dir: Path,
    fonts: PosterFonts,
    chain: str,
    visits: int,
) -> tuple[list[str], list[str]]:
    line2 = f'“bay” suốt năm {year}'
    h_size = _fit(line2, fonts.black, 55.0, 680.0)
    brand_path = brands_dir / f"{chain}.png"
    defs = [
        '    <clipPath id="brand-clip">'
        '<rect x="-202" y="-64" width="404" height="128" rx="28"/>'
        "</clipPath>",
        '    <linearGradient id="rk-plume" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0%" stop-color="#ffffff"/>'
        '<stop offset="28%" stop-color="#ffe165"/>'
        '<stop offset="68%" stop-color="#ff853a" stop-opacity="0.88"/>'
        '<stop offset="100%" stop-color="#ff5a67" stop-opacity="0"/>'
        "</linearGradient>",
    ]
    brand_img = (
        f'<image href="{_png_uri(str(brand_path), 404)}" x="-202" y="-64" '
        'width="404" height="128" preserveAspectRatio="xMidYMid meet" '
        'clip-path="url(#brand-clip)"/>'
    )
    brand_card = (
        f'  <g class="top-brand brand-{chain}" '
        'transform="translate(575 689) rotate(4.2)">'
        f'<g class="in"{_anim("tt-pop", 0.58, 1.56)}>'
        '<rect x="-236" y="-70" width="472" height="176" rx="42" '
        'fill="#560d34" opacity="0.20"/>'
        '<rect x="-236" y="-88" width="472" height="176" rx="42" '
        'fill="#ffffff"/>'
        + brand_img
        + "</g></g>"
    )
    _, order_card = _metric_card(
        1001, 524, "#ffe8a0", _icon_receipt, "Đơn hàng:",
        format_count(visits), fonts, "#560d34", 1.82,
    )
    body = [
        _rocket_launch_intro(),
        f'  <g class="in"{_anim("tt-drop", 0.50, 1.24)}>'
        + _txt(450, 256, "Chuỗi đã cùng bạn", h_size, "#ffffff", 900)
        + _txt(450, 334, line2, h_size, "#ffffff", 900)
        + "</g>",
        _rocket(1.44),
        brand_card,
        order_card,
        f'  <g class="in"{_anim("tt-rise", 0.48, 2.02)}>'
        + _txt(450, 1234, "Chuỗi cửa hàng được bạn", 30, "#ffffff", 900)
        + _txt(450, 1286, "mua nhiều nhất", 30, "#ffffff", 900)
        + "</g>",
    ]
    return defs, body


def _wish_icon_clover() -> str:
    return (
        '<g transform="translate(0 43) scale(1.18)">'
        '<path d="M0 4 Q-2 15 3 19" fill="none" stroke="#45a82c" '
        'stroke-width="2.6" stroke-linecap="round"/>'
        '<circle cx="-6" cy="-6" r="6.4" fill="#63c844"/>'
        '<circle cx="6" cy="-6" r="6.4" fill="#4cb22f"/>'
        '<circle cx="-6" cy="5.5" r="6.4" fill="#4cb22f"/>'
        '<circle cx="6" cy="5.5" r="6.4" fill="#72d352"/>'
        '<circle cx="0" cy="0" r="3" fill="#43a329"/>'
        "</g>"
    )


def _wish_icon_bag() -> str:
    return (
        '<g transform="translate(0 43) scale(1.18)">'
        '<path d="M-6 -14 L6 -14 L4 -7 L-4 -7 Z" fill="#d9b77c"/>'
        '<path d="M-4 -7 C-12 -3 -13 13 -7 16 L7 16 '
        'C13 13 12 -3 4 -7 Z" fill="#d8b67b"/>'
        '<path d="M2 -7 C8 -2 9 12 4 16 L7 16 C13 13 12 -3 4 -7 Z" '
        'fill="#c19a5b"/>'
        '<rect x="-5.5" y="-8.5" width="11" height="3" rx="1.5" '
        'fill="#96612b"/>'
        '<text class="t" x="0" y="10.5" text-anchor="middle" '
        'font-size="14" font-weight="900" fill="#6c451b">$</text>'
        "</g>"
    )


def _wish_icon_sparkles() -> str:
    return (
        '<g transform="translate(0 43) scale(1.18)">'
        '<path d="M4 -12 L6.6 -2.6 L15 0 L6.6 2.6 L4 12 '
        'L1.4 2.6 L-7 0 L1.4 -2.6 Z" fill="#ffda47"/>'
        '<path d="M-10 -15 L-8.6 -10 L-4 -8.6 L-8.6 -7.2 L-10 -2 '
        'L-11.4 -7.2 L-16 -8.6 L-11.4 -10 Z" fill="#ffca28"/>'
        '<path d="M-8 6 L-7 9.4 L-3.6 10.4 L-7 11.4 L-8 14.8 '
        'L-9 11.4 L-12.4 10.4 L-9 9.4 Z" fill="#ffe57f"/>'
        "</g>"
    )


def _wish_card(
    cid: str,
    cx: int,
    cy: int,
    w: int,
    h: int,
    angle: float,
    stripe: str,
    title: str,
    icon_svg: str,
    delay: float,
) -> tuple[str, str]:
    hw, hh = w / 2, h / 2
    clip = (
        f'    <clipPath id="{cid}">'
        f'<rect x="{-hw:.1f}" y="{-hh:.1f}" width="{w}" height="{h}" '
        'rx="26"/></clipPath>'
    )
    node = (
        f'  <g transform="translate({cx} {cy}) rotate({angle})">'
        f'<g class="in"{_anim("tt-pop", 0.54, delay)}>'
        f'<rect x="{-hw:.1f}" y="{-hh + 15:.1f}" width="{w}" height="{h}" '
        'rx="26" fill="#560d34" opacity="0.16"/>'
        f'<rect x="{-hw:.1f}" y="{-hh:.1f}" width="{w}" height="{h}" '
        'rx="26" fill="#ffffff"/>'
        f'<rect x="{-hw:.1f}" y="{-hh:.1f}" width="{w}" height="26" '
        f'fill="{stripe}" clip-path="url(#{cid})"/>'
        + _txt(0, 4, title, 45 if w > 400 or len(title) < 10 else 41,
               NAVY, 900)
        + icon_svg
        + "</g></g>"
    )
    return clip, node


def _firework(
    cx: int,
    cy: int,
    radius: float,
    rays: int,
    primary: str,
    secondary: str,
    period: float,
    delay: float,
) -> str:
    scale = radius / 100.0
    rise_style = (
        f"animation: fw-rise {period:.2f}s cubic-bezier(.15,.72,.35,1) "
        f"{delay:.2f}s infinite both;"
    )
    flash_style = (
        f"animation: fw-flash {period:.2f}s ease-out "
        f"{delay:.2f}s infinite both;"
    )
    droop_style = (
        f"animation: fw-droop {period:.2f}s ease-in "
        f"{delay:.2f}s infinite both;"
    )
    ray_style = (
        f"animation: fw-ray {period:.2f}s ease-out "
        f"{delay:.2f}s infinite both;"
    )
    inner_style = (
        f"animation: fw-ray-in {period:.2f}s ease-out "
        f"{delay:.2f}s infinite both;"
    )
    glit_style = (
        f"animation: fw-glitter {period:.2f}s ease-in-out "
        f"{delay:.2f}s infinite both;"
    )
    outer: list[str] = []
    inner: list[str] = []
    dots: list[str] = []
    for i in range(rays):
        ang = 2.0 * math.pi * i / rays
        ca, sa = math.cos(ang), math.sin(ang)
        col = primary if i % 2 == 0 else secondary
        outer.append(
            f'<path d="M{18 * ca:.1f} {18 * sa:.1f} '
            f'L{100 * ca:.1f} {100 * sa:.1f}" stroke="{col}" '
            'stroke-width="6.4" stroke-linecap="round" '
            f'stroke-dasharray="34 100" style="{ray_style}"/>'
        )
        ang2 = ang + math.pi / rays
        c2, s2 = math.cos(ang2), math.sin(ang2)
        inner.append(
            f'<path d="M{12 * c2:.1f} {12 * s2:.1f} '
            f'L{62 * c2:.1f} {62 * s2:.1f}" stroke="{secondary}" '
            'stroke-width="4.6" stroke-linecap="round" '
            f'stroke-dasharray="22 72" style="{inner_style}"/>'
        )
        dr = 4.6 if i % 2 == 0 else 3.2
        dots.append(
            f'<circle cx="{105 * ca:.1f}" cy="{105 * sa:.1f}" r="{dr}" '
            f'fill="{col}"/>'
        )
    trail = (
        f'<g style="{rise_style}">'
        '<rect x="-3.5" y="0" width="7" height="132" rx="3.5" '
        'fill="url(#fw-trail-g)"/>'
        '<circle cx="0" cy="0" r="16" fill="url(#fw-glow)" opacity="0.85"/>'
        '<circle cx="0" cy="0" r="6" fill="#ffffff"/>'
        "</g>"
    )
    flash = (
        f'<circle cx="0" cy="0" r="{radius * 0.58:.1f}" '
        f'fill="url(#fw-glow)" style="{flash_style}"/>'
    )
    spray = (
        f'<g style="{droop_style}">'
        f'<g transform="scale({scale:.3f})">'
        + "".join(outer)
        + "".join(inner)
        + f'<g style="{glit_style}">'
        + "".join(dots)
        + "</g></g></g>"
    )
    return (
        f'    <g class="fw-burst" transform="translate({cx} {cy})">'
        f"{trail}{flash}{spray}</g>"
    )


def _fireworks_layer() -> tuple[list[str], str]:
    defs = [
        '    <radialGradient id="fw-glow">'
        '<stop offset="0%" stop-color="#ffffff"/>'
        '<stop offset="42%" stop-color="#ffe87a" stop-opacity="0.85"/>'
        '<stop offset="100%" stop-color="#ffe87a" stop-opacity="0"/>'
        "</radialGradient>",
        '    <linearGradient id="fw-trail-g" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0%" stop-color="#ffffff"/>'
        '<stop offset="36%" stop-color="#ffe566" stop-opacity="0.92"/>'
        '<stop offset="100%" stop-color="#ffbe55" stop-opacity="0"/>'
        "</linearGradient>",
    ]
    bursts = (
        (152, 232, 124, 14, "#fff49e", "#ffffff", 2.5, 0.00),
        (748, 198, 136, 16, "#ffe45e", "#fff9d6", 2.7, 0.42),
        (462, 124, 98, 12, "#ffffff", "#ffe66d", 2.8, 0.90),
        (100, 520, 102, 12, "#b8fff0", "#ffffff", 2.6, 1.25),
        (804, 498, 110, 14, "#ffe675", "#ffd6eb", 2.8, 1.60),
        (114, 1082, 86, 12, "#ffe87a", "#ffffff", 2.7, 0.72),
        (788, 1068, 92, 12, "#b8fff0", "#ffe87a", 2.6, 1.42),
    )
    inner = "\n".join(_firework(*spec) for spec in bursts)
    return defs, f'  <g class="fireworks">\n{inner}\n  </g>'


def _slide_outro(
    icons_dir: Path, fonts: PosterFonts, next_year: str, wish: str,
) -> tuple[list[str], list[str]]:
    cards = (
        ("wc-1", 240, 792, 380, 172, -7.2, "#16c9a2", "An khang",
         _wish_icon_clover(), 0.28),
        ("wc-2", 660, 780, 380, 172, 6.1, "#fae361", "Thịnh vượng",
         _wish_icon_bag(), 0.42),
        ("wc-3", 450, 992, 460, 172, -2.0, "#ef566b", "Vạn sự như ý",
         _wish_icon_sparkles(), 0.56),
    )
    fw_defs, fw_layer = _fireworks_layer()
    defs: list[str] = [*fw_defs]
    card_nodes: list[str] = []
    for spec in cards:
        clip, node = _wish_card(*spec)
        defs.append(clip)
        card_nodes.append(node)
    heading = f"Chúc mừng năm mới {next_year}"
    h_size = _fit(heading, fonts.black, 45.0, 744.0)
    w_size = _fit(wish, fonts.black, 24.0, 748.0, min_size=15.0)
    sparkle = (
        '  <path d="M746 631 L750 642 L761 646 L750 650 L746 661 '
        'L742 650 L731 646 L742 642 Z" fill="#6f8799" '
        'stroke="#2f4352" stroke-width="1.5" opacity="0.72"/>'
    )
    body = [
        fw_layer,
        f'  <g class="in"{_anim("tt-pop", 0.62, 0.08)}>'
        f'<g class="in"{_loop("st-float", 3.6, 0.85)}>'
        + _image_centered(icons_dir / "tet_goat.png", 448, 412, 616)
        + "</g></g>",
        sparkle,
        *card_nodes,
        f'  <g class="in"{_anim("tt-rise", 0.56, 0.72)}>'
        '<rect x="42" y="1201" width="816" height="178" rx="44" '
        f'fill="{BANNER_NAVY}"/>'
        + _txt(450, 1278, heading, h_size, GOLD_TEXT, 900)
        + _txt(450, 1332, wish, w_size, GOLD_TEXT, 900)
        + "</g>",
    ]
    return defs, body


def build_story_slide(
    index: int,
    *,
    width: int,
    height: int,
    icons_dir: Path,
    brands_dir: Path,
    fonts: PosterFonts,
    year: str,
    next_year: str,
    chain: str = "dienmayxanh",
    visits: int = 0,
    visited_chains: Sequence[str] = (),
    data: StatementData | None = None,
    wish: str = "Cùng MWG đón một năm an khang, thịnh vượng",
) -> str:
    """Build animated SVG for slide `index` (1..5) of the MWG story recap."""
    defs = _bg_defs(index >= 4)
    body = _backdrop(index, icons_dir)
    extra_css: list[str] = []
    if index == 1:
        extra_defs, content = _slide_intro(year, fonts)
        weights: tuple[int, ...] = (600, 900)
    elif index == 2:
        metrics = data or StatementData(
            customer_name="", order_count=visits,
            top_chain=chain, savings=0, total_spend=0,
        )
        extra_defs, content, extra_css = _slide_metrics(metrics, fonts)
        weights = (600, 900)
    elif index == 3:
        visited = _normalize_visited(visited_chains, chain)
        extra_defs, content, extra_css = _slide_map(
            year, icons_dir, fonts, visited,
        )
        weights = (600, 900)
    elif index == 4:
        extra_defs, content = _slide_top_chain(
            year, brands_dir, fonts, chain, visits,
        )
        weights = (600, 900)
    elif index == 5:
        extra_defs, content = _slide_outro(icons_dir, fonts, next_year, wish)
        weights = (900,)
    else:
        raise ValueError(f"Unsupported story slide index: {index}")
    defs.extend(extra_defs)
    body.extend(content)
    if index in (1, 2):
        body.extend(_progress_pill())
    elif index == 4:
        body.append(
            f'  <g{_anim("tt-fade", 0.45, 1.24)}>'
            + "".join(_progress_pill())
            + "</g>"
        )
    css = "\n".join(
        [_font_face_css(fonts, weights), _STORY_CSS, *extra_css]
    )
    return _svg(width, height, body, defs="\n".join(defs), css=css)
