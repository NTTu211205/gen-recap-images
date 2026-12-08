# Encode captured PNG frames into H.264 MP4 with ffmpeg: one segment per
# slide, then a lossless join (no re-encode) into the final video.

import subprocess
import tempfile
from collections.abc import Sequence
from functools import lru_cache
from pathlib import Path

X264_PRESETS = (
    "ultrafast", "superfast", "veryfast", "faster", "fast",
    "medium", "slow", "slower", "veryslow",
)
_TIMEOUT_S = 300


@lru_cache(maxsize=1)
def ffmpeg_exe() -> str:
    """Static ffmpeg shipped by imageio-ffmpeg (FFMPEG_BINARY overrides)."""
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def _run(args: list[str], stdin: bytes | None = None) -> None:
    result = subprocess.run(
        [ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y", *args],
        input=stdin if stdin is not None else b"",
        capture_output=True, timeout=_TIMEOUT_S, check=False,
    )
    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", "replace").strip()[-500:]
        raise RuntimeError(f"ffmpeg failed ({result.returncode}): {detail}")


def encode_segment(
    pngs: Sequence[bytes], *, fps: int, crf: int, preset: str,
) -> bytes:
    """PNG frames -> one H.264 MP4 segment (yuv420p, BT.709 tagged so
    players show the same colours as the PNG frames)."""
    if not pngs:
        raise ValueError("No frames to encode")
    with tempfile.TemporaryDirectory(prefix="recap-seg-") as tmp:
        out = Path(tmp) / "segment.mp4"
        _run([
            "-f", "image2pipe", "-framerate", str(fps), "-c:v", "png",
            "-i", "-",
            "-vf", "scale=out_color_matrix=bt709:out_range=tv,"
                   "format=yuv420p,setparams=color_primaries=bt709:"
                   "color_trc=bt709:colorspace=bt709:range=tv",
            "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
            "-tune", "animation", "-r", str(fps),
            "-colorspace", "bt709", "-color_primaries", "bt709",
            "-color_trc", "bt709", "-color_range", "tv",
            "-an", str(out),
        ], stdin=b"".join(pngs))
        return out.read_bytes()


def concat_segments(segments: Sequence[bytes]) -> bytes:
    """Join segments encoded with identical settings, without re-encoding;
    `faststart` puts the index first so playback starts while loading."""
    if not segments:
        raise ValueError("No segments to join")
    with tempfile.TemporaryDirectory(prefix="recap-mp4-") as tmp:
        folder = Path(tmp)
        lines = []
        for index, data in enumerate(segments):
            path = folder / f"part{index}.mp4"
            path.write_bytes(data)
            lines.append(f"file '{path.name}'")
        playlist = folder / "list.txt"
        playlist.write_text("\n".join(lines) + "\n", encoding="utf-8")
        out = folder / "recap.mp4"
        _run([
            "-f", "concat", "-safe", "0", "-i", str(playlist),
            "-c", "copy", "-movflags", "+faststart", str(out),
        ])
        return out.read_bytes()
