# Render animated MWG recap slides via Playwright and return base64 JSON.
# All visual/spending options are configured via .env; endpoint is GET.

import logging
from typing import Annotated

import requests
from fastapi import APIRouter, Depends, HTTPException, Path, Response

from src.api.dependencies import get_intro_recap_service
from src.db.orders_repository import (
    CustomerNotFoundError,
    DatabaseConnectionError,
)
from src.schemas.recap import (
    ErrorResponse, IntroRecapResponse, RecapImageItem,
)
from src.services.intro_recap_service import IntroRecapService
from src.services.recap_service import RecapBusyError

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Recap"])


@router.get(
    "/recap/{customerId}",
    response_model=IntroRecapResponse,
    summary="Generate animated recap images for a customer",
    description=(
        "Render the animated MWG recap slides (`image_1`, `image_2`, "
        "`image_3`, `image_4`, `image_5`) as self-contained animated SVG "
        "(`image/svg+xml`, or `webp`/`gif` via `.env`) with live spending, "
        "discount, and top visited store chain queried from PostgreSQL "
        "`orders`, returning all images encoded as base64 JSON."
    ),
    responses={
        404: {"model": ErrorResponse, "description": "Customer not found"},
        422: {"model": ErrorResponse, "description": "Invalid customerId"},
        500: {"model": ErrorResponse, "description": "Local generation error"},
        502: {"model": ErrorResponse, "description": "Upstream error"},
        503: {
            "model": ErrorResponse,
            "description": "Service busy or database unavailable",
        },
        504: {"model": ErrorResponse, "description": "Request timed out"},
    },
)
def generate_image(
    customerId: Annotated[
        str,
        Path(
            min_length=1,
            max_length=64,
            pattern=r"^[A-Za-z0-9_-]+$",
            examples=["1053047337"],
            description="Customer identifier.",
        ),
    ],
    response: Response,
    service: Annotated[IntroRecapService, Depends(get_intro_recap_service)],
) -> IntroRecapResponse:
    """Run blocking Playwright capture and animation encoding off-loop."""
    try:
        result = service.generate(customerId)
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
    except requests.Timeout:
        raise HTTPException(504, "MWG generation timed out") from None
    except (requests.RequestException, ValueError) as error:
        logger.warning("MWG generation failed (%s)", type(error).__name__)
        raise HTTPException(502, "MWG generation failed") from None
    except Exception as error:
        logger.error("Recap generation failed (%s)", type(error).__name__)
        raise HTTPException(500, "Recap generation failed") from None

    response.headers["Cache-Control"] = "no-store"
    return IntroRecapResponse(
        customer_id=result.customer_id,
        total_images=len(result.images),
        images=[
            RecapImageItem(
                slide=item.slide,
                image_base64=item.image_base64,
                mime_type=item.mime_type,
                data_uri=item.data_uri,
                is_animated=item.is_animated,
                frames=item.frames,
            )
            for item in result.images
        ],
    )
