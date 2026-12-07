# Read API settings from .env without exposing DB credentials.

from pathlib import Path
from urllib.parse import quote_plus

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from src.core import paths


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
        default="nhìn lại năm qua bạn", max_length=80,
    )
    INTRO_SUBTITLE_LINE2: str = Field(
        default="đã mua những gì", max_length=80,
    )
    INTRO_IMAGE_SIZE: str = Field(
        default="720x1280",
        pattern=r"^[1-9][0-9]{2,3}x[1-9][0-9]{2,3}$",
    )
    INTRO_INCLUDE_STARS: bool = True
    INTRO_INCLUDE_CART: bool = True

    # Spending summary slide (image_2); live values come from the DB
    SUMMARY_YEAR: str = Field(default="2026", max_length=16)
    SUMMARY_TRANSACTIONS: str = Field(default="30", max_length=32)
    SUMMARY_TOTAL_SPEND: str = Field(default="20.000.000", max_length=40)
    SUMMARY_TOTAL_SAVINGS: str = Field(default="20000", max_length=40)

    # Top chain slide (image_3)
    TOP_BRAND_TITLE_LINE1: str = Field(
        default="Chuỗi cửa hàng được bạn", max_length=80,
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
        default="Cảm ơn bạn đã đồng", max_length=80,
    )
    OUTRO_THANKS_LINE2: str = Field(default="hành cùng MWG", max_length=80)
    OUTRO_FOOTER_LINE1: str = Field(
        default="Cùng MWG tạo ra những trải nghiệm", max_length=100,
    )
    OUTRO_FOOTER_LINE2: str = Field(
        default="mua sắm đáng nhớ nhé !", max_length=100,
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

    # PostgreSQL connection settings
    DATABASE_URL: SecretStr | None = None
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = Field(default=5432, ge=1, le=65535)
    POSTGRES_DB: str = "mwg_recap"
    POSTGRES_USER: str = "mwg"
    POSTGRES_PASSWORD: SecretStr = SecretStr("mwg_secret")
    DB_CONNECT_TIMEOUT_SECONDS: int = Field(default=5, ge=1, le=60)

    OUTPUT_DIR: Path = paths.OUTPUT_DIR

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
        if self.DATABASE_URL is not None:
            raw = self.DATABASE_URL.get_secret_value().strip()
            if raw:
                return raw
        user = quote_plus(self.POSTGRES_USER)
        password = quote_plus(self.POSTGRES_PASSWORD.get_secret_value())
        return (
            f"postgresql://{user}:{password}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )


settings = Settings()
