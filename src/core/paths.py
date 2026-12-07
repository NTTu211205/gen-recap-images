# Resolve shared resource locations from the project root, not the caller cwd.

from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[2]
OUTPUT_DIR = PROJECT_DIR / "output"
BACKGROUND_DIR = PROJECT_DIR / "background"
INTRO_BACKGROUND_PATH = BACKGROUND_DIR / "intro_background.png"
INTRO_ICONS_DIR = BACKGROUND_DIR / "icons"
BRANDS_DIR = BACKGROUND_DIR / "brands"
DANCING_SCRIPT_BOLD_PATH = BACKGROUND_DIR / "DancingScript-Bold.ttf"
DANCING_SCRIPT_SEMIBOLD_PATH = BACKGROUND_DIR / "DancingScript-SemiBold.ttf"
