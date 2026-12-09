# Generate the 5 self-contained animated SVG recap slides with pure CSS.
# Zero JavaScript is used so animations run natively inside <img src="...">:
# - Slide 1 (image_1): Deep navy hourglass with falling yellow dots & MWG coins
# - Slide 2 (image_2): "SAO KÊ MUA SẮM của bạn" tilted receipt + MWG coins
# - Slide 3 (image_3): Blueprint "Bản đồ hành trình {year} của bạn" 7 stops
# - Slide 4 (image_4): "Chuỗi cửa hàng được bạn mua nhiều nhất" Holo No.1 card
# - Slide 5 (image_5): Festive red "2027" bento outro with Tet goat & li xi

from __future__ import annotations

import base64
from functools import lru_cache
import html as html_lib
from pathlib import Path
from typing import Sequence

_VB_W = 720
_VB_H = 1280

TOP_BRAND_COUNT_DELAY_S = 0.25
TOP_BRAND_COUNT_DURATION_S = 0.85

# All 7 MWG chains along the blueprint S-curve (bottom-left -> top-right):
# (canonical_key, store_png, cx, cy)
JOURNEY_CHAIN_STOPS: tuple[tuple[str, str, int, int], ...] = (
    ("dienmayxanh", "store_dienmayxanh.png", 316, 1028),
    ("thegioididong", "store_thegioididong.png", 580, 954),
    ("bachhoaxanh", "store_bachhoaxanh.png", 590, 814),
    ("topzone", "store_topzone.png", 448, 728),
    ("avakids", "store_avakids.png", 206, 686),
    ("erablue", "store_erablue.png", 180, 488),
    ("ankhang", "store_ankhang.png", 454, 404),
)

# Kept for asset validation in IntroRecapService.from_settings.
SUMMARY_BRAND_LAYOUT: tuple[tuple[str, float, float, float, float], ...] = (
    ("dienmayxanh.png", 0.50, 0.45, 0.30, 0.00),
    ("avakids.png", 0.20, 0.48, 0.30, 0.14),
    ("thegioididong.png", 0.75, 0.50, 0.30, 0.28),
    ("bachhoaxanh.png", 0.38, 0.54, 0.30, 0.42),
    ("topzone.png", 0.68, 0.57, 0.30, 0.57),
    ("erablue.png", 0.28, 0.61, 0.30, 0.71),
    ("ankhang.png", 0.65, 0.63, 0.30, 0.86),
)


@lru_cache(maxsize=64)
def _load_data_uri(path_str: str, mime: str) -> str:
    raw = Path(path_str).read_bytes()
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:{mime};base64,{b64}"


def _esc(text: str) -> str:
    return html_lib.escape(text, quote=True)


def _font_css(title_font_path: Path, subtitle_font_path: Path) -> str:
    """Embed the configured TTF/OTF font(s) as @font-face rules."""
    title_uri = _load_data_uri(str(title_font_path.resolve()), "font/ttf")
    if subtitle_font_path.resolve() == title_font_path.resolve():
        return (
            "@font-face {\n"
            "  font-family: 'RecapFont';\n"
            f"  src: url('{title_uri}') format('truetype');\n"
            "  font-weight: 100 900;\n"
            "  font-style: normal;\n"
            "}\n"
        )
    sub_uri = _load_data_uri(str(subtitle_font_path.resolve()), "font/ttf")
    return (
        "@font-face {\n"
        "  font-family: 'RecapFont';\n"
        f"  src: url('{title_uri}') format('truetype');\n"
        "  font-weight: 700 900;\n"
        "  font-style: normal;\n"
        "}\n"
        "@font-face {\n"
        "  font-family: 'RecapFont';\n"
        f"  src: url('{sub_uri}') format('truetype');\n"
        "  font-weight: 400 600;\n"
        "  font-style: normal;\n"
        "}\n"
    )


def _format_int(value: int, sep: str) -> str:
    if not sep:
        return str(value)
    return f"{value:,}".replace(",", sep)


def _build_countup_steps(
    raw_value: str,
    *,
    steps: int = 22,
    start_delay: float = 0.35,
    step_dur: float = 0.08,
    total_duration: float | None = None,
) -> tuple[list[tuple[str, float, float]], str, float, bool]:
    """Generate non-overlapping pure-CSS count-up frame timings."""
    text = raw_value.strip()
    digits = text.replace(".", "").replace(",", "")
    if not digits.isdigit():
        return [], text, start_delay, False
    target = int(digits)
    sep = "." if "." in text else ("," if "," in text else "")
    if target <= 0:
        return [], text, start_delay, False

    raw_nums: list[int] = []
    for idx in range(steps):
        progress = idx / steps
        eased = 1.0 - (1.0 - progress) ** 3
        val = int(round(target * eased))
        if val >= target:
            val = max(0, target - 1)
        if not raw_nums or val != raw_nums[-1]:
            raw_nums.append(val)

    if not raw_nums:
        return [], text, start_delay, False

    count = len(raw_nums)
    if total_duration is not None and total_duration > 0:
        slot = total_duration / count
        final_delay = start_delay + total_duration
    else:
        slot = step_dur
        final_delay = start_delay + count * slot

    result: list[tuple[str, float, float]] = []
    for idx, num in enumerate(raw_nums):
        delay = start_delay + idx * slot
        result.append((_format_int(num, sep), delay, slot))
    return result, text, final_delay, True


