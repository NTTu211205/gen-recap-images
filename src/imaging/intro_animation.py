# Render an animated MWG intro image with rising stars using Playwright.

import base64
import html as html_lib
import io
import json
import logging
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Literal

from PIL import Image
from playwright.sync_api import Browser, Playwright, sync_playwright

logger = logging.getLogger(__name__)

OutputFormat = Literal["webp", "gif"]

# Anchored corner/accent icons (icon_file, cx_ratio, cy_ratio, width_ratio)
STATIC_ACCENT_ICONS: tuple[tuple[str, float, float, float], ...] = (
    ("yellow_droplets.png", 0.870, 0.180, 0.120),
)

# Rising stars & sparkles: (icon_file, cx, start_cy, width_ratio, phase, sway)
StarSpec = tuple[str, float, float, float, float, float]
BrandSpec = tuple[str, float, float, float, float]

# Staggered brand pill layout: (filename, cx, cy, width_ratio, float_phase)
SUMMARY_BRAND_LAYOUT: tuple[BrandSpec, ...] = (
    ("dienmayxanh.png", 0.515, 0.432, 0.255, 0.00),
    ("avakids.png", 0.210, 0.476, 0.255, 0.14),
    ("thegioididong.png", 0.755, 0.498, 0.255, 0.28),
    ("bachhoaxanh.png", 0.385, 0.538, 0.255, 0.42),
    ("topzone.png", 0.675, 0.568, 0.255, 0.57),
    ("erablue.png", 0.275, 0.614, 0.255, 0.71),
    ("ankhang.png", 0.655, 0.632, 0.255, 0.86),
)

RISING_STAR_SPECS: tuple[StarSpec, ...] = (
    ("star_4point_lavender.png", 0.104, 0.193, 0.082, 0.00, 0.008),
    ("star_4point_lavender.png", 0.172, 0.150, 0.050, 0.15, -0.006),
    ("star_4point_lavender.png", 0.122, 0.453, 0.064, 0.30, 0.007),
    ("star_4point_lavender.png", 0.727, 0.498, 0.068, 0.45, -0.008),
    ("star_4point_lavender.png", 0.922, 0.404, 0.028, 0.60, 0.005),
    ("star_4point_lavender.png", 0.370, 0.483, 0.030, 0.72, -0.005),
    ("star_4point_lavender.png", 0.095, 0.355, 0.024, 0.85, 0.006),
    ("star_4point_lavender.png", 0.788, 0.256, 0.022, 0.22, -0.005),
    ("star_4point_lavender.png", 0.240, 0.760, 0.048, 0.55, 0.007),
    ("star_4point_lavender.png", 0.840, 0.700, 0.042, 0.12, -0.006),
    ("star_4point_yellow.png", 0.892, 0.440, 0.064, 0.35, -0.008),
    ("star_4point_yellow.png", 0.145, 0.690, 0.044, 0.80, 0.007),
    ("star_5point_pink.png", 0.514, 0.149, 0.040, 0.18, 0.006),
    ("star_5point_pink.png", 0.659, 0.168, 0.030, 0.64, -0.006),
    ("star_5point_pink.png", 0.610, 0.780, 0.036, 0.40, 0.005),
    ("dot_lavender.png", 0.080, 0.427, 0.035, 0.10, 0.005),
    ("dot_lavender.png", 0.644, 0.123, 0.022, 0.25, -0.004),
    ("dot_lavender.png", 0.338, 0.177, 0.017, 0.42, 0.004),
    ("dot_lavender.png", 0.436, 0.126, 0.014, 0.58, -0.004),
    ("dot_lavender.png", 0.268, 0.460, 0.016, 0.74, 0.004),
    ("dot_lavender.png", 0.242, 0.480, 0.013, 0.88, -0.004),
    ("dot_lavender.png", 0.274, 0.506, 0.020, 0.33, 0.005),
    ("dot_lavender.png", 0.724, 0.548, 0.020, 0.51, -0.005),
    ("dot_lavender.png", 0.778, 0.580, 0.015, 0.67, 0.004),
    ("dot_lavender.png", 0.924, 0.312, 0.013, 0.91, -0.004),
    ("dot_lavender.png", 0.360, 0.830, 0.018, 0.17, 0.005),
    ("dot_lavender.png", 0.690, 0.840, 0.022, 0.79, -0.005),
)


def _file_data_uri(path: Path, mime: str) -> str:
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def build_intro_html(
    *,
    width: int,
    height: int,
    background_path: Path,
    icons_dir: Path,
    title_font_path: Path,
    subtitle_font_path: Path,
    title: str,
    subtitle_line1: str,
    subtitle_line2: str,
    include_stars: bool = True,
    include_cart: bool = True,
) -> str:
    """Build a self-contained HTML scene driven by setAnimationProgress(p)."""
    bg_uri = _file_data_uri(background_path, "image/png")
    bold_font_uri = _file_data_uri(title_font_path, "font/ttf")
    semi_font_uri = _file_data_uri(subtitle_font_path, "font/ttf")

    icon_names = {
        "mwg_logo.png",
        "shopping_cart.png",
        *(item[0] for item in STATIC_ACCENT_ICONS),
        *(item[0] for item in RISING_STAR_SPECS),
    }
    icon_uris = {
        name: _file_data_uri(icons_dir / name, "image/png")
        for name in sorted(icon_names)
    }

    static_elements = []
    if include_stars:
        for icon_name, cx, cy, w_ratio in STATIC_ACCENT_ICONS:
            cls = (
                "accent droplets"
                if icon_name == "yellow_droplets.png"
                else "accent"
            )
            static_elements.append(
                f'<img class="{cls}" src="{icon_uris[icon_name]}" '
                f'style="left:{cx * 100:.3f}%;top:{cy * 100:.3f}%;'
                f'width:{w_ratio * 100:.3f}%;" alt="" />'
            )

    star_items = []
    if include_stars:
        for idx, (name, cx, cy, w_ratio, phase, sway) in enumerate(
            RISING_STAR_SPECS
        ):
            star_items.append({
                "id": f"star-{idx}",
                "src": icon_uris[name],
                "cx": cx,
                "cy": cy,
                "w": w_ratio,
                "phase": phase,
                "sway": sway,
            })

    cart_html = ""
    if include_cart:
        cart_html = (
            '<div class="cart-wrap">'
            '  <div class="cart-shadow"></div>'
            f'  <img class="cart-img" src="{icon_uris["shopping_cart.png"]}" '
            'alt="" />'
            "</div>"
        )

    title_esc = html_lib.escape(title.strip())
    sub1_esc = html_lib.escape(subtitle_line1.strip())
    sub2_esc = html_lib.escape(subtitle_line2.strip())
    title_px = round(width * 0.165)
    sub1_px = round(width * 0.088)
    sub2_px = round(width * 0.104)
    stars_json = json.dumps(star_items)

    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8" />
