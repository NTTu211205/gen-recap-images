# Turn the animated SVG slides into one looping GIF or one MP4: a pool of
# warm headless Chromium processes pause every CSS animation, seek it frame
# by frame and screenshot it.

import asyncio
import base64
import hashlib
import io
import logging
import re
import threading
from collections import OrderedDict
from collections.abc import Sequence
from concurrent.futures import Executor, ThreadPoolExecutor
from dataclasses import dataclass
from time import perf_counter

from PIL import Image, ImageChops

from src.imaging.video_encode import concat_segments, encode_segment

logger = logging.getLogger(__name__)

# Index 255 of every frame palette is reserved for GIF delta transparency.
_UNCHANGED = 255
_PALETTE_SAMPLES = 6
_IS_NONZERO = [0] + [255] * 255
# Quantised frames / encoded MP4 segments kept for `reuse` slides;
# .env-only slides need ~2 entries each.
_STATIC_CACHE_LIMIT = 4
_CHROMIUM_ARGS = ["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"]


@dataclass(frozen=True)
class GifSlide:
    svg: str
    speed: float = 1.0  # >1 plays the slide's animation faster
    seconds: float | None = None  # how long the slide shows; None = default
    # Same for every customer (text from .env only): keep its quantised
    # frames in memory and skip capturing it on later renders.
    reuse: bool = False


def _sized_svg_markup(svg: str, width: int, height: int) -> str:
    """Drop the XML prolog and set the root <svg> to the GIF frame size."""
    body = svg.split("?>", 1)[1] if svg.lstrip().startswith("<?xml") else svg
    return re.sub(
        r'(<svg\b[^>]*?)\swidth="[^"]*"\s+height="[^"]*"',
        rf'\1 width="{width}" height="{height}"', body, count=1,
    )