def _render_countup_text(
    *,
    elem_id: str,
    raw_value: str,
    suffix: str,
    x: float,
    y: float,
    font_size: float,
    fill: str,
    start_delay: float,
    total_duration: float,
    steps: int = 20,
    anchor: str = "start",
    font_family: str = "",
) -> str:
    """Render a count-up animated numeric <text> group (pure CSS, no JS)."""
    step_list, final_text, final_delay, animated = _build_countup_steps(
        raw_value,
        steps=steps,
        start_delay=start_delay,
        total_duration=total_duration,
    )
    sfx = _esc(suffix)
    ff = f' font-family="{font_family}"' if font_family else ""
    if not animated:
        return (
            f'<text id="{elem_id}" x="{x:.1f}" y="{y:.1f}" '
            f'text-anchor="{anchor}" font-size="{font_size:.1f}" '
            f'font-weight="800" fill="{fill}"{ff}>'
            f'{_esc(final_text)}{sfx}</text>'
        )

    parts: list[str] = [f'<g id="{elem_id}">']
    for val_text, delay, dur in step_list:
        parts.append(
            f'<text class="cu-step" x="{x:.1f}" y="{y:.1f}" '
            f'text-anchor="{anchor}" font-size="{font_size:.1f}" '
            f'font-weight="800" fill="{fill}"{ff} '
            f'style="animation-delay:{delay:.3f}s;'
            f'animation-duration:{dur:.3f}s">'
            f'{_esc(val_text)}{sfx}</text>'
        )
    parts.append(
        f'<text class="cu-final" x="{x:.1f}" y="{y:.1f}" '
        f'text-anchor="{anchor}" font-size="{font_size:.1f}" '
        f'font-weight="800" fill="{fill}"{ff} '
        f'style="animation-delay:{final_delay:.3f}s">'
        f'{_esc(final_text)}{sfx}</text>'
    )
    parts.append("</g>")
    return "\n".join(parts)


def _fit_font_size(text: str, base_size: float, max_width: float) -> float:
    if not text:
        return base_size
    est = len(text) * base_size * 0.60
    if est <= max_width:
        return base_size
    return max(18.0, base_size * (max_width / est))


def _truncate(text: str, max_chars: int) -> str:
    cleaned = text.strip()
    if len(cleaned) <= max_chars:
        return cleaned
    return cleaned[: max_chars - 1].rstrip() + "…"


def _shared_defs() -> str:
    return """
  <filter id="soft-shadow" x="-15%" y="-12%" width="130%" height="140%">
    <feDropShadow dx="0" dy="14" stdDeviation="18"
                  flood-color="#02081E" flood-opacity="0.38"/>
  </filter>
  <filter id="pill-shadow" x="-20%" y="-20%" width="140%" height="160%">
    <feDropShadow dx="0" dy="8" stdDeviation="12"
                  flood-color="#030A24" flood-opacity="0.28"/>
  </filter>
  <filter id="no1-shadow" x="-15%" y="-15%" width="130%" height="145%">
    <feDropShadow dx="0" dy="10" stdDeviation="9"
                  flood-color="#293568" flood-opacity="0.28"/>
  </filter>
  <filter id="soft-gray">
    <feColorMatrix type="saturate" values="0.2"/>
  </filter>
"""


def _shared_css(title_font_path: Path, subtitle_font_path: Path) -> str:
    return (
        _font_css(title_font_path, subtitle_font_path)
        + """
text {
  font-family: 'RecapFont', sans-serif;
}
.mono {
  font-family: 'SF Mono', 'Menlo', 'Consolas', 'DejaVu Sans Mono', monospace;
}
@keyframes float-y {
  0%, 100% { transform: translateY(0px); }
  50% { transform: translateY(-9px); }
}
@keyframes float-sm {
  0%, 100% { transform: translateY(0px); }
  50% { transform: translateY(-5px); }
}
@keyframes card-rise {
  0% { opacity: 0; transform: translateY(28px); }
  100% { opacity: 1; transform: translateY(0px); }
}
@keyframes receipt-print {
  0% { opacity: 0; transform: translateY(-38px); }
  100% { opacity: 1; transform: translateY(0px); }
}
@keyframes pop-in {
  0% { opacity: 0; transform: scale(0.76); }
  75% { opacity: 1; transform: scale(1.06); }
  100% { opacity: 1; transform: scale(1); }
}
@keyframes pulse-cta {
  0%, 100% { opacity: 0.86; transform: translateY(0px); }
  50% { opacity: 1; transform: translateY(-3px); }
}
@keyframes dot-fall {
  from { stroke-dashoffset: 36; }
  to { stroke-dashoffset: 0; }
}
@keyframes dash-flow {
  from { stroke-dashoffset: 40; }
  to { stroke-dashoffset: 0; }
}
@keyframes sparkle-twinkle {
  0%, 100% { opacity: 0.45; transform: scale(0.8); }
  50% { opacity: 1; transform: scale(1.15); }
}
@keyframes holo-sweep {
  0% { transform: translateX(-380px) rotate(18deg); opacity: 0; }
  25% { opacity: 0.42; }
  75% { opacity: 0.42; }
  100% { transform: translateX(520px) rotate(18deg); opacity: 0; }
}
@keyframes cu-flash {
  0%, 99.9% { opacity: 1; }
  100% { opacity: 0; }
}
@keyframes cu-hold {
  0% { opacity: 0; }
  100% { opacity: 1; }
}
.float-a { animation: float-y 3.5s ease-in-out infinite; }
.float-b { animation: float-y 4.0s ease-in-out 0.6s infinite; }
.float-c { animation: float-y 3.2s ease-in-out 1.1s infinite; }
.float-sm { animation: float-sm 3.0s ease-in-out infinite; }
.card-rise {
  opacity: 0;
  animation: card-rise 0.55s cubic-bezier(0.22, 1, 0.36, 1) forwards;
}
.receipt-print {
  opacity: 0;
  animation: receipt-print 0.72s cubic-bezier(0.22, 1, 0.36, 1) forwards;
}
.pop-in {
  opacity: 0;
  transform-box: fill-box;
  transform-origin: center;
  animation: pop-in 0.48s cubic-bezier(0.22, 1, 0.36, 1) forwards;
}
.sparkle {
  transform-box: fill-box;
  transform-origin: center;
  animation: sparkle-twinkle 2.4s ease-in-out infinite;
}
.cu-step {
  opacity: 0;
  animation: cu-flash 0.08s linear 1 forwards;
}
.cu-final {
  opacity: 0;
  animation: cu-hold 0.02s linear 1 forwards;
}
"""
    )