<style>
  @font-face {{
    font-family: 'DancingScript';
    src: url('{bold_font_uri}') format('truetype');
    font-weight: 700;
    font-style: normal;
  }}
  @font-face {{
    font-family: 'DancingScript';
    src: url('{semi_font_uri}') format('truetype');
    font-weight: 600;
    font-style: normal;
  }}
  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }}
  html, body {{
    width: {width}px;
    height: {height}px;
    overflow: hidden;
    background: #1f0f38;
  }}
  .stage {{
    position: relative;
    width: {width}px;
    height: {height}px;
    overflow: hidden;
    background-image: url('{bg_uri}');
    background-size: 100% 100%;
    background-repeat: no-repeat;
  }}
  .accent {{
    position: absolute;
    transform: translate(-50%, -50%);
    z-index: 2;
    pointer-events: none;
  }}
  .stars-layer {{
    position: absolute;
    inset: 0;
    z-index: 4;
    pointer-events: none;
  }}
  .rising-star {{
    position: absolute;
    transform: translate(-50%, -50%);
    will-change: transform, opacity, top, left;
  }}
  .cart-wrap {{
    position: absolute;
    left: 50.0%;
    top: 66.5%;
    width: 66.0%;
    transform: translate(-50%, -50%);
    z-index: 7;
    pointer-events: none;
  }}
  .cart-img {{
    position: relative;
    display: block;
    width: 100%;
    height: auto;
    z-index: 2;
  }}
  .cart-shadow {{
    position: absolute;
    left: 14%;
    bottom: -2%;
    width: 72%;
    height: 10%;
    border-radius: 50%;
    background: rgba(8, 16, 48, 0.42);
    filter: blur(12px);
    z-index: 1;
  }}
  .mwg-logo {{
    position: absolute;
    left: 50%;
    top: 11.2%;
    width: 26%;
    height: auto;
    transform: translate(-50%, -50%);
    z-index: 10;
    pointer-events: none;
    filter: drop-shadow(0 2px 10px rgba(255, 206, 40, 0.28));
  }}
  .text-block {{
    position: absolute;
    left: 0;
    right: 0;
    top: 0;
    bottom: 0;
    z-index: 10;
    pointer-events: none;
    text-align: center;
    color: #ffffff;
    font-family: 'DancingScript', cursive;
  }}
  .text-line {{
    position: absolute;
    left: 50%;
    transform: translateX(-50%);
    width: max-content;
    white-space: nowrap;
    line-height: 1.15;
    text-shadow:
      0 0 10px rgba(235, 220, 255, 0.85),
      0 0 22px rgba(220, 198, 255, 0.55);
  }}
  .line-title {{
    top: 19.0%;
    font-weight: 700;
    font-size: {title_px}px;
  }}
  .line-sub1 {{
    top: 30.2%;
    font-weight: 600;
    font-size: {sub1_px}px;
  }}
  .line-sub2 {{
    top: 36.2%;
    font-weight: 600;
    font-size: {sub2_px}px;
  }}
</style>
</head>
<body>
  <div class="stage">
    {"".join(static_elements)}
    <div id="stars-layer" class="stars-layer"></div>
    {cart_html}
    <img class="mwg-logo" src="{icon_uris["mwg_logo.png"]}" alt="MWG" />
    <div class="text-block">
      <div class="text-line line-title">{title_esc}</div>
      <div class="text-line line-sub1">{sub1_esc}</div>
      <div class="text-line line-sub2">{sub2_esc}</div>
    </div>
  </div>
<script>
  const STARS = {stars_json};
  const STAGE_W = {width};
  const STAGE_H = {height};
  const Y_MIN = 0.02;
  const Y_MAX = 0.86;
  const SPAN = Y_MAX - Y_MIN;

  const layer = document.getElementById('stars-layer');
  const starNodes = STARS.map((s) => {{
    const img = document.createElement('img');
    img.className = 'rising-star';
    img.src = s.src;
    img.style.width = (s.w * 100).toFixed(3) + '%';
    layer.appendChild(img);
    return {{ spec: s, el: img }};
  }});

  // Auto-fit text lines so custom Vietnamese strings never overflow 84% width
  function fitTextLines() {{
    const maxW = STAGE_W * 0.84;
    document.querySelectorAll('.text-line').forEach((el) => {{
      let size = parseFloat(getComputedStyle(el).fontSize);
      while (el.getBoundingClientRect().width > maxW && size > 14) {{
        size -= 2;
        el.style.fontSize = size + 'px';
      }}
    }});
  }}
  window.fitTextLines = fitTextLines;

  window.setAnimationProgress = function(progress) {{
    const p = ((progress % 1) + 1) % 1;
    const droplets = document.querySelector('.droplets');
    if (droplets) {{
      const wave = Math.sin(p * Math.PI * 3);
      const pulse = 1 + 0.08 * wave;
      const rot = 4.0 * wave;
      const burst = 2.0 * wave;
      droplets.style.transform =
        `translate(calc(-50% + ${{burst.toFixed(2)}}px), ` +
        `calc(-50% - ${{burst.toFixed(2)}}px)) ` +
        `rotate(${{rot.toFixed(2)}}deg) scale(${{pulse.toFixed(4)}})`;
    }}
    for (const {{ spec, el }} of starNodes) {{
      // Seamless upward wrap: at p=0 and p=1, y returns to exact spec.cy
      const rel = (((spec.cy - Y_MIN) - p * SPAN) % SPAN + SPAN) % SPAN;
      const y = Y_MIN + rel;
      const swayX =
        spec.cx + spec.sway * Math.sin((p + spec.phase) * Math.PI * 2);

      // Smooth fade-in from bottom edge and fade-out near top edge
      let edgeAlpha = 1.0;
      if (y > 0.74) {{
        edgeAlpha = Math.max(0, (Y_MAX - y) / (Y_MAX - 0.74));
      }} else if (y < 0.14) {{
        edgeAlpha = Math.max(0, (y - Y_MIN) / (0.14 - Y_MIN));
      }}
      const twinkle = 0.76 + 0.24 * Math.sin((p + spec.phase) * Math.PI * 2);
      const scale = 0.90 + 0.14 * Math.sin((p + spec.phase) * Math.PI * 2);

      el.style.left = (swayX * 100).toFixed(3) + '%';
      el.style.top = (y * 100).toFixed(3) + '%';
      el.style.opacity = (edgeAlpha * twinkle).toFixed(4);
      el.style.transform =
        `translate(-50%, -50%) scale(${{scale.toFixed(4)}})`;
    }}
  }};

  window.setAnimationProgress(0);
