# Provide application-owned services to HTTP endpoints.

from fastapi import Request

from src.services.intro_recap_service import IntroRecapService


async def get_intro_recap_service(request: Request) -> IntroRecapService:
    return request.app.state.intro_recap_service
