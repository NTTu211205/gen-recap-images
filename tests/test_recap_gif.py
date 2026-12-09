# Verify GET /api/v1/recap/{customerId}/gif and the GIF encoder.

import asyncio
import base64
import io
import tempfile
import unittest
from contextlib import AsyncExitStack
from decimal import Decimal
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from httpx import ASGITransport, AsyncClient
from PIL import Image, ImageChops, ImageDraw

import _env  # noqa: F401  (must run before app/src read Settings)
from app import app
from src.core.paths import INTRO_ICONS_DIR
from src.db.orders_repository import (
    CustomerNotFoundError,
    CustomerOrderStats,
    PostgresOrdersRepository,
)
from src.imaging.gif_render import (
    _SEEK_JS, GifSlide, SvgGifRenderer, _sized_svg_markup, encode_gif,
    plan_chunks,
)
from src.imaging.tet_slides import PosterText
from src.services.intro_recap_service import (
    GIF_SLIDE_SPEED, GifRecapResult, IntroRecapService, NoOrdersInYearError,
)


def _moving_square_frames(count: int, colour: str) -> list[Image.Image]:
    frames = []
    for index in range(count):
        image = Image.new("RGB", (60, 100), (10, 30, 90))
        ImageDraw.Draw(image).rectangle(
            (5 + index * 8, 40, 20 + index * 8, 55), fill=colour,
        )
        frames.append(image)
    return frames


class GifEncoderTests(unittest.TestCase):
    def test_slides_become_one_looping_gif_with_all_frames(self):
        slides = [_moving_square_frames(3, "yellow"),
                  _moving_square_frames(3, "red")]
        data = encode_gif(slides, fps=10)
        with Image.open(io.BytesIO(data)) as gif:
            self.assertEqual(gif.format, "GIF")
            self.assertEqual(gif.n_frames, 6)
            self.assertEqual(gif.info["duration"], 100)
            self.assertEqual(gif.info["loop"], 0)
            for index, expected in enumerate(slides[0] + slides[1]):
                gif.seek(index)
                decoded = gif.convert("RGB")
                # every pixel survives delta encoding with no ghost trails
                self.assertIsNone(
                    ImageChops.difference(decoded, expected).getbbox(),
                )

    def test_frame_delays_keep_exact_total_length(self):
        from src.imaging.gif_render import _frame_durations
        delays = _frame_durations(288, 12)  # 3+8+8+5 s at 12 fps
        self.assertEqual(sum(delays), 24000)
        self.assertEqual(set(delays), {80, 90})
        self.assertEqual(_frame_durations(3, 10), [100, 100, 100])

    def test_chunks_cover_every_frame_once_for_parallel_tabs(self):
        counts = [36, 96, 96, 60]
        chunks = plan_chunks(counts, 4)
        for slide, count in enumerate(counts):
            ranges = [(a, b) for s, a, b in chunks if s == slide]
            covered = [i for a, b in ranges for i in range(a, b)]
            self.assertEqual(covered, list(range(count)))
        self.assertEqual(len(chunks), 6)  # 288 frames / 4 tabs ~ 72 each
        self.assertEqual(plan_chunks(counts, 1),
                         [(0, 0, 36), (1, 0, 96), (2, 0, 96), (3, 0, 60)])
        self.assertEqual(plan_chunks([], 4), [])

    def test_static_pixels_do_not_shimmer_and_moving_leaves_no_trail(self):
        from src.imaging.gif_render import _quantize_slide
        base = Image.new("RGB", (64, 64))
        px = base.load()
        for x in range(64):
            for y in range(64):
                px[x, y] = (10 + x // 2, 24 + y // 2, 70 + (x + y) // 2)
        frames = []
        for step in range(4):
            im = base.copy()
            ImageDraw.Draw(im).rectangle(
                (4, 4 + step * 12, 16, 16 + step * 12), fill=(255, 240, 40),
            )
            frames.append(im)
        quantized = _quantize_slide(frames)
        # static corner keeps exact palette index across frames
        self.assertEqual(
            quantized[0].getpixel((55, 55)), quantized[3].getpixel((55, 55)),
        )
        # decoded GIF restores background cleanly where square passed on step 1
        data = encode_gif([frames], fps=10)
        with Image.open(io.BytesIO(data)) as gif:
            gif.seek(3)
            restored = gif.convert("RGB").getpixel((10, 22))
            self.assertLess(restored[0], 60)
            self.assertGreater(restored[2], 70)

    def test_empty_input_is_rejected(self):
        with self.assertRaises(ValueError):
            encode_gif([[]], fps=12)

    def test_svg_is_resized_for_the_frame(self):
        markup = _sized_svg_markup(
            '<?xml version="1.0"?>\n<svg xmlns="x" viewBox="0 0 720 1280" '
            'width="720" height="1280"><rect width="5" height="5"/></svg>',
            360, 640,
        )
        self.assertNotIn("<?xml", markup)
        self.assertIn('width="360" height="640"', markup)
        self.assertIn('<rect width="5" height="5"/>', markup)


def _png(colour) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (40, 40), colour).save(buffer, format="PNG")
    return buffer.getvalue()