def _svg_document(width: int, height: int, css: str, body: str) -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{width}" height="{height}" '
        f'viewBox="0 0 {_VB_W} {_VB_H}">\n'
        f'<defs>\n{_shared_defs()}\n<style>\n{css}\n</style>\n</defs>\n'
        f'{body}\n'
        '</svg>\n'
    )


def _sparkle_4pt(cx: float, cy: float, r: float, delay: float = 0.0,
                 fill: str = "#FFFFFF") -> str:
    d = (
        f"M {cx},{cy - r} "
        f"Q {cx},{cy} {cx + r},{cy} "
        f"Q {cx},{cy} {cx},{cy + r} "
        f"Q {cx},{cy} {cx - r},{cy} "
        f"Q {cx},{cy} {cx},{cy - r} Z"
    )
    return (
        f'<path class="sparkle" d="{d}" fill="{fill}" '
        f'style="animation-delay:{delay:.2f}s"/>'
    )


def _barcode_svg(x: float, y: float, width: float, height: float) -> str:
    """Crisp deterministic barcode bars for Slide 2 receipt."""
    pattern = (
        4, 2, 2, 4, 6, 2, 3, 2, 5, 3, 2, 6, 2, 2, 4, 3,
        6, 2, 2, 5, 3, 2, 4, 2, 6, 3, 2, 4, 2, 5, 2, 3,
        6, 2, 4, 2, 2, 5, 3, 2, 4, 6, 2, 2, 3, 4, 2, 5,
        2, 3, 6, 2, 2, 4, 3, 5, 2, 2, 4, 2, 6, 2, 3, 4,
    )
    total_units = sum(pattern)
    scale = width / total_units
    bars: list[str] = []
    cursor = x
    for idx, unit in enumerate(pattern):
        w = unit * scale
        if idx % 2 == 0:
            bars.append(
                f'<rect x="{cursor:.2f}" y="{y:.1f}" '
                f'width="{w:.2f}" height="{height:.1f}" fill="#0B1642"/>'
            )
        cursor += w
    return "\n".join(bars)


