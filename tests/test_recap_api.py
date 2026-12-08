# Verify GET /api/v1/recap/{customerId}: 4 SVG slides, DB metrics, errors.

import asyncio
import base64
from datetime import datetime
from decimal import Decimal
import tempfile
import unittest
from contextlib import AsyncExitStack
from pathlib import Path
from threading import Event
from unittest.mock import MagicMock, patch


import psycopg
from httpx import ASGITransport, AsyncClient

import _env  # noqa: F401  (must run before app/src read Settings)
from app import app
from src.core.config import Settings
from src.core.paths import (
    BACKGROUND_DIR,
    BRANDS_DIR,
    TITLE_FONT_PATH,
    SUBTITLE_FONT_PATH,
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
from src.imaging.svg_animation import (
    TOP_BRAND_COUNT_DELAY_S,
    TOP_BRAND_COUNT_DURATION_S,
    _build_countup_steps,
    build_intro_svg,
    build_outro_svg,
    build_summary_svg,
    build_top_brand_svg,
)
from src.services.intro_recap_service import (
    IntroRecapResult, IntroRecapService, NoOrdersInYearError, RecapBusyError,
    RecapSlideResult,
)


class RecapApiTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        stack = AsyncExitStack()
        self.addAsyncCleanup(stack.aclose)
        directory = stack.enter_context(tempfile.TemporaryDirectory())
        self.output_dir = Path(directory)
        self.b64 = base64.b64encode(b"<svg/>").decode("ascii")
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

    async def test_get_recap_returns_four_svg_base64_slides(self):
        response = await self.client.get("/api/v1/recap/1053047337")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["cache-control"], "no-store")
        body = response.json()
        self.assertEqual(body["customer_id"], "1053047337")
        self.assertEqual(body["total_images"], 4)
        self.assertEqual(len(body["images"]), 4)
        self.assertEqual(
            [item["slide"] for item in body["images"]],
            ["image_1", "image_2", "image_3", "image_4"],
        )
        for item in body["images"]:
            self.assertEqual(item["mime_type"], "image/svg+xml")
            self.assertTrue(item["is_animated"])
            self.assertNotIn("image_base64", item)
            self.assertEqual(
                item["data_uri"], f"data:image/svg+xml;base64,{self.b64}",
            )
        self.service.generate.assert_called_once_with("1053047337")
        self.startup.assert_called_once()
        self.assertTrue(body["has_orders"])
        self.assertIsNone(body["message"])

    async def test_customer_without_orders_in_year_gets_message(self):
        error = NoOrdersInYearError(
            "1053047337", "Bạn không có đơn hàng nào trong năm 2026",
        )
        self.service.generate.side_effect = error
        self.service.generate_gif.side_effect = error
        for path in ("/api/v1/recap/1053047337",
                     "/api/v1/recap/1053047337/gif"):
            response = await self.client.get(path)
            self.assertEqual(response.status_code, 200, path)
            self.assertEqual(response.headers["content-type"],
                             "application/json")
            self.assertEqual(response.headers["cache-control"], "no-store")
            self.assertEqual(response.json(), {
                "customer_id": "1053047337",
                "has_orders": False,
                "message": "Bạn không có đơn hàng nào trong năm 2026",
                "total_images": 0,
                "images": [],
            })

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

    async def test_errors_have_safe_failure_responses(self):
        for error, status in (
            (CustomerNotFoundError("secret-key"), 404),
            (DatabaseConnectionError("secret-key"), 503),
            (ValueError("secret-key"), 500),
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
        service = IntroRecapService(
            background_path=INTRO_BACKGROUND_PATH,
            icons_dir=INTRO_ICONS_DIR,
            brands_dir=BRANDS_DIR,
            title_font_path=TITLE_FONT_PATH,
            subtitle_font_path=SUBTITLE_FONT_PATH,
            output_dir=self.output_dir,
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
        item_fields = schema["components"]["schemas"]["RecapImageItem"]
        self.assertNotIn("image_base64", item_fields["properties"])
        self.assertIn("data_uri", item_fields["required"])
        self.assertNotIn("requestBody", operation)
        self.assertEqual(
            set(operation["responses"]["200"]["content"]),
            {"application/json"},
        )

    async def test_lifespan_fails_when_database_unreachable(self):
        bad_service = MagicMock(spec=IntroRecapService)
        bad_service.check_database_connection.side_effect = (
            DatabaseConnectionError("Cannot connect to PostgreSQL")
        )
        with patch(
            "app.IntroRecapService.from_settings", return_value=bad_service,
        ):
            with self.assertRaises(DatabaseConnectionError):
                async with app.router.lifespan_context(app):
                    pass


class IntroRecapUnitTests(unittest.TestCase):
    def test_from_settings_reads_intro_and_summary_env_options(self):
        cfg = Settings(
            _env_file=None,
            INTRO_TITLE="MWG 2026",
            INTRO_SUBTITLE_LINE1="nhìn lại hành trình",
            INTRO_SUBTITLE_LINE2="mua sắm của bạn",
            INTRO_IMAGE_SIZE="720x1280",
            INTRO_INCLUDE_STARS=False,
            INTRO_INCLUDE_CART=True,
            SUMMARY_YEAR="2026",
            SUMMARY_TRANSACTIONS="30",
            SUMMARY_TOTAL_SPEND="20.000.000",
            SUMMARY_TOTAL_SAVINGS="20000",
            NO_ORDERS_MESSAGE="Năm {year} bạn chưa mua gì",
            POSTGRES_HOST="db.internal",
            POSTGRES_PORT=5432,
            POSTGRES_DB="recap_db",
            POSTGRES_USER="recap_user",
            POSTGRES_PASSWORD="secret-value",
        )
        svc = IntroRecapService.from_settings(cfg)
        self.assertEqual(svc.title, "MWG 2026")
        self.assertEqual(svc.summary_transactions, "30")
        self.assertEqual(svc.summary_total_spend, "20.000.000")
        self.assertEqual(svc.summary_total_savings, "20000")
        self.assertEqual(svc.no_orders_message, "Năm {year} bạn chưa mua gì")

    def test_font_comes_from_env_inside_background_dir(self):
        db = dict(
            _env_file=None, POSTGRES_HOST="db", POSTGRES_PORT=5432,
            POSTGRES_DB="d", POSTGRES_USER="u", POSTGRES_PASSWORD="p",
        )
        default = Settings(**db)
        self.assertEqual(default.font_paths(),
                         (TITLE_FONT_PATH, TITLE_FONT_PATH))
        self.assertEqual(TITLE_FONT_PATH.parent, BACKGROUND_DIR)

        split = Settings(**db, FONT_FILE="DancingScript-Bold.ttf",
                         FONT_SUBTITLE_FILE="DancingScript-SemiBold.ttf")
        title, subtitle = split.font_paths()
        self.assertEqual(title, BACKGROUND_DIR / "DancingScript-Bold.ttf")
        self.assertEqual(subtitle,
                         BACKGROUND_DIR / "DancingScript-SemiBold.ttf")
        svc = IntroRecapService.from_settings(split)
        self.assertEqual(svc.title_font_path, title)
        svg = build_top_brand_svg(
            width=720, height=1280, background_path=INTRO_BACKGROUND_PATH,
            icons_dir=INTRO_ICONS_DIR, brands_dir=BRANDS_DIR,
            title_font_path=title, subtitle_font_path=subtitle,
            brand_filename="store_dienmayxanh.png",
            brand_label="Điện máy XANH", visit_count=5,
        )
        self.assertEqual(svg.count("data:font/ttf;base64,"), 2)
        self.assertIn("font-weight: 700;", svg)
        self.assertIn("font-weight: 600;", svg)

        for bad in ("../secret.ttf", "fonts/a.ttf", "font.woff2", ""):
            with self.assertRaises(ValueError, msg=bad):
                Settings(**db, FONT_FILE=bad)

        missing = Settings(**db, FONT_FILE="KhongCo.ttf")
        with self.assertRaisesRegex(FileNotFoundError, "FONT_FILE"):
            IntroRecapService.from_settings(missing)

    def test_database_config_requires_env_without_hardcoded_defaults(self):
        empty = Settings(_env_file=None)
        with self.assertRaises(ValueError) as ctx:
            empty.resolved_database_url()
        for key in (
            "POSTGRES_HOST",
            "POSTGRES_PORT",
            "POSTGRES_DB",
            "POSTGRES_USER",
            "POSTGRES_PASSWORD",
        ):
            self.assertIn(key, str(ctx.exception))
        with self.assertRaises(ValueError):
            IntroRecapService.from_settings(empty)

        partial = Settings(
            _env_file=None,
            POSTGRES_HOST="db.local",
            POSTGRES_PORT=5432,
            POSTGRES_DB="app_db",
            POSTGRES_USER="app_user",
        )
        with self.assertRaises(ValueError) as partial_ctx:
            partial.resolved_database_url()
        self.assertIn("POSTGRES_PASSWORD", str(partial_ctx.exception))
        self.assertNotIn("POSTGRES_HOST", str(partial_ctx.exception))

        encoded = Settings(
            _env_file=None,
            POSTGRES_HOST="db.local",
            POSTGRES_PORT=5432,
            POSTGRES_DB="app_db",
            POSTGRES_USER="u@name",
            POSTGRES_PASSWORD="p:w/d",
        )
        self.assertEqual(
            encoded.resolved_database_url(),
            "postgresql://u%40name:p%3Aw%2Fd@db.local:5432/app_db",
        )

        with_url = Settings(
            _env_file=None,
            DATABASE_URL="postgresql://direct:pw@remote:5432/prod",
        )
        self.assertEqual(
            with_url.resolved_database_url(),
            "postgresql://direct:pw@remote:5432/prod",
        )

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
                title_font_path=TITLE_FONT_PATH,
                subtitle_font_path=SUBTITLE_FONT_PATH,
                output_dir=Path(tmp_dir),
                orders_repo=orders_repo,
            )
            svg_result = svg_svc.generate("1053047337")
        self.assertEqual(
            [img.slide for img in svg_result.images],
            ["image_1", "image_2", "image_3", "image_4"],
        )
        for img in svg_result.images:
            self.assertEqual(img.mime_type, "image/svg+xml")
        svg_1_text = base64.b64decode(
            svg_result.images[0].image_base64
        ).decode("utf-8")
        svg_2_text = base64.b64decode(
            svg_result.images[1].image_base64
        ).decode("utf-8")
        svg_4_text = base64.b64decode(  # top chain, now image_3
            svg_result.images[2].image_base64
        ).decode("utf-8")
        svg_5_text = base64.b64decode(  # outro, now image_4
            svg_result.images[3].image_base64
        ).decode("utf-8")
        all_svg = "".join(
            base64.b64decode(img.image_base64).decode("utf-8")
            for img in svg_result.images
        )
        self.assertNotIn("products-showcase", all_svg)
        self.assertIn("<svg", svg_1_text)
        self.assertIn("Cùng MWG", svg_1_text)
        self.assertIn(">2026<", svg_1_text)
        self.assertIn("cart-drive", svg_1_text)
        self.assertIn("wheel-spin", svg_1_text)
        self.assertIn("infinite", svg_1_text)
        self.assertNotIn("<script", svg_1_text)
        self.assertIn("Năm 2026", svg_2_text)
        self.assertIn("45.327.150", svg_2_text)
        self.assertIn(">500<", svg_2_text)
        self.assertIn('aria-label="VNĐ"', svg_2_text)
        self.assertIn('id="tx-val"', svg_2_text)
        self.assertIn(">24<", svg_2_text)
        self.assertIn('aria-label="giao dịch"', svg_2_text)
        self.assertIn("type-pop", svg_2_text)
        orders_repo.get_customer_spending.assert_called_with(
            "1053047337", year=2026,
        )
        self.assertIn("1 forwards", svg_2_text)
        self.assertIn("brand-bob", svg_2_text)
        self.assertNotIn("<script", svg_2_text)
        self.assertIn("Chuỗi cửa hàng bạn", svg_4_text)
        self.assertIn("mua nhiều nhất", svg_4_text)
        self.assertIn('data-brand="Điện máy XANH"', svg_4_text)
        self.assertIn(">12<", svg_4_text)
        self.assertIn("đơn hàng", svg_4_text)
        self.assertIn("type-pop", svg_4_text)
        self.assertNotIn("<script", svg_4_text)
        self.assertIn("Chúc mừng năm mới", svg_5_text)
        self.assertIn("2027", svg_5_text)
        self.assertIn("cùng MWG", svg_5_text)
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

    def test_build_svg_slides_embed_assets_and_animations(self):
        svg1 = build_intro_svg(
            width=720,
            height=1280,
            background_path=INTRO_BACKGROUND_PATH,
            icons_dir=INTRO_ICONS_DIR,
            title_font_path=TITLE_FONT_PATH,
            subtitle_font_path=SUBTITLE_FONT_PATH,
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
            title_font_path=TITLE_FONT_PATH,
            subtitle_font_path=SUBTITLE_FONT_PATH,
            total_spend="45.327.150",
            total_savings="500",
        )
        self.assertIn("45.327.150", svg2)
        self.assertIn(">500<", svg2)
        self.assertIn('aria-label="VNĐ"', svg2)
        self.assertIn('id="spend-val"', svg2)
        self.assertIn('id="save-val"', svg2)
        self.assertIn("count-land", svg2)
        self.assertIn("type-pop", svg2)
        self.assertIn("brand-bob", svg2)
        self.assertIn("icon-swap-show", svg2)

        svg4 = build_top_brand_svg(
            width=720,
            height=1280,
            background_path=INTRO_BACKGROUND_PATH,
            icons_dir=INTRO_ICONS_DIR,
            brands_dir=BRANDS_DIR,
            title_font_path=TITLE_FONT_PATH,
            subtitle_font_path=SUBTITLE_FONT_PATH,
            brand_filename="store_thegioididong.png",
            brand_label="Thế Giới Di Động",
            visit_count=8,
        )
        self.assertIn("Chuỗi cửa hàng bạn", svg4)
        self.assertIn("mua nhiều nhất", svg4)
        self.assertIn('data-brand="Thế Giới Di Động"', svg4)
        self.assertIn(">8<", svg4)
        self.assertIn("type-pop", svg4)
        self.assertNotIn("VNĐ", svg4)
        self.assertIn("icon-swap-show", svg4)

        svg5 = build_outro_svg(
            width=720,
            height=1280,
            background_path=INTRO_BACKGROUND_PATH,
            icons_dir=INTRO_ICONS_DIR,
            title_font_path=TITLE_FONT_PATH,
            subtitle_font_path=SUBTITLE_FONT_PATH,
        )
        self.assertIn("Chúc mừng năm mới", svg5)
        self.assertIn("2027", svg5)
        self.assertIn("cùng MWG", svg5)
        self.assertIn("happy-new-year-img", svg5)
        self.assertIn("fireworks-layer", svg5)
        self.assertIn("petals-back-layer", svg5)
        self.assertNotIn("stars-layer", svg5)

    def test_slides_use_scoutie_sans_embedded_once(self):
        self.assertEqual(TITLE_FONT_PATH.name,
                         "ScoutieSans-Italic-VariableFont_wght.ttf")
        svg = build_top_brand_svg(
            width=720, height=1280,
            background_path=INTRO_BACKGROUND_PATH,
            icons_dir=INTRO_ICONS_DIR, brands_dir=BRANDS_DIR,
            title_font_path=TITLE_FONT_PATH,
            subtitle_font_path=SUBTITLE_FONT_PATH,
            brand_filename="store_dienmayxanh.png",
            brand_label="Điện máy XANH", visit_count=5,
        )
        self.assertEqual(svg.count("data:font/ttf;base64,"), 1)
        self.assertIn("font-weight: 100 900;", svg)
        self.assertIn("font-family: 'RecapFont', sans-serif;", svg)
        self.assertNotIn("DancingScript", svg)

    def test_top_brand_order_count_lands_fast_without_overlap(self):
        end = TOP_BRAND_COUNT_DELAY_S + TOP_BRAND_COUNT_DURATION_S
        self.assertLessEqual(end, 1.2)
        for target in (1, 5, 12, 30, 31, 250):
            steps, final, final_delay, animated = _build_countup_steps(
                str(target), steps=24, start_delay=TOP_BRAND_COUNT_DELAY_S,
                step_dur=0.095, total_duration=TOP_BRAND_COUNT_DURATION_S,
            )
            self.assertTrue(animated)
            self.assertEqual(final, str(target))
            self.assertAlmostEqual(final_delay, end, places=6)
            # every number disappears when the next one appears
            starts = [delay for _, delay, _ in steps] + [final_delay]
            for (_, delay, dur), next_start in zip(steps, starts[1:]):
                self.assertLessEqual(delay + dur, next_start + 1e-9, target)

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

        with self.assertRaises(ValueError):
            PostgresOrdersRepository("   ")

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
            return_value=conn,
        ):
            repo.check_connection()
        cursor.execute.assert_called_with("SELECT 1")

        with patch(
            "src.db.orders_repository.psycopg.connect",
            side_effect=psycopg.OperationalError("connection failed"),
        ):
            with self.assertRaises(DatabaseConnectionError) as err_ctx:
                repo.check_connection()
            self.assertNotIn("p@localhost", str(err_ctx.exception))
            with self.assertRaises(DatabaseConnectionError):
                repo.get_customer_spending("1053047337")
