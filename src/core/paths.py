# Resolve shared resource locations from the project root, not the caller cwd.

from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[2]
OUTPUT_DIR = PROJECT_DIR / "output"
BACKGROUND_DIR = PROJECT_DIR / "background"
INTRO_ICONS_DIR = BACKGROUND_DIR / "icons"
BRANDS_DIR = BACKGROUND_DIR / "brands"
# Slide font: Be Vietnam Pro (SIL OFL, licenses/) in four static weights,
# each overridable in .env (FONT_MEDIUM_FILE ... FONT_EXTRABOLD_FILE).
DEFAULT_FONT_FILES = {
    "FONT_MEDIUM_FILE": "BeVietnamPro-Medium.ttf",
    "FONT_SEMIBOLD_FILE": "BeVietnamPro-SemiBold.ttf",
    "FONT_BOLD_FILE": "BeVietnamPro-Bold.ttf",
    "FONT_EXTRABOLD_FILE": "BeVietnamPro-ExtraBold.ttf",
}