# =========================================================================
# SLIDE 1 (image_1): Deep Navy Hourglass Intro
# =========================================================================
def build_intro_svg(
    *,
    width: int,
    height: int,
    background_path: Path,
    icons_dir: Path,
    title_font_path: Path,
    subtitle_font_path: Path,
    title: str = "365 NGÀY ĐÃ TRÔI QUA",
    subtitle_line1: str = "Cùng nhìn lại",
    subtitle_line2: str = "năm {year} nhé",
    year: str = "2026",
    cta_text: str = "Chạm để bắt đầu →",
    include_stars: bool = True,
    include_cart: bool = True,
) -> str:
    """Slide 1: Deep blue hourglass with falling sand dots & MWG coins."""
    css = _shared_css(title_font_path, subtitle_font_path)
    logo_uri = _load_data_uri(
        str((icons_dir / "mwg_logo.png").resolve()), "image/png",
    )
    coin_text_uri = _load_data_uri(
        str((icons_dir / "coin_mwg_text.png").resolve()), "image/png",
    )
    coin_logo_uri = _load_data_uri(
        str((icons_dir / "coin_mwg_logo.png").resolve()), "image/png",
    )

    line2_text = subtitle_line2.replace("{year}", year)
    highlight = f"năm {year}"
    if highlight in line2_text:
        before, after = line2_text.split(highlight, 1)
        line2_svg = (
            f'{_esc(before)}'
            f'<tspan fill="#FFD819">{_esc(highlight)}</tspan>'
            f'{_esc(after)}'
        )
    elif year and year in line2_text:
        before, after = line2_text.split(year, 1)
        line2_svg = (
            f'{_esc(before)}'
            f'<tspan fill="#FFD819">{_esc(year)}</tspan>'
            f'{_esc(after)}'
        )
    else:
        line2_svg = _esc(line2_text)

    # Symmetrical hourglass silhouette: top y=400, waist y=680, bottom y=966
    glass_d = (
        "M 232 400 "
        "C 232 528, 344 614, 344 684 "
        "C 344 754, 232 840, 232 972 "
        "L 488 972 "
        "C 488 840, 376 754, 376 684 "
        "C 376 614, 488 528, 488 400 Z"
    )

    body = f"""
  <defs>
    <radialGradient id="s1-bg" cx="50%" cy="46%" r="65%">
      <stop offset="0%" stop-color="#224BC2"/>
      <stop offset="52%" stop-color="#143294"/>
      <stop offset="100%" stop-color="#06123B"/>
    </radialGradient>
    <clipPath id="hourglass-clip">
      <path d="{glass_d}"/>
    </clipPath>
  </defs>
  <rect width="{_VB_W}" height="{_VB_H}" fill="url(#s1-bg)"/>

  <!-- Top-left white MWG pill -->
  <g filter="url(#pill-shadow)">
    <rect x="38" y="38" width="150" height="64" rx="16" fill="#FFFFFF"/>
    <image href="{logo_uri}" x="52" y="48" width="122" height="44"
           preserveAspectRatio="xMidYMid meet"/>
  </g>

  <!-- Centered header -->
  <g class="card-rise" style="animation-delay:0.08s">
    <text x="360" y="166" text-anchor="middle" font-size="22"
          font-weight="600" letter-spacing="4"
          fill="#9EB4E8">{_esc(title)}</text>
    <text x="360" y="232" text-anchor="middle" font-size="52"
          font-weight="800" fill="#FFFFFF">{_esc(subtitle_line1)}</text>
    <text x="360" y="294" text-anchor="middle" font-size="52"
          font-weight="800" fill="#FFFFFF">{line2_svg}</text>
  </g>

  <!-- Center hourglass -->
  <g id="hourglass-hero">
    <path d="{glass_d}" fill="#FFFFFF" fill-opacity="0.10"/>
    <!-- Upper sand cone -->
    <g clip-path="url(#hourglass-clip)">
      <polygon points="280,466 440,466 360,642"
               fill="#94A0B0" opacity="0.80"/>
      <!-- Falling golden drops -->
      <line x1="360" y1="686" x2="360" y2="812"
            stroke="#FFD819" stroke-width="6" stroke-linecap="round"
            stroke-dasharray="2 16"
            style="animation: dot-fall 1.1s linear infinite;"/>
      <!-- Pile of MWG coins at bottom of hourglass -->
      <g class="float-sm">
        <image href="{coin_logo_uri}" x="342" y="782" width="60" height="60"/>
        <image href="{coin_text_uri}" x="278" y="796" width="64" height="64"/>
        <image href="{coin_logo_uri}" x="238" y="862" width="76" height="76"/>
        <image href="{coin_text_uri}" x="312" y="832" width="84" height="84"/>
        <image href="{coin_logo_uri}" x="384" y="870" width="76" height="76"/>
      </g>
    </g>
    <path d="{glass_d}" fill="none" stroke="#FFFFFF" stroke-width="6.5"
          stroke-linejoin="round"/>
    <!-- Yellow top & bottom caps -->
    <rect x="200" y="368" width="320" height="32" rx="16" fill="#FFD819"/>
    <rect x="200" y="972" width="320" height="32" rx="16" fill="#FFD819"/>
  </g>

  <!-- Bottom CTA -->
  <text x="360" y="1190" text-anchor="middle" font-size="25"
        font-weight="800" fill="#FFD819"
        style="animation: pulse-cta 2.4s ease-in-out infinite;">
    {_esc(cta_text)}
  </text>"""
    return _svg_document(width, height, css, body)


