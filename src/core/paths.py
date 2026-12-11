# Resolve shared resource locations from the project root, not the caller cwd.

from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[2]
OUTPUT_DIR = PROJECT_DIR / "output"
BACKGROUND_DIR = PROJECT_DIR / "background"
INTRO_ICONS_DIR = BACKGROUND_DIR / "icons"
BRANDS_DIR = BACKGROUND_DIR / "brands"
# Slide fonts, each overridable in .env: Be Vietnam Pro (SIL OFL,
# licenses/) in three weights.
DEFAULT_FONT_FILES = {
    "FONT_MEDIUM_FILE": "ScoutieSans-Italic-VariableFont_wght.ttf",
    "FONT_SEMIBOLD_FILE": "ScoutieSans-Italic-VariableFont_wght.ttf",
    "FONT_BLACK_FILE": "ScoutieSans-Italic-VariableFont_wght.ttf",
}