class GifRendererTests(unittest.TestCase):
    def _renderer(self, workers=2):
        renderer = SvgGifRenderer(width=40, height=40, fps=4, workers=workers)
        self.addCleanup(renderer.close)
        return renderer

    def test_reuse_slides_are_captured_once_then_served_from_memory(self):
        renderer = self._renderer()
        captured_svgs = []

        async def fake_capture(slides):
            captured_svgs.append([s.svg for s in slides])
            return [
                [_png((255, 20 * i, 0) if s.svg == "static" else (0, 0, 9 * i))
                 for i in range(renderer._frame_count(s))]
                for s in slides
            ]

        renderer._capture = fake_capture
        slides = [
            GifSlide("static", seconds=1, reuse=True),
            GifSlide("customer", seconds=2),
        ]
        first = renderer.render(slides)
        second = renderer.render(slides)
        self.assertEqual(captured_svgs, [["static", "customer"], ["customer"]])
        self.assertEqual(first, second)  # reused frames give the same GIF
        with Image.open(io.BytesIO(second)) as gif:
            self.assertEqual(gif.n_frames, 12)
            self.assertEqual(gif.convert("RGB").getpixel((5, 5)), (255, 0, 0))
        # prepare() fills the cache without capturing it again
        renderer.prepare(slides)
        self.assertEqual(len(captured_svgs), 2)
        # a different static SVG (changed .env text) is captured afresh
        renderer.render([GifSlide("static-2", seconds=1, reuse=True)])
        self.assertEqual(captured_svgs[-1], ["static-2"])

    def _fake_browser(self, cdp_send):
        page = MagicMock()
        page.set_content = AsyncMock()
        page.evaluate = AsyncMock()
        page.screenshot = AsyncMock(return_value=b"slow-png")
        cdp = MagicMock()
        cdp.send = AsyncMock(side_effect=cdp_send)
        context = MagicMock()
        context.new_page = AsyncMock(return_value=page)
        context.new_cdp_session = AsyncMock(return_value=cdp)
        context.close = AsyncMock()
        browser = MagicMock()
        browser.new_context = AsyncMock(return_value=context)
        return browser, page, cdp

    def _capture_range(self, renderer, browser, frames):
        return asyncio.run_coroutine_threadsafe(
            renderer._capture_range(browser, GifSlide("<svg/>"), 0, frames),
            renderer._loop,
        ).result()

    def test_frames_use_chromium_fast_png_screenshot(self):
        renderer = self._renderer()
        fast_png = base64.b64encode(b"fast-png").decode("ascii")
        browser, page, cdp = self._fake_browser(
            lambda *_: {"data": fast_png},
        )
        self.assertEqual(self._capture_range(renderer, browser, 3),
                         [b"fast-png"] * 3)
        cdp.send.assert_awaited_with(
            "Page.captureScreenshot",
            {"format": "png", "optimizeForSpeed": True},
        )
        page.screenshot.assert_not_awaited()
        # every frame seeks, then waits for a painted frame before the
        # compositor capture (otherwise transform/opacity layers lag)
        seeks = [c for c in page.evaluate.await_args_list
                 if c.args[0] == _SEEK_JS]
        self.assertEqual([c.args[1] for c in seeks],
                         [0.0, 1000 / renderer.fps, 2000 / renderer.fps])
        self.assertEqual(_SEEK_JS.count("requestAnimationFrame"), 2)

    def test_fast_screenshot_failure_falls_back_to_page_screenshot(self):
        renderer = self._renderer()
        browser, page, cdp = self._fake_browser(RuntimeError("unsupported"))
        with self.assertLogs("src.imaging.gif_render", "WARNING"):
            shots = self._capture_range(renderer, browser, 3)
        self.assertEqual(shots, [b"slow-png"] * 3)
        self.assertEqual(cdp.send.await_count, 1)  # not retried per frame
        self.assertEqual(page.screenshot.await_count, 3)

    def test_each_frame_range_gets_its_own_browser(self):
        renderer = self._renderer(workers=2)
        busy, used, overlaps = set(), [], []

        async def fake_browsers():
            return ["chromium-a", "chromium-b"]

        async def fake_range(browser, slide, start, stop):
            if browser in busy:
                overlaps.append(browser)
            busy.add(browser)
            used.append(browser)
            await asyncio.sleep(0.01)
            busy.discard(browser)
            return [b"png"] * (stop - start)

        renderer._ensure_browsers = fake_browsers
        renderer._capture_range = fake_range
        slides = [GifSlide("a", seconds=2), GifSlide("b", seconds=3)]
        shots = asyncio.run_coroutine_threadsafe(
            renderer._capture(slides), renderer._loop,
        ).result()
        self.assertEqual([len(s) for s in shots], [8, 12])
        self.assertEqual(overlaps, [])
        self.assertEqual(set(used), {"chromium-a", "chromium-b"})