# =========================================================================
# SLIDE 2 (image_2): "SAO KÊ MUA SẮM của bạn" Receipt
# =========================================================================
def build_summary_svg(
    *,
    width: int,
    height: int,
    background_path: Path,
    icons_dir: Path,
    brands_dir: Path,
    title_font_path: Path,
    subtitle_font_path: Path,
    year: str = "2026",
    transaction_count: str = "30",
    total_spend: str = "20.000.000",
    total_savings: str = "20.000",
    customer_name: str = "Khách hàng MWG",
    top_chain_label: str = "Điện máy XANH",
    customer_id: str = "0001",
    include_stars: bool = True,
) -> str:
    """Slide 2: Dark navy shopping statement with tilted printed receipt."""
    css = _shared_css(title_font_path, subtitle_font_path)
    logo_uri = _load_data_uri(
        str((icons_dir / "mwg_logo.png").resolve()), "image/png",
    )
    coin_logo_uri = _load_data_uri(
        str((icons_dir / "coin_mwg_logo.png").resolve()), "image/png",
    )
    coin_text_uri = _load_data_uri(
        str((icons_dir / "coin_mwg_text.png").resolve()), "image/png",
    )

    display_name = _truncate(customer_name or "Khách hàng MWG", 20)
    display_chain = _truncate(top_chain_label or "Điện máy XANH", 18)
    code_tail = (customer_id[-4:] if customer_id else "0001").zfill(4)

    spend_size = _fit_font_size(f"{total_spend}đ", 27.0, 220.0)
    spend_svg = _render_countup_text(
        elem_id="spend-val",
        raw_value=total_spend,
        suffix="đ",
        x=214,
        y=56,
        font_size=spend_size,
        fill="#0D1947",
        start_delay=0.55,
        total_duration=1.10,
        anchor="end",
        font_family="'SF Mono','Menlo','Consolas',monospace",
    )
    save_svg = _render_countup_text(
        elem_id="save-val",
        raw_value=total_savings,
        suffix="đ",
        x=214,
        y=-20,
        font_size=22.0,
        fill="#0D1947",
        start_delay=0.45,
        total_duration=0.95,
        anchor="end",
        font_family="'SF Mono','Menlo','Consolas',monospace",
    )

    body = f"""
  <defs>
    <radialGradient id="s2-bg" cx="50%" cy="48%" r="65%">
      <stop offset="0%" stop-color="#132562"/>
      <stop offset="100%" stop-color="#071238"/>
    </radialGradient>
  </defs>
  <rect width="{_VB_W}" height="{_VB_H}" fill="url(#s2-bg)"/>

  <!-- Header -->
  <image href="{logo_uri}" x="46" y="46" width="170" height="64"
         preserveAspectRatio="xMinYMid meet"/>
  <text class="mono" x="670" y="84" text-anchor="end" font-size="20"
        font-weight="600" letter-spacing="3.5"
        fill="#8EA2D4">RECAP · {_esc(year)}</text>

  <!-- Title -->
  <text x="50" y="232" font-size="52" font-weight="800"
        fill="#FFFFFF">SAO KÊ MUA SẮM</text>
  <text x="50" y="294" font-size="52" font-weight="800"
        fill="#FFFFFF">của bạn</text>

  <!-- Printer slot -->
  <rect x="80" y="362" width="560" height="28" rx="14" fill="#172A69"/>

  <!-- Tilted cream receipt -->
  <g class="receipt-print" style="animation-delay:0.15s">
    <g transform="translate(366, 654) rotate(-1.4)" filter="url(#soft-shadow)">
      <rect x="-254" y="-284" width="508" height="568" rx="4" fill="#FFFDF5"/>
      <line x1="-254" y1="264" x2="254" y2="264"
            stroke="#E5E0CE" stroke-width="2"/>

      <text class="mono" x="0" y="-224" text-anchor="middle" font-size="25"
            font-weight="800" letter-spacing="1.5"
            fill="#0D1947">HÓA ĐƠN NĂM {_esc(year)}</text>
      <text class="mono" x="0" y="-190" text-anchor="middle" font-size="18"
            font-weight="600"
            fill="#667599">Kỳ: 01/01/{_esc(year)} – 31/12/{_esc(year)}</text>

      <line x1="-214" y1="-158" x2="214" y2="-158" stroke="#BAC3D8"
            stroke-width="2" stroke-dasharray="6 5"/>

      <!-- Row 1: Khách hàng -->
      <text class="mono" x="-214" y="-116" font-size="20" font-weight="600"
            fill="#404F78">Khách hàng</text>
      <text class="mono" x="214" y="-116" text-anchor="end" font-size="20"
            font-weight="800" fill="#0D1947">{_esc(display_name)}</text>

      <!-- Row 2: Số đơn hàng -->
      <text class="mono" x="-214" y="-84" font-size="20" font-weight="600"
            fill="#404F78">Số đơn hàng</text>
      <text id="txn-val" class="mono" x="214" y="-84" text-anchor="end"
            font-size="20" font-weight="800"
            fill="#0D1947">{_esc(transaction_count)}</text>

      <!-- Row 3: Chuỗi ghé nhiều -->
      <text class="mono" x="-214" y="-52" font-size="20" font-weight="600"
            fill="#404F78">Chuỗi ghé nhiều</text>
      <text class="mono" x="214" y="-52" text-anchor="end" font-size="20"
            font-weight="800" fill="#0D1947">{_esc(display_chain)}</text>

      <!-- Row 4: Tiết kiệm -->
      <text class="mono" x="-214" y="-20" font-size="20" font-weight="600"
            fill="#404F78">Tiết kiệm</text>
      {save_svg}

      <line x1="-214" y1="10" x2="214" y2="10" stroke="#BAC3D8"
            stroke-width="2" stroke-dasharray="6 5"/>

      <!-- Total row -->
      <text class="mono" x="-214" y="56" font-size="26" font-weight="800"
            fill="#0D1947">TỔNG CHI TIÊU</text>
      {spend_svg}

      <text class="mono" x="0" y="108" text-anchor="middle" font-size="17"
            font-weight="600" fill="#5D6D94">Vuốt để xem chi tiết →</text>

      <!-- Barcode -->
      <g id="receipt-barcode">
        {_barcode_svg(-202, 134, 404, 74)}
      </g>
      <text class="mono" x="0" y="236" text-anchor="middle" font-size="18"
            font-weight="600" letter-spacing="3.5"
            fill="#2E3D66">MWG {_esc(year)} {_esc(code_tail)}</text>
    </g>
  </g>

  <!-- Floating MWG coins -->
  <g class="float-a">
    <image href="{coin_logo_uri}" x="36" y="1024" width="104" height="104"/>
  </g>
  <g class="float-b">
    <image href="{coin_text_uri}" x="592" y="1102" width="88" height="88"/>
  </g>

  <!-- Footer -->
  <text x="360" y="1224" text-anchor="middle" font-size="21"
        font-weight="700"
        fill="#DCE6FF">Cảm ơn bạn đã mua sắm cùng MWG</text>"""
    return _svg_document(width, height, css, body)


