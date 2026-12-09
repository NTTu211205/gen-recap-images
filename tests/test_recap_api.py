# Verify GET /api/v1/recap/{customerId}: 5 SVG slides, DB metrics, errors.

import asyncio
import base64
import math
import re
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
from src.core.paths import BACKGROUND_DIR, BRANDS_DIR, INTRO_ICONS_DIR
from src.db.orders_repository import (
    CustomerNotFoundError,
    CustomerOrderStats,
    DatabaseConnectionError,
    PostgresOrdersRepository,
    format_vnd,
    resolve_brand_asset,
)
from src.imaging.tet_slides import (
    JOURNEY_LAYOUTS,
    PosterText,
    SlideText,
    StatementData,
    build_journey_svg,
    build_poster_svg,
    build_scrapbook_svg,
    build_statement_svg,
    build_top_chain_svg,
    format_money,
    journey_layout,
)
from src.services.intro_recap_service import (
    DEFAULT_POSTER_FONTS, IntroRecapResult, IntroRecapService,
    NoOrdersInYearError, RecapBusyError,
    RecapSlideResult, chain_key,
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
                *(RecapSlideResult(
                    slide=name,
                    image_base64=self.b64,
                    mime_type="image/svg+xml",
                    data_uri=f"data:image/svg+xml;base64,{self.b64}",
                    output_path=self.output_dir / f"{name}.svg",
                    is_animated=True,
                    frames=1,
                ) for name in ("image_4", "image_5")),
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

    async def test_get_recap_returns_five_svg_base64_slides(self):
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
            icons_dir=INTRO_ICONS_DIR, output_dir=self.output_dir,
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
    def test_recap_years_must_be_four_digits(self):
        for field in ("SUMMARY_YEAR", "OUTRO_YEAR"):
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    Settings(_env_file=None, **{field: "this-year"})

    def test_from_settings_reads_poster_copy_from_env(self):
        cfg = Settings(
            _env_file=None,
            INTRO_IMAGE_SIZE="720x1280",
            SUMMARY_YEAR="2026",
            NO_ORDERS_MESSAGE="Năm {year} bạn chưa mua gì",
            OUTRO_YEAR="2028",
            OUTRO_HEADER="MWG / Xuân / {next_year}",
            OUTRO_ZODIAC="Xuân Mậu Thân",
            OUTRO_THANKS="Cảm ơn bạn suốt năm {year}.",
            OUTRO_WISH="An khang thịnh vượng",
            SCRAPBOOK_TITLE="Kỷ niệm",
            SCRAPBOOK_HINT="Xem tiếp / nhé",
            JOURNEY_STATS="{orders} đơn",
            TOP_CHAIN_CHECKIN="{visits} lượt",
            POSTGRES_HOST="db.internal",
            POSTGRES_PORT=5432,
            POSTGRES_DB="recap_db",
            POSTGRES_USER="recap_user",
            POSTGRES_PASSWORD="secret-value",
        )
        svc = IntroRecapService.from_settings(cfg)
        self.assertEqual(svc.no_orders_message, "Năm {year} bạn chưa mua gì")
        poster = dict(svc._build_static_svgs())["image_5"]
        for text in (">An khang<", ">Thịnh vượng<", ">Vạn sự như ý<",
                     ">Chúc mừng năm mới 2028<", ">An khang thịnh vượng<"):
            self.assertIn(text, poster)
        self.assertIn('width="720" height="1280"', poster)
        intro = dict(svc._build_static_svgs())["image_1"]
        for text in (">Năm<", ">2026<", ">RECAP<", ">CỦA BẠN<",
                     ">Vuốt để bắt đầu ›<"):
            self.assertIn(text, intro)
        self.assertEqual(svc.slide_text.journey_stats, "{orders} đơn")
        self.assertEqual(svc.slide_text.top_chain_checkin, "{visits} lượt")

    def test_fonts_come_from_env_inside_background_dir(self):
        db = dict(
            _env_file=None, POSTGRES_HOST="db", POSTGRES_PORT=5432,
            POSTGRES_DB="d", POSTGRES_USER="u", POSTGRES_PASSWORD="p",
        )
        default = Settings(**db)
        self.assertEqual(default.font_paths(), {
            "FONT_MEDIUM_FILE": BACKGROUND_DIR / "BeVietnamPro-Medium.ttf",
            "FONT_SEMIBOLD_FILE": BACKGROUND_DIR / "BeVietnamPro-SemiBold.ttf",
            "FONT_BLACK_FILE": BACKGROUND_DIR / "BeVietnamPro-Black.ttf",
            "FONT_SCRIPT_FILE": BACKGROUND_DIR / "DancingScript-Bold.ttf",
            "FONT_MONO_FILE": BACKGROUND_DIR / "RobotoMono-Variable.ttf",
        })
        svc = IntroRecapService.from_settings(default)
        self.assertEqual(svc.fonts, DEFAULT_POSTER_FONTS)

        swapped = Settings(**db, FONT_BLACK_FILE="BeVietnamPro-SemiBold.ttf")
        self.assertEqual(
            IntroRecapService.from_settings(swapped).fonts.black,
            BACKGROUND_DIR / "BeVietnamPro-SemiBold.ttf",
        )
        for bad in ("../secret.ttf", "fonts/a.ttf", "font.woff2", ""):
            with self.assertRaises(ValueError, msg=bad):
                Settings(**db, FONT_MEDIUM_FILE=bad)
        missing = Settings(**db, FONT_SEMIBOLD_FILE="KhongCo.ttf")
        with self.assertRaisesRegex(FileNotFoundError, "FONT_SEMIBOLD_FILE"):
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

    def test_generate_puts_orders_and_top_chain_on_slides_2_and_3(self):
        orders_repo = MagicMock(spec=PostgresOrdersRepository)
        orders_repo.get_customer_spending.return_value = CustomerOrderStats(
            customer_id=1053047337,
            order_count=1024,
            total_spend=Decimal("45327150.00"),
            total_discount=Decimal("500.00"),
            top_chain_name="Thế Giới Di Động",
            top_chain_visits=12,
            visited_chains=("Bách Hóa Xanh", "Thế Giới Di Động",
                            "Chuỗi lạ", "Điện Máy Xanh"),
            customer_name="Nguyễn Văn A",
        )
        with tempfile.TemporaryDirectory() as tmp_dir:
            svc = IntroRecapService(
                icons_dir=INTRO_ICONS_DIR, output_dir=Path(tmp_dir),
                orders_repo=orders_repo,
            )
            result = svc.generate("1053047337")
        orders_repo.get_customer_spending.assert_called_with(
            "1053047337", year=2026,
        )
        self.assertEqual(
            [img.slide for img in result.images],
            ["image_1", "image_2", "image_3", "image_4", "image_5"],
        )
        texts = []
        for img in result.images:
            self.assertEqual(img.mime_type, "image/svg+xml")
            text = base64.b64decode(img.image_base64).decode("utf-8")
            self.assertIn('viewBox="0 0 900 1600"', text)
            self.assertIn('width="720" height="1280"', text)
            self.assertNotIn("<script", text)
            texts.append(text)
        intro, metrics, shopping_map, top_chain, outro = texts
        self.assertIn(">2026<", intro)
        self.assertIn(">RECAP<", intro)
        # slide 2: order count, savings, and total spend count up from zero
        for value in (">Giao dịch:<", ">0<", ">1.024<", ">Tiết kiệm:<",
                      ">0đ<", ">500đ<", ">Tổng chi tiêu:<", ">45.327.150đ<",
                      "@keyframes cnt-ord-0", "@keyframes cnt-sav-0",
                      "@keyframes cnt-spd-0"):
            self.assertIn(value, metrics)
        # slide 3: 7-chain map ticks visited chains sequentially (0/7 -> 3/7)
        self.assertEqual(
            set(re.findall(r'map-pin visited pin-(\w+)', shopping_map)),
            {"bachhoaxanh", "thegioididong", "dienmayxanh"},
        )
        self.assertEqual(
            len(re.findall(r'map-pin unvisited pin-\w+', shopping_map)), 4,
        )
        draw_delays = [
            float(d) for d in re.findall(
                r'tt-draw 0\.24s ease-out ([0-9.]+)s', shopping_map,
            )
        ]
        self.assertEqual(len(draw_delays), 3)
        self.assertEqual(draw_delays, sorted(draw_delays))
        self.assertGreater(draw_delays[1] - draw_delays[0], 0.4)
        for label in (">0/7 chuỗi<", ">1/7 chuỗi<", ">2/7 chuỗi<",
                      ">3/7 chuỗi<"):
            self.assertIn(label, shopping_map)
        # slide 4: giant rocket launch intro before top chain card and count
        self.assertIn("rocket-launch", top_chain)
        self.assertIn("st-rocket-blast", top_chain)
        self.assertIn("top-brand brand-thegioididong", top_chain)
        self.assertIn(">Đơn hàng:<", top_chain)
        self.assertIn(">12<", top_chain)
        # slide 5: launching fireworks behind New Year wish cards and banner
        self.assertGreaterEqual(outro.count('class="fw-burst"'), 5)
        self.assertIn("fw-rise", outro)
        for value in (">An khang<", ">Thịnh vượng<", ">Vạn sự như ý<",
                      ">Chúc mừng năm mới 2027<"):
            self.assertIn(value, outro)
        self.assertNotIn("45.327.150", shopping_map + top_chain)

    def test_story_map_and_large_spend_scale_dynamically(self):
        from src.imaging.story_slides import MAP_PINS, build_story_slide
        from src.core.paths import BRANDS_DIR
        from src.services.intro_recap_service import DEFAULT_POSTER_FONTS
        from src.imaging.tet_slides import StatementData

        all_keys = [key for key, _, _ in MAP_PINS]
        for count in range(1, 8):
            svg = build_story_slide(
                3, width=720, height=1280, icons_dir=INTRO_ICONS_DIR,
                brands_dir=BRANDS_DIR, fonts=DEFAULT_POSTER_FONTS,
                year="2026", next_year="2027",
                visited_chains=all_keys[:count],
            )
            self.assertIn(f">{count}/7 chuỗi<", svg)
            self.assertEqual(len(re.findall(r"map-pin visited ", svg)), count)
            self.assertEqual(
                len(re.findall(r"map-pin unvisited ", svg)), 7 - count,
            )
        big = build_story_slide(
            2, width=720, height=1280, icons_dir=INTRO_ICONS_DIR,
            brands_dir=BRANDS_DIR, fonts=DEFAULT_POSTER_FONTS,
            year="2026", next_year="2027",
            data=StatementData("VIP", 99999, "TopZone", 9876543210,
                               123456789000),
        )
        self.assertIn(">123.456.789.000đ<", big)

    def test_chain_names_map_to_slide_chains(self):
        self.assertEqual(chain_key("Bách Hóa Xanh"), "bachhoaxanh")
        self.assertEqual(chain_key("AVA KIDS"), "avakids")
        self.assertEqual(chain_key(None), "dienmayxanh")
        self.assertEqual(chain_key("Chuỗi lạ"), "dienmayxanh")

    def test_scrapbook_has_seven_taped_tiles_cart_and_logo(self):
        svg = build_scrapbook_svg(
            width=900, height=1600, icons_dir=INTRO_ICONS_DIR,
            fonts=DEFAULT_POSTER_FONTS,
        )
        self.assertEqual(svg.count('class="in tile tile-'), 7)
        self.assertEqual(svg.count('class="left tape"'), 2)
        # 19 x 34 beige dots, 48px apart, rows fading in from the top
        self.assertEqual(svg.count('class="dot-row"'), 34)
        self.assertEqual(svg.count("a3 3 0 1 0 6 0"), 19 * 34)
        # Black + Dancing Script; 7 stores, star, cart and logo
        self.assertEqual(svg.count("data:font/ttf;base64,"), 2)
        self.assertIn("font-family: 'Script'", svg)
        self.assertEqual(svg.count("data:image/png;base64,"), 10)
        for text in (">Sổ lưu niệm<", ">2026 của bạn<", ">Lật trang để xem<",
                     ">những kỷ niệm<"):
            self.assertIn(text, svg)
        self.assertIn("1 both;", svg)

    def test_journey_route_runs_through_the_visited_stations(self):
        reference = ("dienmayxanh", "thegioididong", "topzone", "avakids",
                     "erablue", "ankhang")
        svg = build_journey_svg(
            width=900, height=1600, icons_dir=INTRO_ICONS_DIR,
            fonts=DEFAULT_POSTER_FONTS, order_count=7, chains=reference,
            text=SlideText(year="2030", journey_stats="{orders} lần"),
        )
        self.assertEqual(svg.count('class="in station station-'), 6)
        self.assertNotIn("station-bachhoaxanh", svg)
        # six stations = the reference layout and goal position
        self.assertIn('class="route" points="549.8,501.9', svg)
        self.assertIn('<rect x="496" y="392" width="204"', svg)
        self.assertIn('stroke-dasharray="5 23"', svg)
        self.assertIn('mask="url(#route-reveal)"', svg)
        # the reveal starts at the cart (bottom left) end
        self.assertIn('class="route-mask" points="137.0,1381.0', svg)
        self.assertIn(f'<tspan fill="{"#ffd500"}">2030</tspan>', svg)
        self.assertIn(">7 lần<", svg)
        self.assertIn(">ĐÍCH: RECAP<", svg)
        # stations pop in route order, cart first
        delays = [
            float(re.search(
                rf"station-{key}\".*?\) ([0-9.]+)s 1 both", svg,
            ).group(1))
            for key in ("dienmayxanh", "thegioididong", "topzone",
                        "avakids", "erablue", "ankhang")
        ]
        self.assertEqual(delays, sorted(delays))

        # one chain: one station, a short route, the goal above it
        one = build_journey_svg(
            width=900, height=1600, icons_dir=INTRO_ICONS_DIR,
            fonts=DEFAULT_POSTER_FONTS, order_count=5,
            chains=["thegioididong"],
        )
        self.assertEqual(
            re.findall(r'class="in station station-(\w+)"', one),
            ["thegioididong"],
        )
        self.assertIn('class="route" points="600.0,700.0 300.0,1180.0"', one)
        self.assertIn('<rect x="530" y="586" width="204"', one)
        self.assertIn(">1 điểm dừng · 5 lần ghé<", one)
        self.assertEqual(one.count("store_"), 0)
        self.assertEqual(one.count("data:image/png;base64,"), 4)
        # all seven chains use the extra slot; the goal stays on canvas
        seven = build_journey_svg(
            width=900, height=1600, icons_dir=INTRO_ICONS_DIR,
            fonts=DEFAULT_POSTER_FONTS, order_count=50,
            chains=reference + ("bachhoaxanh",),
        )
        self.assertEqual(seven.count('class="in station station-'), 7)
        # ... with "ĐÍCH" under the last stop, clear of the route
        self.assertIn('<rect x="676" y="723" width="204"', seven)
        for bad in ([], ["khong-co"]):
            with self.assertRaises(ValueError):
                build_journey_svg(
                    width=900, height=1600, icons_dir=INTRO_ICONS_DIR,
                    fonts=DEFAULT_POSTER_FONTS, order_count=1, chains=bad,
                )

    def test_each_number_of_chains_has_its_own_layout(self):
        for count in range(1, 8):
            start, centres, route = journey_layout(count)
            self.assertEqual(len(centres), count)
            self.assertEqual(len(route), count + 1)
            stops = (start,) + centres
            for i, a in enumerate(stops):
                # inside the map, below the subtitle and the goal pill
                self.assertTrue(80 <= a[0] <= 820 and 500 <= a[1] <= 1390)
                for b in stops[i + 1:]:  # stations never overlap
                    self.assertGreater(math.dist(a, b), 2 * 66 + 40)
        svg = build_journey_svg(
            width=900, height=1600, icons_dir=INTRO_ICONS_DIR,
            fonts=DEFAULT_POSTER_FONTS, order_count=1,
            chains=["thegioididong"],
        )
        # the cart stands in front of its start station
        self.assertIn('<circle cx="300" cy="1180"', svg)
        cart_w, cart_h = 240, 240 * 900 / 783
        self.assertIn(
            f'x="{278 - cart_w / 2:.1f}" y="{1244 - cart_h / 2:.1f}" '
            f'width="{cart_w:.1f}"', svg,
        )
        self.assertEqual(sorted(JOURNEY_LAYOUTS), list(range(1, 8)))

    def test_receipt_fits_long_values_and_reveals_the_total_last(self):
        data = StatementData(
            customer_name=("Nguyễn Thị Phương Thảo Hoàng Long Lâm Nguyệt "
                           "Trần Bảo Ngọc Anh"),
            order_count=1024, top_chain="Nhà thuốc An Khang",
            savings=1250000, total_spend=123456789000,
        )
        svg = build_statement_svg(
            width=900, height=1600, icons_dir=INTRO_ICONS_DIR,
            fonts=DEFAULT_POSTER_FONTS, data=data,
        )
        for text in (">SAO KÊ MUA SẮM<", ">của bạn<", ">HÓA ĐƠN NĂM 2026<",
                     ">Kỳ: 01/01/2026 — 31/12/2026<", ">1.024<",
                     ">Nhà thuốc An Khang<", ">1.250.000đ<",
                     ">123.456.789.000đ<", ">MWG 2026 0001<",
                     ">Cảm ơn bạn đã mua sắm cùng MWG<"):
            self.assertIn(text, svg)
        # a name too long for the row is cut with "…" at the minimum size
        self.assertIn("…<", svg)
        self.assertNotIn("Ngọc Anh<", svg)
        # Roboto Mono embedded once as a variable font
        self.assertIn("font-family: 'Mono'", svg)
        self.assertIn("font-weight: 100 700;", svg)
        # "???" leaves before the total arrives
        out = float(re.search(r"st-out [0-9.]+s \S+ ([0-9.]+)s", svg)[1])
        total = float(re.search(r"st-in [0-9.]+s \S+ ([0-9.]+)s", svg)[1])
        self.assertLess(out, total)
        self.assertEqual(format_money(0), "0đ")

    def test_top_chain_pin_shows_brand_and_other_chains_faint(self):
        svg = build_top_chain_svg(
            width=900, height=1600, icons_dir=INTRO_ICONS_DIR,
            brands_dir=BRANDS_DIR, fonts=DEFAULT_POSTER_FONTS,
            chain="topzone", visits=3,
        )
        self.assertEqual(svg.count('class="road '), 3)
        self.assertIn('cx="450" cy="1120" r="140"', svg)
        self.assertIn('class="in pin"', svg)
        self.assertEqual(svg.count('class="in faint faint-'), 5)
        self.assertNotIn("faint-topzone", svg)
        self.assertIn(">3 lần check-in<", svg)
        self.assertIn(">Chuỗi cửa hàng được bạn<", svg)
        self.assertIn(">mua nhiều nhất<", svg)
        with self.assertRaises(ValueError):
            build_top_chain_svg(
                width=900, height=1600, icons_dir=INTRO_ICONS_DIR,
                brands_dir=BRANDS_DIR, fonts=DEFAULT_POSTER_FONTS,
                chain="khong-co", visits=3,
            )

    def test_poster_embeds_fonts_goat_and_logo_once(self):
        poster = build_poster_svg(
            width=720, height=1280, icons_dir=INTRO_ICONS_DIR,
            fonts=DEFAULT_POSTER_FONTS,
        )
        self.assertEqual(poster.count("data:font/ttf;base64,"), 3)
        for weight in (500, 600, 900):
            self.assertIn(f"font-weight: {weight};", poster)
        self.assertEqual(poster.count("data:image/png;base64,"), 2)
        for text in (">MWG / TẾT / 2027<", ">Xuân<", ">Đinh Mùi<", ">20<",
                     ">27<", ">Chúc<", ">mừng<", ">năm<", ">mới<",
                     ">2027<", ">Cảm ơn bạn đã đồng hành<",
                     ">cùng MWG suốt năm 2026.<",
                     ">Cùng MWG đón một năm an<", ">khang, thịnh vượng<"):
            self.assertIn(text, poster)
        self.assertIn('clip-path="url(#red-block)"', poster)
        # entrances hold their first frame; only the sparkle loops
        self.assertIn("1 both;", poster)
        self.assertEqual(poster.count("infinite"), 1)
        custom = build_poster_svg(
            width=720, height=1280, icons_dir=INTRO_ICONS_DIR,
            fonts=DEFAULT_POSTER_FONTS,
            text=PosterText(year="2030", next_year="2031"),
        )
        self.assertIn(">MWG / TẾT / 2031<", custom)
        self.assertIn(">31<", custom)
        self.assertIn("suốt năm 2030.", custom)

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
            True, "Nguyễn Văn A", 24, Decimal("45327150.00"),
            Decimal("500.00"), "Điện Máy Xanh", 12,
            ["Thế Giới Di Động", "Điện Máy Xanh"],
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
        self.assertEqual(stats.visited_chains,
                         ("Thế Giới Di Động", "Điện Máy Xanh"))
        self.assertEqual(stats.customer_name, "Nguyễn Văn A")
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
            False, None, 0, Decimal("0"), Decimal("0"), None, 0, [],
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