</script>
</body>
</html>
"""


def _parse_counter_spec(
    raw: str,
    *,
    start_p: float,
    end_p: float,
) -> dict[str, object]:
    """Parse a formatted integer string into JS count-up animation config."""
    text = raw.strip()
    digits = text.replace(".", "").replace(",", "")
    if digits.isdigit():
        sep = "." if "." in text else ("," if "," in text else "")
        target: int | None = int(digits)
    else:
        sep = ""
        target = None
    return {
        "target": target,
        "separator": sep,
        "finalText": text,
        "startP": start_p,
        "endP": end_p,
    }


def build_summary_html(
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
    total_savings: str = "20000",
    include_stars: bool = True,
) -> str:
    """Build Slide 2 (annual spending summary & brand ecosystem) HTML scene."""
    bg_uri = _file_data_uri(background_path, "image/png")
    bold_font_uri = _file_data_uri(title_font_path, "font/ttf")
    semi_font_uri = _file_data_uri(subtitle_font_path, "font/ttf")
    gold_star_uri = _file_data_uri(
        icons_dir / "star_4point_yellow.png", "image/png",
    )

    star_icon_names = {item[0] for item in RISING_STAR_SPECS}
    icon_uris = {
        name: _file_data_uri(icons_dir / name, "image/png")
        for name in sorted(star_icon_names)
    }

    star_items = []
    if include_stars:
        # Subtle subset of rising stars so text & brand badges stay crisp
        for idx, (name, cx, cy, w_ratio, phase, sway) in enumerate(
            RISING_STAR_SPECS[::2]
        ):
            star_items.append({
                "id": f"sstar-{idx}",
                "src": icon_uris[name],
                "cx": cx,
                "cy": cy,
                "w": w_ratio * 0.78,
                "phase": phase,
                "sway": sway,
            })

    brand_items = []
    for idx, (fname, cx, cy, w_ratio, phase) in enumerate(
        SUMMARY_BRAND_LAYOUT
    ):
        brand_items.append({
            "id": f"brand-{idx}",
            "src": _file_data_uri(brands_dir / fname, "image/png"),
            "cx": cx,
            "cy": cy,
            "w": w_ratio,
            "phase": phase,
        })

    year_esc = html_lib.escape(year.strip())
    tx_esc = html_lib.escape(transaction_count.strip())
    spend_esc = html_lib.escape(total_spend.strip())
    save_esc = html_lib.escape(total_savings.strip())

    months_html = "".join(f"<span>{m:02d}</span>" for m in range(1, 13))
    month_px = round(width * 0.022)
    cal_year_px = round(width * 0.115)
    tx_text_px = round(width * 0.072)
    tx_num_px = round(width * 0.112)
    label_px = round(width * 0.076)
    spend_px = round(width * 0.124)
    savings_px = round(width * 0.116)
    stars_json = json.dumps(star_items)
    brands_json = json.dumps(brand_items)
    spend_counter_json = json.dumps(
        _parse_counter_spec(total_spend, start_p=0.0, end_p=0.80)
    )
    save_counter_json = json.dumps(
        _parse_counter_spec(total_savings, start_p=0.08, end_p=0.84)
    )

    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8" />
<style>
  @font-face {{
    font-family: 'DancingScript';
    src: url('{bold_font_uri}') format('truetype');
    font-weight: 700;
    font-style: normal;
  }}
  @font-face {{
    font-family: 'DancingScript';
    src: url('{semi_font_uri}') format('truetype');
    font-weight: 600;
    font-style: normal;
  }}
  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }}
  html, body {{
    width: {width}px;
    height: {height}px;
    overflow: hidden;
    background: #0c1b4d;
  }}
  .stage {{
    position: relative;
    width: {width}px;
    height: {height}px;
    overflow: hidden;
    background-image: url('{bg_uri}');
    background-size: 100% 100%;
    background-repeat: no-repeat;
  }}
  .stars-layer {{
    position: absolute;
    inset: 0;
    z-index: 2;
    pointer-events: none;
  }}
  .rising-star {{
    position: absolute;
    transform: translate(-50%, -50%);
    will-change: transform, opacity, top, left;
  }}
  .calendar-wrap {{
    position: absolute;
    left: 50%;
    top: 5.4%;
    width: 55%;
    transform: translateX(-50%);
    z-index: 6;
  }}
  .cal-pin {{
    position: absolute;
    top: -{round(height * 0.011)}px;
    width: {round(width * 0.017)}px;
    height: {round(height * 0.022)}px;
    border-radius: 999px;
    background: linear-gradient(180deg, #fff2b2 0%, #f1c95a 60%, #d49f2c 100%);
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.35);
    z-index: 8;
  }}
  .cal-pin-left {{ left: 29.5%; }}
  .cal-pin-right {{ left: 68.5%; }}
  .calendar-box {{
    position: relative;
    border: {max(2, round(width * 0.0045))}px solid #f2cf66;
    border-radius: {round(width * 0.028)}px;
    background: rgba(8, 22, 72, 0.22);
    box-shadow: 0 0 14px rgba(242, 207, 102, 0.25);
    overflow: visible;
  }}
  .cal-months {{
    display: flex;
    justify-content: space-between;
    padding: {round(height * 0.006)}px {round(width * 0.026)}px;
    border-bottom: {max(1, round(width * 0.003))}px solid #f2cf66;
    color: rgba(255, 255, 255, 0.92);
    font-family: 'Georgia', 'Times New Roman', serif;
    font-size: {month_px}px;
    letter-spacing: 0.5px;
  }}
  .cal-year {{
    text-align: center;
    padding: {round(height * 0.002)}px 0 {round(height * 0.007)}px;
    color: #ffffff;
    font-family: 'Georgia', 'Times New Roman', serif;
    font-style: italic;
    font-weight: 700;
    font-size: {cal_year_px}px;
    line-height: 1.05;
    letter-spacing: 2px;
    text-shadow: 0 0 14px rgba(235, 225, 255, 0.6);
  }}
  .cal-sparkle {{
    position: absolute;
    right: -{round(width * 0.024)}px;
    bottom: -{round(width * 0.024)}px;
    width: {round(width * 0.056)}px;
    height: auto;
    z-index: 9;
    filter: drop-shadow(0 0 8px rgba(255, 232, 120, 0.85));
  }}
  .text-line {{
    position: absolute;
    left: 50%;
    transform: translateX(-50%);
    width: max-content;
    white-space: nowrap;
    z-index: 8;
    color: #ffffff;
    font-family: 'DancingScript', cursive;
    text-align: center;
    line-height: 1.15;
    text-shadow:
      0 0 10px rgba(235, 225, 255, 0.78),
      0 0 22px rgba(190, 210, 255, 0.45);
  }}
  .line-tx {{
    top: 17.6%;
    font-weight: 600;
    font-size: {tx_text_px}px;
  }}
  .tx-num {{
    display: inline-block;
    margin: 0 {round(width * 0.015)}px;
    font-weight: 700;
    font-size: {tx_num_px}px;
    vertical-align: baseline;
  }}
  .line-spend-label {{
    top: 25.4%;
    font-weight: 600;
    font-size: {label_px}px;
  }}
  .line-spend-val {{
    top: 30.8%;
    font-weight: 700;
    font-size: {spend_px}px;
    color: #e6f64b;
    letter-spacing: 1px;
    text-shadow:
      0 0 12px rgba(230, 246, 75, 0.75),
      0 0 26px rgba(210, 235, 50, 0.40);
  }}
  .brands-layer {{
    position: absolute;
    inset: 0;
    z-index: 7;
    pointer-events: none;
  }}
  .brand-pill {{
    position: absolute;
    transform: translate(-50%, -50%);
    height: auto;
    border-radius: {round(width * 0.016)}px;
    filter: drop-shadow(0 6px 14px rgba(4, 12, 42, 0.50));
    will-change: transform;
  }}
  .line-save-label {{
    top: 72.2%;
    font-weight: 600;
    font-size: {label_px}px;
  }}
  .line-save-val {{
    top: 78.0%;
    font-weight: 700;
    font-size: {savings_px}px;
    letter-spacing: 2px;
  }}
</style>
</head>
<body>
  <div class="stage">
    <div id="stars-layer" class="stars-layer"></div>
    <div class="calendar-wrap">
      <div class="cal-pin cal-pin-left"></div>
      <div class="cal-pin cal-pin-right"></div>
      <div class="calendar-box">
        <div class="cal-months">{months_html}</div>
        <div class="cal-year">{year_esc}</div>
        <img id="cal-sparkle" class="cal-sparkle" src="{gold_star_uri}"
             alt="" />
      </div>
    </div>
    <div class="text-line line-tx">
      Bạn đã có <span class="tx-num">{tx_esc}</span> giao dịch
    </div>
    <div class="text-line line-spend-label">Tổng số tiền chi tiêu</div>
    <div id="spend-val" class="text-line line-spend-val">{spend_esc}</div>
    <div id="brands-layer" class="brands-layer"></div>
    <div class="text-line line-save-label">Tiết kiệm số tiền lên tới</div>
    <div id="save-val" class="text-line line-save-val">{save_esc}</div>
  </div>
<script>
  const STARS = {stars_json};
  const BRANDS = {brands_json};
  const SPEND_COUNTER = {spend_counter_json};
  const SAVE_COUNTER = {save_counter_json};
  const STAGE_W = {width};
  const Y_MIN = 0.02;
  const Y_MAX = 0.88;
  const SPAN = Y_MAX - Y_MIN;

  const spendEl = document.getElementById('spend-val');
  const saveEl = document.getElementById('save-val');

  function formatGrouped(num, sep) {{
    const s = String(Math.max(0, Math.round(num)));
    if (!sep) return s;
    return s.replace(/\\B(?=(\\d{{3}})+(?!\\d))/g, sep);
  }}

  function updateCounter(el, spec, p) {{
    if (!el || spec.target === null) return;
    if (p <= spec.startP) {{
      el.textContent = '0';
      el.style.transform = 'translateX(-50%) scale(1)';
      return;
    }}
    if (p < spec.endP) {{
      const t = (p - spec.startP) / (spec.endP - spec.startP);
      const eased = 1 - Math.pow(1 - t, 2.2);
      const val = Math.min(spec.target, Math.round(spec.target * eased));
      el.textContent = formatGrouped(val, spec.separator);
      el.style.transform = 'translateX(-50%) scale(1)';
      return;
    }}
    el.textContent = spec.finalText;
    const popSpan = 0.10;
    const popT = (p - spec.endP) / popSpan;
    const scale = popT < 1 ? 1 + 0.055 * Math.sin(popT * Math.PI) : 1;
    el.style.transform = `translateX(-50%) scale(${{scale.toFixed(4)}})`;
  }}

  const starsLayer = document.getElementById('stars-layer');
  const starNodes = STARS.map((s) => {{
    const img = document.createElement('img');
    img.className = 'rising-star';
    img.src = s.src;
    img.style.width = (s.w * 100).toFixed(3) + '%';
    starsLayer.appendChild(img);
    return {{ spec: s, el: img }};
  }});

  const brandsLayer = document.getElementById('brands-layer');
  const brandNodes = BRANDS.map((b) => {{
    const img = document.createElement('img');
    img.className = 'brand-pill';
    img.src = b.src;
    img.style.left = (b.cx * 100).toFixed(3) + '%';
    img.style.top = (b.cy * 100).toFixed(3) + '%';
    img.style.width = (b.w * 100).toFixed(3) + '%';
    brandsLayer.appendChild(img);
    return {{ spec: b, el: img }};
  }});

  function fitTextLines() {{
    if (spendEl) spendEl.textContent = SPEND_COUNTER.finalText;
    if (saveEl) saveEl.textContent = SAVE_COUNTER.finalText;
    const maxW = STAGE_W * 0.88;
    document.querySelectorAll('.text-line').forEach((el) => {{
      let size = parseFloat(getComputedStyle(el).fontSize);
      while (el.getBoundingClientRect().width > maxW && size > 14) {{
        size -= 2;
        el.style.fontSize = size + 'px';
      }}
    }});
  }}
  window.fitTextLines = fitTextLines;

  window.setAnimationProgress = function(progress) {{
    const p = Math.min(1, Math.max(0, progress));
    updateCounter(spendEl, SPEND_COUNTER, p);
    updateCounter(saveEl, SAVE_COUNTER, p);
    const sparkle = document.getElementById('cal-sparkle');
    if (sparkle) {{
      const w = Math.sin(p * Math.PI * 4);
      sparkle.style.transform =
        `scale(${{(0.92 + 0.16 * w).toFixed(4)}}) ` +
        `rotate(${{(12 * w).toFixed(2)}}deg)`;
    }}
    for (const {{ spec, el }} of brandNodes) {{
      const dy = 4.5 * Math.sin((p + spec.phase) * Math.PI * 2);
      el.style.transform =
        `translate(-50%, calc(-50% + ${{dy.toFixed(2)}}px))`;
    }}
    for (const {{ spec, el }} of starNodes) {{
      const rel = (((spec.cy - Y_MIN) - p * SPAN) % SPAN + SPAN) % SPAN;
      const y = Y_MIN + rel;
      const swayX =
        spec.cx + spec.sway * Math.sin((p + spec.phase) * Math.PI * 2);
      let edgeAlpha = 1.0;
      if (y > 0.76) {{
        edgeAlpha = Math.max(0, (Y_MAX - y) / (Y_MAX - 0.76));
      }} else if (y < 0.14) {{
        edgeAlpha = Math.max(0, (y - Y_MIN) / (0.14 - Y_MIN));
      }}
      const twinkle = 0.65 + 0.25 * Math.sin((p + spec.phase) * Math.PI * 2);
      el.style.left = (swayX * 100).toFixed(3) + '%';
      el.style.top = (y * 100).toFixed(3) + '%';
      el.style.opacity = (edgeAlpha * twinkle * 0.65).toFixed(4);
    }}
  }};

  window.setAnimationProgress(0);
</script>
</body>
</html>
"""


