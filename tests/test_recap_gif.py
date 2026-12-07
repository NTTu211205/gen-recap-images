# Verify GET /api/v1/recap/{customerId}/gif and the GIF encoder.

import io
import tempfile
import unittest
from contextlib import AsyncExitStack
from decimal import Decimal
from pathlib import Path
from unittest.mock import MagicMock, patch

from httpx import ASGITransport, AsyncClient
from PIL import Image, ImageChops, ImageDraw

import _env  # noqa: F401  (must run before app/src read Settings)
from app import app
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
    PostgresOrdersRepository,
)
from src.imaging.gif_render import (
    GifSlide, SvgGifRenderer, _sized_svg_markup, encode_gif, plan_chunks,
)
from src.services.intro_recap_service import (
    GIF_SLIDE_SPEED, GifRecapResult, IntroRecapService,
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


class GifServiceTests(unittest.TestCase):
    def _service(self, tmp, repo, renderer, **kwargs):
        return IntroRecapService(
            background_path=INTRO_BACKGROUND_PATH,
            icons_dir=INTRO_ICONS_DIR, brands_dir=BRANDS_DIR,
            title_font_path=DANCING_SCRIPT_BOLD_PATH,
            subtitle_font_path=DANCING_SCRIPT_SEMIBOLD_PATH,
            output_dir=Path(tmp), orders_repo=repo, gif_renderer=renderer,
            **kwargs,
        )

    def _repo(self, spend="26963000"):
        repo = MagicMock(spec=PostgresOrdersRepository)
        repo.get_customer_spending.return_value = CustomerOrderStats(
            customer_id=1053047337, order_count=5,
            total_spend=Decimal(spend), total_discount=Decimal("1000"),
            top_chain_name="Thế Giới Di Động", top_chain_visits=5,
        )
        return repo

    def test_repeat_call_is_served_from_cache_until_data_changes(self):
        renderer = MagicMock(spec=SvgGifRenderer)
        renderer.render.return_value = b"GIF89a-1"
        with tempfile.TemporaryDirectory() as tmp:
            first = self._service(tmp, self._repo(), renderer)
            a = first.generate_gif("1053047337")
            b = first.generate_gif("1053047337")
            self.assertEqual(renderer.render.call_count, 1)
            self.assertEqual(a.output_path, b.output_path)
            self.assertEqual(b.gif, b"GIF89a-1")
            # new DB numbers -> different SVG -> new render
            renderer.render.return_value = b"GIF89a-2"
            changed = self._service(tmp, self._repo("99000"), renderer)
            c = changed.generate_gif("1053047337")
            self.assertEqual(renderer.render.call_count, 2)
            self.assertNotEqual(c.output_path, a.output_path)
            # cache off -> always render
            off = self._service(tmp, self._repo(), renderer, gif_cache=False)
            off.generate_gif("1053047337")
            self.assertEqual(renderer.render.call_count, 3)

    def test_generate_gif_sends_four_slides_and_speeds_up_outro(self):
        repo = MagicMock(spec=PostgresOrdersRepository)
        repo.get_customer_spending.return_value = CustomerOrderStats(
            customer_id=1053047337, order_count=5,
            total_spend=Decimal("26963000"), total_discount=Decimal("1000"),
            top_chain_name="Thế Giới Di Động", top_chain_visits=5,
        )
        renderer = MagicMock(spec=SvgGifRenderer)
        renderer.render.return_value = b"GIF89a-fake"
        with tempfile.TemporaryDirectory() as tmp:
            service = IntroRecapService(
                background_path=INTRO_BACKGROUND_PATH,
                icons_dir=INTRO_ICONS_DIR, brands_dir=BRANDS_DIR,
                title_font_path=DANCING_SCRIPT_BOLD_PATH,
                subtitle_font_path=DANCING_SCRIPT_SEMIBOLD_PATH,
                output_dir=Path(tmp), orders_repo=repo,
                gif_renderer=renderer,
            )
            result = service.generate_gif("1053047337")
            self.assertEqual(result.output_path.read_bytes(), b"GIF89a-fake")
        self.assertEqual(result.gif, b"GIF89a-fake")
        slides = renderer.render.call_args.args[0]
        self.assertEqual(len(slides), 4)
        self.assertTrue(all(isinstance(s, GifSlide) for s in slides))
        self.assertEqual([s.speed for s in slides],
                         [1.0, 1.0, 1.0, GIF_SLIDE_SPEED["image_4"]])
        self.assertEqual([s.seconds for s in slides], [3.0, 8.0, 8.0, 5.0])
        self.assertIn("26.963.000", slides[1].svg)
        self.assertIn("mega-done", slides[3].svg)  # black-box fix present
        repo.get_customer_spending.assert_called_once_with(
            "1053047337", year=2026,
        )


class GifSettingsTests(unittest.TestCase):
    def test_slide_seconds_come_from_env(self):
        from src.core.config import Settings
        defaults = Settings(_env_file=None)
        self.assertEqual(defaults.GIF_SIZE, "1080x1920")
        self.assertEqual(defaults.gif_slide_seconds(), (3.0, 8.0, 8.0, 5.0))
        custom = Settings(_env_file=None, GIF_SLIDE_SECONDS="2, 4.5,4,3")
        self.assertEqual(custom.gif_slide_seconds(), (2.0, 4.5, 4.0, 3.0))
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
