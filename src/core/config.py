# Read API settings without exposing MWG credentials in representations.

from pathlib import Path
from typing import Literal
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
    CORS_ALLOW_ORIGINS: str = (
        "http://localhost:3000,http://127.0.0.1:3000,"
        "http://localhost:3001,http://127.0.0.1:3001"
    )
    MWG_API_KEY: SecretStr = SecretStr("")
    MWG_COOKIE: SecretStr | None = None
    API_URL: str = "https://ai.itmwg.vn/ai-mwg/qwen-edit-image/v1/images/edits"
    IMAGE_SIZE: str = "512x512"
    IMAGE_STEPS: int = 4
    IMAGE_CFG: float = 1.0
    IMAGE_WORKERS: int = Field(default=2, ge=1, le=8)
    MWG_REQUEST_TIMEOUT_SECONDS: float = Field(
        default=120, gt=0, le=600, allow_inf_nan=False,
    )
    # Animated intro recap settings (loaded from .env)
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
    INTRO_OUTPUT_FORMAT: Literal["svg", "webp", "gif"] = "svg"
    INTRO_FRAMES: int = Field(default=50, ge=8, le=120)
    INTRO_FPS: int = Field(default=10, ge=4, le=30)
    INTRO_INCLUDE_STARS: bool = True
    INTRO_INCLUDE_CART: bool = True

    # Spending summary slide settings (spend & savings now loaded from DB)
    SUMMARY_YEAR: str = Field(default="2026", max_length=16)
    SUMMARY_TRANSACTIONS: str = Field(default="30", max_length=32)
    SUMMARY_TOTAL_SPEND: str = Field(default="20.000.000", max_length=40)
    SUMMARY_TOTAL_SAVINGS: str = Field(default="20000", max_length=40)
    SUMMARY_FRAMES: int = Field(default=30, ge=8, le=120)
    SUMMARY_FPS: int = Field(default=10, ge=4, le=30)

    # Featured products slide (image_3) settings
    PRODUCTS_TITLE_LINE1: str = Field(
        default="Cùng nhìn lại các sản", max_length=80,
    )
    PRODUCTS_TITLE_LINE2: str = Field(
        default="phẩm tiêu biểu", max_length=80,
    )
    PRODUCTS_TITLE_LINE3: str = Field(
        default="bạn đã mua", max_length=80,
    )

    # Top-visited chain slide (image_4) settings
    TOP_BRAND_TITLE_LINE1: str = Field(
        default="Địa điểm được bạn ghé", max_length=80,
    )
    TOP_BRAND_TITLE_LINE2: str = Field(
        default="thăm nhiều nhất", max_length=80,
    )
    TOP_BRAND_DEFAULT_CHAIN: str = Field(
        default="Điện Máy Xanh", max_length=80,
    )
    TOP_BRAND_DEFAULT_VISITS: int = Field(default=12, ge=0, le=100000)

    # Outro slide (image_5 - Happy New Year) settings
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

    # PostgreSQL connection settings
    DATABASE_URL: SecretStr | None = None
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = Field(default=5432, ge=1, le=65535)
    POSTGRES_DB: str = "mwg_recap"
    POSTGRES_USER: str = "mwg"
    POSTGRES_PASSWORD: SecretStr = SecretStr("mwg_secret")
    DB_CONNECT_TIMEOUT_SECONDS: int = Field(default=5, ge=1, le=60)

    CATALOG_PATH: Path = paths.CATALOG_PATH
    CATEGORY_LABELS_PATH: Path = paths.CATEGORY_LABELS_PATH
    OUTPUT_DIR: Path = paths.OUTPUT_DIR

    @property
    def MWG_IMAGE_WORKERS(self) -> int:
        return self.IMAGE_WORKERS

    def cors_allow_origins_list(self) -> list[str]:
        origins = [
            origin.strip()
            for origin in self.CORS_ALLOW_ORIGINS.split(",")
            if origin.strip()
        ]
        return origins or ["http://localhost:3000"]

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