def build_outro_html(
    *,
    width: int,
    height: int,
    background_path: Path,
    icons_dir: Path,
    title_font_path: Path,
    subtitle_font_path: Path,
    title_line1: str = "Chúc mừng năm mới",
    year: str = "2027",
    thanks_line1: str = "Cảm ơn bạn đã đồng",
    thanks_line2: str = "hành cùng MWG",
    footer_line1: str = "Cùng MWG tạo ra những trải nghiệm",
    footer_line2: str = "mua sắm đáng nhớ nhé !",
    include_stars: bool = True,
) -> str:
    """Build Slide 5 (image_5) HTML scene for WebP/GIF fallback rendering."""
    bg_uri = _file_data_uri(background_path, "image/png")
    logo_uri = _file_data_uri(icons_dir / "mwg_logo.png", "image/png")
    hero_uri = _file_data_uri(icons_dir / "tet_goat.png", "image/png")
    bold_font_uri = _file_data_uri(title_font_path, "font/ttf")
    semi_font_uri = _file_data_uri(subtitle_font_path, "font/ttf")

    star_icon_names = {item[0] for item in RISING_STAR_SPECS}
    icon_uris = {
        name: _file_data_uri(icons_dir / name, "image/png")
        for name in sorted(star_icon_names)
    }
    star_items = []
    if include_stars:
        for idx, (name, cx, cy, w_ratio, phase, sway) in enumerate(
            RISING_STAR_SPECS[::2]
        ):
            star_items.append({
                "id": f"ostar-{idx}",
                "src": icon_uris[name],
                "cx": cx,
                "cy": cy,
                "w": w_ratio * 0.80,
                "phase": phase,
                "sway": sway,
            })

    red_px = round(width * 0.118)
    thanks_px = round(width * 0.108)
    footer_px = round(width * 0.056)
    stars_json = json.dumps(star_items)

    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8" />
