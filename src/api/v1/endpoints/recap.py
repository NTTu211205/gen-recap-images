# Render an animated MWG intro image (rising stars) via Playwright as base64.
# The legacy productcodes recap pipeline is temporarily disconnected.

import logging
from typing import Annotated

import requests
from fastapi import APIRouter, Body, Depends, HTTPException, Response

from src.api.dependencies import get_intro_recap_service
from src.schemas.recap import (
    ErrorResponse, IntroRecapRequest, IntroRecapResponse,
)
from src.services.intro_recap_service import IntroRecapService
from src.services.recap_service import RecapBusyError

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Recap"])


@router.post(
    "/recap",
    response_model=IntroRecapResponse,
    summary="Generate an animated intro recap image with rising stars",
    description=(
        "Temporarily bypasses the legacy product-code recap pipeline. "
        "Uses Playwright to animate the extracted star icons moving upward "
        "over the blank purple background with the 3D shopping cart and "
        "Dancing Script typography, returning an animated WebP (or GIF) "
        "encoded as base64 JSON. Request body is optional."
    ),
    responses={
        500: {"model": ErrorResponse, "description": "Local generation error"},
        502: {"model": ErrorResponse, "description": "Upstream error"},
        503: {"model": ErrorResponse, "description": "Generation is busy"},
        504: {"model": ErrorResponse, "description": "Request timed out"},
    },
)
def generate_image(
    response: Response,
    service: Annotated[IntroRecapService, Depends(get_intro_recap_service)],
    payload: Annotated[IntroRecapRequest | None, Body()] = None,
) -> IntroRecapResponse:
    """Run blocking Playwright capture and animation encoding off-loop."""
    req = payload or IntroRecapRequest()
    try:
        result = service.generate(
            title=req.title,
            subtitle_line1=req.subtitle_line1,
            subtitle_line2=req.subtitle_line2,
            size=req.size,
            output_format=req.output_format,
            frames=req.frames,
            fps=req.fps,
            include_stars=req.include_stars,
            include_cart=req.include_cart,
        )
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
        image_base64=result.image_base64,
        mime_type=result.mime_type,
        data_uri=result.data_uri,
        is_animated=result.is_animated,
        frames=result.frames,
    )
