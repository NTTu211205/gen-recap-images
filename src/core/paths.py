# Resolve shared resource locations from the project root, not the caller cwd.

from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[2]
OUTPUT_DIR = PROJECT_DIR / "output"
BACKGROUND_DIR = PROJECT_DIR / "background"
INTRO_ICONS_DIR = BACKGROUND_DIR / "icons"
BRANDS_DIR = BACKGROUND_DIR / "brands"
# Slide fonts, each overridable in .env: Be Vietnam Pro (SIL OFL,
# licenses/) in three weights and Dancing Script for the hand-written lines.
DEFAULT_FONT_FILES = {
    "FONT_MEDIUM_FILE": "BeVietnamPro-Medium.ttf",
    "FONT_SEMIBOLD_FILE": "BeVietnamPro-SemiBold.ttf",
    "FONT_BLACK_FILE": "BeVietnamPro-Black.ttf",
    "FONT_SCRIPT_FILE": "DancingScript-Bold.ttf",
    # Roboto Mono (SIL OFL), variable weight: the receipt on image_3
    "FONT_MONO_FILE": "RobotoMono-Variable.ttf",
}
