# Verify GET /api/v1/recap/{customerId}: 5 SVG slides, DB metrics, errors.

import asyncio
import base64
import re
from datetime import datetime
from decimal import Decimal
import tempfile
import unittest
from contextlib import AsyncExitStack
from pathlib import Path
from threading import Event
from unittest.mock import MagicMock, patch
from xml.etree import ElementTree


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
from src.imaging.infographic_slides import (
    CHAINS,
    SlideText,
    SpendingData,
    build_cover_svg,
    build_network_svg,
    build_outro_svg,
    build_spending_svg,
    build_top_chain_svg,
    format_money,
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
    def test_from_settings_reads_slide_copy_from_env(self):
        cfg = Settings(
            _env_file=None,
            INTRO_IMAGE_SIZE="720x1280",
            SUMMARY_YEAR="2026",
            NO_ORDERS_MESSAGE="Năm {year} bạn chưa mua gì",
            OUTRO_YEAR="2028",
            OUTRO_TITLE="Năm mới vui vẻ",
            OUTRO_WISH="An khang thịnh vượng",
            COVER_TITLE="Nhìn lại / năm {year}",
            COVER_RIBBON="ĐI THÔI",
            ORDERS_SUBTITLE="đơn năm {year}",
            NETWORK_UNIT="hệ thống",
            TOP_CHAIN_ORDERS="{orders} lượt",
            POSTGRES_HOST="db.internal",
            POSTGRES_PORT=5432,
            POSTGRES_DB="recap_db",
            POSTGRES_USER="recap_user",
            POSTGRES_PASSWORD="secret-value",
        )
        svc = IntroRecapService.from_settings(cfg)
        self.assertEqual(svc.no_orders_message, "Năm {year} bạn chưa mua gì")
        static = dict(svc._build_static_svgs())
        outro = static["image_5"]
        for text in (">Năm mới vui vẻ<", ">2028<", ">An khang thịnh vượng<"):
            self.assertIn(text, outro)
        self.assertIn('width="720" height="1280"', outro)
        cover = static["image_1"]
        for text in (">Nhìn lại<", ">năm 2026<", ">ĐI THÔI<", ">2026<"):
            self.assertIn(text, cover)
        self.assertEqual(svc.slide_text.orders_subtitle, "đơn năm {year}")
        self.assertEqual(svc.slide_text.network_unit, "hệ thống")
        self.assertEqual(svc.slide_text.top_chain_orders, "{orders} lượt")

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

    def test_generate_puts_customer_numbers_on_slides_2_to_4(self):
        orders_repo = MagicMock(spec=PostgresOrdersRepository)
        orders_repo.get_customer_spending.return_value = CustomerOrderStats(
            customer_id=1053047337,
            order_count=1024,
            total_spend=Decimal("45327150.00"),
            total_discount=Decimal("500.40"),
            top_chain_name="Thế Giới Di Động",
            top_chain_visits=12,
            visited_chains=("Bách Hóa Xanh", "Thế Giới Di Động",
                            "Chuỗi lạ", "Điện Máy Xanh"),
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
        cover, spending, network, top_chain, outro = texts
        self.assertIn(">Cùng MWG<", cover)
        # orders, savings (rounded to whole đồng) and total spend
        for value in (">Bạn đã chốt<", ">1.024<", ">giao dịch năm 2026<",
                      ">TIẾT KIỆM<", ">500đ<", ">TỔNG CHI TIÊU<",
                      ">45.327.150đ<"):
            self.assertIn(value, spending)
        # the chains bought at light up (the unknown one counts as Điện
        # máy XANH and is not repeated); the other 3 stay grey
        self.assertEqual(
            sorted(re.findall(r'class="in station lit-(\w+)"', network)),
            ["bachhoaxanh", "dienmayxanh", "thegioididong"],
        )
        self.assertEqual(network.count('class="in station dim-'), 3)
        self.assertIn(">3/6<", network)
        # the top chain: name and its orders
        self.assertIn(">Thế Giới Di Động<", top_chain)
        self.assertIn(">12 đơn hàng<", top_chain)
        self.assertIn(">Chúc mừng năm mới<", outro)
        self.assertNotIn("45.327.150", network + top_chain)

    def test_every_slide_is_well_formed_xml_for_img_tags(self):
        # <img src="data:image/svg+xml..."> parses SVG as strict XML: one
        # error (e.g. a repeated attribute) and the browser shows nothing.
        common = dict(width=720, height=1280, icons_dir=INTRO_ICONS_DIR,
                      fonts=DEFAULT_POSTER_FONTS)
        svgs = [
            build_cover_svg(**common),
            build_spending_svg(**common, data=SpendingData(5, 1000, 2000)),
            build_outro_svg(**common),
        ]
        for visited in ((), ("topzone",), CHAINS):
            svgs.append(build_network_svg(
                **common, brands_dir=BRANDS_DIR, visited=visited,
            ))
        for chain in CHAINS:
            svgs.append(build_top_chain_svg(
                **common, brands_dir=BRANDS_DIR, chain=chain,
                chain_label="A & B <C>", orders=7,
            ))
        for svg in svgs:
            ElementTree.fromstring(svg.encode("utf-8"))

    def test_chain_names_map_to_slide_chains(self):
        self.assertEqual(chain_key("Bách Hóa Xanh"), "bachhoaxanh")
        self.assertEqual(chain_key("AVA KIDS"), "avakids")
        self.assertEqual(chain_key(None), "dienmayxanh")
        self.assertEqual(chain_key("Chuỗi lạ"), "dienmayxanh")

    def test_cover_has_title_year_timeline_and_start_button(self):
        svg = build_cover_svg(
            width=900, height=1600, icons_dir=INTRO_ICONS_DIR,
            fonts=DEFAULT_POSTER_FONTS, text=SlideText(year="2030"),
        )
        for text in (">Cùng MWG<", ">nhìn lại<", ">2030<", ">BẮT ĐẦU NÀO<",
                     ">Recap 2030<"):
            self.assertIn(text, svg)
        # no illustration bitmaps: the MWG logo is the one image
        self.assertEqual(svg.count("data:image/png;base64,"), 1)
        # graph paper, a 12-month timeline growing in, the date range
        self.assertIn('fill="url(#grid)"', svg)
        self.assertEqual(svg.count("ig-bar"), 12 + 1)  # bars + keyframes
        for month in (">T1<", ">T12<", ">01.01 — 31.12.2030<"):
            self.assertIn(month, svg)
        # progress footer: slide 1 of 5
        self.assertIn(">01 / 05<", svg)
        # SemiBold + Black, entrances hold their end frame, loops repeat
        self.assertEqual(svg.count("data:font/ttf;base64,"), 2)
        self.assertIn("1 both;", svg)
        self.assertIn("infinite both;", svg)

    def test_spending_fits_long_amounts(self):
        svg = build_spending_svg(
            width=900, height=1600, icons_dir=INTRO_ICONS_DIR,
            fonts=DEFAULT_POSTER_FONTS,
            data=SpendingData(1234567, 1250000, 123456789000),
        )
        for text in (">1.234.567<", ">1.250.000đ<", ">123.456.789.000đ<"):
            self.assertIn(text, svg)
        size = float(re.search(
            r'font-size="([0-9.]+)" font-weight="900" fill="#1d4ed8"', svg,
        )[1])
        self.assertLessEqual(size, 220)
        self.assertEqual(format_money(0), "0đ")
        # stacked bar shares: savings / (total spend + savings)
        shares = build_spending_svg(
            width=900, height=1600, icons_dir=INTRO_ICONS_DIR,
            fonts=DEFAULT_POSTER_FONTS, data=SpendingData(5, 1000, 3000),
        )
        self.assertIn(">75%<", shares)
        self.assertIn(">25%<", shares)
        self.assertIn(">8,0%<", build_spending_svg(
            width=900, height=1600, icons_dir=INTRO_ICONS_DIR,
            fonts=DEFAULT_POSTER_FONTS,
            data=SpendingData(27, 7390000, 85080000),
        ))
        empty = build_spending_svg(
            width=900, height=1600, icons_dir=INTRO_ICONS_DIR,
            fonts=DEFAULT_POSTER_FONTS, data=SpendingData(0, 0, 0),
        )
        self.assertEqual(empty.count(">0%<"), 2)

    def test_network_lights_only_the_visited_chains(self):
        common = dict(width=900, height=1600, icons_dir=INTRO_ICONS_DIR,
                      brands_dir=BRANDS_DIR, fonts=DEFAULT_POSTER_FONTS)
        for visited in ((), ("ankhang",), CHAINS):
            svg = build_network_svg(**common, visited=visited)
            self.assertEqual(svg.count('class="in station lit-'),
                             len(visited))
            self.assertEqual(svg.count('class="in station dim-'),
                             6 - len(visited))
            self.assertIn(f">{len(visited)}/6<", svg)
            # a blue outlined, checked tile per visited chain, a dashed
            # one per other; the meter fills one segment per visit
            self.assertEqual(svg.count('r="22" fill="#1d4ed8"'),
                             len(visited))
            self.assertEqual(svg.count('stroke-dasharray="8 7"'),
                             6 - len(visited))
            self.assertEqual(svg.count('height="16" rx="8" fill="#1d4ed8"'),
                             len(visited))
        self.assertIn(">chuỗi MWG<", svg)
        empty = build_network_svg(
            **common, visited=["topzone"],
            text=SlideText(network_unit="", network_footer=""),
        )
        self.assertNotIn("chuỗi", empty)
        with self.assertRaises(ValueError):
            build_network_svg(**common, visited=["khong-co"])

    def test_top_chain_shows_logo_name_and_orders(self):
        svg = build_top_chain_svg(
            width=900, height=1600, icons_dir=INTRO_ICONS_DIR,
            brands_dir=BRANDS_DIR, fonts=DEFAULT_POSTER_FONTS,
            chain="topzone", chain_label="TopZone", orders=1234,
        )
        self.assertIn(">TopZone<", svg)
        self.assertIn(">1.234 đơn hàng<", svg)
        self.assertIn(">Chuỗi cửa hàng được bạn<", svg)
        self.assertIn(">mua nhiều nhất<", svg)
        # podium: #1 column plus two runner-up columns growing up
        self.assertEqual(svg.count('class="bottom"'), 3)
        self.assertIn(">#1<", svg)
        # header logo + brand logo
        self.assertEqual(svg.count("data:image/png;base64,"), 2)
        with self.assertRaises(ValueError):
            build_top_chain_svg(
                width=900, height=1600, icons_dir=INTRO_ICONS_DIR,
                brands_dir=BRANDS_DIR, fonts=DEFAULT_POSTER_FONTS,
                chain="khong-co", chain_label="?", orders=3,
            )

    def test_outro_greets_the_new_year(self):
        svg = build_outro_svg(
            width=720, height=1280, icons_dir=INTRO_ICONS_DIR,
            fonts=DEFAULT_POSTER_FONTS,
            text=SlideText(next_year="2031"),
        )
        for text in (">Chúc mừng năm mới<", ">2031<",
                     ">Cùng MWG đón một năm an khang, thịnh vượng<"):
            self.assertIn(text, svg)
        # rising bar chart with a drawn trend line; only the two MWG logos
        self.assertEqual(svg.count('class="bottom"'), 7)
        self.assertIn("rc-draw", svg)
        self.assertEqual(svg.count("data:image/png;base64,"), 2)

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
        ):
            fname, _ = resolve_brand_asset(raw_chain)
            self.assertEqual(fname, expected_file)
        # EraBlue is no longer an MWG chain in the recap
        self.assertEqual(CHAINS, ("dienmayxanh", "thegioididong",
                                  "bachhoaxanh", "topzone", "avakids",
                                  "ankhang"))
        self.assertEqual(chain_key("EraBlue"), "dienmayxanh")

        with self.assertRaises(ValueError):
            PostgresOrdersRepository("   ")

        repo = PostgresOrdersRepository("postgresql://u:p@localhost:5432/db")
        with self.assertRaises(CustomerNotFoundError):
            repo.get_customer_spending("not-a-number")

        cursor = MagicMock()
        cursor.fetchone.return_value = (
            True, 24, Decimal("45327150.00"),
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
        self.assertNotIn("full_name", cursor.execute.call_args.args[0])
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
            False, 0, Decimal("0"), Decimal("0"), None, 0, [],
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