# =========================================================================
# SLIDE 3 (image_3): Blueprint "Bản đồ hành trình {year} của bạn"
# =========================================================================
def build_journey_svg(
    *,
    width: int,
    height: int,
    icons_dir: Path,
    title_font_path: Path,
    subtitle_font_path: Path,
    visited_chains: Sequence[str] = (),
    year: str = "2026",
    transaction_count: str = "30",
    title_line1: str = "Bản đồ hành trình",
    title_line2: str = "{year} của bạn",
) -> str:
    """Slide 3: Royal blue blueprint grid map across 7 MWG store stops."""
    css = _shared_css(title_font_path, subtitle_font_path)
    logo_uri = _load_data_uri(
        str((icons_dir / "mwg_logo.png").resolve()), "image/png",
    )
    cart_uri = _load_data_uri(
        str((icons_dir / "shopping_cart.png").resolve()), "image/png",
    )
    coin_logo_uri = _load_data_uri(
        str((icons_dir / "coin_mwg_logo.png").resolve()), "image/png",
    )

    visited_set = set(visited_chains)
    visited_count = sum(
        1 for key, *_ in JOURNEY_CHAIN_STOPS if key in visited_set
    )

    line2_text = title_line2.replace("{year}", year)
    if year and year in line2_text:
        before, after = line2_text.split(year, 1)
        line2_svg = (
            f'{_esc(before)}'
            f'<tspan fill="#FFD819">{_esc(year)}</tspan>'
            f'{_esc(after)}'
        )
    else:
        line2_svg = _esc(line2_text)

    # Dotted yellow path connecting cart -> all 7 stops -> ĐÍCH: RECAP
    path_pts = [(116, 1110)] + [
        (cx, cy) for _, _, cx, cy in JOURNEY_CHAIN_STOPS
    ]
    path_d = "M " + " L ".join(f"{x} {y}" for x, y in path_pts)

    stops_svg: list[str] = []
    for idx, (key, store_png, cx, cy) in enumerate(JOURNEY_CHAIN_STOPS):
        store_uri = _load_data_uri(
            str((icons_dir / store_png).resolve()), "image/png",
        )
        visited = key in visited_set
        delay = 0.14 + idx * 0.09
        if visited:
            stops_svg.append(
                f'  <g class="pop-in" data-chain="{key}" data-visited="true" '
                f'style="animation-delay:{delay:.2f}s">\n'
                f'    <g filter="url(#pill-shadow)">\n'
                f'      <circle cx="{cx}" cy="{cy}" r="54" fill="#FFFFFF" '
                f'stroke="#FFD819" stroke-width="6.5"/>\n'
                f'    </g>\n'
                f'    <image href="{store_uri}" x="{cx - 38}" y="{cy - 34}" '
                f'width="76" height="68" '
                f'preserveAspectRatio="xMidYMid meet"/>\n'
                f'  </g>'
            )
        else:
            stops_svg.append(
                f'  <g data-chain="{key}" data-visited="false">\n'
                f'    <circle cx="{cx}" cy="{cy}" r="50" fill="#FFFFFF" '
                f'fill-opacity="0.55" stroke="#FFD819" '
                f'stroke-opacity="0.45" stroke-width="4.5"/>\n'
                f'    <image href="{store_uri}" x="{cx - 35}" y="{cy - 31}" '
                f'width="70" height="62" '
                f'preserveAspectRatio="xMidYMid meet" '
                f'opacity="0.50" filter="url(#soft-gray)"/>\n'
                f'  </g>'
            )

    body = f"""
  <defs>
    <linearGradient id="s3-bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#1E52E0"/>
      <stop offset="55%" stop-color="#1A46CC"/>
      <stop offset="100%" stop-color="#1236AE"/>
    </linearGradient>
    <pattern id="bp-grid" width="44" height="44"
             patternUnits="userSpaceOnUse">
      <path d="M 44 0 L 0 0 0 44" fill="none" stroke="#FFFFFF"
            stroke-opacity="0.08" stroke-width="1.2"/>
    </pattern>
  </defs>
  <rect width="{_VB_W}" height="{_VB_H}" fill="url(#s3-bg)"/>
  <rect width="{_VB_W}" height="{_VB_H}" fill="url(#bp-grid)"/>

  <!-- Header -->
  <image href="{logo_uri}" x="48" y="48" width="160" height="60"
         preserveAspectRatio="xMinYMid meet"/>
  <text x="50" y="196" font-size="52" font-weight="800"
        fill="#FFFFFF">{_esc(title_line1)}</text>
  <text x="50" y="256" font-size="52" font-weight="800"
        fill="#FFFFFF">{line2_svg}</text>
  <text id="visited-chains-count" x="50" y="302" font-size="23"
        font-weight="600" fill="#DCE6FF">
    {visited_count}/7 điểm dừng · {_esc(transaction_count)} lần ghé
  </text>

  <!-- Dotted yellow journey line -->
  <path d="{path_d}" fill="none" stroke="#FFD819" stroke-width="7"
        stroke-linecap="round" stroke-linejoin="round"
        stroke-dasharray="2 18"
        style="animation: dash-flow 1.3s linear infinite;"/>

  <!-- Destination pill above top stop -->
  <g transform="translate(476, 330)" filter="url(#pill-shadow)">
    <rect x="-86" y="-22" width="172" height="40" rx="20" fill="#FFD819"/>
    <text x="0" y="6" text-anchor="middle" font-size="19" font-weight="800"
          fill="#0F1C4D">ĐÍCH: RECAP</text>
  </g>

  <!-- 7 MWG store stops -->
  <g id="journey-stops">
{chr(10).join(stops_svg)}
  </g>

  <!-- Bottom-left shopping cart & bottom-right coin -->
  <g class="float-a">
    <image href="{cart_uri}" x="8" y="1032" width="206" height="236"
           preserveAspectRatio="xMidYMid meet"/>
  </g>
  <g class="float-b">
    <image href="{coin_logo_uri}" x="580" y="1104" width="96" height="96"/>
  </g>"""
    return _svg_document(width, height, css, body)


