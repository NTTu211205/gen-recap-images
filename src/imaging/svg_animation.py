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

# Neat 2-row centered brand pill bar at the bottom of image_2 (4 top + 3 bot):
# (filename, cx, cy, width_ratio, float_phase)
SUMMARY_BRAND_LAYOUT: tuple[BrandSpec, ...] = (
    ("dienmayxanh.png", 0.176, 0.816, 0.198, 0.00),
    ("thegioididong.png", 0.392, 0.816, 0.198, 0.14),
    ("bachhoaxanh.png", 0.608, 0.816, 0.198, 0.28),
    ("topzone.png", 0.824, 0.816, 0.198, 0.42),
    ("avakids.png", 0.284, 0.862, 0.198, 0.57),
    ("erablue.png", 0.500, 0.862, 0.198, 0.71),
    ("ankhang.png", 0.716, 0.862, 0.198, 0.86),
)

# Intro slide (image_1): sparse, tasteful stars/coins flanking the cart only
# (clamped to lower y_min/y_max so the top headline stays spotless).
INTRO_STAR_SPECS: tuple[StarSpec, ...] = (
    ("star_4point_lavender.png", 0.072, 0.560, 0.036, 0.00, 0.004),
    ("star_4point_lavender.png", 0.118, 0.640, 0.026, 0.35, -0.003),
    ("star_4point_yellow.png", 0.118, 0.720, 0.044, 0.18, 0.004),
    ("dot_lavender.png", 0.095, 0.495, 0.015, 0.60, 0.003),
    ("star_4point_yellow.png", 0.906, 0.525, 0.038, 0.45, -0.004),
    ("star_4point_lavender.png", 0.892, 0.625, 0.046, 0.20, 0.004),
    ("star_5point_pink.png", 0.868, 0.725, 0.036, 0.72, -0.004),
    ("dot_lavender.png", 0.924, 0.680, 0.014, 0.85, -0.003),
)

