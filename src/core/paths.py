# Resolve shared resource locations from the project root, not the caller cwd.

from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[2]
OUTPUT_DIR = PROJECT_DIR / "output"
BACKGROUND_DIR = PROJECT_DIR / "background"
INTRO_BACKGROUND_PATH = BACKGROUND_DIR / "intro_background.png"
INTRO_ICONS_DIR = BACKGROUND_DIR / "icons"
BRANDS_DIR = BACKGROUND_DIR / "brands"
# Default slide font (override with FONT_FILE in .env): Scoutie Sans Italic,
# variable weight 200-800, so titles (700) and subtitles (600) share a file.
DEFAULT_FONT_FILE = "ScoutieSans-Italic-VariableFont_wght.ttf"
RECAP_FONT_PATH = BACKGROUND_DIR / DEFAULT_FONT_FILE
TITLE_FONT_PATH = RECAP_FONT_PATH
SUBTITLE_FONT_PATH = RECAP_FONT_PATH
