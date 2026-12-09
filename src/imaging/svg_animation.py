# Generate the 5 self-contained animated SVG recap slides with pure CSS.
# Zero JavaScript is used so animations run natively inside <img src="...">:
# - Slide 1 (image_1): Intro with floating 3D shopping icons + bottom CTA card.
# - Slide 2 (image_2): "3 lá bài của năm {year}" with 3 tilted stat cards.
# - Slide 3 (image_3): "Chuyến xe mua sắm đi qua những đâu?" 7-chain road map.
# - Slide 4 (image_4): Bento grid showing top chain, orders, and categories.
# - Slide 5 (image_5): Happy New Year outro with Tet goat, festive ring & card.

from __future__ import annotations

import base64
from functools import lru_cache
import html as html_lib
import math
from pathlib import Path
from typing import Sequence

from PIL import Image

# Canonical viewBox dimensions for all 5 vertical mobile story slides.
_VB_W = 720
_VB_H = 1280

# Timing constants for slide 4 order count-up (kept public for unit tests).
TOP_BRAND_COUNT_DELAY_S = 0.25
TOP_BRAND_COUNT_DURATION_S = 0.85

# All 7 MWG chains in road order (bottom-left -> top-right) on Slide 3:
# (canonical_key, store_png, cx, cy)
JOURNEY_CHAIN_STOPS: tuple[tuple[str, str, int, int], ...] = (
    ("thegioididong", "store_thegioididong.png", 112, 1076),
    ("dienmayxanh", "store_dienmayxanh.png", 322, 1016),
    ("bachhoaxanh", "store_bachhoaxanh.png", 568, 954),
    ("topzone", "store_topzone.png", 528, 766),
    ("avakids", "store_avakids.png", 272, 722),
    ("erablue", "store_erablue.png", 146, 536),
    ("ankhang", "store_ankhang.png", 418, 444),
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

_ALL_CATEGORY_SLOTS: tuple[str, ...] = (
    "shopping_bag",
    "smartphone",
    "monitor",
    "headphones",
    "laptop",
    "gift_box",
)


@lru_cache(maxsize=64)
def _load_data_uri(path_str: str, mime: str) -> str:
    raw = Path(path_str).read_bytes()
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:{mime};base64,{b64}"


@lru_cache(maxsize=64)
def _image_size(path_str: str) -> tuple[int, int]:
    with Image.open(path_str) as im:
        return im.size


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
        "  font-weight: 700;\n"
        "  font-style: normal;\n"
        "}\n"
        "@font-face {\n"
        "  font-family: 'RecapFont';\n"
        f"  src: url('{sub_uri}') format('truetype');\n"
        "  font-weight: 600;\n"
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
    """Generate non-overlapping pure-CSS count-up frame timings.

    Returns (intermediate_steps, final_text, final_delay_s, is_animated).
    Each intermediate step is (formatted_text, delay_s, duration_s).
    """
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
        dur = slot
        result.append((_format_int(num, sep), delay, dur))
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
) -> str:
    """Render a count-up animated numeric <text> group (pure CSS, no JS)."""
    step_list, final_text, final_delay, animated = _build_countup_steps(
        raw_value,
        steps=steps,
        start_delay=start_delay,
        total_duration=total_duration,
    )
    sfx = _esc(suffix)
    if not animated:
        return (
            f'<text id="{elem_id}" x="{x:.1f}" y="{y:.1f}" '
            f'text-anchor="{anchor}" font-size="{font_size:.1f}" '
            f'font-weight="800" fill="{fill}">{_esc(final_text)}{sfx}</text>'
        )

    parts: list[str] = [f'<g id="{elem_id}">']
    for val_text, delay, dur in step_list:
        parts.append(
            f'<text class="cu-step" x="{x:.1f}" y="{y:.1f}" '
            f'text-anchor="{anchor}" font-size="{font_size:.1f}" '
            f'font-weight="800" fill="{fill}" '
            f'style="animation-delay:{delay:.3f}s;'
            f'animation-duration:{dur:.3f}s">'
            f'{_esc(val_text)}{sfx}</text>'
        )
    parts.append(
        f'<text class="cu-final" x="{x:.1f}" y="{y:.1f}" '
        f'text-anchor="{anchor}" font-size="{font_size:.1f}" '
        f'font-weight="800" fill="{fill}" '
        f'style="animation-delay:{final_delay:.3f}s">'
        f'{_esc(final_text)}{sfx}</text>'
    )
    parts.append("</g>")
    return "\n".join(parts)


def _fit_font_size(text: str, base_size: float, max_width: float) -> float:
    """Estimate character width and shrink font_size if text is very long."""
    if not text:
        return base_size
    # Baloo 2 ExtraBold average glyph width is ~0.58 * font_size
    est = len(text) * base_size * 0.58
    if est <= max_width:
        return base_size
    return max(26.0, base_size * (max_width / est))


def _shared_defs() -> str:
    """Common SVG drop-shadow filters and gradients used across slides."""
    return """
  <filter id="card-shadow" x="-15%" y="-12%" width="130%" height="140%">
    <feDropShadow dx="0" dy="14" stdDeviation="16"
                  flood-color="#4A4E8C" flood-opacity="0.12"/>
  </filter>
  <filter id="pill-shadow" x="-20%" y="-20%" width="140%" height="160%">
    <feDropShadow dx="0" dy="8" stdDeviation="10"
                  flood-color="#4A4E8C" flood-opacity="0.13"/>
  </filter>
  <filter id="icon-shadow" x="-25%" y="-20%" width="150%" height="160%">
    <feDropShadow dx="0" dy="10" stdDeviation="9"
                  flood-color="#2D336B" flood-opacity="0.16"/>
  </filter>
  <filter id="soft-gray">
    <feColorMatrix type="saturate" values="0.15"/>
  </filter>
  <linearGradient id="g-gold" x1="0%" y1="0%" x2="100%" y2="100%">
    <stop offset="0%" stop-color="#FFE666"/>
    <stop offset="55%" stop-color="#FFCA28"/>
    <stop offset="100%" stop-color="#F5A600"/>
  </linearGradient>
  <linearGradient id="g-gold-rim" x1="0%" y1="0%" x2="0%" y2="100%">
    <stop offset="0%" stop-color="#F9B814"/>
    <stop offset="100%" stop-color="#D98200"/>
  </linearGradient>
  <linearGradient id="g-blue" x1="0%" y1="0%" x2="100%" y2="100%">
    <stop offset="0%" stop-color="#6B8BFF"/>
    <stop offset="100%" stop-color="#3E5AF2"/>
  </linearGradient>
  <linearGradient id="g-blue-dark" x1="0%" y1="0%" x2="0%" y2="100%">
    <stop offset="0%" stop-color="#3B4274"/>
    <stop offset="100%" stop-color="#1E2246"/>
  </linearGradient>
  <linearGradient id="g-screen" x1="0%" y1="0%" x2="100%" y2="100%">
    <stop offset="0%" stop-color="#F7C7E3"/>
    <stop offset="50%" stop-color="#C9B7F5"/>
    <stop offset="100%" stop-color="#7B93F7"/>
  </linearGradient>
  <linearGradient id="g-heart" x1="20%" y1="10%" x2="90%" y2="95%">
    <stop offset="0%" stop-color="#FF7878"/>
    <stop offset="50%" stop-color="#F4494F"/>
    <stop offset="100%" stop-color="#D62934"/>
  </linearGradient>
  <linearGradient id="g-pink" x1="0%" y1="0%" x2="100%" y2="100%">
    <stop offset="0%" stop-color="#FF94C2"/>
    <stop offset="100%" stop-color="#F862A4"/>
  </linearGradient>
  <linearGradient id="g-red-env" x1="0%" y1="0%" x2="100%" y2="100%">
    <stop offset="0%" stop-color="#F44E5B"/>
    <stop offset="100%" stop-color="#D12638"/>
  </linearGradient>
"""