class GifServiceTests(unittest.TestCase):
    def _service(self, tmp, repo, renderer, **kwargs):
        return IntroRecapService(
            icons_dir=INTRO_ICONS_DIR,
            output_dir=Path(tmp), orders_repo=repo, gif_renderer=renderer,
            **kwargs,
        )

    def _repo(self, spend="26963000", orders=5):
        repo = MagicMock(spec=PostgresOrdersRepository)
        repo.get_customer_spending.return_value = CustomerOrderStats(
            customer_id=1053047337, order_count=orders,
            total_spend=Decimal(spend), total_discount=Decimal("1000"),
            top_chain_name="Thế Giới Di Động", top_chain_visits=5,
            visited_chains=("Thế Giới Di Động",),
        )
        return repo

    def test_gif_is_cached_per_order_numbers_and_text(self):
        renderer = MagicMock(spec=SvgGifRenderer)
        renderer.render.return_value = b"GIF89a-1"
        with tempfile.TemporaryDirectory() as tmp:
            first = self._service(tmp, self._repo(), renderer)
            a = first.generate_gif("1053047337")
            b = first.generate_gif("1053047337")
            self.assertEqual(renderer.render.call_count, 1)
            self.assertEqual(a.output_path, b.output_path)
            self.assertEqual(b.gif, b"GIF89a-1")
            # another customer with the same numbers -> cached
            self.assertEqual(first.generate_gif("42").output_path,
                             a.output_path)
            self.assertEqual(renderer.render.call_count, 1)
            # the spend is on the receipt (image_3) -> new render
            other = self._service(tmp, self._repo("99000"), renderer)
            self.assertNotEqual(other.generate_gif("42").output_path,
                                a.output_path)
            self.assertEqual(renderer.render.call_count, 2)
            # another order count is on image_2/3 -> new render
            more = self._service(tmp, self._repo(orders=9), renderer)
            self.assertNotEqual(more.generate_gif("42").output_path,
                                a.output_path)
            self.assertEqual(renderer.render.call_count, 3)
            # new .env copy -> different SVG -> new render
            renderer.render.return_value = b"GIF89a-2"
            changed = self._service(
                tmp, self._repo(), renderer,
                poster_text=PosterText(wish="Vạn sự như ý"),
            )
            c = changed.generate_gif("1053047337")
            self.assertEqual(renderer.render.call_count, 4)
            self.assertNotEqual(c.output_path, a.output_path)
            # cache off -> always render
            off = self._service(tmp, self._repo(), renderer, gif_cache=False)
            off.generate_gif("1053047337")
            self.assertEqual(renderer.render.call_count, 5)

    def test_no_orders_in_year_gives_message_and_renders_nothing(self):
        repo = MagicMock(spec=PostgresOrdersRepository)
        repo.get_customer_spending.return_value = CustomerOrderStats(
            customer_id=1053047337, order_count=0,
            total_spend=Decimal("0"), total_discount=Decimal("0"),
        )
        renderer = MagicMock(spec=SvgGifRenderer)
        with tempfile.TemporaryDirectory() as tmp:
            service = self._service(
                tmp, repo, renderer, summary_year="2026",
                no_orders_message="Không có đơn hàng nào trong năm {year}",
            )
            for generate in (service.generate, service.generate_gif):
                with self.assertRaises(NoOrdersInYearError) as caught:
                    generate("1053047337")
                self.assertEqual(caught.exception.customer_id, "1053047337")
                self.assertEqual(caught.exception.message,
                                 "Không có đơn hàng nào trong năm 2026")
            self.assertEqual(list(Path(tmp).iterdir()), [])  # no files
            # the busy lock was released after each early exit
            self.assertTrue(service._capacity.acquire(blocking=False))
        renderer.render.assert_not_called()

    def test_generate_gif_reuses_only_the_static_slides(self):
        repo = self._repo()
        renderer = MagicMock(spec=SvgGifRenderer)
        renderer.render.return_value = b"GIF89a-fake"
        with tempfile.TemporaryDirectory() as tmp:
            service = self._service(tmp, repo, renderer)
            result = service.generate_gif("1053047337")
            self.assertEqual(result.output_path.read_bytes(), b"GIF89a-fake")
        self.assertEqual(result.gif, b"GIF89a-fake")
        slides = renderer.render.call_args.args[0]
        self.assertEqual(len(slides), 5)
        self.assertTrue(all(isinstance(s, GifSlide) for s in slides))
        self.assertEqual(GIF_SLIDE_SPEED, {})
        self.assertEqual([s.speed for s in slides], [1.0] * 5)
        self.assertEqual([s.seconds for s in slides],
                         [3.0, 8.0, 6.0, 8.0, 5.0])
        # image_1 and image_5 are the same for every customer: captured
        # once, then reused; image_2-4 carry the customer's data
        self.assertEqual([s.reuse for s in slides],
                         [True, False, False, False, True])
        self.assertIn('class="dot-row"', slides[0].svg)
        self.assertIn(">1 điểm dừng · 5 lần ghé<", slides[1].svg)
        self.assertIn(">26.963.000đ<", slides[2].svg)
        self.assertIn(">5 lần check-in<", slides[3].svg)
        self.assertIn(">Chúc<", slides[4].svg)
        repo.get_customer_spending.assert_called_once_with(
            "1053047337", year=2026,
        )


