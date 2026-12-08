# Return a customer's 4 animated recap slides: SVG data URIs, one GIF or
# one MP4 video.
# Slide text is configured via .env; metrics come from PostgreSQL.

import logging
from collections.abc import Callable
from typing import Annotated, TypeVar

from fastapi import APIRouter, Depends, HTTPException, Path, Response
from fastapi.responses import FileResponse, JSONResponse

from src.api.dependencies import get_intro_recap_service
from src.db.orders_repository import (
    CustomerNotFoundError,
    DatabaseConnectionError,
)
from src.schemas.recap import (
    ErrorResponse, IntroRecapResponse, RecapImageItem,
)
from src.services.intro_recap_service import (
    IntroRecapService, NoOrdersInYearError, RecapBusyError,
)

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Recap"])

T = TypeVar("T")
CustomerId = Annotated[
    str,
    Path(
        min_length=1,
        max_length=64,
        pattern=r"^[A-Za-z0-9_-]+$",
        examples=["1053047337"],
        description="Customer identifier.",
    ),
]
ERROR_RESPONSES = {
    404: {"model": ErrorResponse, "description": "Customer not found"},
    422: {"model": ErrorResponse, "description": "Invalid customerId"},
    500: {"model": ErrorResponse, "description": "Local generation error"},
    503: {
        "model": ErrorResponse,
        "description": "Service busy or database unavailable",
    },
}


def _no_orders_body(error: NoOrdersInYearError) -> IntroRecapResponse:
    return IntroRecapResponse(
        customer_id=error.customer_id, has_orders=False,
        message=error.message, total_images=0, images=[],
    )


def _run_safely(generate: Callable[[str], T], customer_id: str) -> T:
    """Map service errors to HTTP errors without leaking their messages.
    NoOrdersInYearError passes through: it is a normal 200 answer."""
    try:
        return generate(customer_id)
    except NoOrdersInYearError:
        raise
    except CustomerNotFoundError:
        raise HTTPException(404, "Customer not found") from None
    except DatabaseConnectionError:
        logger.error("PostgreSQL query failed for customer recap")
        raise HTTPException(503, "Database unavailable") from None
    except RecapBusyError:
        raise HTTPException(
            503, "A recap is already being generated; try again later",
            headers={"Retry-After": "5"},
        ) from None
    except Exception as error:
        logger.error("Recap generation failed (%s)", type(error).__name__)
        raise HTTPException(500, "Recap generation failed") from None


@router.get(
    "/recap/{customerId}",
    response_model=IntroRecapResponse,
    summary="Generate animated recap images for a customer",
    description=(
        "Render the animated MWG recap slides (`image_1` intro, "
        "`image_2` summary, `image_3` top chain, `image_4` outro) as "
        "self-contained animated SVG "
        "(`image/svg+xml`) with live spending, "
        "discount, and top visited store chain queried from PostgreSQL "
        "`orders`, returning all images encoded as base64 JSON. If the "
        "customer has no order in `SUMMARY_YEAR`, returns `has_orders: "
        "false`, no images and the `NO_ORDERS_MESSAGE` text in `message`."
    ),
    responses=ERROR_RESPONSES,
)
def generate_image(
    customerId: CustomerId,
    response: Response,
    service: Annotated[IntroRecapService, Depends(get_intro_recap_service)],
) -> IntroRecapResponse:
    """Build the SVG slides in the threadpool (DB query is blocking)."""
    response.headers["Cache-Control"] = "no-store"
    try:
        result = _run_safely(service.generate, customerId)
    except NoOrdersInYearError as error:
        return _no_orders_body(error)
    return IntroRecapResponse(
        customer_id=result.customer_id,
        total_images=len(result.images),
        images=[
            RecapImageItem(
                slide=item.slide,
                mime_type=item.mime_type,
                data_uri=item.data_uri,
                is_animated=item.is_animated,
                frames=item.frames,
            )
            for item in result.images
        ],
    )


@router.get(
    "/recap/{customerId}/gif",
    response_class=Response,
    summary="Generate the recap as one animated GIF",
    description=(
        "Same 4 slides as `/recap/{customerId}`, played one after another "
        "in a single looping GIF (per-slide `GIF_SLIDE_SECONDS`, size "
        "`GIF_SIZE`, `GIF_FPS` frames per second from `.env`). Returns the "
        "GIF bytes directly (`image/gif`). Takes several seconds. If the "
        "customer has no order in `SUMMARY_YEAR`, returns JSON instead "
        "(`application/json`, `has_orders: false`, text in `message`)."
    ),
    responses={
        200: {
            "model": IntroRecapResponse,
            "content": {"image/gif": {}},
            "description": (
                "Animated GIF of the 4 recap slides, or JSON with "
                "`has_orders: false` when the customer has no order "
                "in the year"
            ),
        },
        **ERROR_RESPONSES,
    },
)
def generate_gif(
    customerId: CustomerId,
    service: Annotated[IntroRecapService, Depends(get_intro_recap_service)],
) -> Response:
    """Render in the threadpool: DB query and Chromium capture block."""
    try:
        result = _run_safely(service.generate_gif, customerId)
    except NoOrdersInYearError as error:
        return JSONResponse(
            _no_orders_body(error).model_dump(),
            headers={"Cache-Control": "no-store"},
        )
    return Response(
        content=result.gif,
        media_type="image/gif",
        headers={
            "Cache-Control": "no-store",
            "Content-Disposition": (
                f'inline; filename="recap_{result.customer_id}.gif"'
            ),
        },
    )


@router.get(
    "/recap/{customerId}/mp4",
    response_class=Response,
    summary="Generate the recap as one MP4 video",
    description=(
        "Same 4 slides as `/recap/{customerId}`, played one after another "
        "in a single H.264 MP4 video without audio (per-slide "
        "`GIF_SLIDE_SECONDS`, size `GIF_SIZE`, `VIDEO_FPS` frames per "
        "second, quality `VIDEO_CRF` from `.env`). Returns the video bytes "
        "directly (`video/mp4`) and supports HTTP `Range` requests, so "
        "`<video>` players (including Safari/iOS) can stream and seek. "
        "Takes several seconds. If the customer has no order in "
        "`SUMMARY_YEAR`, returns JSON instead (`application/json`, "
        "`has_orders: false`, text in `message`)."
    ),
    responses={
        200: {
            "model": IntroRecapResponse,
            "content": {"video/mp4": {}},
            "description": (
                "MP4 video of the 4 recap slides, or JSON with "
                "`has_orders: false` when the customer has no order "
                "in the year"
            ),
        },
        206: {"description": "Partial video content (Range request)"},
        **ERROR_RESPONSES,
    },
)
def generate_mp4(
    customerId: CustomerId,
    service: Annotated[IntroRecapService, Depends(get_intro_recap_service)],
) -> Response:
    """Render in the threadpool: DB query, Chromium capture and ffmpeg
    block. Served from the cached file so Range requests work."""
    try:
        result = _run_safely(service.generate_mp4, customerId)
    except NoOrdersInYearError as error:
        return JSONResponse(
            _no_orders_body(error).model_dump(),
            headers={"Cache-Control": "no-store"},
        )
    return FileResponse(
        result.output_path,
        media_type="video/mp4",
        filename=f"recap_{result.customer_id}.mp4",
        content_disposition_type="inline",
        headers={"Cache-Control": "no-store"},
    )
