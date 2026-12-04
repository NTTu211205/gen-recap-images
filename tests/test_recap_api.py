# Verify the animated base64 HTTP contract and HTML/WebP animation helpers.

import asyncio
import base64
import io
import tempfile
import unittest
from contextlib import AsyncExitStack
from pathlib import Path
from threading import Event
from unittest.mock import MagicMock, patch

import requests
from httpx import ASGITransport, AsyncClient
from PIL import Image

from app import app
from src.core.paths import (
    DANCING_SCRIPT_BOLD_PATH,
    DANCING_SCRIPT_SEMIBOLD_PATH,
    INTRO_BACKGROUND_PATH,
    INTRO_ICONS_DIR,
)
from src.imaging.intro_animation import (
    PlaywrightIntroRenderer,
    build_intro_html,
    encode_animated_frames,
)
from src.services.intro_recap_service import (
    IntroRecapResult, IntroRecapService,
)
from src.services.recap_service import RecapBusyError


def _sample_animated_webp_bytes() -> bytes:
    frames = [
        Image.new("RGB", (64, 112), (48, 22, 92)),
        Image.new("RGB", (64, 112), (62, 30, 118)),
    ]
    data, _ = encode_animated_frames(frames, output_format="webp")
    return data


class RecapApiTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        stack = AsyncExitStack()
        self.addAsyncCleanup(stack.aclose)
        directory = stack.enter_context(tempfile.TemporaryDirectory())
        self.output_dir = Path(directory)
        self.webp_bytes = _sample_animated_webp_bytes()
        self.b64 = base64.b64encode(self.webp_bytes).decode("ascii")
        self.result = IntroRecapResult(
            image_base64=self.b64,
            mime_type="image/webp",
            data_uri=f"data:image/webp;base64,{self.b64}",
            output_path=self.output_dir / "intro.webp",
            is_animated=True,
            frames=50,
        )
        self.service = MagicMock(spec=IntroRecapService)
        self.service.generate.return_value = self.result
        self.startup = stack.enter_context(patch(
            "app.IntroRecapService.from_settings", return_value=self.service,
        ))
        await stack.enter_async_context(app.router.lifespan_context(app))
        self.client = await stack.enter_async_context(AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test",
        ))

    async def test_post_without_body_returns_animated_base64_json(self):
        response = await self.client.post("/api/v1/recap")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["cache-control"], "no-store")
        body = response.json()
        self.assertEqual(body["mime_type"], "image/webp")
        self.assertTrue(body["is_animated"])
        self.assertEqual(body["frames"], 50)
        self.assertEqual(body["image_base64"], self.b64)
        self.assertEqual(
            body["data_uri"], f"data:image/webp;base64,{self.b64}",
        )
        decoded = base64.b64decode(body["image_base64"])
        self.assertEqual(decoded, self.webp_bytes)
        with Image.open(io.BytesIO(decoded)) as img:
            self.assertTrue(getattr(img, "is_animated", False))
            self.assertGreater(getattr(img, "n_frames", 1), 1)
        self.service.generate.assert_called_once_with(
            title="Cùng MWG",
            subtitle_line1="nhìn lại năm qua bạn",
            subtitle_line2="đã mua những gì",
            size="720x1280",
            output_format="webp",
            frames=50,
            fps=10,
            include_stars=True,
            include_cart=True,
        )
        self.startup.assert_called_once()

    async def test_post_with_custom_payload_forwards_fields(self):
        response = await self.client.post(
            "/api/v1/recap",
            json={
                "title": "MWG 2026",
                "subtitle_line1": "hành trình mua sắm",
                "subtitle_line2": "của riêng bạn",
                "size": "576x1024",
                "output_format": "gif",
                "frames": 16,
                "fps": 10,
                "include_stars": True,
                "include_cart": False,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.service.generate.assert_called_once_with(
            title="MWG 2026",
            subtitle_line1="hành trình mua sắm",
            subtitle_line2="của riêng bạn",
            size="576x1024",
            output_format="gif",
            frames=16,
            fps=10,
            include_stars=True,
            include_cart=False,
        )

    async def test_invalid_size_is_rejected_before_generation(self):
        response = await self.client.post(
            "/api/v1/recap", json={"size": "not-a-size"},
        )
        self.assertEqual(response.status_code, 422)
        self.service.generate.assert_not_called()

    async def test_upstream_and_local_errors_have_safe_failure_responses(self):
        for error, status in (
            (requests.Timeout("secret-key"), 504),
            (requests.RequestException("secret-key"), 502),
            (ValueError("secret-key"), 502),
            (OSError("secret-key"), 500),
            (RecapBusyError("secret-key"), 503),
        ):
            with self.subTest(status=status, error=type(error).__name__):
                self.service.generate.side_effect = error
                response = await self.client.post("/api/v1/recap")
                self.assertEqual(response.status_code, status)
                self.assertNotIn("secret-key", response.text)
                if status == 503:
                    self.assertEqual(response.headers["retry-after"], "5")

    async def test_health_responds_and_parallel_generation_is_rejected(self):
        started, release = Event(), Event()
        renderer = MagicMock(spec=PlaywrightIntroRenderer)
        service = IntroRecapService(
            background_path=INTRO_BACKGROUND_PATH,
            icons_dir=INTRO_ICONS_DIR,
            title_font_path=DANCING_SCRIPT_BOLD_PATH,
            subtitle_font_path=DANCING_SCRIPT_SEMIBOLD_PATH,
            output_dir=self.output_dir,
            renderer=renderer,
        )

        def slow_generation(**kwargs):
            started.set()
            if not release.wait(5):
                raise RuntimeError("Test worker was not released")
            return self.result

        app.state.intro_recap_service = service
        with patch.object(service, "_generate", side_effect=slow_generation):
            pending = asyncio.create_task(self.client.post("/api/v1/recap"))
            try:
                self.assertTrue(await asyncio.to_thread(started.wait, 3))
                health = await self.client.get("/api/v1/health")
                self.assertEqual(health.status_code, 200)
                busy = await self.client.post("/api/v1/recap")
                self.assertEqual(busy.status_code, 503)
            finally:
                release.set()
                response = await asyncio.wait_for(pending, timeout=3)
            self.assertEqual(response.status_code, 200)

    async def test_routes_docs_and_openapi_match_base64_json_response(self):
        root = await self.client.get("/")
        self.assertEqual(root.json()["status"], "ok")
        for path in ("/api/v1/health", "/api/docs", "/api/redoc"):
            response = await self.client.get(path)
            self.assertEqual(response.status_code, 200)
        response = await self.client.get("/api/openapi.json")
        schema = response.json()
        operation = schema["paths"]["/api/v1/recap"]["post"]
        self.assertEqual(
            set(operation["responses"]["200"]["content"]),
            {"application/json"},
        )

    def test_build_intro_html_and_animation_encoding(self):
        html_doc = build_intro_html(
            width=576,
            height=1024,
            background_path=INTRO_BACKGROUND_PATH,
            icons_dir=INTRO_ICONS_DIR,
            title_font_path=DANCING_SCRIPT_BOLD_PATH,
            subtitle_font_path=DANCING_SCRIPT_SEMIBOLD_PATH,
            title="Cùng MWG",
            subtitle_line1="nhìn lại năm qua bạn",
            subtitle_line2="đã mua những gì",
        )
        self.assertIn("DancingScript", html_doc)
        self.assertIn("setAnimationProgress", html_doc)
        self.assertIn("Cùng MWG", html_doc)
        self.assertIn("cart-img", html_doc)

        frames = [
            Image.new("RGB", (40, 60), (40, 20, 80)),
            Image.new("RGB", (40, 60), (70, 35, 130)),
        ]
        for fmt, expected_mime in (
            ("webp", "image/webp"),
            ("gif", "image/gif"),
        ):
            raw, mime = encode_animated_frames(frames, output_format=fmt)
            self.assertEqual(mime, expected_mime)
            with Image.open(io.BytesIO(raw)) as animated:
                self.assertTrue(getattr(animated, "is_animated", False))
                self.assertEqual(getattr(animated, "n_frames", 1), 2)
