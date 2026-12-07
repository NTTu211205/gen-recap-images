# Define the public recap output types and JSON error response.

from typing import Any

from pydantic import BaseModel


class RecapImageItem(BaseModel):
    slide: str
    image_base64: str
    mime_type: str = "image/svg+xml"
    data_uri: str
    is_animated: bool = True
    frames: int = 1


class IntroRecapResponse(BaseModel):
    customer_id: str
    total_images: int
    images: list[RecapImageItem]


class ErrorResponse(BaseModel):
    detail: str | dict[str, Any] | list[dict[str, Any]]
