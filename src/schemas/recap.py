# Define the public recap input/output types and JSON error response.

from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field, StringConstraints

ProductCode = Annotated[str, StringConstraints(
    strict=True, strip_whitespace=True, min_length=1, max_length=32,
    pattern=r"^[0-9]+$",
)]

ImageSize = Annotated[str, StringConstraints(
    strip_whitespace=True, pattern=r"^[1-9][0-9]{2,3}x[1-9][0-9]{2,3}$",
)]


class IntroRecapRequest(BaseModel):
    title: str = Field(default="Cùng MWG", max_length=60)
    subtitle_line1: str = Field(default="nhìn lại năm qua bạn", max_length=80)
    subtitle_line2: str = Field(default="đã mua những gì", max_length=80)
    size: ImageSize = Field(default="720x1280")
    output_format: Literal["webp", "gif"] = Field(
        default="webp",
        description="Animated image format: webp (24-bit smooth) or gif.",
    )
    frames: int = Field(default=50, ge=8, le=120)
    fps: int = Field(default=10, ge=4, le=30)
    include_stars: bool = Field(
        default=True,
        description="Animate extracted star icons rising upward.",
    )
    include_cart: bool = Field(
        default=True,
        description="Composite extracted 3D shopping cart onto background.",
    )


class IntroRecapResponse(BaseModel):
    image_base64: str
    mime_type: str = "image/webp"
    data_uri: str
    is_animated: bool = True
    frames: int = 50


class ErrorResponse(BaseModel):
    detail: str | dict[str, Any] | list[dict[str, Any]]