# =========================================================================
# SLIDE 4 (image_4): Holographic "No.1" Top Brand Card
# =========================================================================
def build_top_brand_svg(
    *,
    width: int,
    height: int,
    background_path: Path,
    icons_dir: Path,
    brands_dir: Path,
    title_font_path: Path,
    subtitle_font_path: Path,
    brand_filename: str = "dienmayxanh.png",
    brand_label: str = "Điện máy XANH",
    visit_count: int = 12,
    title_line1: str = "Chuỗi cửa hàng được bạn",
    title_line2: str = "mua nhiều nhất",
    include_stars: bool = True,
) -> str:
    """Slide 4: Deep navy backdrop with tilted holographic No.1 card."""
    css = _shared_css(title_font_path, subtitle_font_path)

    brand_path = brands_dir / brand_filename
    if not brand_path.is_file():
        stripped = brand_filename.removeprefix("store_")
        alt = brands_dir / stripped
        brand_path = alt if alt.is_file() else (icons_dir / brand_filename)
    brand_uri = _load_data_uri(str(brand_path.resolve()), "image/png")
    logo_uri = _load_data_uri(
        str((icons_dir / "mwg_logo.png").resolve()), "image/png",
    )

    visit_str = str(max(0, int(visit_count)))
    visit_font = _fit_font_size(visit_str, 74.0, 290.0)
    orders_count_svg = _render_countup_text(
        elem_id="top-brand-visits",
        raw_value=visit_str,
        suffix="",
        x=-238,
        y=352,
        font_size=visit_font,
        fill="#0D1947",
        start_delay=TOP_BRAND_COUNT_DELAY_S,
        total_duration=TOP_BRAND_COUNT_DURATION_S,
        steps=20,
    )

    body = f"""
  <defs>
    <radialGradient id="s4-bg" cx="50%" cy="54%" r="60%">
      <stop offset="0%" stop-color="#172A6E"/>
      <stop offset="100%" stop-color="#071238"/>
    </radialGradient>
    <linearGradient id="holo-bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FCE4F4"/>
      <stop offset="28%" stop-color="#DCEAFF"/>
      <stop offset="56%" stop-color="#E5FAF0"/>
      <stop offset="80%" stop-color="#FFF5D6"/>
      <stop offset="100%" stop-color="#FBE3F2"/>
    </linearGradient>
    <pattern id="holo-stripes" width="54" height="54"
             patternUnits="userSpaceOnUse" patternTransform="rotate(24)">
      <rect x="0" y="0" width="12" height="54"
            fill="#FFFFFF" fill-opacity="0.32"/>
    </pattern>
    <linearGradient id="chrome-text" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="32%" stop-color="#CBD3EC"/>
      <stop offset="52%" stop-color="#7B87B4"/>
      <stop offset="72%" stop-color="#ECEFF9"/>
      <stop offset="100%" stop-color="#8B96C2"/>
    </linearGradient>
    <linearGradient id="holo-sheen" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.65"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="holo-card-clip">
      <rect x="-284" y="-400" width="568" height="800" rx="40"/>
    </clipPath>
  </defs>
  <rect width="{_VB_W}" height="{_VB_H}" fill="url(#s4-bg)"/>

  <!-- Title -->
  <text x="48" y="132" font-size="40" font-weight="800"
        fill="#FFFFFF">{_esc(title_line1)}</text>
  <text x="48" y="182" font-size="40" font-weight="800"
        fill="#FFFFFF">{_esc(title_line2)}</text>

  <!-- Tilted Holographic Card -->
  <g class="card-rise" style="animation-delay:0.12s"
     data-brand="{_esc(brand_label)}">
    <g transform="translate(360, 704) rotate(-2.4)" filter="url(#soft-shadow)">
      <rect x="-284" y="-400" width="568" height="800" rx="40"
            fill="url(#holo-bg)"/>
      <g clip-path="url(#holo-card-clip)">
        <rect x="-284" y="-400" width="568" height="800"
              fill="url(#holo-stripes)"/>
        <!-- Animated holo light sweep -->
        <rect x="-120" y="-520" width="160" height="1040"
              fill="url(#holo-sheen)"
              style="animation: holo-sweep 4.2s ease-in-out infinite;"/>
      </g>
      <rect x="-284" y="-400" width="568" height="800" rx="40"
            fill="none" stroke="#FFFFFF" stroke-opacity="0.6"
            stroke-width="2.5"/>

      <!-- Card top label -->
      <text x="-242" y="-338" font-size="21" font-weight="800"
            letter-spacing="3.5" fill="#172456">MWG · HOLO EDITION</text>

      <!-- White brand pill -->
      <g class="float-sm" filter="url(#pill-shadow)">
        <rect x="-228" y="-254" width="456" height="170" rx="28"
              fill="#FFFFFF"/>
        <image href="{brand_uri}" x="-196" y="-232" width="392" height="126"
               preserveAspectRatio="xMidYMid meet"/>
      </g>

      <!-- Metallic chrome No.1 -->
      <g filter="url(#no1-shadow)">
        <text x="0" y="154" text-anchor="middle" font-size="168"
              font-weight="900" letter-spacing="-2"
              fill="url(#chrome-text)">No.1</text>
      </g>
      {_sparkle_4pt(-136, 76, 12, 0.2)}
      {_sparkle_4pt(-108, 154, 14, 0.9)}
      {_sparkle_4pt(52, 62, 11, 1.5)}

      <!-- Bottom-left order count -->
      <text x="-238" y="282" font-size="22" font-weight="800"
            fill="#142152">Đơn hàng</text>
      {orders_count_svg}

      <!-- Bottom-right MWG logo -->
      <image href="{logo_uri}" x="134" y="304" width="114" height="44"
             preserveAspectRatio="xMaxYMid meet"/>
    </g>
  </g>

  <!-- Outer card sparkles -->
  {_sparkle_4pt(644, 384, 12, 0.3)}
  {_sparkle_4pt(680, 460, 14, 1.1)}
  {_sparkle_4pt(546, 1126, 11, 0.7)}"""
    return _svg_document(width, height, css, body)


