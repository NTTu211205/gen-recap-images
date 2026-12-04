# Provide application-owned services to HTTP endpoints.

from fastapi import Request

from src.services.intro_recap_service import IntroRecapService
from src.services.recap_service import RecapService


async def get_recap_service(request: Request) -> RecapService:
    return request.app.state.recap_service


async def get_intro_recap_service(request: Request) -> IntroRecapService:
    return request.app.state.intro_recap_service
