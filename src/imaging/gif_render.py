# Turn the animated SVG slides into one looping GIF: warm headless Chromium
# tabs pause every CSS animation, seek it frame by frame and screenshot it.

import asyncio
import io
import logging
import re
import threading
from collections.abc import Sequence
from concurrent.futures import Executor, ThreadPoolExecutor
from dataclasses import dataclass
from time import perf_counter

from PIL import Image, ImageChops

logger = logging.getLogger(__name__)

# Index 255 of every frame palette is reserved for GIF delta transparency.
_UNCHANGED = 255
_PALETTE_SAMPLES = 6
_IS_NONZERO = [0] + [255] * 255


@dataclass(frozen=True)
class GifSlide:
    svg: str
    speed: float = 1.0  # >1 plays the slide's animation faster
    seconds: float | None = None  # how long the slide shows; None = default


def _sized_svg_markup(svg: str, width: int, height: int) -> str:
    """Drop the XML prolog and set the root <svg> to the GIF frame size."""
    body = svg.split("?>", 1)[1] if svg.lstrip().startswith("<?xml") else svg
    return re.sub(
        r'(<svg\b[^>]*?)\swidth="[^"]*"\s+height="[^"]*"',
        rf'\1 width="{width}" height="{height}"', body, count=1,
    )


def _frame_durations(count: int, fps: int) -> list[int]:
    """GIF delays are whole centiseconds: mix e.g. 80/90 ms so the total
    length stays exact (12 fps would otherwise play 4% fast at 80 ms)."""
    marks = [round(index * 100 / fps) for index in range(count + 1)]
    return [(marks[i + 1] - marks[i]) * 10 for i in range(count)]


def _quantize_slide(
    slide_frames: Sequence[Image.Image],
    executor: Executor | None = None,
) -> list[Image.Image]:
    """One 255-colour FASTOCTREE palette per slide with Floyd-Steinberg
    dithering. Pixels whose source RGB did not change keep their previous
    palette index so Pillow's delta encoder drops them without shimmer."""
    if not slide_frames:
        return []
    rgb_frames = [
        f if f.mode == "RGB" else f.convert("RGB") for f in slide_frames
    ]
    width, height = rgb_frames[0].size
    count = len(rgb_frames)
    samples = min(_PALETTE_SAMPLES, count)
    picks = (
        [0]
        if samples == 1
        else sorted({
            round(i * (count - 1) / (samples - 1))
            for i in range(samples)
        })
    )
    sample = Image.new("RGB", (width, height * len(picks)))
    for row, index in enumerate(picks):
        sample.paste(rgb_frames[index], (0, height * row))
    palette = sample.quantize(colors=255, method=Image.Quantize.FASTOCTREE)
    palette.load()
    raw_pal = list(palette.getpalette()[:765])
    raw_pal.extend([0] * (765 - len(raw_pal)))
    colours = raw_pal + [0, 0, 0]

    def map_frame(rgb: Image.Image) -> Image.Image:
        indexed = rgb.quantize(
            palette=palette, dither=Image.Dither.FLOYDSTEINBERG,
        )
        # Raw palette indices as "L" (convert() would remap colours
        # instead of keeping the index values).
        return Image.frombytes("L", indexed.size, indexed.tobytes())

    mapper = executor.map if executor is not None else map
    indices = list(mapper(map_frame, rgb_frames))

    frames: list[Image.Image] = []
    previous_idx: Image.Image | None = None
    previous_rgb: Image.Image | None = None
    for rgb, current in zip(rgb_frames, indices):
        if previous_idx is None or previous_rgb is None:
            previous_idx = current.copy()
            previous_rgb = rgb.copy()
        else:
            diff_rgb = ImageChops.difference(rgb, previous_rgb)
            r_d, g_d, b_d = diff_rgb.split()
            rg_max = ImageChops.lighter(r_d, g_d)
            rgb_max = ImageChops.lighter(rg_max, b_d)
            changed = rgb_max.point(_IS_NONZERO)
            previous_idx.paste(current, mask=changed)
            previous_rgb.paste(rgb, mask=changed)
        gif_frame = Image.frombytes("P", previous_idx.size,
                                    previous_idx.tobytes())
        gif_frame.putpalette(colours)
        frames.append(gif_frame)
    return frames


def _save_gif(frames: Sequence[Image.Image], fps: int) -> bytes:
    if not frames:
        raise ValueError("No frames to encode")
    buffer = io.BytesIO()
    frames[0].save(
        buffer, format="GIF", save_all=True, append_images=frames[1:],
        duration=_frame_durations(len(frames), fps), loop=0,
        transparency=_UNCHANGED, disposal=1, optimize=True,
    )
    return buffer.getvalue()


def encode_gif(
    slides: Sequence[Sequence[Image.Image]], *, fps: int,
    executor: Executor | None = None,
) -> bytes:
    """Encode frames (grouped per slide) into one looping GIF; frames are
    quantised in parallel per slide when an executor is given."""
    frames = [
        frame
        for slide in slides
        for frame in _quantize_slide(slide, executor=executor)
    ]
    return _save_gif(frames, fps)