# Subtle far-edge sparkles/coins for sleek minimal slides (image_2, image_3).
SUBTLE_EDGE_STAR_SPECS: tuple[StarSpec, ...] = (
    ("star_4point_lavender.png", 0.055, 0.260, 0.024, 0.10, 0.003),
    ("star_4point_yellow.png", 0.068, 0.640, 0.028, 0.52, -0.003),
    ("dot_lavender.png", 0.048, 0.450, 0.012, 0.30, 0.002),
    ("star_4point_yellow.png", 0.945, 0.310, 0.024, 0.25, -0.003),
    ("star_4point_lavender.png", 0.932, 0.680, 0.026, 0.70, 0.003),
    ("dot_lavender.png", 0.952, 0.500, 0.012, 0.84, -0.002),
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


def _navy_backdrop_defs() -> str:
    """Deep midnight-navy gradient veil for consistent modern contrast."""
    return (
        '    <linearGradient id="navy-veil" x1="0" y1="0" x2="0" y2="1">\n'
        '      <stop offset="0%" stop-color="#020b2e" '
        'stop-opacity="0.54" />\n'
        '      <stop offset="48%" stop-color="#031242" '
        'stop-opacity="0.34" />\n'
        '      <stop offset="80%" stop-color="#041957" '
        'stop-opacity="0.46" />\n'
        '      <stop offset="100%" stop-color="#05216e" '
        'stop-opacity="0.78" />\n'
        "    </linearGradient>"
    )


def _navy_backdrop_markup(bg_uri: str, width: int, height: int) -> str:
    return (
        f'  <image href="{bg_uri}" x="0" y="0" width="{width}" '
        f'height="{height}" preserveAspectRatio="none" />\n'
        f'  <rect x="0" y="0" width="{width}" height="{height}" '
        f'fill="url(#navy-veil)" />'
    )


def _build_countup_steps(
    raw: str,
    *,
    steps: int,
    start_delay: float,
    step_dur: float,
    total_duration: float | None = None,
    hide_before_start: bool = False,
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
        if start_delay > 0 and not hide_before_start:
            frames.append(("0", 0.0, times[1]))
        else:
            frames.append(("0", times[0], max(0.001, times[1] - times[0])))
        for v in range(1, target):
            dur = max(0.001, times[v + 1] - times[v])
            frames.append((_format_grouped(v, sep), times[v], dur))
        return frames, final_text, times[target], True

    if total_duration is not None:
        step_dur = total_duration / max(1, steps)

    if start_delay > 0 and not hide_before_start:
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
    year: str = "2026",
    subtitle_line1: str = "Nhìn lại năm qua",
    subtitle_line2: str = "bạn đã mua những gì?",
    include_stars: bool = True,
    include_cart: bool = True,
) -> str:
    """Build Slide 1 (image_1): clean MWG year intro + 3D cart + side coins."""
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
            scale_factor=1.0,
            duration_s=6.0,
            opacity_mult=0.92,
            y_min=0.45,
            y_max=0.84,
            swap_icons=COIN_ICON_MAP,
            seed=2026,
        )

    title_text = title.strip()
    year_text = year.strip()
    sub1_text = subtitle_line1.strip()
    sub2_text = subtitle_line2.strip()

    title_px = _fit_font_size(
        title_text, title_font_path, round(width * 0.088), width * 0.78,
    )
    year_px = _fit_font_size(
        year_text, title_font_path, round(width * 0.215), width * 0.80,
    )
    sub_init = round(width * 0.056)
    sub1_fit = _fit_font_size(
        sub1_text, subtitle_font_path, sub_init, width * 0.78,
    )
    sub2_fit = _fit_font_size(
        sub2_text, subtitle_font_path, sub_init, width * 0.78,
    )
    sub_px = min(sub1_fit, sub2_fit)

    cx = width / 2
    logo_w = width * 0.220
    logo_h = logo_w * logo_ratio
    logo_x = cx - logo_w / 2
    logo_y = height * 0.080 - logo_h / 2

    title_y = height * 0.172
    year_y = height * 0.292
    sub1_y = height * 0.354
    sub2_y = height * 0.398

    cart_w = width * 0.670
    cart_h = cart_w * cart_ratio
    cart_x = cx - cart_w / 2
    cart_y = height * 0.668 - cart_h / 2
    shadow_cx = cart_x + cart_w * 0.525
    shadow_cy = cart_y + cart_h * 0.945
    shadow_rx = cart_w * 0.37
    shadow_ry = cart_h * 0.048

    cart_markup = ""
    cart_css = ""
    if include_cart:
        enter_x = -width * 0.78
        glide_x = width * 0.022
        pull_x = width * 0.008
        exit_x = width * 0.84
        pivot_x = cart_x + cart_w * 0.44
        pivot_y = cart_y + cart_h * 0.88

        # Overlay tilted 3D spinning hub spokes + subtle tire grooves directly
        # onto the two foreground wheel faces of shopping_cart.png (783x900).
        wheel_specs = (
            (0.2152, 0.8322, 0.0260),
            (0.5383, 0.9461, 0.0268),
        )
        wheel_parts: list[str] = []
        for wf_x, wf_y, rf_y in wheel_specs:
            wx = cart_x + cart_w * wf_x
            wy = cart_y + cart_h * wf_y
            hr = cart_h * rf_y
            spokes = "".join(
                f'<line x1="0" y1="0" '
                f'x2="{math.cos(math.radians(a)) * hr * 0.80:.1f}" '
                f'y2="{math.sin(math.radians(a)) * hr * 0.80:.1f}" '
                f'stroke="#9a6100" stroke-width="{max(1.8, hr * 0.16):.1f}" '
                f'stroke-linecap="round" opacity="0.76" />'
                for a in (0, 120, 240)
            )
            treads = "".join(
                f'<line '
                f'x1="{math.cos(math.radians(a)) * hr * 1.14:.1f}" '
                f'y1="{math.sin(math.radians(a)) * hr * 1.14:.1f}" '
                f'x2="{math.cos(math.radians(a)) * hr * 1.48:.1f}" '
                f'y2="{math.sin(math.radians(a)) * hr * 1.48:.1f}" '
                f'stroke="#6e7787" stroke-width="{max(1.4, hr * 0.12):.1f}" '
                f'stroke-linecap="round" opacity="0.55" />'
                for a in range(0, 360, 60)
            )
            wheel_parts.append(
                f'        <g transform="translate({wx:.1f} {wy:.1f}) '
                f'rotate(-18) scale(0.68 1)">\n'
                f'          <g class="cart-wheel-spin">\n'
                f"            {treads}\n"
                f"            {spokes}\n"
                f'            <circle cx="0" cy="0" '
                f'r="{hr * 0.22:.1f}" fill="#b57400" opacity="0.88" />\n'
                f'            <circle cx="{hr * 0.48:.1f}" cy="0" '
                f'r="{hr * 0.14:.1f}" fill="#fff6b8" opacity="0.90" />\n'
                f"          </g>\n"
                f"        </g>"
            )
        wheels_markup = "\n".join(wheel_parts)

        # Speed streaks (<rect> so horizontal objectBoundingBox gradients show)
        # + tiny dust puffs trailing behind the wheels when rolling fast.
        sl_x = cart_x + cart_w * 0.04
        speed_lines = (
            f'      <g class="cart-speed-fx">\n'
            f'        <rect x="{sl_x - 84:.1f}" '
            f'y="{cart_y + cart_h * 0.34:.1f}" width="74" height="3.2" '
            f'rx="1.6" fill="url(#speed-grad)" />\n'
            f'        <rect x="{sl_x - 112:.1f}" '
            f'y="{cart_y + cart_h * 0.56:.1f}" width="108" height="3.6" '
            f'rx="1.8" fill="url(#speed-gold)" />\n'
            f'        <rect x="{sl_x - 68:.1f}" '
            f'y="{cart_y + cart_h * 0.79:.1f}" width="84" height="2.8" '
            f'rx="1.4" fill="url(#speed-grad)" />\n'
            f'        <circle cx="{cart_x + cart_w * 0.13:.1f}" '
            f'cy="{cart_y + cart_h * 0.87:.1f}" r="5.0" '
            f'fill="#dce8ff" opacity="0.48" />\n'
            f'        <circle cx="{cart_x + cart_w * 0.06:.1f}" '
            f'cy="{cart_y + cart_h * 0.85:.1f}" r="3.2" '
            f'fill="#ffd400" opacity="0.55" />\n'
            f'        <circle cx="{cart_x + cart_w * 0.44:.1f}" '
            f'cy="{cart_y + cart_h * 0.96:.1f}" r="4.5" '
            f'fill="#dce8ff" opacity="0.44" />\n'
            f"      </g>"
        )
        cart_markup = (
            '  <g id="shopping-cart-rig" class="cart-drive">\n'
            f'    <ellipse cx="{shadow_cx:.1f}" cy="{shadow_cy:.1f}" '
            f'rx="{shadow_rx:.1f}" ry="{shadow_ry:.1f}" '
            f'fill="rgba(3,10,36,0.52)" filter="url(#cart-floor)" />\n'
            f"{speed_lines}\n"
            f'    <g transform="translate({pivot_x:.1f} {pivot_y:.1f})">\n'
            '      <g class="cart-bounce">\n'
            f'        <g transform="translate({-pivot_x:.1f} '
            f'{-pivot_y:.1f})">\n'
            f'          <image href="{cart_uri}" x="{cart_x:.1f}" '
            f'y="{cart_y:.1f}" width="{cart_w:.1f}" '
            f'height="{cart_h:.1f}" />\n'
            f"{wheels_markup}\n"
            "        </g>\n"
            "      </g>\n"
            "    </g>\n"
            "  </g>"
        )
        cart_css = (
            "  @keyframes cart-drive {\n"
            f"    0% {{ transform: translateX({enter_x:.1f}px); "
            "opacity: 0; }\n"
            f"    4% {{ transform: translateX({enter_x * 0.88:.1f}px); "
            "opacity: 1; }\n"
            "    28% { transform: translateX(0px); opacity: 1; }\n"
            f"    58% {{ transform: translateX({glide_x:.1f}px); "
            "opacity: 1; }\n"
            f"    63% {{ transform: translateX({pull_x:.1f}px); "
            "opacity: 1; }\n"
            f"    96% {{ transform: translateX({exit_x:.1f}px); "
            "opacity: 1; }\n"
            f"    100% {{ transform: translateX({exit_x:.1f}px); "
            "opacity: 0; }\n"
            "  }\n"
            "  @keyframes cart-bounce {\n"
            "    0%, 12%, 20% { transform: translateY(0px) rotate(1.8deg); }\n"
            "    6%, 16%, 24% { transform: translateY(-3px) "
            "rotate(1.6deg); }\n"
            "    28% { transform: translateY(0px) rotate(2.3deg); }\n"
            "    34% { transform: translateY(-1px) rotate(-1.5deg); }\n"
            "    40%, 58% { transform: translateY(0px) rotate(0deg); }\n"
            "    63% { transform: translateY(1px) rotate(-2.6deg); }\n"
            "    70%, 80%, 90% { transform: translateY(-3.5px) "
            "rotate(2.6deg); }\n"
            "    75%, 85%, 96%, 100% { transform: translateY(0px) "
            "rotate(2.4deg); }\n"
            "  }\n"
            "  @keyframes wheel-spin {\n"
            "    0% { transform: rotate(0deg); }\n"
            "    28% { transform: rotate(420deg); }\n"
            "    58% { transform: rotate(452deg); }\n"
            "    63% { transform: rotate(438deg); }\n"
            "    96%, 100% { transform: rotate(960deg); }\n"
            "  }\n"
            "  @keyframes speed-fx {\n"
            "    0%, 28%, 62%, 100% { opacity: 0; }\n"
            "    8%, 22% { opacity: 0.48; }\n"
            "    69%, 92% { opacity: 0.62; }\n"
            "  }\n"
            "  .cart-drive {\n"
            "    animation: cart-drive 3.0s linear infinite;\n"
            "  }\n"
            "  .cart-bounce {\n"
            "    animation: cart-bounce 3.0s ease-in-out infinite;\n"
            "  }\n"
            "  .cart-wheel-spin {\n"
            "    animation: wheel-spin 3.0s linear infinite;\n"
            "  }\n"
            "  .cart-speed-fx {\n"
            "    animation: speed-fx 3.0s ease-in-out infinite;\n"
            "  }"
        )

    title_esc = html_lib.escape(title_text)
    year_esc = html_lib.escape(year_text)
    sub1_esc = html_lib.escape(sub1_text)
    sub2_esc = html_lib.escape(sub2_text)
    backdrop_defs = _navy_backdrop_defs()
    backdrop_markup = _navy_backdrop_markup(bg_uri, width, height)

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg"
     viewBox="0 0 {width} {height}" width="{width}" height="{height}">
  <defs>
{backdrop_defs}
    <linearGradient id="speed-grad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#c8dcff" stop-opacity="0" />
      <stop offset="100%" stop-color="#ffffff" stop-opacity="0.72" />
    </linearGradient>
    <linearGradient id="speed-gold" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#ffd400" stop-opacity="0" />
      <stop offset="100%" stop-color="#ffd400" stop-opacity="0.78" />
    </linearGradient>
    <filter id="cart-floor" x="-30%" y="-60%" width="160%" height="220%">
      <feGaussianBlur stdDeviation="11" />
    </filter>
    <filter id="crisp-shadow" x="-15%" y="-20%" width="130%" height="145%">
      <feDropShadow dx="0" dy="3" stdDeviation="4"
                    flood-color="#010820" flood-opacity="0.45" />
    </filter>
{stars_defs}
  </defs>
  <style><![CDATA[
{font_face_css}
  .headline-white {{
    fill: #ffffff;
    font-family: 'RecapFont', sans-serif;
    text-anchor: middle;
    filter: url(#crisp-shadow);
  }}
  .hero-gold {{
    fill: #FFD400;
    font-family: 'RecapFont', sans-serif;
    text-anchor: middle;
    letter-spacing: 1px;
    filter: url(#crisp-shadow);
  }}
  .subtitle-soft {{
    fill: #e8efff;
    font-family: 'RecapFont', sans-serif;
    text-anchor: middle;
  }}
{cart_css}
{stars_css}
  ]]></style>

{backdrop_markup}
  <g id="stars-layer">
{stars_markup}
  </g>
{cart_markup}
  <image href="{logo_uri}" x="{logo_x:.1f}" y="{logo_y:.1f}"
         width="{logo_w:.1f}" height="{logo_h:.1f}" />
  <text class="headline-white" x="{cx:.1f}" y="{title_y:.1f}"
        font-size="{title_px}" font-weight="700">{title_esc}</text>
  <text class="hero-gold" x="{cx:.1f}" y="{year_y:.1f}"
        font-size="{year_px}" font-weight="800">{year_esc}</text>
  <text class="subtitle-soft" x="{cx:.1f}" y="{sub1_y:.1f}"
        font-size="{sub_px}" font-weight="600">{sub1_esc}</text>
  <text class="subtitle-soft" x="{cx:.1f}" y="{sub2_y:.1f}"
        font-size="{sub_px}" font-weight="600">{sub2_esc}</text>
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
    font_weight: int = 700,
    hide_before_start: bool = False,
) -> str:
    """Emit stacked SVG <text> nodes: count up ONCE, then freeze forever."""
    intermediates, final_text, final_delay, animated = _build_countup_steps(
        raw_value,
        steps=steps,
        start_delay=start_delay,
        step_dur=step_dur,
        total_duration=total_duration,
        hide_before_start=hide_before_start,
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
        if hide_before_start and start_delay > 0:
            return (
                f'  <g transform="translate({x:.1f} {y:.1f})">\n'
                f'    <text id="{element_id}" class="{css_class} count-final"'
                f' x="0" y="0" font-size="{font_size}" '
                f'font-weight="{font_weight}" '
                f'style="animation: count-land 0.36s ease-out '
                f'{start_delay:.3f}s 1 forwards;">'
                f"{final_esc}{suffix_markup}</text>\n"
                f"  </g>"
            )
        return (
            f'  <text id="{element_id}" class="{css_class}" '
            f'x="{x:.1f}" y="{y:.1f}" font-size="{font_size}" '
            f'font-weight="{font_weight}">{final_esc}{suffix_markup}</text>'
        )

    lines: list[str] = [f'  <g id="{element_id}-group">']
    for label, delay, dur in intermediates:
        esc = html_lib.escape(label)
        lines.append(
            f'    <text class="{css_class} count-step" '
            f'x="{x:.1f}" y="{y:.1f}" font-size="{font_size}" '
            f'font-weight="{font_weight}" '
            f'style="animation: count-flash {dur:.3f}s steps(1, end) '
            f'{delay:.3f}s 1 none;">{esc}{suffix_markup}</text>'
        )
    lines.append(
        f'    <g transform="translate({x:.1f} {y:.1f})">\n'
        f'      <text id="{element_id}" class="{css_class} count-final" '
        f'x="0" y="0" font-size="{font_size}" font-weight="{font_weight}" '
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
    """Build Slide 2 (image_2): editorial metrics with typewriter + counters,
    subtle dividers, and a centered 4+3 brand pill bar at the bottom."""
    bg_uri = _cached_data_uri(str(background_path), "image/png")
    logo_path = icons_dir / "mwg_logo.png"
    logo_uri = _cached_data_uri(str(logo_path), "image/png")
    logo_ratio = _cached_image_ratio(str(logo_path))
    font_face_css = _font_face_css(title_font_path, subtitle_font_path)

    stars_defs, stars_css, stars_markup = ("", "", "")
    if include_stars:
        stars_defs, stars_css, stars_markup = _build_stars_defs_and_markup(
            specs=SUBTLE_EDGE_STAR_SPECS,
            icons_dir=icons_dir,
            width=width,
            height=height,
            scale_factor=0.85,
            duration_s=7.6,
            opacity_mult=0.22,
            y_min=0.05,
            y_max=0.90,
            swap_icons=COIN_ICON_MAP,
            seed=2,
        )

    cx = width / 2
    logo_w = width * 0.220
    logo_h = logo_w * logo_ratio
    logo_x = cx - logo_w / 2
    logo_y = height * 0.080 - logo_h / 2

    year_label = f"Năm {year.strip()}"
    year_lbl_px = _fit_font_size(
        year_label, title_font_path, round(width * 0.058), width * 0.72,
    )
    tx_num_px = _fit_font_size(
        transaction_count.strip(), title_font_path,
        round(width * 0.148), width * 0.70,
    )
    tx_lbl_px = round(width * 0.039)
    section_lbl_px = round(width * 0.043)
    spend_px = _fit_font_size(
        total_spend.strip(), title_font_path,
        round(width * 0.124), width * 0.86,
    )
    savings_px = _fit_font_size(
        total_savings.strip(), title_font_path,
        round(width * 0.096), width * 0.82,
    )
    unit_spend_px = round(width * 0.031)
    unit_save_px = round(width * 0.029)

    year_lbl_y = height * 0.156
    tx_num_y = height * 0.258
    tx_lbl_y = height * 0.296
    div1_y = height * 0.340
    spend_lbl_y = height * 0.396
    spend_val_y = height * 0.486
    spend_unit_y = height * 0.522
    div2_y = height * 0.568
    save_lbl_y = height * 0.622
    save_val_y = height * 0.692
    save_unit_y = height * 0.724
    div_half_w = width * 0.075

    # Sequential typewriter labels + one-shot count-up numbers (~4.7s total)
    year_markup, t_cur = _build_typewriter_text(
        year_label, css_class="heading-white", x=cx, y=year_lbl_y,
        font_size=year_lbl_px, font_weight=700,
        start_delay=0.12, char_step=0.036,
    )
    tx_start = t_cur + 0.04
    tx_counter_markup = _build_counter_svg_elements(
        element_id="tx-val",
        raw_value=transaction_count,
        x=cx,
        y=tx_num_y,
        font_size=tx_num_px,
        css_class="metric-gold",
        steps=16,
        start_delay=tx_start,
        step_dur=0.04,
        total_duration=0.62,
        font_weight=800,
        hide_before_start=True,
    )
    tx_lbl_markup, t_after_tx = _build_typewriter_text(
        "giao dịch", css_class="label-soft", x=cx, y=tx_lbl_y,
        font_size=tx_lbl_px, font_weight=600,
        start_delay=tx_start + 0.26, char_step=0.032,
    )
    div1_delay = max(tx_start + 0.62, t_after_tx) + 0.04
    spend_lbl_markup, t_after_slbl = _build_typewriter_text(
        "Tổng số tiền chi tiêu", css_class="label-soft", x=cx, y=spend_lbl_y,
        font_size=section_lbl_px, font_weight=600,
        start_delay=div1_delay + 0.10, char_step=0.030,
    )
    spend_start = t_after_slbl - 0.08
    spend_counter_markup = _build_counter_svg_elements(
        element_id="spend-val",
        raw_value=total_spend,
        x=cx,
        y=spend_val_y,
        font_size=spend_px,
        css_class="metric-gold",
        steps=24,
        start_delay=spend_start,
        step_dur=0.05,
        total_duration=1.18,
        font_weight=800,
        hide_before_start=True,
    )
    spend_unit_markup, _ = _build_typewriter_text(
        "VNĐ", css_class="unit-soft", x=cx, y=spend_unit_y,
        font_size=unit_spend_px, font_weight=600,
        start_delay=spend_start + 0.30, char_step=0.045,
    )
    div2_delay = spend_start + 1.18 + 0.06
    save_lbl_markup, t_after_svlbl = _build_typewriter_text(
        "Bạn đã tiết kiệm", css_class="label-soft", x=cx, y=save_lbl_y,
        font_size=section_lbl_px, font_weight=600,
        start_delay=div2_delay + 0.10, char_step=0.030,
    )
    save_start = t_after_svlbl - 0.08
    save_counter_markup = _build_counter_svg_elements(
        element_id="save-val",
        raw_value=total_savings,
        x=cx,
        y=save_val_y,
        font_size=savings_px,
        css_class="metric-white",
        steps=20,
        start_delay=save_start,
        step_dur=0.045,
        total_duration=0.92,
        font_weight=800,
        hide_before_start=True,
    )
    save_unit_markup, _ = _build_typewriter_text(
        "VNĐ", css_class="unit-soft", x=cx, y=save_unit_y,
        font_size=unit_save_px, font_weight=600,
        start_delay=save_start + 0.24, char_step=0.045,
    )
    brands_delay = save_start + 0.62

    # 7 brand pills in a uniform 4 + 3 centered bottom grid
    brand_defs_lines: list[str] = []
    brand_markup_lines: list[str] = []
    brand_rx = round(width * 0.012)
    for idx, (fname, bcx, bcy, bw_ratio, phase) in enumerate(
        SUMMARY_BRAND_LAYOUT
    ):
        bpath = brands_dir / fname
        buri = _cached_data_uri(str(bpath), "image/png")
        bw = width * bw_ratio
        bh = bw * 0.305
        bx = bcx * width
        by = bcy * height
        delay_s = -phase * 3.4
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
            f'preserveAspectRatio="xMidYMid slice" '
            f'clip-path="url(#{clip_id})" />\n'
            f"      </g>\n"
            f"    </g>"
        )
    brand_defs = "\n".join(brand_defs_lines)
    brand_markup = "\n".join(brand_markup_lines)
    backdrop_defs = _navy_backdrop_defs()
    backdrop_markup = _navy_backdrop_markup(bg_uri, width, height)

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg"
     viewBox="0 0 {width} {height}" width="{width}" height="{height}">
  <defs>
{backdrop_defs}
    <filter id="brand-shadow" x="-12%" y="-18%" width="124%" height="148%">
      <feDropShadow dx="0" dy="4" stdDeviation="4"
                    flood-color="#020820" flood-opacity="0.45" />
    </filter>
    <filter id="crisp-shadow" x="-15%" y="-20%" width="130%" height="145%">
      <feDropShadow dx="0" dy="3" stdDeviation="4"
                    flood-color="#010820" flood-opacity="0.42" />
    </filter>
{stars_defs}
{brand_defs}
  </defs>
  <style><![CDATA[
{font_face_css}
  @keyframes brand-bob {{
    0%, 100% {{ transform: translateY(-2.0px); }}
    50% {{ transform: translateY(2.0px); }}
  }}
  @keyframes count-flash {{
    0%, 99.9% {{ opacity: 1; }}
    100% {{ opacity: 0; }}
  }}
  @keyframes count-land {{
    0% {{ opacity: 0; transform: scale(0.96); }}
    1% {{ opacity: 1; transform: scale(0.98); }}
    48% {{ opacity: 1; transform: scale(1.045); }}
    100% {{ opacity: 1; transform: scale(1); }}
  }}
  @keyframes type-pop {{
    0% {{ opacity: 0; baseline-shift: -10px; }}
    65% {{ opacity: 1; baseline-shift: 3px; }}
    100% {{ opacity: 1; baseline-shift: 0px; }}
  }}
  @keyframes reveal-up {{
    0% {{ opacity: 0; transform: translateY(16px); }}
    100% {{ opacity: 1; transform: translateY(0px); }}
  }}
  @keyframes divider-in {{
    0% {{ opacity: 0; transform: scaleX(0.2); }}
    100% {{ opacity: 1; transform: scaleX(1); }}
  }}
  .type-ch {{
    opacity: 0;
  }}
  .reveal-item {{
    opacity: 0;
  }}
  .divider-line {{
    opacity: 0;
    transform-box: fill-box;
    transform-origin: center;
  }}
  .brand-float {{
    animation: brand-bob 3.4s ease-in-out infinite;
  }}
  .heading-white {{
    fill: #ffffff;
    font-family: 'RecapFont', sans-serif;
    text-anchor: middle;
  }}
  .label-soft {{
    fill: #dde6ff;
    font-family: 'RecapFont', sans-serif;
    text-anchor: middle;
  }}
  .unit-soft {{
    fill: #cfdcf8;
    font-family: 'RecapFont', sans-serif;
    text-anchor: middle;
    letter-spacing: 1.4px;
  }}
  .metric-gold {{
    fill: #FFD400;
    font-family: 'RecapFont', sans-serif;
    text-anchor: middle;
    letter-spacing: 0.5px;
    filter: url(#crisp-shadow);
  }}
  .metric-white {{
    fill: #ffffff;
    font-family: 'RecapFont', sans-serif;
    text-anchor: middle;
    letter-spacing: 0.4px;
    filter: url(#crisp-shadow);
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

{backdrop_markup}
  <g id="stars-layer">
{stars_markup}
  </g>

  <image href="{logo_uri}" x="{logo_x:.1f}" y="{logo_y:.1f}"
         width="{logo_w:.1f}" height="{logo_h:.1f}" />

{year_markup}
{tx_counter_markup}
{tx_lbl_markup}

  <line class="divider-line" x1="{cx - div_half_w:.1f}" y1="{div1_y:.1f}"
        x2="{cx + div_half_w:.1f}" y2="{div1_y:.1f}"
        stroke="rgba(255,255,255,0.22)" stroke-width="1.6"
        stroke-linecap="round"
        style="animation: divider-in 0.32s ease-out
               {div1_delay:.3f}s 1 forwards;" />

{spend_lbl_markup}
{spend_counter_markup}
{spend_unit_markup}

  <line class="divider-line" x1="{cx - div_half_w:.1f}" y1="{div2_y:.1f}"
        x2="{cx + div_half_w:.1f}" y2="{div2_y:.1f}"
        stroke="rgba(255,255,255,0.22)" stroke-width="1.6"
        stroke-linecap="round"
        style="animation: divider-in 0.32s ease-out
               {div2_delay:.3f}s 1 forwards;" />

{save_lbl_markup}
{save_counter_markup}
{save_unit_markup}

  <g id="brands-layer" class="reveal-item"
     style="animation: reveal-up 0.48s ease-out
            {brands_delay:.3f}s 1 forwards;">
{brand_markup}
  </g>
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
    thanks_line1: str = "Cảm ơn bạn đã đồng hành",
    thanks_line2: str = "cùng MWG",
    footer_line1: str = "Cùng MWG tạo ra những trải nghiệm",
    footer_line2: str = "mua sắm đáng nhớ nhé!",
    include_stars: bool = True,
) -> str:
    """Build Slide 4 (image_4): firework intro -> clean New Year outro."""
    del include_stars  # Slide 4 uses fireworks & falling petals instead.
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

    t1 = title_line1.strip()
    yr = year.strip()
    th1 = thanks_line1.strip()
    th2 = thanks_line2.strip()
    f1 = footer_line1.strip()
    f2 = footer_line2.strip()

    t1_px = _fit_font_size(t1, title_font_path, round(width * 0.068),
                           width * 0.84)
    yr_px = _fit_font_size(yr, title_font_path, round(width * 0.205),
                           width * 0.80)
    th_init = round(width * 0.047)
    th1_fit = _fit_font_size(th1, subtitle_font_path, th_init, width * 0.84)
    th2_fit = _fit_font_size(th2, subtitle_font_path, th_init, width * 0.84)
    th_px = min(th1_fit, th2_fit)
    f_init = round(width * 0.036)
    f1_fit = _fit_font_size(f1, subtitle_font_path, f_init, width * 0.86)
    f2_fit = _fit_font_size(f2, subtitle_font_path, f_init, width * 0.86)
    f_px = min(f1_fit, f2_fit)

    cx = width / 2
    logo_w = width * 0.220
    logo_h = logo_w * logo_ratio
    logo_x = cx - logo_w / 2
    logo_y = height * 0.080 - logo_h / 2

    hero_w = width * 0.815
    hero_h = hero_w * hero_ratio
    hero_cx = cx
    hero_cy = height * 0.640

    t1_y = height * 0.168
    yr_y = height * 0.290
    th1_y = height * 0.354
    th2_y = height * 0.394
    f1_y = height * 0.878
    f2_y = height * 0.916

    t1_markup, next_t = _build_typewriter_text(
        t1, css_class="headline-white", x=cx, y=t1_y, font_size=t1_px,
        font_weight=700, start_delay=1.08, char_step=0.038,
    )
    yr_markup, next_t = _build_typewriter_text(
        yr, css_class="hero-gold", x=cx, y=yr_y, font_size=yr_px,
        font_weight=800, start_delay=next_t + 0.05, char_step=0.075,
    )
    th1_markup, next_t = _build_typewriter_text(
        th1, css_class="subtitle-soft", x=cx, y=th1_y, font_size=th_px,
        font_weight=600, start_delay=next_t + 0.08, char_step=0.034,
    )
    th2_markup, next_t = _build_typewriter_text(
        th2, css_class="subtitle-soft", x=cx, y=th2_y, font_size=th_px,
        font_weight=600, start_delay=next_t + 0.04, char_step=0.036,
    )
    f1_markup, next_t = _build_typewriter_text(
        f1, css_class="footer-white", x=cx, y=f1_y, font_size=f_px,
        font_weight=600, start_delay=next_t + 0.10, char_step=0.025,
    )
    f2_markup, _ = _build_typewriter_text(
        f2, css_class="footer-gold", x=cx, y=f2_y, font_size=f_px,
        font_weight=700, start_delay=next_t + 0.04, char_step=0.026,
    )
    backdrop_defs = _navy_backdrop_defs()
    backdrop_markup = _navy_backdrop_markup(bg_uri, width, height)

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg"
     viewBox="0 0 {width} {height}" width="{width}" height="{height}">
  <defs>
{backdrop_defs}
    <filter id="hero-shadow" x="-12%" y="-12%" width="124%" height="130%">
      <feDropShadow dx="0" dy="10" stdDeviation="10"
                    flood-color="#020820" flood-opacity="0.48" />
    </filter>
    <filter id="crisp-shadow" x="-15%" y="-20%" width="130%" height="145%">
      <feDropShadow dx="0" dy="3" stdDeviation="4"
                    flood-color="#010820" flood-opacity="0.45" />
    </filter>
{mega_defs}
{fw_defs}
{petal_defs}
  </defs>
  <style><![CDATA[
{font_face_css}
  @keyframes hero-float {{
    0%, 100% {{ transform: translateY(-4.0px) scale(1); }}
    50% {{ transform: translateY(4.0px) scale(1.010); }}
  }}
  @keyframes reveal-up {{
    0% {{ opacity: 0; transform: translateY(20px) scale(0.94); }}
    70% {{ opacity: 1; transform: translateY(-2px) scale(1.015); }}
    100% {{ opacity: 1; transform: translateY(0px) scale(1); }}
  }}
  @keyframes reveal-hero {{
    0% {{ opacity: 0; transform: translateY(30px) scale(0.86); }}
    68% {{ opacity: 1; transform: translateY(-4px) scale(1.025); }}
    100% {{ opacity: 1; transform: translateY(0px) scale(1); }}
  }}
  @keyframes layer-fade-in {{
    0% {{ opacity: 0; }}
    100% {{ opacity: 1; }}
  }}
  @keyframes fw-fade-in {{
    0% {{ opacity: 0; }}
    100% {{ opacity: 0.45; }}
  }}
  @keyframes type-pop {{
    0% {{ opacity: 0; baseline-shift: -12px; }}
    65% {{ opacity: 1; baseline-shift: 4px; }}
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
  .headline-white {{
    fill: #ffffff;
    font-family: 'RecapFont', sans-serif;
    text-anchor: middle;
    filter: url(#crisp-shadow);
  }}
  .hero-gold {{
    fill: #FFD400;
    font-family: 'RecapFont', sans-serif;
    text-anchor: middle;
    letter-spacing: 1px;
    filter: url(#crisp-shadow);
  }}
  .subtitle-soft {{
    fill: #e8efff;
    font-family: 'RecapFont', sans-serif;
    text-anchor: middle;
  }}
  .footer-white {{
    fill: #e8efff;
    font-family: 'RecapFont', sans-serif;
    text-anchor: middle;
  }}
  .footer-gold {{
    fill: #FFD400;
    font-family: 'RecapFont', sans-serif;
    text-anchor: middle;
  }}
{mega_css}
{fw_css}
{petal_css}
  ]]></style>

{backdrop_markup}
{mega_markup}
  <g id="fireworks-layer" class="reveal-layer"
     style="animation: fw-fade-in 0.8s ease-out 2.15s 1 forwards;">
{fw_markup}
  </g>
  <g id="petals-back-layer" class="reveal-layer"
     style="animation: layer-fade-in 0.8s ease-out 2.55s 1 forwards;">
{petals_back}
  </g>

  <g class="reveal-item"
     style="animation: reveal-up 0.55s ease-out 1.00s 1 forwards;">
    <image href="{logo_uri}" x="{logo_x:.1f}" y="{logo_y:.1f}"
           width="{logo_w:.1f}" height="{logo_h:.1f}" />
  </g>

{t1_markup}
{yr_markup}
{th1_markup}
{th2_markup}

  <g transform="translate({hero_cx:.1f} {hero_cy:.1f})">
    <g class="reveal-item"
       style="animation: reveal-hero 0.75s ease-out 2.25s 1 forwards;">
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
    title_line1: str = "Chuỗi cửa hàng bạn",
    title_line2: str = "mua nhiều nhất",
    include_stars: bool = True,
) -> str:
    """Build Slide 3 (image_3): top visited 3D store + typewriter + counter."""
    del brands_dir  # Storefront 3D icons live in icons_dir (store_*.png).
    bg_uri = _cached_data_uri(str(background_path), "image/png")
    logo_path = icons_dir / "mwg_logo.png"
    logo_uri = _cached_data_uri(str(logo_path), "image/png")
    logo_ratio = _cached_image_ratio(str(logo_path))

    store_path = icons_dir / brand_filename
    store_uri = _cached_data_uri(str(store_path), "image/png")
    store_ratio = _cached_image_ratio(str(store_path))

    font_face_css = _font_face_css(title_font_path, subtitle_font_path)

    stars_defs, stars_css, stars_markup = ("", "", "")
    if include_stars:
        stars_defs, stars_css, stars_markup = _build_stars_defs_and_markup(
            specs=SUBTLE_EDGE_STAR_SPECS,
            icons_dir=icons_dir,
            width=width,
            height=height,
            scale_factor=0.85,
            duration_s=7.6,
            opacity_mult=0.22,
            y_min=0.05,
            y_max=0.90,
            swap_icons=COIN_ICON_MAP,
            seed=4,
        )

    t1 = title_line1.strip()
    t2 = title_line2.strip()
    t1_px = _fit_font_size(
        t1, subtitle_font_path, round(width * 0.056), width * 0.84,
    )
    t2_px = _fit_font_size(
        t2, title_font_path, round(width * 0.094), width * 0.84,
    )
    visit_num_px = round(width * 0.165)
    visit_lbl_px = round(width * 0.046)

    cx = width / 2
    logo_w = width * 0.220
    logo_h = logo_w * logo_ratio
    logo_x = cx - logo_w / 2
    logo_y = height * 0.080 - logo_h / 2

    t1_y = height * 0.172
    t2_y = height * 0.238

    store_w = width * 0.835
    store_h = store_w * store_ratio
    store_cy = height * 0.510

    t1_markup, next_t = _build_typewriter_text(
        t1, css_class="subtitle-soft", x=cx, y=t1_y, font_size=t1_px,
        font_weight=600, start_delay=0.10, char_step=0.032,
    )
    t2_markup, after_t2 = _build_typewriter_text(
        t2, css_class="headline-white", x=cx, y=t2_y, font_size=t2_px,
        font_weight=800, start_delay=next_t + 0.05, char_step=0.034,
    )

    visit_markup = ""
    if visit_count > 0:
        visit_num_y = height * 0.798
        visit_lbl_y = height * 0.848
        count_start = after_t2 + 0.06
        visit_counter = _build_counter_svg_elements(
            element_id="visit-count-val",
            raw_value=str(visit_count),
            x=cx,
            y=visit_num_y,
            font_size=visit_num_px,
            css_class="visit-num",
            steps=24,
            start_delay=count_start,
            step_dur=0.095,
            total_duration=TOP_BRAND_COUNT_DURATION_S,
            font_weight=800,
            hide_before_start=True,
        )
        visit_lbl_markup, _ = _build_typewriter_text(
            "đơn hàng", css_class="label-soft", x=cx, y=visit_lbl_y,
            font_size=visit_lbl_px, font_weight=600,
            start_delay=count_start + 0.45, char_step=0.036,
        )
        visit_markup = f"{visit_counter}\n{visit_lbl_markup}"

    brand_esc = html_lib.escape(brand_label.strip())
    backdrop_defs = _navy_backdrop_defs()
    backdrop_markup = _navy_backdrop_markup(bg_uri, width, height)

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg"
     viewBox="0 0 {width} {height}" width="{width}" height="{height}">
  <defs>
{backdrop_defs}
    <radialGradient id="spot-aura" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#6fa8ff" stop-opacity="0.18" />
      <stop offset="55%" stop-color="#2a5ec7" stop-opacity="0.08" />
      <stop offset="100%" stop-color="#031242" stop-opacity="0" />
    </radialGradient>
    <filter id="store-shadow" x="-12%" y="-12%" width="124%" height="130%">
      <feDropShadow dx="0" dy="14" stdDeviation="12"
                    flood-color="#010820" flood-opacity="0.58" />
    </filter>
    <filter id="crisp-shadow" x="-15%" y="-20%" width="130%" height="145%">
      <feDropShadow dx="0" dy="3" stdDeviation="4"
                    flood-color="#010820" flood-opacity="0.45" />
    </filter>
{stars_defs}
  </defs>
  <style><![CDATA[
{font_face_css}
  @keyframes aura-pulse {{
    0%, 100% {{ transform: scale(0.96); opacity: 0.78; }}
    50% {{ transform: scale(1.04); opacity: 1; }}
  }}
  @keyframes brand-hero-bob {{
    0%, 100% {{ transform: translateY(-3.5px) scale(1); }}
    50% {{ transform: translateY(3.5px) scale(1.010); }}
  }}
  @keyframes reveal-hero {{
    0% {{ opacity: 0; transform: translateY(24px) scale(0.90); }}
    68% {{ opacity: 1; transform: translateY(-3px) scale(1.02); }}
    100% {{ opacity: 1; transform: translateY(0px) scale(1); }}
  }}
  @keyframes type-pop {{
    0% {{ opacity: 0; baseline-shift: -10px; }}
    65% {{ opacity: 1; baseline-shift: 3px; }}
    100% {{ opacity: 1; baseline-shift: 0px; }}
  }}
  @keyframes count-flash {{
    0%, 99.9% {{ opacity: 1; }}
    100% {{ opacity: 0; }}
  }}
  @keyframes count-land {{
    0% {{ opacity: 0; transform: scale(0.96); }}
    1% {{ opacity: 1; transform: scale(0.98); }}
    45% {{ opacity: 1; transform: scale(1.055); }}
    100% {{ opacity: 1; transform: scale(1); }}
  }}
  .type-ch {{
    opacity: 0;
  }}
  .reveal-item {{
    opacity: 0;
    transform-box: fill-box;
    transform-origin: center;
  }}
  .aura-anim {{
    animation: aura-pulse 3.6s ease-in-out infinite;
  }}
  .brand-hero-anim {{
    animation: brand-hero-bob 3.8s ease-in-out infinite;
  }}
  .headline-white {{
    fill: #ffffff;
    font-family: 'RecapFont', sans-serif;
    text-anchor: middle;
    filter: url(#crisp-shadow);
  }}
  .subtitle-soft {{
    fill: #e8efff;
    font-family: 'RecapFont', sans-serif;
    text-anchor: middle;
  }}
  .label-soft {{
    fill: #dde6ff;
    font-family: 'RecapFont', sans-serif;
    text-anchor: middle;
  }}
  .visit-num {{
    fill: #FFD400;
    font-family: 'RecapFont', sans-serif;
    text-anchor: middle;
    filter: url(#crisp-shadow);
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

{backdrop_markup}
  <g id="stars-layer">
{stars_markup}
  </g>

  <image href="{logo_uri}" x="{logo_x:.1f}" y="{logo_y:.1f}"
         width="{logo_w:.1f}" height="{logo_h:.1f}" />

{t1_markup}
{t2_markup}

  <g id="top-brand-showcase" data-brand="{brand_esc}"
     transform="translate({cx:.1f} {store_cy:.1f})">
    <g class="reveal-item"
       style="animation: reveal-hero 0.65s ease-out 0.42s 1 forwards;">
      <g class="aura-anim">
        <ellipse cx="0" cy="14" rx="{store_w * 0.54:.1f}"
                 ry="{store_h * 0.52:.1f}" fill="url(#spot-aura)" />
      </g>
      <g class="brand-hero-anim">
        <image id="top-brand-logo" href="{store_uri}"
               x="{-store_w / 2:.1f}" y="{-store_h / 2:.1f}"
               width="{store_w:.1f}" height="{store_h:.1f}"
               filter="url(#store-shadow)" />
      </g>
    </g>
  </g>

{visit_markup}
</svg>
"""