<style>
  @font-face {{
    font-family: 'DancingScript';
    src: url('{bold_font_uri}') format('truetype');
    font-weight: 700;
  }}
  @font-face {{
    font-family: 'DancingScript';
    src: url('{semi_font_uri}') format('truetype');
    font-weight: 600;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: {width}px; height: {height}px;
    overflow: hidden; background: #0c1b4d;
  }}
  .stage {{
    position: relative; width: {width}px; height: {height}px;
    background-image: url('{bg_uri}');
    background-size: 100% 100%; background-repeat: no-repeat;
  }}
  .stars-layer {{ position: absolute; inset: 0; z-index: 2; }}
  .rising-star {{ position: absolute; transform: translate(-50%, -50%); }}
  .mwg-logo {{
    position: absolute; left: 50%; top: 9.5%; width: 27%;
    transform: translate(-50%, -50%); z-index: 8;
  }}
  .hero-img {{
    position: absolute; left: 50%; top: 65.5%; width: 84%;
    transform: translate(-50%, -50%); z-index: 7;
    filter: drop-shadow(0 10px 14px rgba(4, 12, 42, 0.45));
  }}
  .text-line {{
    position: absolute; left: 50%; transform: translateX(-50%);
    width: max-content; white-space: nowrap; z-index: 9;
    font-family: 'DancingScript', cursive; text-align: center;
  }}
  .red {{
    color: #FFD500; font-weight: 700; font-size: {red_px}px;
    text-shadow: 0 0 10px rgba(255, 184, 0, 0.55);
  }}
  .white {{
    color: #ffffff; font-weight: 700; font-size: {thanks_px}px;
    text-shadow: 0 0 10px rgba(235, 225, 255, 0.78);
  }}
  .footer {{
    color: #FFD500; font-weight: 600; font-size: {footer_px}px;
    text-shadow: 0 0 8px rgba(255, 184, 0, 0.65);
  }}