def _shared_css(title_font_path: Path, subtitle_font_path: Path) -> str:
    return (
        _font_css(title_font_path, subtitle_font_path)
        + """
text {
  font-family: 'RecapFont', sans-serif;
}
@keyframes float-y {
  0%, 100% { transform: translateY(0px); }
  50% { transform: translateY(-10px); }
}
@keyframes float-sm {
  0%, 100% { transform: translateY(0px); }
  50% { transform: translateY(-6px); }
}
@keyframes card-rise {
  0% { opacity: 0; transform: translateY(28px); }
  100% { opacity: 1; transform: translateY(0px); }
}
@keyframes pop-in {
  0% { opacity: 0; transform: scale(0.75); }
  75% { opacity: 1; transform: scale(1.06); }
  100% { opacity: 1; transform: scale(1); }
}
@keyframes pulse-cta {
  0%, 100% { transform: scale(1); }
  50% { transform: scale(1.03); }
}
@keyframes cu-flash {
  0%, 99.9% { opacity: 1; }
  100% { opacity: 0; }
}
@keyframes cu-hold {
  0% { opacity: 0; }
  100% { opacity: 1; }
}
@keyframes dash-flow {
  from { stroke-dashoffset: 44; }
  to { stroke-dashoffset: 0; }
}
@keyframes truck-bounce {
  0%, 100% { transform: translateY(0px) rotate(0deg); }
  50% { transform: translateY(-5px) rotate(-1.2deg); }
}
@keyframes pin-bob {
  0%, 100% { transform: translateY(0px); }
  50% { transform: translateY(-8px); }
}
@keyframes glow-pulse {
  0%, 100% { opacity: 0.85; transform: scale(1); }
  50% { opacity: 1; transform: scale(1.03); }
}
.float-a { animation: float-y 3.6s ease-in-out infinite; }
.float-b { animation: float-y 4.1s ease-in-out 0.6s infinite; }
.float-c { animation: float-y 3.3s ease-in-out 1.2s infinite; }
.float-d { animation: float-y 4.4s ease-in-out 0.3s infinite; }
.float-sm { animation: float-sm 3.2s ease-in-out infinite; }
.card-rise {
  opacity: 0;
  animation: card-rise 0.55s cubic-bezier(0.22, 1, 0.36, 1) forwards;
}
.pop-in {
  opacity: 0;
  transform-box: fill-box;
  transform-origin: center;
  animation: pop-in 0.48s cubic-bezier(0.22, 1, 0.36, 1) forwards;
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


def _mwg_pill_badge(icons_dir: Path, x: float = 38, y: float = 38) -> str:
    """Top-left white rounded pill with embedded MWG logo."""
    logo_path = icons_dir / "mwg_logo.png"
    logo_uri = _load_data_uri(str(logo_path.resolve()), "image/png")
    return f"""
  <g filter="url(#pill-shadow)">
    <rect x="{x}" y="{y}" width="142" height="60" rx="30" fill="#FFFFFF"/>
    <image href="{logo_uri}" x="{x + 14}" y="{y + 10}" width="114" height="40"
           preserveAspectRatio="xMidYMid meet"/>
  </g>"""


# --- Crisp 3D/clay vector icon builders (centered around 0,0) ---

def _icon_smartphone(
    cx: float, cy: float, scale: float = 1.0, rot: float = 0.0,
    cls: str = "",
) -> str:
    inner = """
    <ellipse cx="0" cy="70" rx="34" ry="8" fill="#5A63A8" opacity="0.16"/>
    <rect x="-34" y="-62" width="68" height="122" rx="16"
          fill="url(#g-blue-dark)"/>
    <rect x="-27" y="-54" width="54" height="100" rx="11"
          fill="url(#g-blue)"/>
    <path d="M-27,-42 Q0,-56 27,-42 L27,-12 Q-6,-22 -27,-8 Z"
          fill="#FFFFFF" opacity="0.18"/>
    <rect x="-10" y="-48" width="20" height="4" rx="2"
          fill="#1E2246" opacity="0.5"/>
    <circle cx="0" cy="-4" r="13" fill="url(#g-gold)"/>
    <circle cx="-3" cy="-7" r="4" fill="#FFF7B2" opacity="0.65"/>
    <rect x="-12" y="51" width="24" height="4" rx="2"
          fill="#7D8EC9" opacity="0.6"/>
    """
    return _wrap_icon(inner, cx, cy, scale, rot, cls)


def _icon_shopping_bag(cx: float, cy: float, scale: float = 1.0,
                       rot: float = 0.0, cls: str = "") -> str:
    inner = """
    <ellipse cx="0" cy="64" rx="44" ry="9" fill="#5A63A8" opacity="0.15"/>
    <path d="M-24,-34 C-24,-66 24,-66 24,-34" fill="none"
          stroke="url(#g-blue)" stroke-width="11" stroke-linecap="round"/>
    <path d="M-46,-34 L46,-34 L54,48 Q54,58 42,58 L-42,58 Q-54,58 -54,48 Z"
          fill="url(#g-gold)"/>
    <path d="M-42,-30 L-10,-30 L-26,48 L-46,48 Z"
          fill="#FFF8C4" opacity="0.38"/>
    <circle cx="0" cy="14" r="20" fill="#23284D"/>
    <text x="0" y="21" text-anchor="middle" font-size="22" font-weight="800"
          fill="#FFFFFF">M</text>
    """
    return _wrap_icon(inner, cx, cy, scale, rot, cls)


def _icon_gift_box(cx: float, cy: float, scale: float = 1.0, rot: float = 0.0,
                   cls: str = "") -> str:
    inner = """
    <ellipse cx="0" cy="62" rx="52" ry="10" fill="#5A63A8" opacity="0.16"/>
    <path d="M-12,-46 C-42,-74 -52,-38 -14,-34 Z" fill="url(#g-gold)"/>
    <path d="M12,-46 C42,-74 52,-38 14,-34 Z" fill="url(#g-gold)"/>
    <circle cx="0" cy="-42" r="10" fill="#FFCA28"/>
    <rect x="-54" y="-36" width="108" height="28" rx="10" fill="url(#g-blue)"/>
    <rect x="-48" y="-12" width="96" height="68" rx="14" fill="url(#g-blue)"/>
    <rect x="-48" y="-12" width="96" height="8" fill="#2C44C4" opacity="0.28"/>
    <rect x="-12" y="-36" width="24" height="92" rx="4" fill="url(#g-gold)"/>
    <path d="M-38,-28 L-20,-28 L-28,44 L-40,44 Z"
          fill="#FFFFFF" opacity="0.22"/>
    """
    return _wrap_icon(inner, cx, cy, scale, rot, cls)


def _icon_coin_d(cx: float, cy: float, scale: float = 1.0, rot: float = 0.0,
                 cls: str = "") -> str:
    inner = """
    <ellipse cx="0" cy="58" rx="42" ry="9" fill="#5A63A8" opacity="0.15"/>
    <circle cx="0" cy="5" r="48" fill="url(#g-gold-rim)"/>
    <circle cx="0" cy="0" r="46" fill="url(#g-gold)"/>
    <circle cx="0" cy="0" r="35" fill="none" stroke="#E09400"
            stroke-width="3.5" opacity="0.65"/>
    <path d="M-28,-22 A36,36 0 0,1 18,-30" fill="none" stroke="#FFF9CC"
          stroke-width="6" stroke-linecap="round" opacity="0.7"/>
    <text x="0" y="16" text-anchor="middle" font-size="46" font-weight="800"
          fill="#8A4B00">đ</text>
    """
    return _wrap_icon(inner, cx, cy, scale, rot, cls)


def _icon_heart(cx: float, cy: float, scale: float = 1.0, rot: float = 0.0,
                cls: str = "") -> str:
    inner = """
    <ellipse cx="0" cy="54" rx="34" ry="8" fill="#5A63A8" opacity="0.15"/>
    <path d="M0,40 C-8,32 -46,8 -46,-16 C-46,-36 -28,-46 -12,-42
             C-4,-40 0,-32 0,-28 C0,-32 4,-40 12,-42
             C28,-46 46,-36 46,-16 C46,8 8,32 0,40 Z"
          fill="url(#g-heart)"/>
    <ellipse cx="-20" cy="-22" rx="10" ry="6" transform="rotate(-28 -20 -22)"
             fill="#FFFFFF" opacity="0.45"/>
    """
    return _wrap_icon(inner, cx, cy, scale, rot, cls)


def _icon_monitor(cx: float, cy: float, scale: float = 1.0, rot: float = 0.0,
                  cls: str = "") -> str:
    inner = """
    <ellipse cx="0" cy="64" rx="54" ry="9" fill="#5A63A8" opacity="0.16"/>
    <rect x="-14" y="34" width="28" height="20" rx="4" fill="#23284D"/>
    <rect x="-38" y="48" width="76" height="12" rx="6" fill="#23284D"/>
    <rect x="-66" y="-48" width="132" height="88" rx="18"
          fill="url(#g-blue-dark)"/>
    <rect x="-56" y="-38" width="112" height="68" rx="11"
          fill="url(#g-screen)"/>
    <ellipse cx="-30" cy="-14" rx="12" ry="18" transform="rotate(-15 -30 -14)"
             fill="#FFFFFF" opacity="0.45"/>
    """
    return _wrap_icon(inner, cx, cy, scale, rot, cls)


def _icon_cart(cx: float, cy: float, scale: float = 1.0, rot: float = 0.0,
               cls: str = "") -> str:
    inner = """
    <ellipse cx="4" cy="66" rx="68" ry="10" fill="#5A63A8" opacity="0.16"/>
    <rect x="-34" y="-36" width="44" height="44" rx="10" fill="url(#g-gold)"/>
    <rect x="6" y="-48" width="40" height="54" rx="10" fill="url(#g-pink)"/>
    <path d="M-86,-38 L-58,-38 L-40,30 L56,30 L74,-22 L-48,-22"
          fill="none" stroke="url(#g-blue)" stroke-width="11"
          stroke-linecap="round" stroke-linejoin="round"/>
    <circle cx="-26" cy="52" r="13" fill="#23284D"/>
    <circle cx="42" cy="52" r="13" fill="#23284D"/>
    """
    return _wrap_icon(inner, cx, cy, scale, rot, cls)


def _icon_star(cx: float, cy: float, scale: float = 1.0, rot: float = 0.0,
               cls: str = "") -> str:
    inner = """
    <ellipse cx="0" cy="48" rx="30" ry="7" fill="#5A63A8" opacity="0.14"/>
    <path d="M0,-38 L11,-12 L39,-10 L17,8 L24,36 L0,21 L-24,36
             L-17,8 L-39,-10 L-11,-12 Z"
          fill="url(#g-gold)" stroke="#E89D00" stroke-width="3"
          stroke-linejoin="round"/>
    <path d="M0,-30 L7,-11 L-9,-10 Z" fill="#FFF8BE" opacity="0.55"/>
    """
    return _wrap_icon(inner, cx, cy, scale, rot, cls)


def _icon_receipt(cx: float, cy: float, scale: float = 1.0, rot: float = 0.0,
                  cls: str = "") -> str:
    inner = """
    <ellipse cx="0" cy="58" rx="34" ry="7" fill="#5A63A8" opacity="0.16"/>
    <rect x="-36" y="-46" width="72" height="92" rx="8" fill="#FFFFFF"
          stroke="#E8E8F4" stroke-width="2"/>
    <rect x="-24" y="-32" width="48" height="8" rx="4" fill="#4A68F6"/>
    <rect x="-24" y="-16" width="32" height="6" rx="3" fill="#CBD0E2"/>
    <rect x="-24" y="-4" width="44" height="6" rx="3" fill="#CBD0E2"/>
    <rect x="-24" y="8" width="26" height="6" rx="3" fill="#CBD0E2"/>
    <rect x="-24" y="24" width="48" height="9" rx="4.5" fill="#FFCA28"/>
    """
    return _wrap_icon(inner, cx, cy, scale, rot, cls)


def _icon_truck(cx: float, cy: float, scale: float = 1.0, rot: float = 0.0,
                cls: str = "") -> str:
    inner = """
    <ellipse cx="0" cy="56" rx="68" ry="10" fill="#5A63A8" opacity="0.16"/>
    <rect x="-78" y="-36" width="102" height="72" rx="16" fill="url(#g-gold)"/>
    <path d="M-66,-26 L-28,-26 L-28,-12 L-66,-12 Z"
          fill="#FFF8C4" opacity="0.45"/>
    <path d="M24,-20 L58,-20 Q68,-20 72,-8 L78,12 L78,36 L24,36 Z"
          fill="url(#g-blue)"/>
    <path d="M34,-12 L55,-12 Q61,-12 64,-4 L68,8 L34,8 Z"
          fill="#D6E6FF"/>
    <circle cx="-38" cy="36" r="19" fill="#23284D"/>
    <circle cx="-38" cy="36" r="7" fill="#FFFFFF"/>
    <circle cx="52" cy="36" r="19" fill="#23284D"/>
    <circle cx="52" cy="36" r="7" fill="#FFFFFF"/>
    """
    return _wrap_icon(inner, cx, cy, scale, rot, cls)


def _icon_map_pin(cx: float, cy: float, scale: float = 1.0) -> str:
    inner = """
    <path d="M0,42 C-16,22 -30,4 -30,-12 A30,30 0 1,1 30,-12
             C30,4 16,22 0,42 Z" fill="url(#g-blue)"/>
    <circle cx="0" cy="-12" r="14" fill="#FFFFFF"/>
    <circle cx="0" cy="-12" r="7" fill="#FFCA28"/>
    """
    return (
        f'<g transform="translate({cx:.1f},{cy:.1f}) scale({scale:.3f})">'
        f'<g style="animation: pin-bob 2.6s ease-in-out infinite;">'
        f'{inner}</g></g>'
    )


def _icon_crown(cx: float, cy: float, scale: float = 1.0, rot: float = 0.0,
                cls: str = "") -> str:
    inner = """
    <ellipse cx="0" cy="40" rx="40" ry="7" fill="#8C6D1F" opacity="0.16"/>
    <path d="M-40,26 L-44,-22 L-16,2 L0,-30 L16,2 L44,-22 L40,26
             Q40,34 30,34 L-30,34 Q-40,34 -40,26 Z"
          fill="url(#g-gold)" stroke="#E59A00" stroke-width="3"
          stroke-linejoin="round"/>
    <circle cx="-44" cy="-24" r="6" fill="#4A68F6"/>
    <circle cx="0" cy="-34" r="7" fill="#F03E47"/>
    <circle cx="44" cy="-24" r="6" fill="#4A68F6"/>
    """
    return _wrap_icon(inner, cx, cy, scale, rot, cls)


def _icon_headphones(cx: float, cy: float, scale: float = 1.0,
                     rot: float = 0.0, cls: str = "") -> str:
    inner = """
    <path d="M-36,8 A36,36 0 0,1 36,8" fill="none" stroke="#8C99D6"
          stroke-width="10" stroke-linecap="round"/>
    <rect x="-46" y="4" width="18" height="34" rx="9" fill="url(#g-pink)"/>
    <rect x="28" y="4" width="18" height="34" rx="9" fill="url(#g-pink)"/>
    <rect x="-34" y="8" width="8" height="26" rx="4" fill="#FFD3E7"/>
    <rect x="26" y="8" width="8" height="26" rx="4" fill="#FFD3E7"/>
    """
    return _wrap_icon(inner, cx, cy, scale, rot, cls)


def _icon_laptop(cx: float, cy: float, scale: float = 1.0, rot: float = 0.0,
                 cls: str = "") -> str:
    inner = """
    <rect x="-42" y="-34" width="84" height="56" rx="10" fill="#7D8EC9"/>
    <rect x="-35" y="-27" width="70" height="42" rx="6" fill="#C9D6FF"/>
    <path d="M-54,24 L54,24 Q58,34 46,34 L-46,34 Q-58,34 -54,24 Z"
          fill="#DDE4F8"/>
    <rect x="-14" y="26" width="28" height="4" rx="2" fill="#9AA8D6"/>
    """
    return _wrap_icon(inner, cx, cy, scale, rot, cls)


def _icon_red_envelope(cx: float, cy: float, scale: float = 1.0,
                       rot: float = 0.0, cls: str = "") -> str:
    inner = """
    <ellipse cx="0" cy="48" rx="28" ry="6" fill="#8C3D46" opacity="0.16"/>
    <rect x="-28" y="-38" width="56" height="76" rx="9"
          fill="url(#g-red-env)"/>
    <path d="M-28,-22 Q0,-4 28,-22" fill="none" stroke="#B71C2A"
          stroke-width="3" opacity="0.5"/>
    <circle cx="0" cy="-14" r="9" fill="url(#g-gold)"/>
    <path d="M-12,8 Q0,2 12,8" fill="none" stroke="#FFE45E" stroke-width="3"
          stroke-linecap="round"/>
    <path d="M-10,18 Q0,13 10,18" fill="none" stroke="#FFE45E"
          stroke-width="2.5" stroke-linecap="round"/>
    """
    return _wrap_icon(inner, cx, cy, scale, rot, cls)


def _icon_lantern(cx: float, cy: float, scale: float = 1.0, rot: float = 0.0,
                  cls: str = "") -> str:
    inner = """
    <line x1="0" y1="-44" x2="0" y2="-30" stroke="#E59A00" stroke-width="4"/>
    <rect x="-14" y="-32" width="28" height="8" rx="3" fill="#FFCA28"/>
    <ellipse cx="0" cy="0" rx="30" ry="26" fill="url(#g-heart)"/>
    <ellipse cx="0" cy="0" rx="14" ry="25" fill="none" stroke="#FF9EA3"
             stroke-width="2" opacity="0.6"/>
    <rect x="-12" y="24" width="24" height="7" rx="3" fill="#FFCA28"/>
    <line x1="-6" y1="31" x2="-6" y2="45" stroke="#FFCA28" stroke-width="3"
          stroke-linecap="round"/>
    <line x1="0" y1="31" x2="0" y2="48" stroke="#FFCA28"
          stroke-width="3" stroke-linecap="round"/>
    <line x1="6" y1="31" x2="6" y2="45" stroke="#FFCA28"
          stroke-width="3" stroke-linecap="round"/>
    """
    return _wrap_icon(inner, cx, cy, scale, rot, cls)


def _icon_blossom(cx: float, cy: float, scale: float = 1.0, rot: float = 0.0,
                  cls: str = "") -> str:
    petals = []
    for i in range(5):
        ang = math.radians(i * 72 - 90)
        px = math.cos(ang) * 18
        py = math.sin(ang) * 18
        petals.append(
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="14" '
            f'fill="url(#g-gold)"/>'
        )
    inner = (
        '<ellipse cx="0" cy="40" rx="26" ry="6" '
        'fill="#8C6D1F" opacity="0.14"/>'
        + "".join(petals)
        + '<circle cx="0" cy="0" r="9" fill="#FF9800"/>'
        + '<circle cx="0" cy="0" r="4" fill="#FFF3B0"/>'
    )
    return _wrap_icon(inner, cx, cy, scale, rot, cls)


def _icon_firework_burst(cx: float, cy: float, scale: float = 1.0,
                         rot: float = 0.0, cls: str = "") -> str:
    colors = (
        "#5B7BFF", "#FF7EB6", "#FFCA28", "#FF6B6B",
        "#5B7BFF", "#FFCA28", "#FF7EB6", "#FF6B6B",
    )
    rays = []
    for i, col in enumerate(colors):
        ang = math.radians(i * 45)
        x1, y1 = math.cos(ang) * 9, math.sin(ang) * 9
        x2, y2 = math.cos(ang) * 34, math.sin(ang) * 34
        rays.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{col}" stroke-width="6.5" stroke-linecap="round"/>'
        )
    inner = "".join(rays) + '<circle cx="0" cy="0" r="6" fill="#FFCA28"/>'
    return _wrap_icon(inner, cx, cy, scale, rot, cls)


def _wrap_icon(inner: str, cx: float, cy: float, scale: float,
               rot: float, cls: str) -> str:
    anim_open = f'<g class="{cls}">' if cls else "<g>"
    return (
        f'<g transform="translate({cx:.1f},{cy:.1f}) scale({scale:.3f})">'
        f'{anim_open}'
        f'<g transform="rotate({rot:.1f})">{inner}</g>'
        f'</g></g>'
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


# =========================================================================
# SLIDE 1 (image_1): MWG RECAP Intro
# =========================================================================
def build_intro_svg(
    *,
    width: int,
    height: int,
    background_path: Path,
    icons_dir: Path,
    title_font_path: Path,
    subtitle_font_path: Path,
    title: str = "MWG RECAP",
    subtitle_line1: str = "Cùng nhìn lại",
    subtitle_line2: str = "năm {year} nhé!",
    year: str = "2026",
    cta_text: str = "Chạm để bắt đầu →",
    include_stars: bool = True,
    include_cart: bool = True,
) -> str:
    """Slide 1: Pastel lavender intro with floating 3D icons & bottom card."""
    css = _shared_css(title_font_path, subtitle_font_path)
    line2_text = subtitle_line2.replace("{year}", year)

    # Highlight the year inside line 2 in royal blue when present.
    if year and year in line2_text:
        before, after = line2_text.split(year, 1)
        line2_svg = (
            f'{_esc(before)}'
            f'<tspan fill="#4A68F6">{_esc(year)}</tspan>'
            f'{_esc(after)}'
        )
    else:
        line2_svg = _esc(line2_text)

    icons_svg = "\n".join([
        _icon_smartphone(360, 166, 0.96, -5, "float-a"),
        _icon_shopping_bag(150, 294, 0.96, -10, "float-b"),
        _icon_gift_box(556, 244, 1.05, 11, "float-c"),
        _icon_coin_d(392, 426, 1.04, 8, "float-d"),
        _icon_heart(542, 488, 0.94, -8, "float-a"),
        _icon_monitor(194, 582, 1.05, 7, "float-b"),
        (_icon_cart(346, 688, 1.04, 0, "float-c") if include_cart else ""),
        (_icon_star(576, 686, 0.95, 0, "float-d") if include_stars else ""),
    ])

    body = f"""
  <defs>
    <linearGradient id="s1-bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#F2F0FF"/>
      <stop offset="55%" stop-color="#F5F3FF"/>
      <stop offset="100%" stop-color="#DFDBFF"/>
    </linearGradient>
    <radialGradient id="s1-glow" cx="50%" cy="38%" r="55%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.85"/>
      <stop offset="100%" stop-color="#E5E1FF" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect width="{_VB_W}" height="{_VB_H}" fill="url(#s1-bg)"/>
  <rect width="{_VB_W}" height="{_VB_H}" fill="url(#s1-glow)"/>
  {_mwg_pill_badge(icons_dir)}
  <g id="intro-icons">
    {icons_svg}
  </g>
  <g class="card-rise" style="animation-delay:0.15s"
     filter="url(#card-shadow)">
    <rect x="38" y="874" width="644" height="316" rx="48" fill="#E6E4F4"/>
    <rect x="38" y="864" width="644" height="314" rx="48" fill="#FFFFFF"/>
    <text x="76" y="932" font-size="25" font-weight="700"
          letter-spacing="1.2" fill="#7C82A1">{_esc(title)}</text>
    <text x="76" y="996" font-size="60" font-weight="800"
          fill="#1D2246">{_esc(subtitle_line1)}</text>
    <text x="76" y="1060" font-size="60" font-weight="800"
          fill="#1D2246">{line2_svg}</text>
    <g transform="translate(76, 1094)">
      <g style="transform-box:fill-box;transform-origin:center;
                animation:pulse-cta 2.6s ease-in-out 0.8s infinite;">
        <rect x="0" y="0" width="246" height="54" rx="27" fill="#1E2246"/>
        <text x="123" y="35" text-anchor="middle" font-size="22"
              font-weight="700" fill="#FFFFFF">{_esc(cta_text)}</text>
      </g>
    </g>
  </g>"""
    return _svg_document(width, height, css, body)


# =========================================================================
# SLIDE 2 (image_2): "3 lá bài của năm {year}"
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
    include_stars: bool = True,
) -> str:
    """Slide 2: Pastel pink summary with 3 tilted cards & count-up metrics."""
    css = _shared_css(title_font_path, subtitle_font_path)

    txn_size = _fit_font_size(transaction_count, 58.0, 350.0)
    spend_size = _fit_font_size(f"{total_spend}đ", 54.0, 380.0)
    save_size = _fit_font_size(f"{total_savings}đ", 54.0, 380.0)

    txn_svg = _render_countup_text(
        elem_id="txn-val",
        raw_value=transaction_count,
        suffix="",
        x=-194,
        y=36,
        font_size=txn_size,
        fill="#1D2246",
        start_delay=0.30,
        total_duration=0.95,
    )
    spend_svg = _render_countup_text(
        elem_id="spend-val",
        raw_value=total_spend,
        suffix="đ",
        x=-194,
        y=36,
        font_size=spend_size,
        fill="#4A68F6",
        start_delay=0.55,
        total_duration=1.20,
    )
    save_svg = _render_countup_text(
        elem_id="save-val",
        raw_value=total_savings,
        suffix="đ",
        x=-194,
        y=36,
        font_size=save_size,
        fill="#0F9D58",
        start_delay=0.80,
        total_duration=1.10,
    )

    body = f"""
  <defs>
    <linearGradient id="s2-bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFF0F5"/>
      <stop offset="50%" stop-color="#FFE7F0"/>
      <stop offset="100%" stop-color="#FFD0E4"/>
    </linearGradient>
    <radialGradient id="s2-glow" cx="35%" cy="22%" r="55%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.72"/>
      <stop offset="100%" stop-color="#FFDCEB" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect width="{_VB_W}" height="{_VB_H}" fill="url(#s2-bg)"/>
  <rect width="{_VB_W}" height="{_VB_H}" fill="url(#s2-glow)"/>
  {_mwg_pill_badge(icons_dir)}
  <text x="48" y="186" font-size="54" font-weight="800"
        fill="#1D2246">3 lá bài</text>
  <text x="48" y="242" font-size="54" font-weight="800"
        fill="#1D2246">của năm {_esc(year)}</text>

  <!-- Card 1: Giao dịch -->
  <g class="card-rise" style="animation-delay:0.12s">
    <g transform="translate(274, 456) rotate(-5.2)" filter="url(#card-shadow)">
      <rect x="-228" y="-82" width="456" height="174" rx="44" fill="#ECEAF2"/>
      <rect x="-228" y="-88" width="456" height="170" rx="44" fill="#FFFFFF"/>
      <text x="-194" y="-32" font-size="24" font-weight="700"
            fill="#7D86A0">Giao dịch</text>
      {txn_svg}
      {_icon_receipt(174, -84, 0.96, 1.5, "float-sm")}
    </g>
  </g>

  <!-- Card 2: Tổng chi tiêu -->
  <g class="card-rise" style="animation-delay:0.32s">
    <g transform="translate(446, 696) rotate(4.2)" filter="url(#card-shadow)">
      <rect x="-228" y="-82" width="456" height="174" rx="44" fill="#F0E7B2"/>
      <rect x="-228" y="-88" width="456" height="170" rx="44" fill="#FFF8D2"/>
      <text x="-194" y="-32" font-size="24" font-weight="700"
            fill="#7D86A0">Tổng chi tiêu</text>
      {spend_svg}
      {_icon_shopping_bag(178, -80, 0.78, -2, "float-sm")}
    </g>
  </g>

  <!-- Card 3: Tiết kiệm -->
  <g class="card-rise" style="animation-delay:0.52s">
    <g transform="translate(288, 938) rotate(-2.8)" filter="url(#card-shadow)">
      <rect x="-228" y="-82" width="456" height="174" rx="44" fill="#C4E8D5"/>
      <rect x="-228" y="-88" width="456" height="170" rx="44" fill="#DFF7EA"/>
      <text x="-194" y="-32" font-size="24" font-weight="700"
            fill="#7D86A0">Tiết kiệm</text>
      {save_svg}
      {_icon_coin_d(172, -80, 0.92, 5, "float-sm")}
    </g>
  </g>

  {_icon_heart(616, 1098, 0.86, 6, "float-a")}"""
    return _svg_document(width, height, css, body)


# =========================================================================
# SLIDE 3 (image_3): "Chuyến xe mua sắm đi qua những đâu?"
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
    title_line1: str = "Chuyến xe mua sắm",
    title_line2: str = "đi qua những đâu?",
) -> str:
    """Slide 3: Winding road across 7 MWG chains with visited checkmarks."""
    css = _shared_css(title_font_path, subtitle_font_path)
    visited_set = set(visited_chains)
    visited_count = sum(
        1 for key, *_ in JOURNEY_CHAIN_STOPS if key in visited_set
    )

    # Smooth S-curve path connecting all 7 chain stops from bottom-left to top.
    road_d = (
        "M 112 1076 "
        "C 200 1054, 260 1038, 322 1016 "
        "C 425 985, 515 970, 568 954 "
        "C 665 922, 650 806, 528 766 "
        "C 440 740, 355 738, 272 722 "
        "C 140 694, 92 612, 146 536 "
        "C 198 468, 305 456, 418 444"
    )

    nodes_svg: list[str] = []
    for idx, (key, store_png, cx, cy) in enumerate(JOURNEY_CHAIN_STOPS):
        store_path = icons_dir / store_png
        store_uri = _load_data_uri(str(store_path.resolve()), "image/png")
        visited = key in visited_set
        delay = 0.18 + idx * 0.10
        if visited:
            nodes_svg.append(
                f'  <g class="pop-in" data-chain="{key}" data-visited="true" '
                f'style="animation-delay:{delay:.2f}s">\n'
                f'    <g filter="url(#pill-shadow)">\n'
                f'      <circle cx="{cx}" cy="{cy}" r="48" fill="#FFFFFF"/>\n'
                f'    </g>\n'
                f'    <image href="{store_uri}" x="{cx - 34}" y="{cy - 30}" '
                f'width="68" height="60" '
                f'preserveAspectRatio="xMidYMid meet"/>\n'
                f'    <circle cx="{cx + 38}" cy="{cy - 34}" r="18" '
                f'fill="#22B567" stroke="#FFFFFF" stroke-width="3"/>\n'
                f'    <path d="M{cx + 30},{cy - 34} L{cx + 36},{cy - 28} '
                f'L{cx + 46},{cy - 40}" fill="none" stroke="#FFFFFF" '
                f'stroke-width="4" stroke-linecap="round" '
                f'stroke-linejoin="round"/>\n'
                f'  </g>'
            )
        else:
            nodes_svg.append(
                f'  <g data-chain="{key}" data-visited="false">\n'
                f'    <circle cx="{cx}" cy="{cy}" r="46" '
                f'fill="#FFFFFF" opacity="0.48"/>\n'
                f'    <image href="{store_uri}" x="{cx - 34}" y="{cy - 30}" '
                f'width="68" height="60" preserveAspectRatio="xMidYMid meet" '
                f'opacity="0.45" filter="url(#soft-gray)"/>\n'
                f'  </g>'
            )

    body = f"""
  <defs>
    <linearGradient id="s3-bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#EDF5FF"/>
      <stop offset="55%" stop-color="#DDEEFF"/>
      <stop offset="100%" stop-color="#F6E3F0"/>
    </linearGradient>
    <radialGradient id="s3-glow" cx="50%" cy="26%" r="50%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.7"/>
      <stop offset="100%" stop-color="#DDEEFF" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect width="{_VB_W}" height="{_VB_H}" fill="url(#s3-bg)"/>
  <rect width="{_VB_W}" height="{_VB_H}" fill="url(#s3-glow)"/>
  {_mwg_pill_badge(icons_dir)}
  <text x="48" y="186" font-size="50" font-weight="800"
        fill="#1D2246">{_esc(title_line1)}</text>
  <text x="48" y="242" font-size="50" font-weight="800"
        fill="#1D2246">{_esc(title_line2)}</text>

  <!-- Winding road -->
  <path d="{road_d}" fill="none" stroke="#FFFFFF" stroke-width="64"
        stroke-linecap="round" stroke-linejoin="round"
        filter="url(#pill-shadow)"/>
  <path d="{road_d}" fill="none" stroke="#4A68F6" stroke-width="6.5"
        stroke-linecap="round" stroke-dasharray="22 22"
        style="animation: dash-flow 1.4s linear infinite;"/>

  <!-- Map pin & delivery truck -->
  {_icon_map_pin(418, 368, 0.98)}
  <g transform="translate(566, 404) scale(1.06)">
    <g style="animation: truck-bounce 1.8s ease-in-out infinite;">
      {_icon_truck(0, 0, 1.0, -5, "")}
    </g>
  </g>

  <!-- 7 MWG Chain Stops -->
  <g id="journey-stops">
{chr(10).join(nodes_svg)}
  </g>

  <!-- Bottom summary card -->
  <g class="card-rise" style="animation-delay:0.25s"
     filter="url(#card-shadow)">
    <rect x="38" y="1142" width="644" height="122" rx="40" fill="#E6E7F3"/>
    <rect x="38" y="1134" width="644" height="120" rx="40" fill="#FFFFFF"/>
    <text id="visited-chains-count" x="360" y="1196" text-anchor="middle"
          font-size="48" font-weight="800"
          fill="#4A68F6">{visited_count}/7 chuỗi</text>
    <text x="360" y="1234" text-anchor="middle" font-size="22"
          font-weight="600" fill="#7C82A1">đã ghé trong năm {_esc(year)}</text>
  </g>"""
    return _svg_document(width, height, css, body)


# =========================================================================
# SLIDE 4 (image_4): Top Brand Bento Grid
# =========================================================================
def _render_category_grid(active_categories: Sequence[str]) -> str:
    """Render the 2x3 category icon grid inside Slide 4's right bento card."""
    active_set = (
        set(active_categories)
        if active_categories
        else set(_ALL_CATEGORY_SLOTS)
    )
    # 2 rows x 3 cols centered inside card x=[372..692], y=[740..960]
    grid_spec = (
        ("shopping_bag", 434, 800, 0.50, _icon_shopping_bag),
        ("smartphone", 532, 800, 0.48, _icon_smartphone),
        ("monitor", 630, 800, 0.48, _icon_monitor),
        ("headphones", 434, 902, 0.64, _icon_headphones),
        ("laptop", 532, 902, 0.60, _icon_laptop),
        ("gift_box", 630, 902, 0.54, _icon_gift_box),
    )
    parts: list[str] = []
    for idx, (slot, cx, cy, scale, builder) in enumerate(grid_spec):
        is_active = slot in active_set
        if is_active:
            icon_markup = builder(cx, cy, scale, 0.0, "float-sm")
            parts.append(
                f'  <g class="pop-in" data-category="{slot}" '
                f'data-active="true" '
                f'style="animation-delay:{0.35 + idx * 0.08:.2f}s">\n'
                f'    <circle cx="{cx}" cy="{cy}" r="36" '
                f'fill="#F3F5FF" opacity="0.85"/>\n'
                f'    {icon_markup}\n'
                f'  </g>'
            )
        else:
            icon_markup = builder(cx, cy, scale, 0.0, "")
            parts.append(
                f'  <g data-category="{slot}" data-active="false" '
                f'opacity="0.28" filter="url(#soft-gray)">\n'
                f'    {icon_markup}\n'
                f'  </g>'
            )
    return "\n".join(parts)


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
    active_categories: Sequence[str] = (),
    include_stars: bool = True,
) -> str:
    """Slide 4: Pastel bento grid for top chain, order count & categories."""
    css = _shared_css(title_font_path, subtitle_font_path)

    # Resolve brand logo in background/brands/ (fallback to icons_dir)
    brand_path = brands_dir / brand_filename
    if not brand_path.is_file():
        stripped = brand_filename.removeprefix("store_")
        alt = brands_dir / stripped
        brand_path = alt if alt.is_file() else (icons_dir / brand_filename)
    brand_uri = _load_data_uri(str(brand_path.resolve()), "image/png")

    logo_path = icons_dir / "mwg_logo.png"
    logo_uri = _load_data_uri(str(logo_path.resolve()), "image/png")

    visit_str = str(max(0, int(visit_count)))
    visit_font = _fit_font_size(visit_str, 112.0, 250.0)
    orders_count_svg = _render_countup_text(
        elem_id="top-brand-visits",
        raw_value=visit_str,
        suffix="",
        x=62,
        y=866,
        font_size=visit_font,
        fill="#FFFFFF",
        start_delay=TOP_BRAND_COUNT_DELAY_S,
        total_duration=TOP_BRAND_COUNT_DURATION_S,
        steps=20,
    )

    body = f"""
  <defs>
    <linearGradient id="s4-bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#ECE9FF"/>
      <stop offset="55%" stop-color="#EBE9FF"/>
      <stop offset="100%" stop-color="#F7DCEB"/>
    </linearGradient>
  </defs>
  <rect width="{_VB_W}" height="{_VB_H}" fill="url(#s4-bg)"/>

  <!-- Bento 1: Title card -->
  <g class="card-rise" style="animation-delay:0.05s"
     filter="url(#card-shadow)">
    <rect x="28" y="34" width="664" height="222" rx="46" fill="#E6E4F3"/>
    <rect x="28" y="26" width="664" height="220" rx="46" fill="#FFFFFF"/>
    <text x="64" y="106" font-size="38" font-weight="800"
          fill="#1D2246">{_esc(title_line1)}</text>
    <text x="64" y="156" font-size="38" font-weight="800"
          fill="#1D2246">{_esc(title_line2)}</text>
  </g>

  <!-- Bento 2: Hero top chain card -->
  <g class="card-rise" style="animation-delay:0.15s" filter="url(#card-shadow)"
     data-brand="{_esc(brand_label)}">
    <rect x="28" y="284" width="664" height="360" rx="46" fill="#EFE4AE"/>
    <rect x="28" y="276" width="664" height="358" rx="46" fill="#FFF7CC"/>
    {_icon_crown(116, 354, 0.96, -4, "float-sm")}
    <g class="float-sm" filter="url(#pill-shadow)">
      <rect x="130" y="370" width="460" height="170" rx="36" fill="#FFFFFF"/>
      <image href="{brand_uri}" x="160" y="394" width="400" height="122"
             preserveAspectRatio="xMidYMid meet"/>
    </g>
  </g>

  <!-- Bento 3a: Orders count card -->
  <g class="card-rise" style="animation-delay:0.25s"
     filter="url(#card-shadow)">
    <rect x="28" y="670" width="320" height="314" rx="46" fill="#324CD6"/>
    <rect x="28" y="662" width="320" height="312" rx="46" fill="#4361F6"/>
    <text x="62" y="716" font-size="24" font-weight="700"
          fill="#DCE4FF">Đơn hàng</text>
    {orders_count_svg}
  </g>

  <!-- Bento 3b: Categories card -->
  <g class="card-rise" style="animation-delay:0.32s"
     filter="url(#card-shadow)">
    <rect x="372" y="670" width="320" height="314" rx="46" fill="#E6E4F3"/>
    <rect x="372" y="662" width="320" height="312" rx="46" fill="#FFFFFF"/>
    <text x="402" y="716" font-size="24" font-weight="700"
          fill="#6E7491">Các nhóm hàng</text>
    <g id="top-brand-categories">
{_render_category_grid(active_categories)}
    </g>
  </g>

  <!-- Bento 4: Bottom MWG card -->
  <g class="card-rise" style="animation-delay:0.40s"
     filter="url(#card-shadow)">
    <rect x="28" y="1010" width="664" height="202" rx="46" fill="#C4E8D6"/>
    <rect x="28" y="1002" width="664" height="200" rx="46" fill="#DCF6E9"/>
    <image href="{logo_uri}" x="60" y="1072" width="154" height="58"
           preserveAspectRatio="xMidYMid meet"/>
    {_icon_cart(556, 1102, 1.06, 0, "float-c")}
  </g>"""
    return _svg_document(width, height, css, body)


# =========================================================================
# SLIDE 5 (image_5): Happy New Year Outro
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
    footer_line1: str = "",
    footer_line2: str = "",
    include_stars: bool = True,
) -> str:
    """Slide 5: Warm cream New Year card with Tet goat & festive ring."""
    css = _shared_css(title_font_path, subtitle_font_path)
    goat_path = icons_dir / "tet_goat.png"
    goat_uri = _load_data_uri(str(goat_path.resolve()), "image/png")

    line2_resolved = title_line2.replace("{year}", year)
    subtitle_text = thanks_line1
    if thanks_line2:
        subtitle_text = f"{thanks_line1} {thanks_line2}".strip()
    subtitle_size = _fit_font_size(subtitle_text, 23.0, 565.0)

    ring_icons = "\n".join([
        _icon_red_envelope(360, 238, 1.0, 0, "float-a"),
        _icon_star(552, 314, 0.96, 8, "float-b"),
        _icon_lantern(632, 504, 1.0, 0, "float-c"),
        _icon_blossom(562, 706, 1.02, 12, "float-d"),
        _icon_red_envelope(360, 778, 1.0, 0, "float-b"),
        _icon_firework_burst(168, 696, 1.0, 0, "float-c"),
        _icon_coin_d(88, 504, 0.78, 0, "float-d"),
        _icon_blossom(168, 314, 1.02, -10, "float-a"),
    ])

    body = f"""
  <defs>
    <linearGradient id="s5-bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFFDF0"/>
      <stop offset="55%" stop-color="#FFF5D4"/>
      <stop offset="85%" stop-color="#FDE9D8"/>
      <stop offset="100%" stop-color="#F9D5E6"/>
    </linearGradient>
    <radialGradient id="s5-halo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#FCEEFB" stop-opacity="0.95"/>
      <stop offset="100%" stop-color="#F6E6F8" stop-opacity="0.72"/>
    </radialGradient>
  </defs>
  <rect width="{_VB_W}" height="{_VB_H}" fill="url(#s5-bg)"/>
  {_mwg_pill_badge(icons_dir)}

  <!-- Center Tet goat & festive ring -->
  <g id="outro-center">
    <circle cx="360" cy="508" r="236" fill="url(#s5-halo)"
            style="transform-box:fill-box;transform-origin:center;
                   animation: glow-pulse 3.6s ease-in-out infinite;"/>
    <g class="float-sm">
      <image id="happy-new-year-img" href="{goat_uri}"
             x="126" y="320" width="468" height="378"
             preserveAspectRatio="xMidYMid meet"/>
    </g>
    <g id="festive-ring">
      {ring_icons}
    </g>
  </g>

  <!-- Bottom festive red greeting card -->
  <g class="card-rise" style="animation-delay:0.18s"
     filter="url(#card-shadow)">
    <rect x="38" y="904" width="644" height="222" rx="46" fill="#A91826"/>
    <rect x="38" y="894" width="644" height="220" rx="46" fill="#DC2638"/>
    <text x="76" y="972" font-size="56" font-weight="800"
          fill="#FFE438">{_esc(title_line1)}</text>
    <text x="76" y="1032" font-size="56" font-weight="800"
          fill="#FFE438">{_esc(line2_resolved)}</text>
    <text x="76" y="1080" font-size="{subtitle_size:.1f}" font-weight="700"
          fill="#FFE438">{_esc(subtitle_text)}</text>
  </g>"""
    return _svg_document(width, height, css, body)
