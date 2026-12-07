# Verify GET /api/v1/recap/{customerId} multi-slide JSON & animation helpers.

import asyncio
import base64
from datetime import datetime
from decimal import Decimal
import io
import tempfile
import unittest
from contextlib import AsyncExitStack
from pathlib import Path
from threading import Event
from unittest.mock import MagicMock, patch

import psycopg
import requests
from httpx import ASGITransport, AsyncClient
from PIL import Image

from app import app
from src.core.config import Settings
from src.core.paths import (
    BRANDS_DIR,
    DANCING_SCRIPT_BOLD_PATH,
    DANCING_SCRIPT_SEMIBOLD_PATH,
    INTRO_BACKGROUND_PATH,
    INTRO_ICONS_DIR,
)
from src.db.orders_repository import (
    CustomerNotFoundError,
    CustomerOrderStats,
    DatabaseConnectionError,
    PostgresOrdersRepository,
    format_vnd,
    resolve_brand_asset,
)
from src.imaging.intro_animation import (
    PlaywrightIntroRenderer,
    build_intro_html,
    build_summary_html,
    encode_animated_frames,
)
from src.imaging.svg_animation import (
    build_intro_svg,
    build_outro_svg,
    build_products_svg,
    build_summary_svg,
    build_top_brand_svg,
)
from src.services.intro_recap_service import (
    IntroRecapResult, IntroRecapService, RecapSlideResult,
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
            customer_id="1053047337",
            images=[
                RecapSlideResult(
                    slide="image_1",
                    image_base64=self.b64,
                    mime_type="image/svg+xml",
                    data_uri=f"data:image/svg+xml;base64,{self.b64}",
                    output_path=self.output_dir / "image_1.svg",
                    is_animated=True,
                    frames=1,
                ),
                RecapSlideResult(
                    slide="image_2",
                    image_base64=self.b64,
                    mime_type="image/svg+xml",
                    data_uri=f"data:image/svg+xml;base64,{self.b64}",
                    output_path=self.output_dir / "image_2.svg",
                    is_animated=True,
                    frames=1,
                ),
                RecapSlideResult(
                    slide="image_3",
                    image_base64=self.b64,
                    mime_type="image/svg+xml",
                    data_uri=f"data:image/svg+xml;base64,{self.b64}",
                    output_path=self.output_dir / "image_3.svg",
                    is_animated=True,
                    frames=1,
                ),
                RecapSlideResult(
                    slide="image_4",
                    image_base64=self.b64,
                    mime_type="image/svg+xml",
                    data_uri=f"data:image/svg+xml;base64,{self.b64}",
                    output_path=self.output_dir / "image_4.svg",
                    is_animated=True,
                    frames=1,
                ),
                RecapSlideResult(
                    slide="image_5",
                    image_base64=self.b64,
                    mime_type="image/svg+xml",
                    data_uri=f"data:image/svg+xml;base64,{self.b64}",
                    output_path=self.output_dir / "image_5.svg",
                    is_animated=True,
                    frames=1,
                ),
            ],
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

    async def test_get_recap_returns_two_animated_base64_slides(self):
        response = await self.client.get("/api/v1/recap/1053047337")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["cache-control"], "no-store")
        body = response.json()
        self.assertEqual(body["customer_id"], "1053047337")
        self.assertEqual(body["total_images"], 5)
        self.assertEqual(len(body["images"]), 5)
        self.assertEqual(
            [item["slide"] for item in body["images"]],
            ["image_1", "image_2", "image_3", "image_4", "image_5"],
        )
        for item in body["images"]:
            self.assertEqual(item["mime_type"], "image/svg+xml")
            self.assertTrue(item["is_animated"])
            self.assertEqual(item["image_base64"], self.b64)
            self.assertEqual(
                item["data_uri"], f"data:image/svg+xml;base64,{self.b64}",
            )
        self.service.generate.assert_called_once_with("1053047337")
        self.startup.assert_called_once()

    async def test_cors_allows_localhost_3001_origin(self):
        response = await self.client.get(
            "/api/v1/recap/1053047337",
            headers={"Origin": "http://localhost:3001"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.headers.get("access-control-allow-origin"),
            "http://localhost:3001",
        )

    async def test_invalid_customer_id_is_rejected_before_generation(self):
        response = await self.client.get("/api/v1/recap/bad%20id!")
        self.assertEqual(response.status_code, 422)
        self.service.generate.assert_not_called()

    async def test_upstream_and_local_errors_have_safe_failure_responses(self):
        for error, status in (
            (CustomerNotFoundError("secret-key"), 404),
            (DatabaseConnectionError("secret-key"), 503),
            (requests.Timeout("secret-key"), 504),
            (requests.RequestException("secret-key"), 502),
            (ValueError("secret-key"), 502),
            (OSError("secret-key"), 500),
            (RecapBusyError("secret-key"), 503),
        ):
            with self.subTest(status=status, error=type(error).__name__):
                self.service.generate.side_effect = error
                response = await self.client.get("/api/v1/recap/1053047337")
                self.assertEqual(response.status_code, status)
                self.assertNotIn("secret-key", response.text)
                if isinstance(error, RecapBusyError):
                    self.assertEqual(response.headers["retry-after"], "5")

    async def test_health_responds_and_parallel_generation_is_rejected(self):
        started, release = Event(), Event()
        renderer = MagicMock(spec=PlaywrightIntroRenderer)
        service = IntroRecapService(
            background_path=INTRO_BACKGROUND_PATH,
            icons_dir=INTRO_ICONS_DIR,
            brands_dir=BRANDS_DIR,
            title_font_path=DANCING_SCRIPT_BOLD_PATH,
            subtitle_font_path=DANCING_SCRIPT_SEMIBOLD_PATH,
            output_dir=self.output_dir,
            renderer=renderer,
        )

        def slow_generation(customer_id: str):
            started.set()
            if not release.wait(5):
                raise RuntimeError("Test worker was not released")
            return self.result

        app.state.intro_recap_service = service
        with patch.object(service, "_generate", side_effect=slow_generation):
            pending = asyncio.create_task(
                self.client.get("/api/v1/recap/1053047337"),
            )
            try:
                self.assertTrue(await asyncio.to_thread(started.wait, 3))
                health = await self.client.get("/api/v1/health")
                self.assertEqual(health.status_code, 200)
                busy = await self.client.get("/api/v1/recap/999")
                self.assertEqual(busy.status_code, 503)
            finally:
                release.set()
                response = await asyncio.wait_for(pending, timeout=3)
            self.assertEqual(response.status_code, 200)

    async def test_routes_docs_and_openapi_match_get_endpoint(self):
        root = await self.client.get("/")
        self.assertEqual(root.json()["status"], "ok")
        for path in ("/api/v1/health", "/api/docs", "/api/redoc"):
            response = await self.client.get(path)
            self.assertEqual(response.status_code, 200)
        response = await self.client.get("/api/openapi.json")
        schema = response.json()
        operation = schema["paths"]["/api/v1/recap/{customerId}"]["get"]
        self.assertNotIn("requestBody", operation)
        self.assertEqual(
            set(operation["responses"]["200"]["content"]),
            {"application/json"},
        )


class IntroRecapUnitTests(unittest.TestCase):
    def test_from_settings_reads_intro_and_summary_env_options(self):
        cfg = Settings(
            _env_file=None,
            INTRO_TITLE="MWG 2026",
            INTRO_SUBTITLE_LINE1="nhìn lại hành trình",
            INTRO_SUBTITLE_LINE2="mua sắm của bạn",
            INTRO_IMAGE_SIZE="720x1280",
            INTRO_OUTPUT_FORMAT="gif",
            INTRO_FRAMES=30,
            INTRO_FPS=12,
            INTRO_INCLUDE_STARS=False,
            INTRO_INCLUDE_CART=True,
            SUMMARY_YEAR="2026",
            SUMMARY_TRANSACTIONS="30",
            SUMMARY_TOTAL_SPEND="20.000.000",
            SUMMARY_TOTAL_SAVINGS="20000",
            SUMMARY_FRAMES=24,
            SUMMARY_FPS=10,
        )
        svc = IntroRecapService.from_settings(cfg)
        try:
            self.assertEqual(svc.title, "MWG 2026")
            self.assertEqual(svc.output_format, "gif")
            self.assertEqual(svc.summary_transactions, "30")
            self.assertEqual(svc.summary_total_spend, "20.000.000")
            self.assertEqual(svc.summary_total_savings, "20000")
            self.assertEqual(svc.summary_frames, 24)
        finally:
            svc.close()

    def test_generate_uses_db_spend_and_discount_for_summary_slide(self):
        orders_repo = MagicMock(spec=PostgresOrdersRepository)
        orders_repo.get_customer_spending.return_value = CustomerOrderStats(
            customer_id=1053047337,
            order_count=24,
            total_spend=Decimal("45327150.00"),
            total_discount=Decimal("500.00"),
            top_chain_name="Điện Máy Xanh",
            top_chain_visits=12,
        )
        with tempfile.TemporaryDirectory() as tmp_dir:
            # Default SVG mode: fast, pure CSS, image_1/2/4/5
            svg_svc = IntroRecapService(
                background_path=INTRO_BACKGROUND_PATH,
                icons_dir=INTRO_ICONS_DIR,
                brands_dir=BRANDS_DIR,
                title_font_path=DANCING_SCRIPT_BOLD_PATH,
                subtitle_font_path=DANCING_SCRIPT_SEMIBOLD_PATH,
                output_dir=Path(tmp_dir),
                output_format="svg",
                orders_repo=orders_repo,
            )
            svg_result = svg_svc.generate("1053047337")
        self.assertEqual(
            [img.slide for img in svg_result.images],
            ["image_1", "image_2", "image_3", "image_4", "image_5"],
        )
        for img in svg_result.images:
            self.assertEqual(img.mime_type, "image/svg+xml")
        svg_1_text = base64.b64decode(
            svg_result.images[0].image_base64
        ).decode("utf-8")
        svg_2_text = base64.b64decode(
            svg_result.images[1].image_base64
        ).decode("utf-8")
        svg_3_text = base64.b64decode(
            svg_result.images[2].image_base64
        ).decode("utf-8")
        svg_4_text = base64.b64decode(
            svg_result.images[3].image_base64
        ).decode("utf-8")
        svg_5_text = base64.b64decode(
            svg_result.images[4].image_base64
        ).decode("utf-8")
        self.assertIn("<svg", svg_1_text)
        self.assertIn("droplets-wave", svg_1_text)
        self.assertIn("infinite", svg_1_text)
        self.assertNotIn("<script", svg_1_text)
        self.assertIn("45.327.150", svg_2_text)
        self.assertIn(">500<", svg_2_text)
        self.assertIn(" 24 </tspan>giao dịch", svg_2_text)
        self.assertNotIn(" 30 </tspan>", svg_2_text)
        orders_repo.get_customer_spending.assert_called_with(
            "1053047337", year=2026,
        )
        self.assertIn("1 forwards", svg_2_text)
        self.assertIn("brand-bob", svg_2_text)
        self.assertNotIn("<script", svg_2_text)
        self.assertIn("Cùng nhìn lại các sản", svg_3_text)
        self.assertIn("phẩm tiêu biểu", svg_3_text)
        self.assertIn("bạn đã mua", svg_3_text)
        self.assertIn("products-showcase", svg_3_text)
        self.assertNotIn("<script", svg_3_text)
        self.assertIn("Địa điểm được bạn ghé", svg_4_text)
        self.assertIn("thăm nhiều nhất", svg_4_text)
        self.assertIn('data-brand="Điện máy XANH"', svg_4_text)
        self.assertIn(">12<", svg_4_text)
        self.assertIn("lần ghé thăm", svg_4_text)
        self.assertNotIn("<script", svg_4_text)
        self.assertIn("Chúc mừng năm mới", svg_5_text)
        self.assertIn("2027", svg_5_text)
        self.assertIn("happy-new-year-img", svg_5_text)
        self.assertIn("hero-float", svg_5_text)
        self.assertIn("grand-firework", svg_5_text)
        self.assertIn("reveal-up", svg_5_text)
        self.assertIn("type-pop", svg_5_text)
        self.assertIn("fireworks-layer", svg_5_text)
        self.assertIn("petal-mai", svg_5_text)
        self.assertIn("petal-dao", svg_5_text)
        self.assertNotIn("stars-layer", svg_5_text)
        self.assertNotIn("<script", svg_5_text)

        # Fallback WebP mode still works with loop=0 / 1 / 0 / 0 / 0
        renderer = MagicMock(spec=PlaywrightIntroRenderer)
        renderer.render_animation.return_value = (
            _sample_animated_webp_bytes(), "image/webp",
        )
        with tempfile.TemporaryDirectory() as tmp_dir:
            webp_svc = IntroRecapService(
                background_path=INTRO_BACKGROUND_PATH,
                icons_dir=INTRO_ICONS_DIR,
                brands_dir=BRANDS_DIR,
                title_font_path=DANCING_SCRIPT_BOLD_PATH,
                subtitle_font_path=DANCING_SCRIPT_SEMIBOLD_PATH,
                output_dir=Path(tmp_dir),
                output_format="webp",
                orders_repo=orders_repo,
                renderer=renderer,
            )
            webp_result = webp_svc.generate("1053047337")
        self.assertEqual(
            [img.slide for img in webp_result.images],
            ["image_1", "image_2", "image_3", "image_4", "image_5"],
        )
        intro_call = renderer.render_animation.call_args_list[0]
        summary_call = renderer.render_animation.call_args_list[1]
        products_call = renderer.render_animation.call_args_list[2]
        top_brand_call = renderer.render_animation.call_args_list[3]
        outro_call = renderer.render_animation.call_args_list[4]
        self.assertEqual(intro_call.kwargs["loop"], 0)
        self.assertEqual(summary_call.kwargs["loop"], 1)
        self.assertEqual(products_call.kwargs["loop"], 0)
        self.assertEqual(top_brand_call.kwargs["loop"], 0)
        self.assertEqual(outro_call.kwargs["loop"], 0)
        summary_html = summary_call.args[0]
        self.assertIn("45.327.150", summary_html)
        self.assertIn(">500<", summary_html)
        self.assertNotIn("20.000.000", summary_html)
        self.assertNotIn(">20000<", summary_html)

    def test_build_svg_slides_embed_assets_and_animations(self):
        svg1 = build_intro_svg(
            width=720,
            height=1280,
            background_path=INTRO_BACKGROUND_PATH,
            icons_dir=INTRO_ICONS_DIR,
            title_font_path=DANCING_SCRIPT_BOLD_PATH,
            subtitle_font_path=DANCING_SCRIPT_SEMIBOLD_PATH,
        )
        self.assertIn("Cùng MWG", svg1)
        self.assertIn("data:font/ttf;base64,", svg1)
        self.assertIn("star-rise-0", svg1)
        self.assertIn("icon-swap-show", svg1)
        self.assertIn("icon-swap-hide", svg1)

        svg2 = build_summary_svg(
            width=720,
            height=1280,
            background_path=INTRO_BACKGROUND_PATH,
            icons_dir=INTRO_ICONS_DIR,
            brands_dir=BRANDS_DIR,
            title_font_path=DANCING_SCRIPT_BOLD_PATH,
            subtitle_font_path=DANCING_SCRIPT_SEMIBOLD_PATH,
            total_spend="45.327.150",
            total_savings="500",
        )
        self.assertIn("45.327.150", svg2)
        self.assertIn(">500<", svg2)
        self.assertIn("count-land", svg2)
        self.assertIn("brand-bob", svg2)

        svg3 = build_products_svg(
            width=720,
            height=1280,
            background_path=INTRO_BACKGROUND_PATH,
            icons_dir=INTRO_ICONS_DIR,
            title_font_path=DANCING_SCRIPT_BOLD_PATH,
            subtitle_font_path=DANCING_SCRIPT_SEMIBOLD_PATH,
        )
        self.assertIn("Cùng nhìn lại các sản", svg3)
        self.assertIn("phẩm tiêu biểu", svg3)
        self.assertIn("bạn đã mua", svg3)
        self.assertIn("products-showcase", svg3)
        self.assertIn("star-rise-0", svg3)

        svg4 = build_top_brand_svg(
            width=720,
            height=1280,
            background_path=INTRO_BACKGROUND_PATH,
            icons_dir=INTRO_ICONS_DIR,
            brands_dir=BRANDS_DIR,
            title_font_path=DANCING_SCRIPT_BOLD_PATH,
            subtitle_font_path=DANCING_SCRIPT_SEMIBOLD_PATH,
            brand_filename="store_thegioididong.png",
            brand_label="Thế Giới Di Động",
            visit_count=8,
        )
        self.assertIn("Địa điểm được bạn ghé", svg4)
        self.assertIn("thăm nhiều nhất", svg4)
        self.assertIn('data-brand="Thế Giới Di Động"', svg4)
        self.assertIn(">8<", svg4)

        svg5 = build_outro_svg(
            width=720,
            height=1280,
            background_path=INTRO_BACKGROUND_PATH,
            icons_dir=INTRO_ICONS_DIR,
            title_font_path=DANCING_SCRIPT_BOLD_PATH,
            subtitle_font_path=DANCING_SCRIPT_SEMIBOLD_PATH,
        )
        self.assertIn("Chúc mừng năm mới", svg5)
        self.assertIn("2027", svg5)
        self.assertIn("hành cùng MWG", svg5)
        self.assertIn("happy-new-year-img", svg5)
        self.assertIn("fireworks-layer", svg5)
        self.assertIn("petals-back-layer", svg5)
        self.assertNotIn("stars-layer", svg5)

    def test_format_vnd_and_orders_repository(self):
        self.assertEqual(format_vnd(Decimal("0.00")), "0")
        self.assertEqual(format_vnd(Decimal("500.00")), "500")
        self.assertEqual(format_vnd(Decimal("20000")), "20.000")
        self.assertEqual(format_vnd(Decimal("45327150.00")), "45.327.150")

        for raw_chain, expected_file in (
            ("Điện Máy Xanh", "store_dienmayxanh.png"),
            ("Thế Giới Di Động", "store_thegioididong.png"),
            ("Bách Hóa Xanh", "store_bachhoaxanh.png"),
            ("TopZone", "store_topzone.png"),
            ("AVA KIDS", "store_avakids.png"),
            ("An Khang", "store_ankhang.png"),
            ("EraBlue", "store_erablue.png"),
        ):
            fname, _ = resolve_brand_asset(raw_chain)
            self.assertEqual(fname, expected_file)

        repo = PostgresOrdersRepository("postgresql://u:p@localhost:5432/db")
        with self.assertRaises(CustomerNotFoundError):
            repo.get_customer_spending("not-a-number")

        cursor = MagicMock()
        cursor.fetchone.return_value = (
            True, 24, Decimal("45327150.00"), Decimal("500.00"),
            "Điện Máy Xanh", 12,
        )
        conn = MagicMock()
        conn.__enter__.return_value = conn
        conn.cursor.return_value.__enter__.return_value = cursor
        with patch("src.db.orders_repository.psycopg.connect",
                   return_value=conn):
            stats = repo.get_customer_spending("1053047337")
        self.assertEqual(stats.customer_id, 1053047337)
        self.assertEqual(stats.order_count, 24)
        self.assertEqual(stats.total_spend, Decimal("45327150.00"))
        self.assertEqual(stats.total_discount, Decimal("500.00"))
        self.assertEqual(stats.top_chain_name, "Điện Máy Xanh")
        self.assertEqual(stats.top_chain_visits, 12)
        sql, params = cursor.execute.call_args.args
        self.assertIn("GREATEST", sql)
        self.assertEqual(
            params, {"cid": 1053047337, "start": None, "end": None},
        )

        with patch("src.db.orders_repository.psycopg.connect",
                   return_value=conn):
            repo.get_customer_spending("1053047337", year=2026)
        self.assertEqual(cursor.execute.call_args.args[1], {
            "cid": 1053047337,
            "start": datetime(2026, 1, 1),
            "end": datetime(2027, 1, 1),
        })

        cursor.fetchone.return_value = (
            False, 0, Decimal("0"), Decimal("0"), None, 0,
        )
        with patch("src.db.orders_repository.psycopg.connect",
                   return_value=conn):
            with self.assertRaises(CustomerNotFoundError):
                repo.get_customer_spending("999999999")

        with patch(
            "src.db.orders_repository.psycopg.connect",
            side_effect=psycopg.OperationalError("connection failed"),
        ):
            with self.assertRaises(DatabaseConnectionError):
                repo.get_customer_spending("1053047337")

    def test_build_html_slides_and_animation_encoding(self):
        intro_doc = build_intro_html(
            width=720,
            height=1280,
            background_path=INTRO_BACKGROUND_PATH,
            icons_dir=INTRO_ICONS_DIR,
            title_font_path=DANCING_SCRIPT_BOLD_PATH,
            subtitle_font_path=DANCING_SCRIPT_SEMIBOLD_PATH,
            title="Cùng MWG",
            subtitle_line1="nhìn lại năm qua bạn",
            subtitle_line2="đã mua những gì",
        )
        self.assertIn("DancingScript", intro_doc)
        self.assertIn("Cùng MWG", intro_doc)
        self.assertIn("cart-img", intro_doc)

        summary_doc = build_summary_html(
            width=720,
            height=1280,
            background_path=INTRO_BACKGROUND_PATH,
            icons_dir=INTRO_ICONS_DIR,
            brands_dir=BRANDS_DIR,
            title_font_path=DANCING_SCRIPT_BOLD_PATH,
            subtitle_font_path=DANCING_SCRIPT_SEMIBOLD_PATH,
            year="2026",
            transaction_count="30",
            total_spend="20.000.000",
            total_savings="20000",
        )
        self.assertIn("20.000.000", summary_doc)
        self.assertIn("20000", summary_doc)
        self.assertIn("SPEND_COUNTER", summary_doc)
        self.assertIn("SAVE_COUNTER", summary_doc)
        self.assertIn('"target": 20000000', summary_doc)
        self.assertIn('"target": 20000', summary_doc)
        self.assertIn("calendar-box", summary_doc)
        self.assertIn("brands-layer", summary_doc)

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

        once_webp, _ = encode_animated_frames(
            frames, output_format="webp", loop=1,
        )
        with Image.open(io.BytesIO(once_webp)) as animated:
            self.assertEqual(animated.info.get("loop"), 1)

        once_gif, _ = encode_animated_frames(
            frames, output_format="gif", loop=1,
        )
        with Image.open(io.BytesIO(once_gif)) as animated:
            self.assertNotIn("loop", animated.info)
