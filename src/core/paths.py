# Resolve shared resource locations from the project root, not the caller cwd.

from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[2]
OUTPUT_DIR = PROJECT_DIR / "output"
BACKGROUND_DIR = PROJECT_DIR / "background"
INTRO_BACKGROUND_PATH = BACKGROUND_DIR / "intro_background.png"
INTRO_ICONS_DIR = BACKGROUND_DIR / "icons"
BRANDS_DIR = BACKGROUND_DIR / "brands"
# Default slide font (override with FONT_FILE in .env): Baloo 2 variable
# font (weights 400-800) with full Vietnamese diacritics, matching the
# rounded bold style of the 5 recap slides.
DEFAULT_FONT_FILE = "Baloo2-VariableFont_wght.ttf"
RECAP_FONT_PATH = BACKGROUND_DIR / DEFAULT_FONT_FILE
TITLE_FONT_PATH = RECAP_FONT_PATH
SUBTITLE_FONT_PATH = RECAP_FONT_PATH