</style>
</head>
<body>
  <div class="stage">
    <div id="stars-layer" class="stars-layer"></div>
    <img class="mwg-logo" src="{logo_uri}" alt="MWG" />
    <div class="text-line red" style="top:14.5%">
      {html_lib.escape(title_line1.strip())}
    </div>
    <div class="text-line red" style="top:22.8%">
      {html_lib.escape(year.strip())}
    </div>
    <div class="text-line white" style="top:30.5%">
      {html_lib.escape(thanks_line1.strip())}
    </div>
    <div class="text-line white" style="top:38.2%">
      {html_lib.escape(thanks_line2.strip())}
    </div>
    <img id="hero" class="hero-img" src="{hero_uri}" alt="" />
    <div class="text-line footer" style="top:88.5%">
      {html_lib.escape(footer_line1.strip())}
    </div>
    <div class="text-line footer" style="top:92.5%">
      {html_lib.escape(footer_line2.strip())}
    </div>
  </div>
<script>
  const STARS = {stars_json};
  const STAGE_W = {width};
  const Y_MIN = 0.02, Y_MAX = 0.88, SPAN = Y_MAX - Y_MIN;
  const layer = document.getElementById('stars-layer');
  const nodes = STARS.map((s) => {{
    const img = document.createElement('img');
    img.className = 'rising-star';
    img.src = s.src;
    img.style.width = (s.w * 100).toFixed(3) + '%';
    layer.appendChild(img);
    return {{ spec: s, el: img }};
  }});
  window.fitTextLines = function() {{
    const maxW = STAGE_W * 0.88;
    document.querySelectorAll('.text-line').forEach((el) => {{
      let size = parseFloat(getComputedStyle(el).fontSize);
      while (el.getBoundingClientRect().width > maxW && size > 14) {{
        size -= 2; el.style.fontSize = size + 'px';
      }}
    }});
  }};
  window.setAnimationProgress = function(progress) {{
    const p = ((progress % 1) + 1) % 1;
    const hero = document.getElementById('hero');
    if (hero) {{
      const dy = 4.5 * Math.sin(p * Math.PI * 2);
      hero.style.transform =
        `translate(-50%, calc(-50% + ${{dy.toFixed(2)}}px))`;
    }}
    for (const {{ spec, el }} of nodes) {{
      const rel = (((spec.cy - Y_MIN) - p * SPAN) % SPAN + SPAN) % SPAN;
      const y = Y_MIN + rel;
      const x = spec.cx + spec.sway * Math.sin((p + spec.phase) * Math.PI * 2);
      let a = 1.0;
      if (y > 0.76) a = Math.max(0, (Y_MAX - y) / (Y_MAX - 0.76));
      else if (y < 0.14) a = Math.max(0, (y - Y_MIN) / (0.14 - Y_MIN));
      el.style.left = (x * 100).toFixed(3) + '%';
      el.style.top = (y * 100).toFixed(3) + '%';
      el.style.opacity = (a * 0.65).toFixed(4);
    }}
  }};
  window.setAnimationProgress(0);
</script>
</body>
</html>
"""


def build_products_html(
    *,
    width: int,
    height: int,
    background_path: Path,
    icons_dir: Path,
    title_font_path: Path,
    subtitle_font_path: Path,
    title_line1: str = "Cùng nhìn lại các sản",
    title_line2: str = "phẩm tiêu biểu",
    title_line3: str = "bạn đã mua",
    include_stars: bool = True,
) -> str:
    """Build Slide 3 (image_3) HTML scene for WebP/GIF fallback rendering."""
    bg_uri = _file_data_uri(background_path, "image/png")
    logo_uri = _file_data_uri(icons_dir / "mwg_logo.png", "image/png")
    bold_font_uri = _file_data_uri(title_font_path, "font/ttf")
    semi_font_uri = _file_data_uri(subtitle_font_path, "font/ttf")

    star_icon_names = {item[0] for item in RISING_STAR_SPECS}
    icon_uris = {
        name: _file_data_uri(icons_dir / name, "image/png")
        for name in sorted(star_icon_names)
    }
    star_items = []
    if include_stars:
        for idx, (name, cx, cy, w_ratio, phase, sway) in enumerate(
            RISING_STAR_SPECS[::2]
        ):
            star_items.append({
                "id": f"pstar-{idx}",
                "src": icon_uris[name],
                "cx": cx,
                "cy": cy,
                "w": w_ratio * 0.80,
                "phase": phase,
                "sway": sway,
            })

    title_px = round(width * 0.104)
    stars_json = json.dumps(star_items)

    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8" />
<style>
  @font-face {{
    font-family: 'DancingScript';
    src: url('{bold_font_uri}') format('truetype');
    font-weight: 700;
  }}
  @font-face {{
    font-family: 'DancingScript';
    src: url('{semi_font_uri}') format('truetype');
    font-weight: 600;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: {width}px; height: {height}px;
    overflow: hidden; background: #0c1b4d;
  }}
  .stage {{
    position: relative; width: {width}px; height: {height}px;
    background-image: url('{bg_uri}');
    background-size: 100% 100%; background-repeat: no-repeat;
  }}
  .stars-layer {{ position: absolute; inset: 0; z-index: 2; }}
  .rising-star {{ position: absolute; transform: translate(-50%, -50%); }}
  .mwg-logo {{
    position: absolute; left: 50%; top: 8.8%; width: 27%;
    transform: translate(-50%, -50%); z-index: 8;
  }}
  .text-line {{
    position: absolute; left: 50%; transform: translateX(-50%);
    width: max-content; white-space: nowrap; z-index: 9;
    font-family: 'DancingScript', cursive; text-align: center;
    color: #ffffff; font-weight: 700; font-size: {title_px}px;
    text-shadow: 0 0 10px rgba(235, 225, 255, 0.80);
  }}
</style>
</head>
<body>
  <div class="stage">
    <div id="stars-layer" class="stars-layer"></div>
    <img class="mwg-logo" src="{logo_uri}" alt="MWG" />
    <div class="text-line" style="top:13.5%">
      {html_lib.escape(title_line1.strip())}
    </div>
    <div class="text-line" style="top:20.5%">
      {html_lib.escape(title_line2.strip())}
    </div>
    <div class="text-line" style="top:27.5%">
      {html_lib.escape(title_line3.strip())}
    </div>
  </div>
<script>
  const STARS = {stars_json};
  const STAGE_W = {width};
  const Y_MIN = 0.02, Y_MAX = 0.88, SPAN = Y_MAX - Y_MIN;
  const layer = document.getElementById('stars-layer');
  const nodes = STARS.map((s) => {{
    const img = document.createElement('img');
    img.className = 'rising-star';
    img.src = s.src;
    img.style.width = (s.w * 100).toFixed(3) + '%';
    layer.appendChild(img);
    return {{ spec: s, el: img }};
  }});
  window.fitTextLines = function() {{
    const maxW = STAGE_W * 0.90;
    document.querySelectorAll('.text-line').forEach((el) => {{
      let size = parseFloat(getComputedStyle(el).fontSize);
      while (el.getBoundingClientRect().width > maxW && size > 14) {{
        size -= 2; el.style.fontSize = size + 'px';
      }}
    }});
  }};
  window.setAnimationProgress = function(progress) {{
    const p = ((progress % 1) + 1) % 1;
    for (const {{ spec, el }} of nodes) {{
      const rel = (((spec.cy - Y_MIN) - p * SPAN) % SPAN + SPAN) % SPAN;
      const y = Y_MIN + rel;
      const x = spec.cx + spec.sway * Math.sin((p + spec.phase) * Math.PI * 2);
      let a = 1.0;
      if (y > 0.76) a = Math.max(0, (Y_MAX - y) / (Y_MAX - 0.76));
      else if (y < 0.14) a = Math.max(0, (y - Y_MIN) / (0.14 - Y_MIN));
      el.style.left = (x * 100).toFixed(3) + '%';
      el.style.top = (y * 100).toFixed(3) + '%';
      el.style.opacity = (a * 0.65).toFixed(4);
    }}
  }};
  window.setAnimationProgress(0);
</script>
</body>
</html>
"""


