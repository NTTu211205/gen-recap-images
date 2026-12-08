# Generate the 4 self-contained animated SVG recap slides with pure CSS.
# Zero JavaScript is used so animations run natively inside <img src="...">:
# - Slide 1 (image_1): infinite rising stars/MWG coins (randomly
#   alternating) + oscillating yellow droplets.
# - Slide 2 (image_2): one-shot count-up numbers (freeze forever) + infinite
#   rising stars/coins, twinkling calendar sparkle, floating brand pills.

from __future__ import annotations

import base64
from functools import lru_cache
import html as html_lib
import math
from pathlib import Path
import random
import unicodedata

from PIL import Image, ImageFont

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

# Intro slide (image_1) stars/coins frame the side margins and cart edges so
# no particle collides with the MWG logo or the three headline text lines.
INTRO_STAR_SPECS: tuple[StarSpec, ...] = (
    ("star_4point_lavender.png", 0.082, 0.210, 0.068, 0.00, 0.006),
    ("star_4point_lavender.png", 0.095, 0.485, 0.058, 0.30, 0.006),
    ("star_4point_lavender.png", 0.185, 0.125, 0.044, 0.15, -0.005),
    ("star_4point_lavender.png", 0.072, 0.625, 0.036, 0.62, 0.005),
    ("star_4point_lavender.png", 0.170, 0.785, 0.046, 0.55, 0.006),
    ("star_4point_lavender.png", 0.895, 0.690, 0.056, 0.45, -0.006),
    ("star_4point_lavender.png", 0.925, 0.415, 0.028, 0.60, 0.004),
    ("star_4point_lavender.png", 0.865, 0.785, 0.042, 0.12, -0.005),
    ("star_4point_lavender.png", 0.078, 0.350, 0.024, 0.85, 0.004),
    ("star_4point_yellow.png", 0.912, 0.595, 0.056, 0.35, -0.006),
    ("star_4point_yellow.png", 0.120, 0.700, 0.042, 0.80, 0.005),
    ("star_4point_yellow.png", 0.790, 0.130, 0.034, 0.22, -0.004),
    ("star_5point_pink.png", 0.255, 0.145, 0.034, 0.18, 0.005),
    ("star_5point_pink.png", 0.735, 0.155, 0.030, 0.64, -0.005),
    ("star_5point_pink.png", 0.825, 0.820, 0.036, 0.40, 0.005),
    ("dot_lavender.png", 0.062, 0.425, 0.028, 0.10, 0.004),
    ("dot_lavender.png", 0.715, 0.105, 0.020, 0.25, -0.004),
    ("dot_lavender.png", 0.285, 0.110, 0.017, 0.42, 0.004),
    ("dot_lavender.png", 0.135, 0.560, 0.018, 0.74, 0.004),
    ("dot_lavender.png", 0.875, 0.635, 0.018, 0.51, -0.004),
    ("dot_lavender.png", 0.935, 0.285, 0.014, 0.91, -0.003),
    ("dot_lavender.png", 0.225, 0.835, 0.018, 0.17, 0.004),
    ("dot_lavender.png", 0.765, 0.845, 0.020, 0.79, -0.004),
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


@lru_cache(maxsize=64)
def _cached_data_uri(path_str: str, mime: str) -> str:
    raw = Path(path_str).read_bytes()
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:{mime};base64,{b64}"


@lru_cache(maxsize=64)
def _cached_image_ratio(path_str: str) -> float:
    with Image.open(path_str) as img:
        w, h = img.size
        return h / max(1, w)


# Slide text renders at 600-700; measure at the heaviest so a variable
# font (default weight 200) is never measured narrower than it renders.
MEASURE_FONT_WEIGHT = 700


def _font_face_css(title_font_path: Path, subtitle_font_path: Path) -> str:
    """@font-face rules for 'RecapFont': one rule spanning all weights when
    titles and subtitles share one (variable) font file, else one per file."""
    if title_font_path == subtitle_font_path:
        faces = [(title_font_path, "100 900")]
    else:
        faces = [(title_font_path, "700"), (subtitle_font_path, "600")]
    return "\n".join(
        "  @font-face {\n"
        "    font-family: 'RecapFont';\n"
        f"    src: url('{_font_data_uri(path)}') "
        f"format('{_font_css_format(path)}');\n"
        f"    font-weight: {weight};\n"
        "    font-style: normal;\n"
        "  }"
        for path, weight in faces
    )


def _font_css_format(path: Path) -> str:
    return "opentype" if path.suffix.lower() == ".otf" else "truetype"


def _font_data_uri(path: Path) -> str:
    mime = "font/otf" if path.suffix.lower() == ".otf" else "font/ttf"
    return _cached_data_uri(str(path), mime)


@lru_cache(maxsize=512)
def _measure_font(path_str: str, size: int) -> ImageFont.FreeTypeFont:
    font = ImageFont.truetype(path_str, size=size)
    try:
        axes = font.get_variation_axes()
    except OSError:  # static font: nothing to set
        return font
    values = []
    for axis in axes:
        name = axis["name"]
        name = name.decode() if isinstance(name, bytes) else str(name)
        if name.lower().startswith("weight"):
            values.append(min(axis["maximum"],
                              max(axis["minimum"], MEASURE_FONT_WEIGHT)))
        else:
            values.append(axis["default"])
    font.set_variation_by_axes(values)
    return font


def _fit_font_size(
    text: str,
    font_path: Path,
    initial_px: int,
    max_width: float,
    min_px: int = 16,
) -> int:
    size = initial_px
    while size > min_px:
        font = _measure_font(str(font_path), size)
        if font.getlength(text) <= max_width:
            return size
        size -= 2
    return min_px


def _format_grouped(value: int, sep: str) -> str:
    formatted = f"{max(0, value):,}"
    if sep == ".":
        return formatted.replace(",", ".")
    if sep == ",":
        return formatted
    return str(max(0, value))


def _build_countup_steps(
    raw: str,
    *,
    steps: int,
    start_delay: float,
    step_dur: float,
    total_duration: float | None = None,
) -> tuple[list[tuple[str, float, float]], str, float, bool]:
    """Return (intermediate_steps, final_text, final_delay, is_animated)."""
    spec = _parse_counter_spec(raw, start_p=0.0, end_p=1.0)
    target = spec["target"]
    sep = str(spec["separator"])
    final_text = str(spec["finalText"])
    if not isinstance(target, int) or target <= 0:
        return [], final_text, 0.0, False

    frames: list[tuple[str, float, float]] = []
    if total_duration is not None and target <= 30:
        # Step 1-by-1 (0, 1, 2, ..., target - 1) with gentle slow-down curve
        times = [
            start_delay + total_duration * ((v / target) ** 1.45)
            for v in range(target + 1)
        ]
        # Each number shows exactly until the next one starts: a minimum
        # duration would overlap two numbers on fast counts.
        if start_delay > 0:
            frames.append(("0", 0.0, times[1]))
        else:
            frames.append(("0", times[0], max(0.001, times[1] - times[0])))
        for v in range(1, target):
            dur = max(0.001, times[v + 1] - times[v])
            frames.append((_format_grouped(v, sep), times[v], dur))
        return frames, final_text, times[target], True

    if total_duration is not None:
        step_dur = total_duration / max(1, steps)

    if start_delay > 0:
        frames.append(("0", 0.0, start_delay))
    for k in range(steps):
        t = k / steps
        eased = 1.0 - ((1.0 - t) ** 2.2)
        val = min(target, round(target * eased))
        if k == 0:
            val = 0
        elif val >= target:
            val = max(0, target - 1)
        delay = start_delay + k * step_dur
        frames.append((_format_grouped(val, sep), delay, step_dur))

    final_delay = start_delay + steps * step_dur
    return frames, final_text, final_delay, True


# image_3 order counter: wait, then count 0 -> N within this many seconds.
TOP_BRAND_COUNT_DELAY_S = 0.15
TOP_BRAND_COUNT_DURATION_S = 1.0

# Star icons swapped for MWG coins; dots keep their own icon.
COIN_ICON_MAP: dict[str, str] = {
    "star_4point_lavender.png": "coin_mwg_text.png",
    "star_4point_yellow.png": "coin_mwg_logo.png",
    "star_5point_pink.png": "coin_mwg_cutout.png",
}


def _build_stars_defs_and_markup(
    *,
    specs: tuple[tuple[str, float, float, float, float, float], ...],
    icons_dir: Path,
    width: int,
    height: int,
    scale_factor: float,
    duration_s: float,
    opacity_mult: float,
    y_min: float,
    y_max: float,
    swap_icons: dict[str, str] | None = None,
    seed: int = 0,
) -> tuple[str, str, str]:
    """Return (defs_images, css_rules, group_markup) for infinite stars.

    With swap_icons, each mapped star alternates with its partner icon on
    every rise cycle (switching while fully transparent); a seeded RNG
    picks which icon each particle shows first.
    """
    swap_icons = swap_icons or {}
    rng = random.Random(seed)
    unique_names = sorted(
        {item[0] for item in specs}
        | {swap_icons[item[0]] for item in specs if item[0] in swap_icons}
    )
    id_map = {name: f"star-img-{i}" for i, name in enumerate(unique_names)}

    defs_lines: list[str] = []
    ratios: dict[str, float] = {}
    for name in unique_names:
        icon_path = icons_dir / name
        uri = _cached_data_uri(str(icon_path), "image/png")
        ratios[name] = _cached_image_ratio(str(icon_path))
        defs_lines.append(
            f'    <image id="{id_map[name]}" href="{uri}" width="1" '
            f'height="{ratios[name]:.4f}" preserveAspectRatio="none" />'
        )

    span = y_max - y_min
    travel_y = -span * height
    peak_op = round(0.95 * opacity_mult, 3)

    css_lines: list[str] = []
    markup_lines: list[str] = []
    for idx, (name, cx, cy, w_ratio, phase, sway) in enumerate(specs):
        sw = width * w_ratio * scale_factor
        base_x = cx * width
        base_y = y_max * height
        sway_px = sway * width
        # Negative delay places each star at its exact initial cy at t=0s.
        progress = max(0.0, min(0.999, (y_max - cy) / span))
        delay_s = -progress * duration_s
        kf_name = f"star-rise-{idx}"
        css_lines.append(
            f"  @keyframes {kf_name} {{\n"
            f"    0% {{ transform: translate(0px, 0px) scale(0.9); "
            f"opacity: 0; }}\n"
            f"    14% {{ transform: translate({sway_px:.1f}px, "
            f"{travel_y * 0.14:.1f}px) scale(1.0); opacity: {peak_op}; }}\n"
            f"    50% {{ transform: translate({-sway_px:.1f}px, "
            f"{travel_y * 0.50:.1f}px) scale(1.04); opacity: {peak_op}; }}\n"
            f"    86% {{ transform: translate({sway_px * 0.6:.1f}px, "
            f"{travel_y * 0.86:.1f}px) scale(0.96); opacity: {peak_op}; }}\n"
            f"    100% {{ transform: translate(0px, {travel_y:.1f}px) "
            f"scale(0.88); opacity: 0; }}\n"
            f"  }}"
        )
        icons = [name]
        if name in swap_icons:
            icons.append(swap_icons[name])
            if rng.random() < 0.5:
                icons.reverse()
        use_lines: list[str] = []
        for icon_idx, icon in enumerate(icons):
            ih = sw * ratios[icon]
            swap_style = ""
            if len(icons) > 1:
                # Period = 2 rise cycles, so the icon flips at each cycle
                # boundary, exactly when the particle is invisible.
                swap_kf = "icon-swap-show" if icon_idx == 0 else (
                    "icon-swap-hide"
                )
                swap_style = (
                    f' style="animation: {swap_kf} {duration_s * 2:.2f}s '
                    f'step-end {delay_s:.3f}s infinite;"'
                )
            use_lines.append(
                f'        <use href="#{id_map[icon]}"{swap_style} '
                f'transform="translate({-sw / 2:.1f} {-ih / 2:.1f}) '
                f'scale({sw:.2f})" />'
            )
        uses_markup = "\n".join(use_lines)
        markup_lines.append(
            f'    <g transform="translate({base_x:.1f} {base_y:.1f})">\n'
            f'      <g style="animation: {kf_name} {duration_s:.2f}s linear '
            f'{delay_s:.3f}s infinite;">\n'
            f"{uses_markup}\n"
            f"      </g>\n"
            f"    </g>"
        )

    if swap_icons:
        css_lines.append(
            "  @keyframes icon-swap-show {\n"
            "    0% { opacity: 1; }\n"
            "    50%, 100% { opacity: 0; }\n"
            "  }\n"
            "  @keyframes icon-swap-hide {\n"
            "    0% { opacity: 0; }\n"
            "    50%, 100% { opacity: 1; }\n"
            "  }"
        )

    return "\n".join(defs_lines), "\n".join(css_lines), "\n".join(markup_lines)


def build_intro_svg(
    *,
    width: int,
    height: int,
    background_path: Path,
    icons_dir: Path,
    title_font_path: Path,
    subtitle_font_path: Path,
    title: str = "Cùng MWG",
    subtitle_line1: str = "nhìn lại năm qua bạn",
    subtitle_line2: str = "đã mua những gì",
    include_stars: bool = True,
    include_cart: bool = True,
) -> str:
    """Build Slide 1 (image_1) as a pure-CSS infinite animated SVG."""
    bg_uri = _cached_data_uri(str(background_path), "image/png")
    logo_path = icons_dir / "mwg_logo.png"
    logo_uri = _cached_data_uri(str(logo_path), "image/png")
    logo_ratio = _cached_image_ratio(str(logo_path))

    cart_path = icons_dir / "shopping_cart.png"
    cart_uri = _cached_data_uri(str(cart_path), "image/png")
    cart_ratio = _cached_image_ratio(str(cart_path))

    font_face_css = _font_face_css(title_font_path, subtitle_font_path)

    stars_defs, stars_css, stars_markup = ("", "", "")
    if include_stars:
        stars_defs, stars_css, stars_markup = _build_stars_defs_and_markup(
            specs=INTRO_STAR_SPECS,
            icons_dir=icons_dir,
            width=width,
            height=height,
            scale_factor=0.95,
            duration_s=6.5,
            opacity_mult=0.88,
            y_min=0.02,
            y_max=0.86,
            swap_icons=COIN_ICON_MAP,
            seed=2026,
        )

    max_title_w = width * 0.74
    max_sub_w = width * 0.76
    title_text = title.strip()
    sub1_text = subtitle_line1.strip()
    sub2_text = subtitle_line2.strip()

    title_px = _fit_font_size(
        title_text, title_font_path, round(width * 0.142), max_title_w,
    )
    # Use a single balanced font size across both subtitle lines.
    sub_init = round(width * 0.076)
    sub1_fit = _fit_font_size(sub1_text, subtitle_font_path, sub_init,
                              max_sub_w)
    sub2_fit = _fit_font_size(sub2_text, subtitle_font_path, sub_init,
                              max_sub_w)
    sub1_px = sub2_px = min(sub1_fit, sub2_fit)

    logo_w = width * 0.260
    logo_h = logo_w * logo_ratio
    logo_x = width * 0.500 - logo_w / 2
    logo_y = height * 0.106 - logo_h / 2

    cart_w = width * 0.650
    cart_h = cart_w * cart_ratio
    cart_x = width * 0.500 - cart_w / 2
    cart_y = height * 0.670 - cart_h / 2
    shadow_cx = cart_x + cart_w * 0.525
    shadow_cy = cart_y + cart_h * 0.945
    shadow_rx = cart_w * 0.37
    shadow_ry = cart_h * 0.048

    cx = width / 2
    title_y = height * 0.264
    sub1_y = height * 0.332
    sub2_y = height * 0.390

    title_w = _measure_font(str(title_font_path), title_px).getlength(
        title_text,
    )
    title_right = cx + title_w / 2
    title_cap_top = title_y - title_px * 0.72

    accent_markup = ""
    if include_stars:
        accent_lines: list[str] = []
        for icon_name, acx, acy, aw_ratio in STATIC_ACCENT_ICONS:
            apath = icons_dir / icon_name
            auri = _cached_data_uri(str(apath), "image/png")
            aratio = _cached_image_ratio(str(apath))
            if icon_name == "yellow_droplets.png":
                aw = width * 0.105
                ah = aw * aratio
                ax = min(width - aw * 0.62, title_right + aw * 0.18)
                ay = max(logo_y + logo_h + ah * 0.40,
                         title_cap_top - ah * 0.64)
            else:
                aw = width * aw_ratio
                ah = aw * aratio
                ax = acx * width
                ay = acy * height
            cls = (
                ' class="droplets-anim"'
                if icon_name == "yellow_droplets.png"
                else ""
            )
            accent_lines.append(
                f'  <g transform="translate({ax:.1f} {ay:.1f})">\n'
                f"    <g{cls}>\n"
                f'      <image href="{auri}" x="{-aw / 2:.1f}" '
                f'y="{-ah / 2:.1f}" width="{aw:.1f}" height="{ah:.1f}" />\n'
                f"    </g>\n"
                f"  </g>"
            )
        accent_markup = "\n".join(accent_lines)

    cart_markup = ""
    if include_cart:
        cart_markup = (
            f'  <ellipse cx="{shadow_cx:.1f}" cy="{shadow_cy:.1f}" '
            f'rx="{shadow_rx:.1f}" ry="{shadow_ry:.1f}" '
            f'fill="rgba(8,16,48,0.42)" filter="url(#cart-floor)" />\n'
            f'  <image href="{cart_uri}" x="{cart_x:.1f}" y="{cart_y:.1f}" '
            f'width="{cart_w:.1f}" height="{cart_h:.1f}" />'
        )

    title_esc = html_lib.escape(title_text)
    sub1_esc = html_lib.escape(sub1_text)
    sub2_esc = html_lib.escape(sub2_text)

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg"
     viewBox="0 0 {width} {height}" width="{width}" height="{height}">
  <defs>
    <filter id="logo-glow" x="-20%" y="-20%" width="140%" height="140%">
      <feDropShadow dx="0" dy="2" stdDeviation="5"
                    flood-color="#ffce28" flood-opacity="0.28" />
    </filter>
    <filter id="cart-floor" x="-30%" y="-60%" width="160%" height="220%">
      <feGaussianBlur stdDeviation="10" />
    </filter>
    <filter id="text-glow" x="-20%" y="-30%" width="140%" height="160%">
      <feGaussianBlur in="SourceAlpha" stdDeviation="5" result="blur1" />
      <feFlood flood-color="#ebe1ff" flood-opacity="0.82" result="col1" />
      <feComposite in="col1" in2="blur1" operator="in" result="glow1" />
      <feGaussianBlur in="SourceAlpha" stdDeviation="11" result="blur2" />
      <feFlood flood-color="#bed2ff" flood-opacity="0.50" result="col2" />
      <feComposite in="col2" in2="blur2" operator="in" result="glow2" />
      <feMerge>
        <feMergeNode in="glow2" />
        <feMergeNode in="glow1" />
        <feMergeNode in="SourceGraphic" />
      </feMerge>
    </filter>
{stars_defs}
  </defs>
  <style><![CDATA[
{font_face_css}
  @keyframes droplets-wave {{
    0%, 100% {{
      transform: translate(0px, 0px) rotate(0deg) scale(1);
    }}
    25% {{
      transform: translate(2.5px, -2.5px) rotate(4.2deg) scale(1.08);
    }}
    50% {{
      transform: translate(0px, 0px) rotate(0deg) scale(1);
    }}
    75% {{
      transform: translate(-2.5px, 2.5px) rotate(-4.2deg) scale(0.92);
    }}
  }}
  .droplets-anim {{
    animation: droplets-wave 2.6s ease-in-out infinite;
  }}
  .script-text {{
    fill: #ffffff;
    font-family: 'RecapFont', sans-serif;
    text-anchor: middle;
    filter: url(#text-glow);
  }}
{stars_css}
  ]]></style>

  <image href="{bg_uri}" x="0" y="0" width="{width}" height="{height}"
         preserveAspectRatio="none" />
  <g id="stars-layer">
{stars_markup}
  </g>
{accent_markup}
{cart_markup}
  <image href="{logo_uri}" x="{logo_x:.1f}" y="{logo_y:.1f}"
         width="{logo_w:.1f}" height="{logo_h:.1f}"
         filter="url(#logo-glow)" />
  <text class="script-text" x="{cx:.1f}" y="{title_y:.1f}"
        font-size="{title_px}" font-weight="700">{title_esc}</text>
  <text class="script-text" x="{cx:.1f}" y="{sub1_y:.1f}"
        font-size="{sub1_px}" font-weight="600">{sub1_esc}</text>
  <text class="script-text" x="{cx:.1f}" y="{sub2_y:.1f}"
        font-size="{sub2_px}" font-weight="600">{sub2_esc}</text>
</svg>
"""


def _build_counter_svg_elements(
    *,
    element_id: str,
    raw_value: str,
    x: float,
    y: float,
    font_size: int,
    css_class: str,
    steps: int,
    start_delay: float,
    step_dur: float,
    total_duration: float | None = None,
    suffix: str = "",
    suffix_ratio: float = 0.36,
) -> str:
    """Emit stacked SVG <text> nodes: count up ONCE, then freeze forever."""
    intermediates, final_text, final_delay, animated = _build_countup_steps(
        raw_value,
        steps=steps,
        start_delay=start_delay,
        step_dur=step_dur,
        total_duration=total_duration,
    )
    suffix_markup = ""
    if suffix:
        unit_px = max(14, round(font_size * suffix_ratio))
        suffix_esc = html_lib.escape(suffix)
        suffix_markup = (
            f'<tspan class="count-suffix" font-size="{unit_px}" '
            f'font-weight="600" dx="0.22em">{suffix_esc}</tspan>'
        )
    final_esc = html_lib.escape(final_text)
    if not animated:
        return (
            f'  <text id="{element_id}" class="{css_class}" '
            f'x="{x:.1f}" y="{y:.1f}" font-size="{font_size}" '
            f'font-weight="700">{final_esc}{suffix_markup}</text>'
        )

    lines: list[str] = [f'  <g id="{element_id}-group">']
    for label, delay, dur in intermediates:
        esc = html_lib.escape(label)
        lines.append(
            f'    <text class="{css_class} count-step" '
            f'x="{x:.1f}" y="{y:.1f}" font-size="{font_size}" '
            f'font-weight="700" '
            f'style="animation: count-flash {dur:.3f}s steps(1, end) '
            f'{delay:.3f}s 1 none;">{esc}{suffix_markup}</text>'
        )
    lines.append(
        f'    <g transform="translate({x:.1f} {y:.1f})">\n'
        f'      <text id="{element_id}" class="{css_class} count-final" '
        f'x="0" y="0" font-size="{font_size}" font-weight="700" '
        f'style="animation: count-land 0.36s ease-out '
        f'{final_delay:.3f}s 1 forwards;">{final_esc}{suffix_markup}</text>\n'
        f"    </g>"
    )
    lines.append("  </g>")
    return "\n".join(lines)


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
    total_savings: str = "20000",
    include_stars: bool = True,
) -> str:
    """Build Slide 2 (image_2): one-shot counter + infinite stars/brands."""
    bg_uri = _cached_data_uri(str(background_path), "image/png")
    font_face_css = _font_face_css(title_font_path, subtitle_font_path)
    sparkle_path = icons_dir / "star_4point_yellow.png"
    sparkle_uri = _cached_data_uri(str(sparkle_path), "image/png")
    sparkle_ratio = _cached_image_ratio(str(sparkle_path))

    stars_defs, stars_css, stars_markup = ("", "", "")
    if include_stars:
        stars_defs, stars_css, stars_markup = _build_stars_defs_and_markup(
            specs=RISING_STAR_SPECS[::2],
            icons_dir=icons_dir,
            width=width,
            height=height,
            scale_factor=0.78,
            duration_s=7.2,
            opacity_mult=0.62,
            y_min=0.02,
            y_max=0.88,
            swap_icons=COIN_ICON_MAP,
            seed=2,
        )

    # Calendar geometry
    cal_w = width * 0.55
    cal_x = (width - cal_w) / 2
    cal_y = height * 0.054
    cal_header_h = height * 0.026
    cal_body_h = height * 0.082
    cal_h = cal_header_h + cal_body_h
    cal_rx = round(width * 0.028)
    cal_stroke = max(2, round(width * 0.0045))
    pin_w = width * 0.017
    pin_h = height * 0.022
    pin_y = cal_y - height * 0.011
    pin1_x = cal_x + cal_w * 0.295
    pin2_x = cal_x + cal_w * 0.685
    month_px = round(width * 0.022)
    cal_year_px = round(width * 0.115)

    months_markup_lines: list[str] = []
    pad_x = width * 0.026
    usable_w = cal_w - 2 * pad_x
    for idx in range(12):
        mx = cal_x + pad_x + usable_w * (idx / 11.0)
        my = cal_y + cal_header_h * 0.68
        months_markup_lines.append(
            f'    <text x="{mx:.1f}" y="{my:.1f}" text-anchor="middle" '
            f'fill="rgba(255,255,255,0.92)" font-family="Georgia, serif" '
            f'font-size="{month_px}">{idx + 1:02d}</text>'
        )
    months_markup = "\n".join(months_markup_lines)

    sparkle_w = width * 0.056
    sparkle_h = sparkle_w * sparkle_ratio
    sparkle_cx = cal_x + cal_w - width * 0.003
    sparkle_cy = cal_y + cal_h - width * 0.003

    # Text sizing & placement
    max_text_w = width * 0.88
    tx_text_px = round(width * 0.072)
    tx_num_px = round(width * 0.112)
    label_px = round(width * 0.076)
    # Reserve horizontal space for the trailing small "VNĐ" unit
    amount_max_w = max_text_w - width * 0.11
    spend_px = _fit_font_size(
        total_spend.strip(), title_font_path,
        round(width * 0.124), amount_max_w,
    )
    savings_px = _fit_font_size(
        total_savings.strip(), title_font_path,
        round(width * 0.116), amount_max_w,
    )

    cx = width / 2
    tx_y = height * 0.176 + tx_num_px * 0.78
    spend_label_y = height * 0.254 + label_px * 0.82
    spend_val_y = height * 0.308 + spend_px * 0.84
    save_label_y = height * 0.722 + label_px * 0.82
    save_val_y = height * 0.780 + savings_px * 0.84

    # 7 brand pills with rounded clipPaths & infinite float
    brand_defs_lines: list[str] = []
    brand_markup_lines: list[str] = []
    brand_rx = round(width * 0.016)
    for idx, (fname, bcx, bcy, bw_ratio, phase) in enumerate(
        SUMMARY_BRAND_LAYOUT
    ):
        bpath = brands_dir / fname
        buri = _cached_data_uri(str(bpath), "image/png")
        bratio = _cached_image_ratio(str(bpath))
        bw = width * bw_ratio
        bh = bw * bratio
        bx = bcx * width
        by = bcy * height
        delay_s = -phase * 3.2
        clip_id = f"brand-clip-{idx}"
        brand_defs_lines.append(
            f'    <clipPath id="{clip_id}">\n'
            f'      <rect x="{-bw / 2:.1f}" y="{-bh / 2:.1f}" '
            f'width="{bw:.1f}" height="{bh:.1f}" '
            f'rx="{brand_rx}" ry="{brand_rx}" />\n'
            f"    </clipPath>"
        )
        brand_markup_lines.append(
            f'    <g transform="translate({bx:.1f} {by:.1f})">\n'
            f'      <g class="brand-float" filter="url(#brand-shadow)" '
            f'style="animation-delay: {delay_s:.2f}s;">\n'
            f'        <image href="{buri}" x="{-bw / 2:.1f}" '
            f'y="{-bh / 2:.1f}" width="{bw:.1f}" height="{bh:.1f}" '
            f'clip-path="url(#{clip_id})" />\n'
            f"      </g>\n"
            f"    </g>"
        )
    brand_defs = "\n".join(brand_defs_lines)
    brand_markup = "\n".join(brand_markup_lines)

    # One-shot counters (freeze permanently once landed)
    spend_counter_markup = _build_counter_svg_elements(
        element_id="spend-val",
        raw_value=total_spend,
        x=cx,
        y=spend_val_y,
        font_size=spend_px,
        css_class="spend-text",
        steps=26,
        start_delay=0.0,
        step_dur=0.075,
        suffix="VNĐ",
    )
    save_counter_markup = _build_counter_svg_elements(
        element_id="save-val",
        raw_value=total_savings,
        x=cx,
        y=save_val_y,
        font_size=savings_px,
        css_class="script-text",
        steps=24,
        start_delay=0.25,
        step_dur=0.075,
        suffix="VNĐ",
    )

    year_esc = html_lib.escape(year.strip())
    tx_esc = html_lib.escape(transaction_count.strip())
    year_y = cal_y + cal_header_h + cal_body_h * 0.78
    tx_markup = (
        f'  <text class="script-text" x="{cx:.1f}" y="{tx_y:.1f}" '
        f'font-size="{tx_text_px}" font-weight="600">'
        f'Bạn đã có <tspan font-size="{tx_num_px}" font-weight="700">'
        f' {tx_esc} </tspan>giao dịch</text>'
    )

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg"
     viewBox="0 0 {width} {height}" width="{width}" height="{height}">
  <defs>
    <linearGradient id="pin-grad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#fff2b2" />
      <stop offset="60%" stop-color="#f1c95a" />
      <stop offset="100%" stop-color="#d49f2c" />
    </linearGradient>
    <filter id="brand-shadow" x="-12%" y="-15%" width="124%" height="145%">
      <feDropShadow dx="0" dy="6" stdDeviation="6"
                    flood-color="#040c2a" flood-opacity="0.50" />
    </filter>
    <filter id="cal-glow" x="-10%" y="-15%" width="120%" height="130%">
      <feDropShadow dx="0" dy="0" stdDeviation="5"
                    flood-color="#f2cf66" flood-opacity="0.32" />
    </filter>
    <filter id="text-glow" x="-20%" y="-30%" width="140%" height="160%">
      <feGaussianBlur in="SourceAlpha" stdDeviation="4.5" result="blur1" />
      <feFlood flood-color="#ebe1ff" flood-opacity="0.78" result="col1" />
      <feComposite in="col1" in2="blur1" operator="in" result="glow1" />
      <feGaussianBlur in="SourceAlpha" stdDeviation="10" result="blur2" />
      <feFlood flood-color="#bed2ff" flood-opacity="0.45" result="col2" />
      <feComposite in="col2" in2="blur2" operator="in" result="glow2" />
      <feMerge>
        <feMergeNode in="glow2" />
        <feMergeNode in="glow1" />
        <feMergeNode in="SourceGraphic" />
      </feMerge>
    </filter>
    <filter id="lime-glow" x="-20%" y="-30%" width="140%" height="160%">
      <feGaussianBlur in="SourceAlpha" stdDeviation="5" result="blur1" />
      <feFlood flood-color="#e6f64b" flood-opacity="0.75" result="col1" />
      <feComposite in="col1" in2="blur1" operator="in" result="glow1" />
      <feGaussianBlur in="SourceAlpha" stdDeviation="11" result="blur2" />
      <feFlood flood-color="#d2eb32" flood-opacity="0.40" result="col2" />
      <feComposite in="col2" in2="blur2" operator="in" result="glow2" />
      <feMerge>
        <feMergeNode in="glow2" />
        <feMergeNode in="glow1" />
        <feMergeNode in="SourceGraphic" />
      </feMerge>
    </filter>
{stars_defs}
{brand_defs}
  </defs>
  <style><![CDATA[
{font_face_css}
  @keyframes sparkle-pulse {{
    0%, 100% {{ transform: scale(0.92) rotate(-10deg); }}
    50% {{ transform: scale(1.08) rotate(12deg); }}
  }}
  @keyframes brand-bob {{
    0%, 100% {{ transform: translateY(-4.5px); }}
    50% {{ transform: translateY(4.5px); }}
  }}
  @keyframes count-flash {{
    0%, 99.9% {{ opacity: 1; }}
    100% {{ opacity: 0; }}
  }}
  @keyframes count-land {{
    0% {{ opacity: 0; transform: scale(1); }}
    1% {{ opacity: 1; transform: scale(1); }}
    45% {{ opacity: 1; transform: scale(1.06); }}
    100% {{ opacity: 1; transform: scale(1); }}
  }}
  .sparkle-anim {{
    animation: sparkle-pulse 2.2s ease-in-out infinite;
  }}
  .brand-float {{
    animation: brand-bob 3.2s ease-in-out infinite;
  }}
  .script-text {{
    fill: #ffffff;
    font-family: 'RecapFont', sans-serif;
    text-anchor: middle;
    filter: url(#text-glow);
  }}
  .spend-text {{
    fill: #e6f64b;
    font-family: 'RecapFont', sans-serif;
    text-anchor: middle;
    letter-spacing: 1px;
    filter: url(#lime-glow);
  }}
  .count-step {{
    opacity: 0;
  }}
  .count-final {{
    opacity: 0;
    transform-box: fill-box;
    transform-origin: center;
  }}
{stars_css}
  ]]></style>

  <image href="{bg_uri}" x="0" y="0" width="{width}" height="{height}"
         preserveAspectRatio="none" />
  <g id="stars-layer">
{stars_markup}
  </g>

  <g id="calendar-box">
    <rect x="{cal_x:.1f}" y="{cal_y:.1f}" width="{cal_w:.1f}"
          height="{cal_h:.1f}" rx="{cal_rx}" ry="{cal_rx}"
          fill="rgba(8,22,72,0.22)" stroke="#f2cf66"
          stroke-width="{cal_stroke}" filter="url(#cal-glow)" />
    <line x1="{cal_x:.1f}" y1="{cal_y + cal_header_h:.1f}"
          x2="{cal_x + cal_w:.1f}" y2="{cal_y + cal_header_h:.1f}"
          stroke="#f2cf66" stroke-width="{max(1, round(width * 0.003))}" />
    <rect x="{pin1_x:.1f}" y="{pin_y:.1f}" width="{pin_w:.1f}"
          height="{pin_h:.1f}" rx="{pin_w / 2:.1f}" fill="url(#pin-grad)" />
    <rect x="{pin2_x:.1f}" y="{pin_y:.1f}" width="{pin_w:.1f}"
          height="{pin_h:.1f}" rx="{pin_w / 2:.1f}" fill="url(#pin-grad)" />
{months_markup}
    <text x="{cx:.1f}" y="{year_y:.1f}" text-anchor="middle"
          fill="#ffffff" font-family="Georgia, 'Times New Roman', serif"
          font-style="italic" font-weight="700" font-size="{cal_year_px}"
          letter-spacing="2" filter="url(#text-glow)">{year_esc}</text>
    <g transform="translate({sparkle_cx:.1f} {sparkle_cy:.1f})">
      <g class="sparkle-anim">
        <image href="{sparkle_uri}" x="{-sparkle_w / 2:.1f}"
               y="{-sparkle_h / 2:.1f}" width="{sparkle_w:.1f}"
               height="{sparkle_h:.1f}" />
      </g>
    </g>
  </g>

{tx_markup}
  <text class="script-text" x="{cx:.1f}" y="{spend_label_y:.1f}"
        font-size="{label_px}" font-weight="600">Tổng số tiền chi tiêu</text>
{spend_counter_markup}

  <g id="brands-layer">
{brand_markup}
  </g>

  <text class="script-text" x="{cx:.1f}" y="{save_label_y:.1f}"
        font-size="{label_px}"
        font-weight="600">Tiết kiệm số tiền lên tới</text>
{save_counter_markup}
</svg>
"""


_OUTRO_FIREWORKS: tuple[
    tuple[float, float, float, str, str, float, float], ...
] = (
    # (cx_ratio, cy_ratio, r_ratio, primary, secondary, duration_s, delay_s)
    (0.16, 0.14, 0.125, "#ffd84d", "#fff4b0", 4.0, -0.7),
    (0.84, 0.15, 0.125, "#ff5c8a", "#ffd1dc", 4.4, -2.0),
    (0.15, 0.43, 0.110, "#64dfdf", "#ffe46b", 4.8, -3.2),
    (0.86, 0.44, 0.110, "#ff9f1c", "#fff08a", 4.2, -2.4),
)

_OUTRO_PETALS: tuple[
    tuple[str, float, float, float, float, float, float, float, float], ...
] = (
    # (kind, sx_r, sy_r, fall_r, scale, dur_s, phase, sway_px, rot_deg)
    # Pink peach petals detaching from left hoa dao branch
    ("dao", 0.28, 0.53, 0.42, 0.92, 5.4, 0.02, -34.0, -240.0),
    ("dao", 0.22, 0.60, 0.36, 1.00, 4.9, 0.18, -28.0, 210.0),
    ("dao", 0.34, 0.50, 0.45, 0.84, 5.8, 0.33, -40.0, -270.0),
    ("dao", 0.17, 0.57, 0.38, 0.96, 5.1, 0.48, -24.0, 230.0),
    ("dao", 0.25, 0.56, 0.40, 0.88, 5.6, 0.62, 26.0, -220.0),
    ("dao", 0.19, 0.62, 0.34, 0.94, 4.7, 0.77, -32.0, 250.0),
    ("dao", 0.31, 0.52, 0.43, 0.82, 6.0, 0.90, -22.0, -260.0),
    ("dao", 0.15, 0.55, 0.40, 0.90, 5.3, 0.41, -20.0, 195.0),
    ("dao", 0.24, 0.51, 0.44, 0.86, 5.7, 0.69, 30.0, -235.0),
    ("dao", 0.20, 0.59, 0.37, 0.98, 5.0, 0.11, -36.0, 225.0),
    # Golden apricot petals detaching from right hoa mai branch
    ("mai", 0.75, 0.54, 0.41, 0.96, 5.3, 0.07, 34.0, 245.0),
    ("mai", 0.80, 0.61, 0.35, 1.02, 4.8, 0.23, 28.0, -215.0),
    ("mai", 0.73, 0.66, 0.31, 0.90, 4.5, 0.38, 36.0, 230.0),
    ("mai", 0.84, 0.58, 0.38, 0.88, 5.2, 0.53, 26.0, -260.0),
    ("mai", 0.70, 0.51, 0.44, 0.84, 5.9, 0.67, -24.0, 255.0),
    ("mai", 0.77, 0.56, 0.39, 0.94, 5.5, 0.81, 32.0, -225.0),
    ("mai", 0.82, 0.63, 0.33, 0.98, 4.7, 0.94, 24.0, 210.0),
    ("mai", 0.74, 0.60, 0.36, 0.86, 5.1, 0.31, -26.0, -240.0),
    ("mai", 0.86, 0.56, 0.40, 0.92, 5.6, 0.59, 22.0, 265.0),
    ("mai", 0.76, 0.65, 0.32, 0.90, 4.6, 0.15, 30.0, -205.0),
)


def _build_fireworks_defs_and_markup(
    width: int,
    height: int,
) -> tuple[str, str, str]:
    """Build pure-CSS launching & bursting fireworks for the outro slide."""
    # No SVG filter here: a blur filter over a burst whose children are all
    # transparent (between explosions) renders as a black box in Chromium.
    # A wide, faint copy of each spark gives the glow instead.
    defs = ""
    css_lines: list[str] = [
        "  @keyframes fw-rocket {\n"
        "    0% { transform: translateY(240px) scaleY(1.1); opacity: 0; }\n"
        "    4% { opacity: 1; }\n"
        "    25% { transform: translateY(0px) scaleY(0.7); opacity: 1; }\n"
        "    29%, 100% { transform: translateY(-8px) scaleY(0.2); "
        "opacity: 0; }\n"
        "  }",
        "  @keyframes fw-flash {\n"
        "    0%, 24% { transform: scale(0.1); opacity: 0; }\n"
        "    28% { transform: scale(1.15); opacity: 0.95; }\n"
        "    42%, 100% { transform: scale(2.1); opacity: 0; }\n"
        "  }",
    ]
    markup_lines: list[str] = []

    for f_idx, (
        cx_r, cy_r, r_r, primary, secondary, dur_s, delay_s,
    ) in enumerate(_OUTRO_FIREWORKS):
        fx = cx_r * width
        fy = cy_r * height
        radius = r_r * width
        sparks_markup: list[str] = []

        # 12 outer sparks + 6 inner sparks with gentle gravity droop
        for s_idx in range(12):
            ang = math.radians(s_idx * 30.0)
            dx = math.cos(ang) * radius
            dy = math.sin(ang) * radius
            drop_y = dy + radius * 0.22
            kf = f"fw-{f_idx}-sp-{s_idx}"
            css_lines.append(
                f"  @keyframes {kf} {{\n"
                f"    0%, 25% {{ transform: translate(0px, 0px) scale(0.2); "
                f"opacity: 0; }}\n"
                f"    31% {{ transform: translate({dx * 0.45:.1f}px, "
                f"{dy * 0.45:.1f}px) scale(1.0); opacity: 1; }}\n"
                f"    64% {{ transform: translate({dx:.1f}px, "
                f"{dy + radius * 0.10:.1f}px) scale(0.95); opacity: 0.92; }}\n"
                f"    86%, 100% {{ transform: translate({dx * 1.08:.1f}px, "
                f"{drop_y:.1f}px) scale(0.25); opacity: 0; }}\n"
                f"  }}"
            )
            col = primary if s_idx % 2 == 0 else secondary
            tail_x = -math.cos(ang) * 9.0
            tail_y = -math.sin(ang) * 9.0
            sparks_markup.append(
                f'        <g style="animation: {kf} {dur_s:.2f}s ease-out '
                f'{delay_s:.2f}s infinite;">\n'
                f'          <line x1="0" y1="0" x2="{tail_x:.1f}" '
                f'y2="{tail_y:.1f}" stroke="{col}" stroke-width="2.2" '
                f'stroke-linecap="round" opacity="0.85" />\n'
                f'          <circle cx="0" cy="0" r="6.5" fill="{col}" '
                f'opacity="0.28" />\n'
                f'          <circle cx="0" cy="0" r="2.8" fill="{col}" />\n'
                f"        </g>"
            )

        for i_idx in range(6):
            ang = math.radians(i_idx * 60.0 + 15.0)
            dx = math.cos(ang) * radius * 0.56
            dy = math.sin(ang) * radius * 0.56
            kf = f"fw-{f_idx}-in-{i_idx}"
            css_lines.append(
                f"  @keyframes {kf} {{\n"
                f"    0%, 26% {{ transform: translate(0px, 0px) scale(0.2); "
                f"opacity: 0; }}\n"
                f"    34% {{ transform: translate({dx * 0.5:.1f}px, "
                f"{dy * 0.5:.1f}px) scale(1.0); opacity: 1; }}\n"
                f"    68% {{ transform: translate({dx:.1f}px, "
                f"{dy + radius * 0.14:.1f}px) scale(0.8); opacity: 0.8; }}\n"
                f"    84%, 100% {{ transform: translate({dx:.1f}px, "
                f"{dy + radius * 0.24:.1f}px) scale(0.1); opacity: 0; }}\n"
                f"  }}"
            )
            sparks_markup.append(
                f'        <circle cx="0" cy="0" r="2.2" fill="{secondary}" '
                f'style="animation: {kf} {dur_s:.2f}s ease-out '
                f'{delay_s:.2f}s infinite;" />'
            )

        sparks_str = "\n".join(sparks_markup)
        markup_lines.append(
            f'    <g transform="translate({fx:.1f} {fy:.1f})">\n'
            f'      <g style="animation: fw-rocket {dur_s:.2f}s ease-out '
            f'{delay_s:.2f}s infinite;">\n'
            f'        <line x1="0" y1="0" x2="0" y2="34" stroke="{secondary}" '
            f'stroke-width="2.6" stroke-linecap="round" opacity="0.85" />\n'
            f'        <circle cx="0" cy="0" r="3.2" fill="#ffffff" />\n'
            f"      </g>\n"
            f'      <circle cx="0" cy="0" r="14" fill="{secondary}" '
            f'style="animation: fw-flash {dur_s:.2f}s ease-out '
            f'{delay_s:.2f}s infinite;" />\n'
            f"{sparks_str}\n"
            f"    </g>"
        )

    return defs, "\n".join(css_lines), "\n".join(markup_lines)


def _build_petals_defs_and_markup(
    width: int,
    height: int,
) -> tuple[str, str, str, str]:
    """Build falling golden mai & pink cherry blossom petals for image_5."""
    defs = (
        '    <linearGradient id="mai-grad" x1="0" y1="0" x2="1" y2="1">\n'
        '      <stop offset="0%" stop-color="#fff380" />\n'
        '      <stop offset="55%" stop-color="#ffd000" />\n'
        '      <stop offset="100%" stop-color="#f59e0b" />\n'
        "    </linearGradient>\n"
        '    <linearGradient id="dao-grad" x1="0" y1="0" x2="1" y2="1">\n'
        '      <stop offset="0%" stop-color="#ffe5ef" />\n'
        '      <stop offset="55%" stop-color="#ff9ebb" />\n'
        '      <stop offset="100%" stop-color="#f45b84" />\n'
        "    </linearGradient>\n"
        '    <g id="petal-mai">\n'
        '      <path d="M0,-10 C7,-9 10,-2 6,6 C3,10 -3,10 -6,6 '
        'C-10,-2 -7,-9 0,-10 Z" fill="url(#mai-grad)" stroke="#c97a00" '
        'stroke-width="0.9" />\n'
        '      <path d="M0,-7 C2,-2 2,3 0,6" stroke="#fff7b2" '
        'stroke-width="1.1" fill="none" opacity="0.65" />\n'
        "    </g>\n"
        '    <g id="petal-dao">\n'
        '      <path d="M0,-10 C4,-9 9,-4 8,3 C6,8 2,10 0,7.5 '
        'C-2,10 -6,8 -8,3 C-9,-4 -4,-9 0,-10 Z" fill="url(#dao-grad)" '
        'stroke="#c93b68" stroke-width="0.85" />\n'
        '      <path d="M0,-7 C1.5,-2 1.5,2 0,5" stroke="#fff0f5" '
        'stroke-width="1.0" fill="none" opacity="0.7" />\n'
        "    </g>"
    )

    css_lines: list[str] = []
    back_lines: list[str] = []
    front_lines: list[str] = []

    for idx, (
        kind, sx_r, sy_r, fall_r, sc, dur_s, phase, sway_px, rot_deg,
    ) in enumerate(_OUTRO_PETALS):
        bx = sx_r * width
        by = sy_r * height
        fall_dist = fall_r * height
        delay_s = -phase * dur_s
        kf = f"petal-fall-{idx}"
        in_front = idx % 2 == 0
        s0 = sc * (0.95 if in_front else 1.02)
        css_lines.append(
            f"  @keyframes {kf} {{\n"
            f"    0% {{ transform: translate(0px, 0px) rotate(0deg) "
            f"scale({s0 * 0.75:.2f}, {s0 * 0.75:.2f}); opacity: 0; }}\n"
            f"    10% {{ transform: translate({sway_px * 0.25:.1f}px, "
            f"{fall_dist * 0.08:.1f}px) rotate({rot_deg * 0.10:.0f}deg) "
            f"scale({s0:.2f}, {s0:.2f}); opacity: 0.95; }}\n"
            f"    35% {{ transform: translate({sway_px:.1f}px, "
            f"{fall_dist * 0.34:.1f}px) rotate({rot_deg * 0.35:.0f}deg) "
            f"scale({s0 * 0.72:.2f}, {s0:.2f}); opacity: 0.94; }}\n"
            f"    65% {{ transform: translate({sway_px * 0.35:.1f}px, "
            f"{fall_dist * 0.66:.1f}px) rotate({rot_deg * 0.68:.0f}deg) "
            f"scale({s0:.2f}, {s0 * 0.84:.2f}); opacity: 0.88; }}\n"
            f"    88% {{ transform: translate({sway_px * 1.1:.1f}px, "
            f"{fall_dist * 0.90:.1f}px) rotate({rot_deg * 0.90:.0f}deg) "
            f"scale({s0 * 0.78:.2f}, {s0:.2f}); opacity: 0.55; }}\n"
            f"    100% {{ transform: translate({sway_px * 1.25:.1f}px, "
            f"{fall_dist:.1f}px) rotate({rot_deg:.0f}deg) "
            f"scale({s0 * 0.85:.2f}, {s0 * 0.85:.2f}); opacity: 0; }}\n"
            f"  }}"
        )
        href = "#petal-mai" if kind == "mai" else "#petal-dao"
        node = (
            f'    <g transform="translate({bx:.1f} {by:.1f})">\n'
            f'      <use href="{href}" style="animation: {kf} {dur_s:.2f}s '
            f'ease-in-out {delay_s:.2f}s infinite;" />\n'
            f"    </g>"
        )
        if in_front:
            front_lines.append(node)
        else:
            back_lines.append(node)

    return (
        defs,
        "\n".join(css_lines),
        "\n".join(back_lines),
        "\n".join(front_lines),
    )


def _build_typewriter_text(
    text: str,
    *,
    css_class: str,
    x: float,
    y: float,
    font_size: int,
    font_weight: int,
    start_delay: float,
    char_step: float,
    space_step: float = 0.02,
    pop_dur: float = 0.28,
) -> tuple[str, float]:
    """Emit SVG <text> whose characters pop in one-by-one via CSS <tspan>."""
    normalized = unicodedata.normalize("NFC", text.strip())
    esc_full = html_lib.escape(normalized)
    cur = start_delay
    parts: list[str] = []
    for ch in normalized:
        ch_esc = html_lib.escape(ch)
        if ch == " ":
            parts.append(" ")
            cur += space_step
        else:
            parts.append(
                f'<tspan class="type-ch" style="animation: type-pop '
                f"{pop_dur:.2f}s cubic-bezier(0.22,1.35,0.36,1) "
                f'{cur:.3f}s 1 forwards;">{ch_esc}</tspan>'
            )
            cur += char_step
    inner = "".join(parts)
    markup = (
        f'  <text class="{css_class}" x="{x:.1f}" y="{y:.1f}" '
        f'font-size="{font_size}" font-weight="{font_weight}" '
        f'aria-label="{esc_full}">{inner}</text>'
    )
    return markup, cur


def _build_grand_firework_defs_and_markup(
    width: int,
    height: int,
) -> tuple[str, str, str]:
    """Build a giant one-shot opening firework burst (0.0s -> 2.1s)."""
    fx = width * 0.50
    fy = height * 0.34
    start_dy = height * 0.60
    r_outer = width * 0.46
    r_mid = width * 0.30
    r_inner = width * 0.17

    defs = (
        '    <radialGradient id="mega-flash-grad" cx="50%" cy="50%" r="50%">\n'
        '      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.98" />\n'
        '      <stop offset="32%" stop-color="#ffe566" '
        'stop-opacity="0.72" />\n'
        '      <stop offset="68%" stop-color="#ff4d6d" '
        'stop-opacity="0.28" />\n'
        '      <stop offset="100%" stop-color="#0c1b4d" stop-opacity="0" />\n'
        "    </radialGradient>"
    )

    css_lines: list[str] = [
        f"  @keyframes mega-rocket {{\n"
        f"    0% {{ transform: translateY({start_dy:.1f}px) scaleY(1.2); "
        f"opacity: 0; }}\n"
        f"    6% {{ opacity: 1; }}\n"
        f"    92% {{ transform: translateY(0px) scaleY(0.8); opacity: 1; }}\n"
        f"    100% {{ transform: translateY(-10px) scaleY(0.2); "
        f"opacity: 0; }}\n"
        f"  }}",
        # Stop rendering the burst group once it is over (~2.03s). It has
        # no blur filter: over fully transparent children Chromium paints a
        # filtered group as a black box (seen before launch and after burst).
        "  @keyframes mega-done {\n"
        "    to { visibility: hidden; }\n"
        "  }\n"
        "  @keyframes mega-flash {\n"
        "    0% { transform: scale(0.08); opacity: 0; }\n"
        "    18% { transform: scale(1.15); opacity: 1; }\n"
        "    55% { transform: scale(1.85); opacity: 0.45; }\n"
        "    100% { transform: scale(2.4); opacity: 0; }\n"
        "  }",
        "  @keyframes mega-ring {\n"
        "    0% { transform: scale(0.08); opacity: 0.95; }\n"
        "    55% { transform: scale(1.0); opacity: 0.55; }\n"
        "    100% { transform: scale(1.38); opacity: 0; }\n"
        "  }",
    ]

    palette = (
        "#ffd84d", "#ff5c8a", "#fff3a8", "#ff9f1c", "#72efdd", "#ff4d6d",
    )
    sparks: list[str] = []

    # 24 giant outer rays with golden trails & gravity droop
    for i in range(24):
        ang = math.radians(i * 15.0)
        dx = math.cos(ang) * r_outer
        dy = math.sin(ang) * r_outer
        drop_y = dy + r_outer * 0.24
        kf = f"mega-out-{i}"
        css_lines.append(
            f"  @keyframes {kf} {{\n"
            f"    0% {{ transform: translate(0px, 0px) scale(0.15); "
            f"opacity: 0; }}\n"
            f"    14% {{ transform: translate({dx * 0.45:.1f}px, "
            f"{dy * 0.45:.1f}px) scale(1.15); opacity: 1; }}\n"
            f"    65% {{ transform: translate({dx:.1f}px, "
            f"{dy + r_outer * 0.10:.1f}px) scale(1.0); opacity: 0.92; }}\n"
            f"    100% {{ transform: translate({dx * 1.08:.1f}px, "
            f"{drop_y:.1f}px) scale(0.2); opacity: 0; }}\n"
            f"  }}"
        )
        col = palette[i % len(palette)]
        tx = -math.cos(ang) * 24.0
        ty = -math.sin(ang) * 24.0
        sparks.append(
            f'      <g class="mega-part" style="animation: {kf} 1.35s '
            f'ease-out 0.68s 1 forwards;">\n'
            f'        <line x1="0" y1="0" x2="{tx:.1f}" y2="{ty:.1f}" '
            f'stroke="{col}" stroke-width="3.6" stroke-linecap="round" '
            f'opacity="0.92" />\n'
            f'        <circle cx="0" cy="0" r="4.5" fill="#ffffff" />\n'
            f'        <circle cx="0" cy="0" r="6.5" fill="{col}" '
            f'opacity="0.55" />\n'
            f"      </g>"
        )

    # 16 middle ring sparkling embers
    for i in range(16):
        ang = math.radians(i * 22.5 + 7.5)
        dx = math.cos(ang) * r_mid
        dy = math.sin(ang) * r_mid
        kf = f"mega-mid-{i}"
        css_lines.append(
            f"  @keyframes {kf} {{\n"
            f"    0% {{ transform: translate(0px, 0px) scale(0.2); "
            f"opacity: 0; }}\n"
            f"    18% {{ transform: translate({dx * 0.5:.1f}px, "
            f"{dy * 0.5:.1f}px) scale(1.1); opacity: 1; }}\n"
            f"    68% {{ transform: translate({dx:.1f}px, "
            f"{dy + r_mid * 0.14:.1f}px) scale(0.9); opacity: 0.88; }}\n"
            f"    100% {{ transform: translate({dx * 1.06:.1f}px, "
            f"{dy + r_mid * 0.28:.1f}px) scale(0.15); opacity: 0; }}\n"
            f"  }}"
        )
        col = palette[(i + 2) % len(palette)]
        tx = -math.cos(ang) * 14.0
        ty = -math.sin(ang) * 14.0
        sparks.append(
            f'      <g class="mega-part" style="animation: {kf} 1.25s '
            f'ease-out 0.72s 1 forwards;">\n'
            f'        <line x1="0" y1="0" x2="{tx:.1f}" y2="{ty:.1f}" '
            f'stroke="{col}" stroke-width="2.8" stroke-linecap="round" />\n'
            f'        <circle cx="0" cy="0" r="3.6" fill="{col}" />\n'
            f"      </g>"
        )

    # 12 bright inner core diamond sparkles
    for i in range(12):
        ang = math.radians(i * 30.0 + 15.0)
        dx = math.cos(ang) * r_inner
        dy = math.sin(ang) * r_inner
        kf = f"mega-in-{i}"
        css_lines.append(
            f"  @keyframes {kf} {{\n"
            f"    0% {{ transform: translate(0px, 0px) scale(0.2); "
            f"opacity: 0; }}\n"
            f"    22% {{ transform: translate({dx * 0.55:.1f}px, "
            f"{dy * 0.55:.1f}px) scale(1.15); opacity: 1; }}\n"
            f"    100% {{ transform: translate({dx:.1f}px, "
            f"{dy + r_inner * 0.22:.1f}px) scale(0.1); opacity: 0; }}\n"
            f"  }}"
        )
        sparks.append(
            f'      <circle class="mega-part" cx="0" cy="0" r="3.4" '
            f'fill="#fff7c2" style="animation: {kf} 1.05s ease-out '
            f'0.74s 1 forwards;" />'
        )

    sparks_str = "\n".join(sparks)
    markup = (
        f'    <g id="grand-firework" transform="translate({fx:.1f} {fy:.1f})" '
        f'style="animation: mega-done 0.01s linear 2.20s 1 forwards;">\n'
        f'      <g class="mega-part" style="animation: mega-rocket 0.72s '
        f'ease-out 0.00s 1 forwards;">\n'
        f'        <line x1="0" y1="0" x2="0" y2="90" stroke="#ffe566" '
        f'stroke-width="5" stroke-linecap="round" opacity="0.92" />\n'
        f'        <line x1="0" y1="0" x2="0" y2="52" stroke="#ffffff" '
        f'stroke-width="2.5" stroke-linecap="round" />\n'
        f'        <circle cx="0" cy="0" r="6" fill="#ffffff" />\n'
        f"      </g>\n"
        f'      <circle class="mega-part" cx="0" cy="0" r="145" '
        f'fill="url(#mega-flash-grad)" style="animation: mega-flash 0.95s '
        f'ease-out 0.66s 1 forwards;" />\n'
        f'      <circle class="mega-part" cx="0" cy="0" r="160" fill="none" '
        f'stroke="#ffe566" stroke-width="2.6" style="animation: mega-ring '
        f'0.85s ease-out 0.68s 1 forwards;" />\n'
        f"{sparks_str}\n"
        f"    </g>"
    )
    return defs, "\n".join(css_lines), markup


def build_outro_svg(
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
    """Build Slide 5 (image_5): grand firework intro -> reveal -> loop."""
    del include_stars  # Slide 5 uses fireworks & falling petals instead.
    bg_uri = _cached_data_uri(str(background_path), "image/png")
    logo_path = icons_dir / "mwg_logo.png"
    logo_uri = _cached_data_uri(str(logo_path), "image/png")
    logo_ratio = _cached_image_ratio(str(logo_path))

    hero_path = icons_dir / "tet_goat.png"
    hero_uri = _cached_data_uri(str(hero_path), "image/png")
    hero_ratio = _cached_image_ratio(str(hero_path))

    font_face_css = _font_face_css(title_font_path, subtitle_font_path)

    mega_defs, mega_css, mega_markup = _build_grand_firework_defs_and_markup(
        width, height,
    )
    fw_defs, fw_css, fw_markup = _build_fireworks_defs_and_markup(
        width, height,
    )
    petal_defs, petal_css, petals_back, petals_front = (
        _build_petals_defs_and_markup(width, height)
    )

    max_w = width * 0.88
    t1 = title_line1.strip()
    yr = year.strip()
    th1 = thanks_line1.strip()
    th2 = thanks_line2.strip()
    f1 = footer_line1.strip()
    f2 = footer_line2.strip()

    red_px = _fit_font_size(t1, title_font_path, round(width * 0.118), max_w)
    yr_px = _fit_font_size(yr, title_font_path, round(width * 0.118), max_w)
    th1_px = _fit_font_size(
        th1, title_font_path, round(width * 0.108), max_w,
    )
    th2_px = _fit_font_size(
        th2, title_font_path, round(width * 0.108), max_w,
    )
    f1_px = _fit_font_size(
        f1, subtitle_font_path, round(width * 0.056), max_w,
    )
    f2_px = _fit_font_size(
        f2, subtitle_font_path, round(width * 0.056), max_w,
    )

    logo_w = width * 0.270
    logo_h = logo_w * logo_ratio
    logo_x = width * 0.500 - logo_w / 2
    logo_y = height * 0.095 - logo_h / 2

    hero_w = width * 0.840
    hero_h = hero_w * hero_ratio
    hero_cx = width * 0.500
    hero_cy = height * 0.655

    cx = width / 2
    t1_y = height * 0.145 + red_px * 0.85
    yr_y = height * 0.228 + yr_px * 0.85
    th1_y = height * 0.305 + th1_px * 0.85
    th2_y = height * 0.382 + th2_px * 0.85
    f1_y = height * 0.885 + f1_px * 0.85
    f2_y = height * 0.925 + f2_px * 0.85

    t1_markup, next_t = _build_typewriter_text(
        t1, css_class="red-text", x=cx, y=t1_y, font_size=red_px,
        font_weight=700, start_delay=1.12, char_step=0.042,
    )
    yr_markup, next_t = _build_typewriter_text(
        yr, css_class="red-text", x=cx, y=yr_y, font_size=yr_px,
        font_weight=700, start_delay=next_t + 0.06, char_step=0.080,
    )
    th1_markup, next_t = _build_typewriter_text(
        th1, css_class="white-text", x=cx, y=th1_y, font_size=th1_px,
        font_weight=700, start_delay=next_t + 0.10, char_step=0.040,
    )
    th2_markup, next_t = _build_typewriter_text(
        th2, css_class="white-text", x=cx, y=th2_y, font_size=th2_px,
        font_weight=700, start_delay=next_t + 0.06, char_step=0.040,
    )
    f1_markup, next_t = _build_typewriter_text(
        f1, css_class="footer-text", x=cx, y=f1_y, font_size=f1_px,
        font_weight=600, start_delay=next_t + 0.12, char_step=0.028,
    )
    f2_markup, _ = _build_typewriter_text(
        f2, css_class="footer-text", x=cx, y=f2_y, font_size=f2_px,
        font_weight=600, start_delay=next_t + 0.05, char_step=0.028,
    )

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg"
     viewBox="0 0 {width} {height}" width="{width}" height="{height}">
  <defs>
    <filter id="logo-glow" x="-20%" y="-20%" width="140%" height="140%">
      <feDropShadow dx="0" dy="2" stdDeviation="5"
                    flood-color="#ffce28" flood-opacity="0.28" />
    </filter>
    <filter id="hero-shadow" x="-12%" y="-12%" width="124%" height="130%">
      <feDropShadow dx="0" dy="10" stdDeviation="10"
                    flood-color="#040c2a" flood-opacity="0.45" />
    </filter>
    <filter id="red-glow" x="-20%" y="-30%" width="140%" height="160%">
      <feGaussianBlur in="SourceAlpha" stdDeviation="4" result="blur1" />
      <feFlood flood-color="#ffb800" flood-opacity="0.55" result="col1" />
      <feComposite in="col1" in2="blur1" operator="in" result="glow1" />
      <feMerge>
        <feMergeNode in="glow1" />
        <feMergeNode in="SourceGraphic" />
      </feMerge>
    </filter>
    <filter id="text-glow" x="-20%" y="-30%" width="140%" height="160%">
      <feGaussianBlur in="SourceAlpha" stdDeviation="4.5" result="blur1" />
      <feFlood flood-color="#ebe1ff" flood-opacity="0.78" result="col1" />
      <feComposite in="col1" in2="blur1" operator="in" result="glow1" />
      <feGaussianBlur in="SourceAlpha" stdDeviation="10" result="blur2" />
      <feFlood flood-color="#bed2ff" flood-opacity="0.45" result="col2" />
      <feComposite in="col2" in2="blur2" operator="in" result="glow2" />
      <feMerge>
        <feMergeNode in="glow2" />
        <feMergeNode in="glow1" />
        <feMergeNode in="SourceGraphic" />
      </feMerge>
    </filter>
    <filter id="lime-glow" x="-20%" y="-30%" width="140%" height="160%">
      <feGaussianBlur in="SourceAlpha" stdDeviation="3.5" result="blur1" />
      <feFlood flood-color="#ffb800" flood-opacity="0.65" result="col1" />
      <feComposite in="col1" in2="blur1" operator="in" result="glow1" />
      <feMerge>
        <feMergeNode in="glow1" />
        <feMergeNode in="SourceGraphic" />
      </feMerge>
    </filter>
{mega_defs}
{fw_defs}
{petal_defs}
  </defs>
  <style><![CDATA[
{font_face_css}
  @keyframes hero-float {{
    0%, 100% {{ transform: translateY(-4.5px) scale(1); }}
    50% {{ transform: translateY(4.5px) scale(1.012); }}
  }}
  @keyframes reveal-up {{
    0% {{ opacity: 0; transform: translateY(24px) scale(0.92); }}
    70% {{ opacity: 1; transform: translateY(-3px) scale(1.02); }}
    100% {{ opacity: 1; transform: translateY(0px) scale(1); }}
  }}
  @keyframes reveal-hero {{
    0% {{ opacity: 0; transform: translateY(34px) scale(0.84); }}
    68% {{ opacity: 1; transform: translateY(-5px) scale(1.03); }}
    100% {{ opacity: 1; transform: translateY(0px) scale(1); }}
  }}
  @keyframes layer-fade-in {{
    0% {{ opacity: 0; }}
    100% {{ opacity: 1; }}
  }}
  @keyframes type-pop {{
    0% {{ opacity: 0; baseline-shift: -14px; }}
    65% {{ opacity: 1; baseline-shift: 5px; }}
    100% {{ opacity: 1; baseline-shift: 0px; }}
  }}
  .type-ch {{
    opacity: 0;
  }}
  .mega-part {{
    opacity: 0;
  }}
  .reveal-item {{
    opacity: 0;
    transform-box: fill-box;
    transform-origin: center;
  }}
  .reveal-layer {{
    opacity: 0;
  }}
  .hero-anim {{
    animation: hero-float 3.6s ease-in-out infinite;
  }}
  .red-text {{
    fill: #FFD500;
    font-family: 'RecapFont', sans-serif;
    text-anchor: middle;
    filter: url(#red-glow);
  }}
  .white-text {{
    fill: #ffffff;
    font-family: 'RecapFont', sans-serif;
    text-anchor: middle;
    filter: url(#text-glow);
  }}
  .footer-text {{
    fill: #FFD500;
    font-family: 'RecapFont', sans-serif;
    text-anchor: middle;
    filter: url(#lime-glow);
  }}
{mega_css}
{fw_css}
{petal_css}
  ]]></style>

  <image href="{bg_uri}" x="0" y="0" width="{width}" height="{height}"
         preserveAspectRatio="none" />
{mega_markup}
  <g id="fireworks-layer" class="reveal-layer"
     style="animation: layer-fade-in 0.8s ease-out 2.15s 1 forwards;">
{fw_markup}
  </g>
  <g id="petals-back-layer" class="reveal-layer"
     style="animation: layer-fade-in 0.8s ease-out 2.55s 1 forwards;">
{petals_back}
  </g>

  <g class="reveal-item"
     style="animation: reveal-up 0.55s ease-out 1.02s 1 forwards;">
    <image href="{logo_uri}" x="{logo_x:.1f}" y="{logo_y:.1f}"
           width="{logo_w:.1f}" height="{logo_h:.1f}"
           filter="url(#logo-glow)" />
  </g>

{t1_markup}
{yr_markup}
{th1_markup}
{th2_markup}

  <g transform="translate({hero_cx:.1f} {hero_cy:.1f})">
    <g class="reveal-item"
       style="animation: reveal-hero 0.75s ease-out 2.35s 1 forwards;">
      <g class="hero-anim" filter="url(#hero-shadow)">
        <image id="happy-new-year-img" href="{hero_uri}"
               x="{-hero_w / 2:.1f}" y="{-hero_h / 2:.1f}"
               width="{hero_w:.1f}" height="{hero_h:.1f}" />
      </g>
    </g>
  </g>

{f1_markup}
{f2_markup}
  <g id="petals-front-layer" class="reveal-layer"
     style="animation: layer-fade-in 0.8s ease-out 2.60s 1 forwards;">
{petals_front}
  </g>
</svg>
"""


def build_top_brand_svg(
    *,
    width: int,
    height: int,
    background_path: Path,
    icons_dir: Path,
    brands_dir: Path | None = None,
    title_font_path: Path,
    subtitle_font_path: Path,
    brand_filename: str = "store_dienmayxanh.png",
    brand_label: str = "Điện máy XANH",
    visit_count: int = 12,
    title_line1: str = "Chuỗi cửa hàng được bạn",
    title_line2: str = "mua nhiều nhất",
    include_stars: bool = True,
) -> str:
    """Build Slide 4 (image_4): customer's most-visited 3D MWG store icon."""
    del brands_dir  # Storefront 3D icons live in icons_dir (store_*.png).
    bg_uri = _cached_data_uri(str(background_path), "image/png")
    logo_path = icons_dir / "mwg_logo.png"
    logo_uri = _cached_data_uri(str(logo_path), "image/png")
    logo_ratio = _cached_image_ratio(str(logo_path))

    store_path = icons_dir / brand_filename
    store_uri = _cached_data_uri(str(store_path), "image/png")
    store_ratio = _cached_image_ratio(str(store_path))

    sparkle_path = icons_dir / "star_4point_yellow.png"
    sparkle_uri = _cached_data_uri(str(sparkle_path), "image/png")
    sparkle_ratio = _cached_image_ratio(str(sparkle_path))

    font_face_css = _font_face_css(title_font_path, subtitle_font_path)

    stars_defs, stars_css, stars_markup = ("", "", "")
    if include_stars:
        stars_defs, stars_css, stars_markup = _build_stars_defs_and_markup(
            specs=RISING_STAR_SPECS[::2],
            icons_dir=icons_dir,
            width=width,
            height=height,
            scale_factor=0.80,
            duration_s=7.2,
            opacity_mult=0.65,
            y_min=0.02,
            y_max=0.88,
            swap_icons=COIN_ICON_MAP,
            seed=4,
        )

    max_w = width * 0.90
    t1 = title_line1.strip()
    t2 = title_line2.strip()
    t1_px = _fit_font_size(t1, title_font_path, round(width * 0.106), max_w)
    t2_px = _fit_font_size(t2, title_font_path, round(width * 0.106), max_w)
    visit_num_px = round(width * 0.145)
    visit_lbl_px = round(width * 0.082)

    cx = width / 2
    logo_w = width * 0.270
    logo_h = logo_w * logo_ratio
    logo_x = cx - logo_w / 2
    logo_y = height * 0.088 - logo_h / 2

    t1_y = height * 0.138 + t1_px * 0.86
    t2_y = height * 0.212 + t2_px * 0.86

    store_w = width * 0.840
    store_h = store_w * store_ratio
    store_cy = height * 0.515

    # Corner golden sparkles around the 3D storefront
    spark_specs = (
        (-store_w * 0.44, -store_h * 0.42, width * 0.052, 0.0),
        (store_w * 0.45, -store_h * 0.36, width * 0.044, -0.8),
        (-store_w * 0.46, store_h * 0.34, width * 0.038, -1.5),
        (store_w * 0.47, store_h * 0.36, width * 0.046, -2.0),
    )
    spark_lines: list[str] = []
    for sx, sy, sw, sdelay in spark_specs:
        sh = sw * sparkle_ratio
        spark_lines.append(
            f'      <g transform="translate({sx:.1f} {sy:.1f})">\n'
            f'        <g class="badge-sparkle" '
            f'style="animation-delay: {sdelay:.2f}s;">\n'
            f'          <image href="{sparkle_uri}" x="{-sw / 2:.1f}" '
            f'y="{-sh / 2:.1f}" width="{sw:.1f}" height="{sh:.1f}" />\n'
            f"        </g>\n"
            f"      </g>"
        )
    sparks_markup = "\n".join(spark_lines)

    visit_markup = ""
    if visit_count > 0:
        visit_num_y = height * 0.728 + visit_num_px * 0.84
        visit_lbl_y = height * 0.818 + visit_lbl_px * 0.84
        visit_counter = _build_counter_svg_elements(
            element_id="visit-count-val",
            raw_value=str(visit_count),
            x=cx,
            y=visit_num_y,
            font_size=visit_num_px,
            css_class="visit-num",
            steps=24,
            start_delay=TOP_BRAND_COUNT_DELAY_S,
            step_dur=0.095,
            total_duration=TOP_BRAND_COUNT_DURATION_S,
        )
        visit_markup = (
            f"{visit_counter}\n"
            f'  <text class="script-text" x="{cx:.1f}" '
            f'y="{visit_lbl_y:.1f}" font-size="{visit_lbl_px}" '
            f'font-weight="600">đơn hàng</text>'
        )

    t1_esc = html_lib.escape(t1)
    t2_esc = html_lib.escape(t2)
    brand_esc = html_lib.escape(brand_label.strip())

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg"
     viewBox="0 0 {width} {height}" width="{width}" height="{height}">
  <defs>
    <radialGradient id="spot-aura" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#f2cf66" stop-opacity="0.30" />
      <stop offset="55%" stop-color="#4e8cff" stop-opacity="0.16" />
      <stop offset="100%" stop-color="#0c1b4d" stop-opacity="0" />
    </radialGradient>
    <filter id="logo-glow" x="-20%" y="-20%" width="140%" height="140%">
      <feDropShadow dx="0" dy="2" stdDeviation="5"
                    flood-color="#ffce28" flood-opacity="0.28" />
    </filter>
    <filter id="store-shadow" x="-12%" y="-12%" width="124%" height="130%">
      <feDropShadow dx="0" dy="14" stdDeviation="12"
                    flood-color="#040c2a" flood-opacity="0.52" />
    </filter>
    <filter id="text-glow" x="-20%" y="-30%" width="140%" height="160%">
      <feGaussianBlur in="SourceAlpha" stdDeviation="4.5" result="blur1" />
      <feFlood flood-color="#ebe1ff" flood-opacity="0.80" result="col1" />
      <feComposite in="col1" in2="blur1" operator="in" result="glow1" />
      <feGaussianBlur in="SourceAlpha" stdDeviation="10" result="blur2" />
      <feFlood flood-color="#bed2ff" flood-opacity="0.48" result="col2" />
      <feComposite in="col2" in2="blur2" operator="in" result="glow2" />
      <feMerge>
        <feMergeNode in="glow2" />
        <feMergeNode in="glow1" />
        <feMergeNode in="SourceGraphic" />
      </feMerge>
    </filter>
    <filter id="lime-glow" x="-20%" y="-30%" width="140%" height="160%">
      <feGaussianBlur in="SourceAlpha" stdDeviation="5" result="blur1" />
      <feFlood flood-color="#e6f64b" flood-opacity="0.75" result="col1" />
      <feComposite in="col1" in2="blur1" operator="in" result="glow1" />
      <feGaussianBlur in="SourceAlpha" stdDeviation="11" result="blur2" />
      <feFlood flood-color="#d2eb32" flood-opacity="0.40" result="col2" />
      <feComposite in="col2" in2="blur2" operator="in" result="glow2" />
      <feMerge>
        <feMergeNode in="glow2" />
        <feMergeNode in="glow1" />
        <feMergeNode in="SourceGraphic" />
      </feMerge>
    </filter>
{stars_defs}
  </defs>
  <style><![CDATA[
{font_face_css}
  @keyframes aura-pulse {{
    0%, 100% {{ transform: scale(0.95); opacity: 0.72; }}
    50% {{ transform: scale(1.06); opacity: 1; }}
  }}
  @keyframes brand-hero-bob {{
    0%, 100% {{ transform: translateY(-5px) scale(1); }}
    50% {{ transform: translateY(5px) scale(1.014); }}
  }}
  @keyframes sparkle-twinkle {{
    0%, 100% {{ transform: scale(0.82) rotate(-10deg); opacity: 0.75; }}
    50% {{ transform: scale(1.16) rotate(14deg); opacity: 1; }}
  }}
  @keyframes count-flash {{
    0%, 99.9% {{ opacity: 1; }}
    100% {{ opacity: 0; }}
  }}
  @keyframes count-land {{
    0% {{ opacity: 0; transform: scale(1); }}
    1% {{ opacity: 1; transform: scale(1); }}
    45% {{ opacity: 1; transform: scale(1.07); }}
    100% {{ opacity: 1; transform: scale(1); }}
  }}
  .aura-anim {{
    animation: aura-pulse 3.4s ease-in-out infinite;
  }}
  .brand-hero-anim {{
    animation: brand-hero-bob 3.6s ease-in-out infinite;
  }}
  .badge-sparkle {{
    animation: sparkle-twinkle 2.4s ease-in-out infinite;
  }}
  .script-text {{
    fill: #ffffff;
    font-family: 'RecapFont', sans-serif;
    text-anchor: middle;
    filter: url(#text-glow);
  }}
  .visit-num {{
    fill: #e6f64b;
    font-family: 'RecapFont', sans-serif;
    text-anchor: middle;
    filter: url(#lime-glow);
  }}
  .count-step {{
    opacity: 0;
  }}
  .count-final {{
    opacity: 0;
    transform-box: fill-box;
    transform-origin: center;
  }}
{stars_css}
  ]]></style>

  <image href="{bg_uri}" x="0" y="0" width="{width}" height="{height}"
         preserveAspectRatio="none" />
  <g id="stars-layer">
{stars_markup}
  </g>

  <image href="{logo_uri}" x="{logo_x:.1f}" y="{logo_y:.1f}"
         width="{logo_w:.1f}" height="{logo_h:.1f}"
         filter="url(#logo-glow)" />

  <text class="script-text" x="{cx:.1f}" y="{t1_y:.1f}"
        font-size="{t1_px}" font-weight="700">{t1_esc}</text>
  <text class="script-text" x="{cx:.1f}" y="{t2_y:.1f}"
        font-size="{t2_px}" font-weight="700">{t2_esc}</text>

  <g id="top-brand-showcase" data-brand="{brand_esc}"
     transform="translate({cx:.1f} {store_cy:.1f})">
    <g class="aura-anim">
      <ellipse cx="0" cy="10" rx="{store_w * 0.56:.1f}"
               ry="{store_h * 0.56:.1f}" fill="url(#spot-aura)" />
    </g>
    <g class="brand-hero-anim">
      <image id="top-brand-logo" href="{store_uri}"
             x="{-store_w / 2:.1f}" y="{-store_h / 2:.1f}"
             width="{store_w:.1f}" height="{store_h:.1f}"
             filter="url(#store-shadow)" />
{sparks_markup}
    </g>
  </g>

{visit_markup}
</svg>
"""
