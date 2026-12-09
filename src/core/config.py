# Read API settings from .env without exposing DB credentials.

from pathlib import Path
from urllib.parse import quote_plus

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from src.core import paths

# GIF seconds of the receipt slide when GIF_SLIDE_SECONDS lists only 4
RECEIPT_DEFAULT_SECONDS = 6.0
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
    # Size of the 5 SVG slides (designed on a 900x1600 canvas)
    INTRO_IMAGE_SIZE: str = Field(
        default="720x1280",
        pattern=r"^[1-9][0-9]{2,3}x[1-9][0-9]{2,3}$",
    )
    # Year the recap covers (orders are counted in it) and the new year
    SUMMARY_YEAR: str = Field(default="2026", pattern=r"^\d{4}$")
    # Returned instead of slides when the customer has no counted order in
    # SUMMARY_YEAR; "{year}" is replaced with SUMMARY_YEAR.
    NO_ORDERS_MESSAGE: str = Field(
        default="Bạn không có đơn hàng nào trong năm {year}",
        min_length=1, max_length=200,
    )

    # image_1 "Sổ lưu niệm"; "{year}" = SUMMARY_YEAR. The hint is two
    # hand-written lines split by " / ".
    SCRAPBOOK_TITLE: str = Field(default="Sổ lưu niệm", max_length=30)
    SCRAPBOOK_SUBTITLE: str = Field(default="{year} của bạn", max_length=30)
    SCRAPBOOK_HINT: str = Field(
        default="Lật trang để xem / những kỷ niệm", max_length=60,
    )
    # image_2 "Bản đồ hành trình": one station per chain the customer
    # bought at. "{stops}" = number of those chains, "{orders}" = orders
    JOURNEY_TITLE: str = Field(default="Bản đồ hành trình", max_length=30)
    JOURNEY_SUBTITLE: str = Field(default="{year} của bạn", max_length=30)
    JOURNEY_STATS: str = Field(
        default="{stops} điểm dừng · {orders} lần ghé", max_length=50,
    )
    JOURNEY_GOAL: str = Field(default="ĐÍCH: RECAP", max_length=16)
    # image_3 "Sao kê mua sắm": the receipt. The title is two lines split
    # by " / "; the receipt rows show the customer's data.
    STATEMENT_TITLE: str = Field(
        default="SAO KÊ MUA SẮM / của bạn", max_length=50,
    )
    STATEMENT_HINT: str = Field(
        default="Vuốt để xem chi tiết →", max_length=40,
    )
    STATEMENT_FOOTER: str = Field(
        default="Cảm ơn bạn đã mua sắm cùng MWG", max_length=60,
    )
    # image_4: the customer's most visited chain; "{visits}" = its orders
    TOP_CHAIN_TITLE: str = Field(
        default="Chuỗi cửa hàng được bạn mua nhiều nhất", max_length=60,
    )
    TOP_CHAIN_CHECKIN: str = Field(
        default="{visits} lần check-in", max_length=30,
    )

    # Tết poster (image_5). "{year}" = SUMMARY_YEAR, "{next_year}" = OUTRO_YEAR
    OUTRO_YEAR: str = Field(default="2027", pattern=r"^\d{4}$")
    OUTRO_HEADER: str = Field(
        default="MWG / Tết / {next_year}", max_length=40,
    )
    # First word on line 1, the rest on line 2 (top right corner)
    OUTRO_ZODIAC: str = Field(default="Xuân Đinh Mùi", max_length=30)
    # One word per line, followed by OUTRO_YEAR
    OUTRO_TITLE_LINE1: str = Field(default="Chúc mừng năm mới", max_length=40)
    OUTRO_THANKS: str = Field(
        default="Cảm ơn bạn đã đồng hành cùng MWG suốt năm {year}.",
        max_length=100,
    )
    OUTRO_WISH: str = Field(
        default="Cùng MWG đón một năm an khang, thịnh vượng", max_length=90,
    )

    # Slide fonts, one .ttf/.otf file each inside background/
    FONT_MEDIUM_FILE: str = Field(
        default=paths.DEFAULT_FONT_FILES["FONT_MEDIUM_FILE"],
        pattern=_FONT_FILE_PATTERN,
    )
    FONT_SEMIBOLD_FILE: str = Field(
        default=paths.DEFAULT_FONT_FILES["FONT_SEMIBOLD_FILE"],
        pattern=_FONT_FILE_PATTERN,
    )
    FONT_BLACK_FILE: str = Field(
        default=paths.DEFAULT_FONT_FILES["FONT_BLACK_FILE"],
        pattern=_FONT_FILE_PATTERN,
    )
    FONT_SCRIPT_FILE: str = Field(
        default=paths.DEFAULT_FONT_FILES["FONT_SCRIPT_FILE"],
        pattern=_FONT_FILE_PATTERN,
    )
    FONT_MONO_FILE: str = Field(
        default=paths.DEFAULT_FONT_FILES["FONT_MONO_FILE"],
        pattern=_FONT_FILE_PATTERN,
    )

    # GET /recap/{id}/gif: the 5 slides in one looping GIF
    GIF_SIZE: str = Field(
        default="1080x1920", pattern=r"^[1-9][0-9]{2,3}x[1-9][0-9]{2,3}$",
    )
    # Parallel Chromium tabs capturing frames (more = faster on more CPUs)
    GIF_WORKERS: int = Field(default=4, ge=1, le=8)
    # Reuse output/gif_cache/<hash>.gif when slides and settings are unchanged
    GIF_CACHE: bool = True
    GIF_FPS: int = Field(default=12, ge=4, le=30)
    # Seconds each slide shows, in order image_1..image_5 (1-10 each). The
    # older 4-value form (before the receipt slide) still works: the
    # receipt (image_3) then gets RECEIPT_DEFAULT_SECONDS.
    GIF_SLIDE_SECONDS: str = Field(
        default="3,8,6,8,5",
        pattern=r"^\s*\d+(\.\d+)?(\s*,\s*\d+(\.\d+)?){3,4}\s*$",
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
        if len(values) == 4:
            values = values[:2] + (RECEIPT_DEFAULT_SECONDS,) + values[2:]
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