# =========================================================================
# SLIDE 5 (image_5): Festive Red "2027" Bento Outro
# =========================================================================
def build_outro_svg(
    *,
    width: int,
    height: int,
    background_path: Path,
    icons_dir: Path,
    title_font_path: Path,
    subtitle_font_path: Path,
    title_line1: str = "Chúc mừng",
    title_line2: str = "năm mới {year}",
    year: str = "2027",
    thanks_line1: str = "Cùng MWG đón một năm an khang, thịnh vượng",
    thanks_line2: str = "",
    footer_line1: str = "Lì xì",
    footer_line2: str = "đang chờ bạn",
    include_stars: bool = True,
) -> str:
    """Slide 5: Rich red New Year bento layout with Tet goat & li xi pill."""
    css = _shared_css(title_font_path, subtitle_font_path)
    goat_uri = _load_data_uri(
        str((icons_dir / "tet_goat.png").resolve()), "image/png",
    )
    coin_logo_uri = _load_data_uri(
        str((icons_dir / "coin_mwg_logo.png").resolve()), "image/png",
    )
    logo_uri = _load_data_uri(
        str((icons_dir / "mwg_logo.png").resolve()), "image/png",
    )

    line1_text = title_line1.strip()
    if (
        line1_text.lower() == "chúc mừng năm mới"
        and title_line2 == "năm mới {year}"
    ):
        line1_text = "Chúc mừng"
    line2_resolved = title_line2.replace("{year}", year)
    subtitle_text = (
        f"{thanks_line1} {thanks_line2}".strip()
        if thanks_line2
        else thanks_line1
    )
    sub_size = _fit_font_size(subtitle_text, 23.0, 580.0)
    card_sub_size = _fit_font_size(subtitle_text, 21.0, 560.0)

    body = f"""
  <defs>
    <linearGradient id="s5-bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#F24C4C"/>
      <stop offset="48%" stop-color="#C81826"/>
      <stop offset="100%" stop-color="#7A0710"/>
    </linearGradient>
  </defs>
  <rect width="{_VB_W}" height="{_VB_H}" fill="url(#s5-bg)"/>

  <!-- Giant Year Header -->
  <g class="card-rise" style="animation-delay:0.06s">
    <text x="360" y="182" text-anchor="middle" font-size="138"
          font-weight="800" letter-spacing="2"
          fill="#FFFFFF">{_esc(year)}</text>
    <text x="360" y="236" text-anchor="middle" font-size="{sub_size:.1f}"
          font-weight="800" fill="#FFD819">{_esc(subtitle_text)}</text>
  </g>

  <!-- Card 1: Tet Goat Glass Panel -->
  <g class="card-rise" style="animation-delay:0.16s">
    <rect x="38" y="304" width="644" height="482" rx="34"
          fill="#FFFFFF" fill-opacity="0.14"
          stroke="#FFFFFF" stroke-opacity="0.34" stroke-width="1.8"/>
    <text x="68" y="352" font-size="21" font-weight="700"
          fill="#FFE0E0">MWG · Lời chúc</text>
    <g class="float-sm">
      <image id="happy-new-year-img" href="{goat_uri}"
             x="108" y="366" width="504" height="406"
             preserveAspectRatio="xMidYMid meet"/>
    </g>
    {_sparkle_4pt(604, 770, 14, 0.5, "#B09BA2")}
  </g>

  <!-- Card 2: Dark Crimson Greeting Box -->
  <g class="card-rise" style="animation-delay:0.26s">
    <rect x="38" y="810" width="644" height="202" rx="34"
          fill="#520209" fill-opacity="0.72"
          stroke="#FFFFFF" stroke-opacity="0.24" stroke-width="1.5"/>
    <text x="72" y="884" font-size="52" font-weight="800"
          fill="#FFD819">{_esc(line1_text)}</text>
    <text x="72" y="942" font-size="52" font-weight="800"
          fill="#FFD819">{_esc(line2_resolved)}</text>
    <text x="72" y="982" font-size="{card_sub_size:.1f}" font-weight="700"
          fill="#FFD819">{_esc(subtitle_text)}</text>
  </g>

  <!-- Bottom Row: 2 Glass Pills -->
  <g class="card-rise" style="animation-delay:0.36s">
    <rect x="38" y="1088" width="310" height="142" rx="32"
          fill="#FFFFFF" fill-opacity="0.14"
          stroke="#FFFFFF" stroke-opacity="0.28" stroke-width="1.5"/>
    <g class="float-sm">
      <image href="{coin_logo_uri}" x="66" y="1124" width="70" height="70"/>
    </g>
    <text x="152" y="1156" font-size="22" font-weight="800"
          fill="#FFFFFF">{_esc(footer_line1 or "Lì xì")}</text>
    <text x="152" y="1186" font-size="22" font-weight="700"
          fill="#FFFFFF">{_esc(footer_line2 or "đang chờ bạn")}</text>

    <rect x="372" y="1088" width="310" height="142" rx="32"
          fill="#FFFFFF" fill-opacity="0.14"
          stroke="#FFFFFF" stroke-opacity="0.28" stroke-width="1.5"/>
    <rect x="438" y="1124" width="178" height="70" rx="16" fill="#FFFFFF"/>
    <image href="{logo_uri}" x="454" y="1136" width="146" height="46"
           preserveAspectRatio="xMidYMid meet"/>
  </g>"""
    return _svg_document(width, height, css, body)