def plan_chunks(
    frame_counts: Sequence[int], workers: int,
) -> list[tuple[int, int, int]]:
    """Split every slide into (slide, start, stop) frame ranges so `workers`
    browser tabs can capture in parallel with roughly equal work."""
    total = sum(frame_counts)
    if total <= 0:
        return []
    target = max(1, -(-total // max(1, workers)))  # ceil(total / workers)
    chunks = []
    for slide, count in enumerate(frame_counts):
        parts = max(1, -(-count // target))  # ceil: no tab gets 2x work
        step = -(-count // parts)
        chunks += [
            (slide, start, min(count, start + step))
            for start in range(0, count, step)
        ]
    return chunks


class SvgGifRenderer:
    """Warm headless Chromium driven from one private asyncio loop thread.

    Frames are captured in parallel by up to `workers` tabs (each tab owns a
    contiguous frame range of one slide), decoded in a thread pool, then
    encoded by `encode_gif`.
    """

    def __init__(
        self, *, width: int, height: int, fps: int,
        seconds_per_slide: float = 3.0, workers: int = 4,
    ) -> None:
        self.width = width
        self.height = height
        self.fps = fps
        self.seconds_per_slide = seconds_per_slide
        self.workers = max(1, workers)
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(
            target=self._loop.run_forever, name="gif-chromium", daemon=True,
        )
        self._thread.start()
        self._decoder = ThreadPoolExecutor(
            max_workers=self.workers, thread_name_prefix="gif-decode",
        )
        self._playwright = None
        self._browser = None
        self._browser_lock: asyncio.Lock | None = None

    async def _ensure_browser(self):
        if self._browser_lock is None:
            self._browser_lock = asyncio.Lock()
        async with self._browser_lock:
            if self._browser is None or not self._browser.is_connected():
                from playwright.async_api import async_playwright

                if self._playwright is None:
                    self._playwright = await async_playwright().start()
                self._browser = await self._playwright.chromium.launch(
                    headless=True,
                    args=["--no-sandbox", "--disable-dev-shm-usage",
                          "--disable-gpu"],
                )
            return self._browser

    def warm_up(self) -> None:
        """Start Chromium in the background so the first GIF is faster."""
        future = asyncio.run_coroutine_threadsafe(
            self._ensure_browser(), self._loop,
        )
        future.add_done_callback(
            lambda f: f.exception() and logger.warning(
                "Chromium warm-up failed: %s", f.exception(),
            ),
        )

    def _frame_count(self, slide: GifSlide) -> int:
        seconds = slide.seconds or self.seconds_per_slide
        return max(1, round(self.fps * seconds))

    async def _capture_range(
        self, browser, slide: GifSlide, start: int, stop: int,
    ) -> list[bytes]:
        context = await browser.new_context(
            viewport={"width": self.width, "height": self.height},
            device_scale_factor=1,
        )
        try:
            page = await context.new_page()
            markup = _sized_svg_markup(slide.svg, self.width, self.height)
            await page.set_content(
                "<html><body style='margin:0;overflow:hidden'>"
                f"{markup}</body></html>",
                wait_until="load",
            )
            await page.evaluate("document.fonts.ready")
            await page.evaluate(
                "document.getAnimations().forEach(a => a.pause())",
            )
            shots = []
            for index in range(start, stop):
                await page.evaluate(
                    "(t) => document.getAnimations()"
                    ".forEach(a => { a.currentTime = t; })",
                    index * 1000 / self.fps * slide.speed,
                )
                shots.append(await page.screenshot(type="png"))
            return shots
        finally:
            await context.close()

    async def _capture(self, slides: Sequence[GifSlide]) -> list[list[bytes]]:
        browser = await self._ensure_browser()
        counts = [self._frame_count(slide) for slide in slides]
        chunks = plan_chunks(counts, self.workers)
        gate = asyncio.Semaphore(self.workers)

        async def run(slide_index: int, start: int, stop: int):
            async with gate:
                return await self._capture_range(
                    browser, slides[slide_index], start, stop,
                )

        parts = await asyncio.gather(*(run(*chunk) for chunk in chunks))
        per_slide: list[list[bytes]] = [[] for _ in slides]
        for (slide_index, _, _), shots in zip(chunks, parts):
            per_slide[slide_index].extend(shots)  # chunks are in order
        return per_slide

    @staticmethod
    def _decode(png: bytes) -> Image.Image:
        with Image.open(io.BytesIO(png)) as image:
            return image.convert("RGB")

    def render(self, slides: Sequence[GifSlide]) -> bytes:
        started = perf_counter()
        shots = asyncio.run_coroutine_threadsafe(
            self._capture(slides), self._loop,
        ).result()
        captured = perf_counter()
        total = sum(len(s) for s in shots)
        gif_frames: list[Image.Image] = []
        for slide_shots in shots:
            rgb_frames = list(self._decoder.map(self._decode, slide_shots))
            slide_shots.clear()
            gif_frames.extend(
                _quantize_slide(rgb_frames, executor=self._decoder),
            )
            del rgb_frames
        gif = _save_gif(gif_frames, self.fps)
        logger.info(
            "GIF %sx%s: %s frames captured in %.2fs, encoded in %.2fs",
            self.width, self.height, total,
            captured - started, perf_counter() - captured,
        )
        return gif

    def close(self) -> None:
        async def shutdown() -> None:
            if self._browser is not None:
                try:
                    await self._browser.close()
                finally:
                    self._browser = None
            if self._playwright is not None:
                try:
                    await self._playwright.stop()
                finally:
                    self._playwright = None

        try:
            asyncio.run_coroutine_threadsafe(
                shutdown(), self._loop,
            ).result(timeout=10)
        except Exception:
            logger.warning("Failed to stop Chromium cleanly", exc_info=True)
        finally:
            self._loop.call_soon_threadsafe(self._loop.stop)
            self._thread.join(timeout=5)
            self._decoder.shutdown(wait=False)
