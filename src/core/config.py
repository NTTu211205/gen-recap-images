# Read API settings from .env without exposing DB credentials.

from pathlib import Path
from urllib.parse import quote_plus

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from src.core import paths

# A .ttf/.otf file name inside background/ (no folders, so no "../").
_FONT_FILE_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9_. -]*\.(ttf|otf|TTF|OTF)$"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=paths.PROJECT_DIR / ".env", env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "MWG Video Recap"
    APP_VERSION: str = "0.1.0"
    APP_DEBUG: bool = False
    # Comma-separated browser origins, set in .env only; empty = no CORS.
    CORS_ALLOW_ORIGINS: str = ""
    # Slide copy ("{year}" becomes SUMMARY_YEAR). Size of the SVG slides.
    INTRO_IMAGE_SIZE: str = Field(
        default="720x1280",
        pattern=r"^[1-9][0-9]{2,3}x[1-9][0-9]{2,3}$",
    )
    # Cart on image_1/image_2; coins and sparkles on image_2..image_4
    INTRO_INCLUDE_CART: bool = True
    INTRO_INCLUDE_STARS: bool = True

    # image_1: yellow story cover
    STORY_HANDLE: str = Field(default="mwg.recap", max_length=24)
    INTRO_HEADLINE: str = Field(
        default="Năm nay bạn đã mua gì?", min_length=1, max_length=60,
    )
    # Word of INTRO_HEADLINE shown in the navy box (empty = none)
    INTRO_HEADLINE_HIGHLIGHT: str = Field(default="đã", max_length=20)
    INTRO_CTA: str = Field(default="Chạm để xem câu trả lời", max_length=40)

    # image_2: cart, order count and savings (live values come from the DB)
    SUMMARY_YEAR: str = Field(default="2026", max_length=16)
    SUMMARY_TITLE_LINE1: str = Field(
        default="Giỏ hàng {year}", max_length=30,
    )
    SUMMARY_TITLE_HIGHLIGHT: str = Field(default="đầy ắp", max_length=20)
    SUMMARY_TITLE_END: str = Field(default="rồi!", max_length=20)
    SUMMARY_ORDERS_LABEL: str = Field(default="Giao dịch", max_length=24)
    SUMMARY_SAVINGS_LABEL: str = Field(default="Tiết kiệm", max_length=24)
    SUMMARY_SPEND_LABEL: str = Field(default="Tổng chi tiêu", max_length=24)
    # Fallbacks when no DB repository is configured
    SUMMARY_TRANSACTIONS: str = Field(default="30", max_length=32)
    SUMMARY_TOTAL_SPEND: str = Field(default="20.000.000", max_length=40)
    SUMMARY_TOTAL_SAVINGS: str = Field(default="20000", max_length=40)
    # Returned instead of slides when the customer has no counted order in
    # SUMMARY_YEAR; "{year}" is replaced with SUMMARY_YEAR.
    NO_ORDERS_MESSAGE: str = Field(
        default="Bạn không có đơn hàng nào trong năm {year}",
        min_length=1, max_length=200,
    )

    # image_3: spotlight on the most visited chain
    TOP_BRAND_KICKER: str = Field(
        default="Và ngôi sao năm {year} là…", max_length=40,
    )
    TOP_BRAND_CAPTION: str = Field(
        default="Chuỗi cửa hàng được bạn mua nhiều nhất", max_length=60,
    )
    TOP_BRAND_UNIT: str = Field(default="đơn hàng", max_length=20)
    TOP_BRAND_DEFAULT_CHAIN: str = Field(
        default="Điện Máy Xanh", max_length=80,
    )
    TOP_BRAND_DEFAULT_VISITS: int = Field(default=12, ge=0, le=100000)

    # image_4: Tết outro
    OUTRO_TITLE_LINE1: str = Field(default="Chúc mừng năm mới", max_length=40)
    OUTRO_YEAR: str = Field(default="2027", max_length=8)
    OUTRO_WISH: str = Field(
        default="Cùng MWG đón một năm an khang, thịnh vượng", max_length=90,
    )
    OUTRO_ZODIAC: str = Field(default="Xuân Đinh Mùi", max_length=30)

    # Slide font, one .ttf/.otf file per weight inside background/
    FONT_MEDIUM_FILE: str = Field(
        default=paths.DEFAULT_FONT_FILES["FONT_MEDIUM_FILE"],
        pattern=_FONT_FILE_PATTERN,
    )
    FONT_SEMIBOLD_FILE: str = Field(
        default=paths.DEFAULT_FONT_FILES["FONT_SEMIBOLD_FILE"],
        pattern=_FONT_FILE_PATTERN,
    )
    FONT_BOLD_FILE: str = Field(
        default=paths.DEFAULT_FONT_FILES["FONT_BOLD_FILE"],
        pattern=_FONT_FILE_PATTERN,
    )
    FONT_EXTRABOLD_FILE: str = Field(
        default=paths.DEFAULT_FONT_FILES["FONT_EXTRABOLD_FILE"],
        pattern=_FONT_FILE_PATTERN,
    )

    # GET /recap/{id}/gif: the 4 slides in one looping GIF
    GIF_SIZE: str = Field(
        default="1080x1920", pattern=r"^[1-9][0-9]{2,3}x[1-9][0-9]{2,3}$",
    )
    # Parallel Chromium tabs capturing frames (more = faster on more CPUs)
    GIF_WORKERS: int = Field(default=4, ge=1, le=8)
    # Reuse output/gif_cache/<hash>.gif when slides and settings are unchanged
    GIF_CACHE: bool = True
    GIF_FPS: int = Field(default=12, ge=4, le=30)
    # Seconds each slide shows, in order image_1..image_4 (1-10 each)
    GIF_SLIDE_SECONDS: str = Field(
        default="3,8,8,5",
        pattern=r"^\s*\d+(\.\d+)?(\s*,\s*\d+(\.\d+)?){3}\s*$",
    )

    # PostgreSQL connection settings (required via .env; no hardcoded defaults)
    DATABASE_URL: SecretStr | None = None
    POSTGRES_HOST: str | None = None
    POSTGRES_PORT: int | None = Field(default=None, ge=1, le=65535)
    POSTGRES_DB: str | None = None
    POSTGRES_USER: str | None = None
    POSTGRES_PASSWORD: SecretStr | None = None
    DB_CONNECT_TIMEOUT_SECONDS: int = Field(default=5, ge=1, le=60)

    OUTPUT_DIR: Path = paths.OUTPUT_DIR

    def font_paths(self) -> dict[str, Path]:
        """Slide font files keyed by their .env name, inside background/."""
        return {
            name: paths.BACKGROUND_DIR / getattr(self, name).strip()
            for name in paths.DEFAULT_FONT_FILES
        }

    def gif_slide_seconds(self) -> tuple[float, ...]:
        values = tuple(
            float(part) for part in self.GIF_SLIDE_SECONDS.split(",")
        )
        if not all(1.0 <= value <= 10.0 for value in values):
            raise ValueError("GIF_SLIDE_SECONDS values must be 1-10 seconds")
        return values

    def cors_allow_origins_list(self) -> list[str]:
        origins = [
            origin.strip()
            for origin in self.CORS_ALLOW_ORIGINS.split(",")
            if origin.strip()
        ]
        return origins

    def resolved_database_url(self) -> str:
        """Build the PostgreSQL DSN from .env; raise if missing."""
        if self.DATABASE_URL is not None:
            raw = self.DATABASE_URL.get_secret_value().strip()
            if raw:
                return raw
        host = (self.POSTGRES_HOST or "").strip()
        db_name = (self.POSTGRES_DB or "").strip()
        raw_user = (self.POSTGRES_USER or "").strip()
        raw_pass = (
            self.POSTGRES_PASSWORD.get_secret_value()
            if self.POSTGRES_PASSWORD is not None
            else ""
        )
        missing = [
            name for name, value in (
                ("POSTGRES_HOST", host),
                ("POSTGRES_PORT", self.POSTGRES_PORT),
                ("POSTGRES_DB", db_name),
                ("POSTGRES_USER", raw_user),
                ("POSTGRES_PASSWORD", raw_pass.strip()),
            )
            if not value
        ]
        if missing:
            raise ValueError(
                "Missing database config in .env: set DATABASE_URL "
                f"or {', '.join(missing)}"
            )
        user = quote_plus(raw_user)
        password = quote_plus(raw_pass)
        return (
            f"postgresql://{user}:{password}"
            f"@{host}:{self.POSTGRES_PORT}/{db_name}"
        )


settings = Settings()