def build_top_brand_html(
    *,
    width: int,
    height: int,
    background_path: Path,
    icons_dir: Path,
    brands_dir: Path | None = None,
    title_font_path: Path,
    subtitle_font_path: Path,
    brand_filename: str = "store_dienmayxanh.png",
    visit_count: int = 12,
    title_line1: str = "Địa điểm được bạn ghé",
    title_line2: str = "thăm nhiều nhất",
    include_stars: bool = True,
) -> str:
    """Build Slide 4 (image_4) HTML scene for WebP/GIF fallback rendering."""
    del brands_dir
    bg_uri = _file_data_uri(background_path, "image/png")
    logo_uri = _file_data_uri(icons_dir / "mwg_logo.png", "image/png")
    brand_uri = _file_data_uri(icons_dir / brand_filename, "image/png")
    bold_font_uri = _file_data_uri(title_font_path, "font/ttf")
    semi_font_uri = _file_data_uri(subtitle_font_path, "font/ttf")

    star_icon_names = {item[0] for item in RISING_STAR_SPECS}
    icon_uris = {
        name: _file_data_uri(icons_dir / name, "image/png")
        for name in sorted(star_icon_names)
    }
    star_items = []
    if include_stars:
        for idx, (name, cx, cy, w_ratio, phase, sway) in enumerate(
            RISING_STAR_SPECS[::2]
        ):
            star_items.append({
                "id": f"tbstar-{idx}",
                "src": icon_uris[name],
                "cx": cx,
                "cy": cy,
                "w": w_ratio * 0.80,
                "phase": phase,
                "sway": sway,
            })

    title_px = round(width * 0.106)
    num_px = round(width * 0.145)
    lbl_px = round(width * 0.082)
    stars_json = json.dumps(star_items)
    visit_html = ""
    if visit_count > 0:
        visit_html = (
            f'<div id="visit-val" class="text-line num" style="top:72.8%">'
            f"{visit_count}</div>"
            '<div class="text-line lbl" style="top:81.8%">lần ghé thăm</div>'
        )

    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8" />
<style>
  @font-face {{
    font-family: 'DancingScript';
    src: url('{bold_font_uri}') format('truetype');
    font-weight: 700;
  }}
  @font-face {{
    font-family: 'DancingScript';
    src: url('{semi_font_uri}') format('truetype');
    font-weight: 600;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: {width}px; height: {height}px;
    overflow: hidden; background: #0c1b4d;
  }}
  .stage {{
    position: relative; width: {width}px; height: {height}px;
    background-image: url('{bg_uri}');
    background-size: 100% 100%; background-repeat: no-repeat;
  }}
  .stars-layer {{ position: absolute; inset: 0; z-index: 2; }}
  .rising-star {{ position: absolute; transform: translate(-50%, -50%); }}
  .mwg-logo {{
    position: absolute; left: 50%; top: 9.5%; width: 27%;
    transform: translate(-50%, -50%); z-index: 8;
  }}
  .brand-card {{
    position: absolute; left: 50%; top: 51.5%; width: 84%;
    transform: translate(-50%, -50%); z-index: 8;
    filter: drop-shadow(0 14px 16px rgba(4, 12, 42, 0.52));
  }}
  .text-line {{
    position: absolute; left: 50%; transform: translateX(-50%);
    width: max-content; white-space: nowrap; z-index: 9;
    font-family: 'DancingScript', cursive; text-align: center;
    color: #ffffff;
    text-shadow: 0 0 10px rgba(235, 225, 255, 0.78);
  }}
  .title {{ font-weight: 700; font-size: {title_px}px; }}
  .num {{
    color: #e6f64b; font-weight: 700; font-size: {num_px}px;
    text-shadow: 0 0 12px rgba(230, 246, 75, 0.75);
  }}
  .lbl {{ font-weight: 600; font-size: {lbl_px}px; }}
</style>
</head>
<body>
  <div class="stage">
    <div id="stars-layer" class="stars-layer"></div>
    <img class="mwg-logo" src="{logo_uri}" alt="MWG" />
    <div class="text-line title" style="top:14.5%">
      {html_lib.escape(title_line1.strip())}
    </div>
    <div class="text-line title" style="top:22.2%">
      {html_lib.escape(title_line2.strip())}
    </div>
    <img id="brand-card" class="brand-card" src="{brand_uri}" alt="" />
    {visit_html}
  </div>
