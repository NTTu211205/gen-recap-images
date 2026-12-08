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
    # Intro slide (image_1)
    INTRO_TITLE: str = Field(default="Cùng MWG", max_length=60)
    INTRO_SUBTITLE_LINE1: str = Field(
        default="Nhìn lại năm qua", max_length=80,
    )
    INTRO_SUBTITLE_LINE2: str = Field(
        default="bạn đã mua những gì?", max_length=80,
    )
    INTRO_IMAGE_SIZE: str = Field(
        default="720x1280",
        pattern=r"^[1-9][0-9]{2,3}x[1-9][0-9]{2,3}$",
    )
    INTRO_INCLUDE_STARS: bool = True
    INTRO_INCLUDE_CART: bool = True

    # Font for all slide text: a .ttf/.otf file in background/.
    FONT_FILE: str = Field(
        default=paths.DEFAULT_FONT_FILE, pattern=_FONT_FILE_PATTERN,
    )
    # Optional separate file for subtitles (weight 600), for families that
    # ship Bold/SemiBold as separate files; empty = use FONT_FILE.
    FONT_SUBTITLE_FILE: str = Field(
        default="", pattern=rf"^$|{_FONT_FILE_PATTERN}",
    )

    # Spending summary slide (image_2); live values come from the DB
    SUMMARY_YEAR: str = Field(default="2026", max_length=16)
    SUMMARY_TRANSACTIONS: str = Field(default="30", max_length=32)
    SUMMARY_TOTAL_SPEND: str = Field(default="20.000.000", max_length=40)
    SUMMARY_TOTAL_SAVINGS: str = Field(default="20000", max_length=40)
    # Returned instead of slides when the customer has no counted order in
    # SUMMARY_YEAR; "{year}" is replaced with SUMMARY_YEAR.
    NO_ORDERS_MESSAGE: str = Field(
        default="Bạn không có đơn hàng nào trong năm {year}",
        min_length=1, max_length=200,
    )

    # Top chain slide (image_3)
    TOP_BRAND_TITLE_LINE1: str = Field(
        default="Chuỗi cửa hàng bạn", max_length=80,
    )
    TOP_BRAND_TITLE_LINE2: str = Field(
        default="mua nhiều nhất", max_length=80,
    )
    TOP_BRAND_DEFAULT_CHAIN: str = Field(
        default="Điện Máy Xanh", max_length=80,
    )
    TOP_BRAND_DEFAULT_VISITS: int = Field(default=12, ge=0, le=100000)

    # Outro slide (image_4 - Happy New Year)
    OUTRO_TITLE_LINE1: str = Field(default="Chúc mừng năm mới", max_length=80)
    OUTRO_YEAR: str = Field(default="2027", max_length=16)
    OUTRO_THANKS_LINE1: str = Field(
        default="Cảm ơn bạn đã đồng hành", max_length=80,
    )
    OUTRO_THANKS_LINE2: str = Field(default="cùng MWG", max_length=80)
    OUTRO_FOOTER_LINE1: str = Field(
        default="Cùng MWG tạo ra những trải nghiệm", max_length=100,
    )
    OUTRO_FOOTER_LINE2: str = Field(
        default="mua sắm đáng nhớ nhé!", max_length=100,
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

    # GET /recap/{id}/mp4: same slides, size, timing, workers and cache
    # switch as the GIF, encoded as H.264 MP4
    VIDEO_FPS: int = Field(default=24, ge=4, le=60)
    # x264 quality: lower = sharper and bigger (18 near-lossless, 28 small)
    VIDEO_CRF: int = Field(default=20, ge=0, le=51)
    # x264 speed/size trade-off; slower presets give smaller files
    VIDEO_PRESET: str = Field(
        default="veryfast",
        pattern=r"^(ultrafast|superfast|veryfast|faster|fast|medium|slow"
                r"|slower|veryslow)$",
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

    def font_paths(self) -> tuple[Path, Path]:
        """(title font, subtitle font) resolved inside background/."""
        title = paths.BACKGROUND_DIR / self.FONT_FILE.strip()
        subtitle_name = self.FONT_SUBTITLE_FILE.strip()
        subtitle = (
            paths.BACKGROUND_DIR / subtitle_name if subtitle_name else title
        )
        return title, subtitle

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