class GifSettingsTests(unittest.TestCase):
    def test_slide_seconds_come_from_env(self):
        from src.core.config import Settings
        defaults = Settings(_env_file=None)
        self.assertEqual(defaults.GIF_SIZE, "1080x1920")
        self.assertEqual(defaults.gif_slide_seconds(),
                         (3.0, 8.0, 6.0, 8.0, 5.0))
        custom = Settings(_env_file=None, GIF_SLIDE_SECONDS="2, 4.5,7,4,3")
        self.assertEqual(custom.gif_slide_seconds(),
                         (2.0, 4.5, 7.0, 4.0, 3.0))
        # the 4-value form from before the receipt slide still works
        legacy = Settings(_env_file=None, GIF_SLIDE_SECONDS="3,8,5,5")
        self.assertEqual(legacy.gif_slide_seconds(),
                         (3.0, 8.0, 6.0, 5.0, 5.0))
        with self.assertRaises(ValueError):
            Settings(_env_file=None, GIF_SLIDE_SECONDS="3,6,6")
        with self.assertRaises(ValueError):
            Settings(_env_file=None,
                     GIF_SLIDE_SECONDS="3,6,60,3").gif_slide_seconds()


class GifApiTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        stack = AsyncExitStack()
        self.addAsyncCleanup(stack.aclose)
        self.service = MagicMock(spec=IntroRecapService)
        self.service.generate_gif.return_value = GifRecapResult(
            "1053047337", b"GIF89a-bytes", Path("/tmp/x.gif"),
        )
        stack.enter_context(patch(
            "app.IntroRecapService.from_settings", return_value=self.service,
        ))
        await stack.enter_async_context(app.router.lifespan_context(app))
        self.client = await stack.enter_async_context(AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test",
        ))

    async def test_gif_endpoint_returns_image_bytes(self):
        response = await self.client.get("/api/v1/recap/1053047337/gif")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["content-type"], "image/gif")
        self.assertEqual(response.content, b"GIF89a-bytes")
        self.assertIn('filename="recap_1053047337.gif"',
                      response.headers["content-disposition"])
        self.assertEqual(response.headers["cache-control"], "no-store")
        self.service.generate_gif.assert_called_once_with("1053047337")

    async def test_gif_endpoint_maps_errors_and_documents_gif(self):
        self.service.generate_gif.side_effect = CustomerNotFoundError("x")
        response = await self.client.get("/api/v1/recap/999/gif")
        self.assertEqual(response.status_code, 404)
        bad = await self.client.get("/api/v1/recap/bad%20id/gif")
        self.assertEqual(bad.status_code, 422)
        schema = (await self.client.get("/api/openapi.json")).json()
        operation = schema["paths"]["/api/v1/recap/{customerId}/gif"]["get"]
        self.assertIn("image/gif", operation["responses"]["200"]["content"])


if __name__ == "__main__":
    unittest.main()