<script>
  const STARS = {stars_json};
  const STAGE_W = {width};
  const Y_MIN = 0.02, Y_MAX = 0.88, SPAN = Y_MAX - Y_MIN;
  const layer = document.getElementById('stars-layer');
  const nodes = STARS.map((s) => {{
    const img = document.createElement('img');
    img.className = 'rising-star';
    img.src = s.src;
    img.style.width = (s.w * 100).toFixed(3) + '%';
    layer.appendChild(img);
    return {{ spec: s, el: img }};
  }});
  window.fitTextLines = function() {{
    const maxW = STAGE_W * 0.90;
    document.querySelectorAll('.text-line').forEach((el) => {{
      let size = parseFloat(getComputedStyle(el).fontSize);
      while (el.getBoundingClientRect().width > maxW && size > 14) {{
        size -= 2; el.style.fontSize = size + 'px';
      }}
    }});
  }};
  window.setAnimationProgress = function(progress) {{
    const p = Math.min(1, Math.max(0, progress));
    const visitEl = document.getElementById('visit-val');
    if (visitEl && {visit_count} > 0) {{
      if (p < 0.78) {{
        const t = p / 0.78;
        const eased = 1 - Math.pow(1 - t, 1.8);
        visitEl.textContent = String(
          Math.min({visit_count}, Math.round({visit_count} * eased))
        );
      }} else {{
        visitEl.textContent = '{visit_count}';
      }}
    }}
    const card = document.getElementById('brand-card');
    if (card) {{
      const dy = 6.0 * Math.sin(p * Math.PI * 2);
      card.style.transform =
        `translate(-50%, calc(-50% + ${{dy.toFixed(2)}}px))`;
    }}
    for (const {{ spec, el }} of nodes) {{
      const rel = (((spec.cy - Y_MIN) - p * SPAN) % SPAN + SPAN) % SPAN;
      const y = Y_MIN + rel;
      const x = spec.cx + spec.sway * Math.sin((p + spec.phase) * Math.PI * 2);
      let a = 1.0;
      if (y > 0.76) a = Math.max(0, (Y_MAX - y) / (Y_MAX - 0.76));
      else if (y < 0.14) a = Math.max(0, (y - Y_MIN) / (0.14 - Y_MIN));
      el.style.left = (x * 100).toFixed(3) + '%';
      el.style.top = (y * 100).toFixed(3) + '%';
      el.style.opacity = (a * 0.65).toFixed(4);
    }}
  }};
  window.setAnimationProgress(0);
</script>
</body>
</html>
"""


def encode_animated_frames(
    frames: list[Image.Image],
    *,
    output_format: OutputFormat = "webp",
    duration_ms: int = 80,
    loop: int = 0,
) -> tuple[bytes, str]:
    """Encode PIL frames into an animated WebP or GIF (loop=1 plays once)."""
    if not frames:
        raise ValueError("Cannot encode animation without frames")
    buffer = io.BytesIO()
    if output_format == "gif":
        palette_frames = [
            frame.convert("RGB").convert(
                "P", palette=Image.Palette.ADAPTIVE, colors=256,
            )
            for frame in frames
        ]
        gif_kwargs: dict[str, object] = {
            "format": "GIF",
            "save_all": True,
            "append_images": palette_frames[1:],
            "duration": duration_ms,
            "optimize": True,
        }
        if loop != 1:
            gif_kwargs["loop"] = loop
        palette_frames[0].save(buffer, **gif_kwargs)
        return buffer.getvalue(), "image/gif"

    rgb_frames = [frame.convert("RGB") for frame in frames]
    rgb_frames[0].save(
        buffer,
        format="WEBP",
        save_all=True,
        append_images=rgb_frames[1:],
        duration=duration_ms,
        loop=loop,
        quality=95,
        method=4,
    )
    return buffer.getvalue(), "image/webp"


class PlaywrightIntroRenderer:
    """Keep a warm headless Chromium instance on a dedicated worker thread."""

    def __init__(self) -> None:
        self._executor = ThreadPoolExecutor(
            max_workers=1, thread_name_prefix="playwright-intro",
        )
        self._playwright: Playwright | None = None
        self._browser: Browser | None = None

    def _ensure_browser(self) -> Browser:
        if self._browser is None or not self._browser.is_connected():
            if self._playwright is None:
                self._playwright = sync_playwright().start()
            self._browser = self._playwright.chromium.launch(
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                ],
            )
        return self._browser

    def _render_on_worker(
        self,
        html_content: str,
        *,
        width: int,
        height: int,
        frame_count: int,
        duration_ms: int,
        output_format: OutputFormat,
        loop: int = 0,
    ) -> tuple[bytes, str]:
        browser = self._ensure_browser()
        context = browser.new_context(
            viewport={"width": width, "height": height},
            device_scale_factor=1,
        )
        try:
            page = context.new_page()
            page.set_content(html_content, wait_until="load")
            page.evaluate(
                "() => document.fonts.ready.then(() => {"
                "  if (window.fitTextLines) window.fitTextLines();"
                "})"
            )
            frames: list[Image.Image] = []
            denom = max(1, frame_count - 1) if loop == 1 else frame_count
            for idx in range(frame_count):
                progress = idx / denom
                page.evaluate(
                    "(p) => window.setAnimationProgress(p)", progress,
                )
                png_bytes = page.screenshot(type="png")
                with Image.open(io.BytesIO(png_bytes)) as img:
                    frames.append(img.convert("RGB"))
            return encode_animated_frames(
                frames,
                output_format=output_format,
                duration_ms=duration_ms,
                loop=loop,
            )
        finally:
            context.close()

    def render_animation(
        self,
        html_content: str,
        *,
        width: int,
        height: int,
        frame_count: int = 24,
        duration_ms: int = 80,
        output_format: OutputFormat = "webp",
        loop: int = 0,
    ) -> tuple[bytes, str]:
        future = self._executor.submit(
            self._render_on_worker,
            html_content,
            width=width,
            height=height,
            frame_count=frame_count,
            duration_ms=duration_ms,
            output_format=output_format,
            loop=loop,
        )
        return future.result()

    def close(self) -> None:
        def _shutdown() -> None:
            if self._browser is not None:
                try:
                    self._browser.close()
                finally:
                    self._browser = None
            if self._playwright is not None:
                try:
                    self._playwright.stop()
                finally:
                    self._playwright = None

        try:
            self._executor.submit(_shutdown).result(timeout=10)
        except Exception:
            logger.warning("Failed to cleanly stop Playwright", exc_info=True)
        finally:
            self._executor.shutdown(wait=False)