async def _fast_png_screenshot(cdp) -> bytes:
    """Viewport PNG straight from Chromium with its fast encoder.

    Same rasterised pixels as page.screenshot (PNG is lossless either way);
    `optimizeForSpeed` only lowers the PNG compression effort, which was
    ~80% of the per-frame cost at 1080x1920 (736 -> 150 ms per frame).
    """
    result = await cdp.send(
        "Page.captureScreenshot",
        {"format": "png", "optimizeForSpeed": True},
    )
    return base64.b64decode(result["data"])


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
    """Pool of warm headless Chromium processes driven from one private
    asyncio loop thread.

    Tabs inside one Chromium share its single software rasteriser, so they
    barely capture in parallel; each of the `workers` frame ranges therefore
    runs in its own browser process. Frames are decoded and quantised in a
    thread pool, then encoded into one GIF. Slides marked `reuse` keep their
    quantised frames in memory, so later renders only capture the rest.
    """

    def __init__(
        self, *, width: int, height: int, fps: int,
        seconds_per_slide: float = 3.0, workers: int = 4,
        video_fps: int | None = None, video_crf: int = 20,
        video_preset: str = "veryfast",
    ) -> None:
        self.width = width
        self.height = height
        self.fps = fps
        self.video_fps = video_fps or fps
        self.video_crf = video_crf
        self.video_preset = video_preset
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
        self._browsers: list = []
        self._browser_lock: asyncio.Lock | None = None
        self._static_frames: OrderedDict[str, list[Image.Image]] = (
            OrderedDict()
        )
        self._static_segments: OrderedDict[str, bytes] = OrderedDict()
        self._static_lock = threading.Lock()

    async def _ensure_browsers(self) -> list:
        """Return `workers` connected browsers, relaunching any that died."""
        if self._browser_lock is None:
            self._browser_lock = asyncio.Lock()
        async with self._browser_lock:
            if self._playwright is None:
                from playwright.async_api import async_playwright

                self._playwright = await async_playwright().start()
            alive = [b for b in self._browsers if b.is_connected()]
            missing = self.workers - len(alive)
            if missing > 0:
                launched = await asyncio.gather(*(
                    self._playwright.chromium.launch(
                        headless=True, args=_CHROMIUM_ARGS,
                    )
                    for _ in range(missing)
                ))
                alive.extend(launched)
            self._browsers = alive
            return list(alive)

    def warm_up(self) -> None:
        """Start the Chromium pool in the background so the first GIF is
        faster."""
        future = asyncio.run_coroutine_threadsafe(
            self._ensure_browsers(), self._loop,
        )
        future.add_done_callback(
            lambda f: f.exception() and logger.warning(
                "Chromium warm-up failed: %s", f.exception(),
            ),
        )

    def _frame_count(self, slide: GifSlide, fps: int | None = None) -> int:
        seconds = slide.seconds or self.seconds_per_slide
        return max(1, round((fps or self.fps) * seconds))

    async def _capture_range(
        self, browser, slide: GifSlide, start: int, stop: int,
        fps: int | None = None,
    ) -> list[bytes]:
        fps = fps or self.fps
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
            cdp = await context.new_cdp_session(page)
            fast = True
            shots = []
            for index in range(start, stop):
                await page.evaluate(
                    "(t) => document.getAnimations()"
                    ".forEach(a => { a.currentTime = t; })",
                    index * 1000 / fps * slide.speed,
                )
                if fast:
                    try:
                        shots.append(await _fast_png_screenshot(cdp))
                        continue
                    except Exception as error:
                        fast = False
                        logger.warning(
                            "Fast screenshot unavailable (%s); "
                            "falling back to page.screenshot",
                            type(error).__name__,
                        )
                shots.append(await page.screenshot(type="png"))
            return shots
        finally:
            await context.close()

    async def _capture(
        self, slides: Sequence[GifSlide], fps: int | None = None,
    ) -> list[list[bytes]]:
        browsers = await self._ensure_browsers()
        counts = [self._frame_count(slide, fps) for slide in slides]
        chunks = plan_chunks(counts, len(browsers))
        # Each chunk borrows a whole browser, so no two ranges of this
        # render share one rasteriser.
        pool: asyncio.Queue = asyncio.Queue()
        for browser in browsers:
            pool.put_nowait(browser)

        async def run(slide_index: int, start: int, stop: int):
            browser = await pool.get()
            try:
                return await self._capture_range(
                    browser, slides[slide_index], start, stop, fps,
                )
            finally:
                pool.put_nowait(browser)

        parts = await asyncio.gather(*(run(*chunk) for chunk in chunks))
        per_slide: list[list[bytes]] = [[] for _ in slides]
        for (slide_index, _, _), shots in zip(chunks, parts):
            per_slide[slide_index].extend(shots)  # chunks are in order
        return per_slide

    @staticmethod
    def _decode(png: bytes) -> Image.Image:
        with Image.open(io.BytesIO(png)) as image:
            return image.convert("RGB")

    def _static_key(self, slide: GifSlide, fps: int | None = None) -> str:
        fps = fps or self.fps
        digest = hashlib.sha256(slide.svg.encode("utf-8")).hexdigest()
        return (
            f"{self.width}x{self.height}@{fps}"
            f":{slide.speed}:{self._frame_count(slide, fps)}:{digest}"
        )

    def _cached_static(self, slide: GifSlide) -> list[Image.Image] | None:
        if not slide.reuse:
            return None
        key = self._static_key(slide)
        with self._static_lock:
            frames = self._static_frames.get(key)
            if frames is not None:
                self._static_frames.move_to_end(key)
            return frames

    def _store_static(
        self, slide: GifSlide, frames: list[Image.Image],
    ) -> None:
        with self._static_lock:
            self._static_frames[self._static_key(slide)] = frames
            while len(self._static_frames) > _STATIC_CACHE_LIMIT:
                self._static_frames.popitem(last=False)

    def _video_key(self, slide: GifSlide) -> str:
        return (
            f"{self._static_key(slide, self.video_fps)}"
            f":crf{self.video_crf}:{self.video_preset}"
        )

    def _cached_segment(self, slide: GifSlide) -> bytes | None:
        if not slide.reuse:
            return None
        key = self._video_key(slide)
        with self._static_lock:
            segment = self._static_segments.get(key)
            if segment is not None:
                self._static_segments.move_to_end(key)
            return segment

    def _store_segment(self, slide: GifSlide, segment: bytes) -> None:
        with self._static_lock:
            self._static_segments[self._video_key(slide)] = segment
            while len(self._static_segments) > _STATIC_CACHE_LIMIT:
                self._static_segments.popitem(last=False)

    def _encode_segment(self, pngs: list[bytes]) -> bytes:
        return encode_segment(
            pngs, fps=self.video_fps, crf=self.video_crf,
            preset=self.video_preset,
        )

    def _video_segments(
        self, slides: Sequence[GifSlide],
    ) -> tuple[list[bytes], int, int]:
        """One H.264 segment per slide: reused from memory where possible,
        otherwise captured at `video_fps` and encoded (slides in parallel).
        Returns (segments, captured frames, reused segments)."""
        segments: list[bytes | None] = [
            self._cached_segment(slide) for slide in slides
        ]
        todo = [i for i, cached in enumerate(segments) if cached is None]
        shots = (
            asyncio.run_coroutine_threadsafe(
                self._capture([slides[i] for i in todo], self.video_fps),
                self._loop,
            ).result()
            if todo else []
        )
        captured = sum(len(s) for s in shots)
        encoded = list(self._decoder.map(self._encode_segment, shots))
        del shots
        for index, segment in zip(todo, encoded):
            if slides[index].reuse:
                self._store_segment(slides[index], segment)
            segments[index] = segment
        return (
            [s for s in segments if s is not None],
            captured, len(slides) - len(todo),
        )

    def prepare_video(self, slides: Sequence[GifSlide]) -> None:
        """Encode and keep the `reuse` slides' MP4 segments now."""
        started = perf_counter()
        _, captured, _ = self._video_segments(
            [slide for slide in slides if slide.reuse],
        )
        if captured:
            logger.info(
                "MP4 %sx%s: %s static frames prepared in %.2fs",
                self.width, self.height, captured, perf_counter() - started,
            )

    def render_video(self, slides: Sequence[GifSlide]) -> bytes:
        """All slides back to back in one H.264 MP4 (no audio)."""
        started = perf_counter()
        segments, captured, reused = self._video_segments(slides)
        prepared = perf_counter()
        video = concat_segments(segments)
        logger.info(
            "MP4 %sx%s@%s: %s frames captured+encoded, %s slides reused "
            "in %.2fs (%s browsers), joined in %.2fs",
            self.width, self.height, self.video_fps, captured, reused,
            prepared - started, self.workers, perf_counter() - prepared,
        )
        return video

    def _slide_frames(
        self, slides: Sequence[GifSlide],
    ) -> tuple[list[list[Image.Image]], int, int]:
        """Quantised frames per slide: reused from memory where possible,
        otherwise captured. Returns (frames, captured, reused) counts."""
        frames: list[list[Image.Image] | None] = [
            self._cached_static(slide) for slide in slides
        ]
        todo = [i for i, cached in enumerate(frames) if cached is None]
        shots = (
            asyncio.run_coroutine_threadsafe(
                self._capture([slides[i] for i in todo]), self._loop,
            ).result()
            if todo else []
        )
        captured = sum(len(s) for s in shots)
        for index, slide_shots in zip(todo, shots):
            rgb_frames = list(self._decoder.map(self._decode, slide_shots))
            slide_shots.clear()
            quantised = _quantize_slide(rgb_frames, executor=self._decoder)
            del rgb_frames
            if slides[index].reuse:
                self._store_static(slides[index], quantised)
            frames[index] = quantised
        reused = sum(
            len(f) for i, f in enumerate(frames) if i not in todo and f
        )
        return [f or [] for f in frames], captured, reused

    def prepare(self, slides: Sequence[GifSlide]) -> None:
        """Capture and keep the `reuse` slides now (e.g. at startup)."""
        started = perf_counter()
        _, captured, _ = self._slide_frames(
            [slide for slide in slides if slide.reuse],
        )
        if captured:
            logger.info(
                "GIF %sx%s: %s static frames prepared in %.2fs",
                self.width, self.height, captured, perf_counter() - started,
            )

    def render(self, slides: Sequence[GifSlide]) -> bytes:
        started = perf_counter()
        per_slide, captured, reused = self._slide_frames(slides)
        prepared = perf_counter()
        gif = _save_gif(
            [frame for frames in per_slide for frame in frames], self.fps,
        )
        logger.info(
            "GIF %sx%s: %s frames captured + %s reused in %.2fs "
            "(%s browsers), encoded in %.2fs",
            self.width, self.height, captured, reused,
            prepared - started, self.workers, perf_counter() - prepared,
        )
        return gif

    def close(self) -> None:
        async def shutdown() -> None:
            browsers, self._browsers = self._browsers, []
            results = await asyncio.gather(
                *(browser.close() for browser in browsers),
                return_exceptions=True,
            )
            if self._playwright is not None:
                try:
                    await self._playwright.stop()
                finally:
                    self._playwright = None
            for result in results:
                if isinstance(result, Exception):
                    raise result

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
