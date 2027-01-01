"""Read-only, design-neutral diagnostics for tileable 8-bit textures."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

MAX_PIXELS = 16_777_216
MODES = {"L": 1, "LA": 2, "RGB": 3, "RGBA": 4}


def inspect_pixels(data: bytes, width: int, height: int, mode: str) -> dict:
    """Compare wrap-boundary differences with adjacent interior texel differences.

    Values are encoded 8-bit channel values, not linear light or perceptual Delta E.
    Equal borders are not required; a seamless texture can have natural gradients.
    """
    if mode not in MODES:
        raise ValueError("expected 8-bit L, LA, RGB or RGBA pixels")
    if type(width) is not int or type(height) is not int or min(width, height) < 2:
        raise ValueError("width and height must be integers >= 2")
    if width * height > MAX_PIXELS:
        raise ValueError("texture exceeds pixel budget")
    channels = MODES[mode]
    if not isinstance(data, bytes) or len(data) != width * height * channels:
        raise ValueError("incorrect packed pixel buffer")
    stride = width * channels

    def axis(horizontal):
        if horizontal:
            inner_pairs = (width - 1) * height
            seam_pairs = height
            offset = channels
            starts = (y * stride + x * channels for y in range(height)
                      for x in range(width - 1))
            edges = ((y * stride, y * stride + stride - channels)
                     for y in range(height))
        else:
            inner_pairs = width * (height - 1)
            seam_pairs = width
            offset = stride
            starts = (i for i in range(0, (height - 1) * stride, channels))
            edges = ((x * channels, (height - 1) * stride + x * channels)
                     for x in range(width))
        inner = [0] * channels
        boundary = [0] * channels
        maximum = [0] * channels
        for a in starts:
            for c in range(channels):
                d = data[a+c] - data[a+offset+c]
                inner[c] += d*d
        for a, b in edges:
            for c in range(channels):
                d = abs(data[a+c] - data[b+c])
                boundary[c] += d*d
                maximum[c] = max(maximum[c], d)
        detail = {}
        for c, name in enumerate(mode):
            i = math.sqrt(inner[c] / inner_pairs)
            s = math.sqrt(boundary[c] / seam_pairs)
            detail[name] = {
                "interior_rms": i,
                "wrap_rms": s,
                "wrap_max": maximum[c],
                "wrap_to_interior_rms": s / i if i else None,
            }
        i = math.sqrt(sum(inner) / (inner_pairs * channels))
        s = math.sqrt(sum(boundary) / (seam_pairs * channels))
        return {"interior_pairs": inner_pairs, "wrap_pairs": seam_pairs,
                "interior_rms": i, "wrap_rms": s,
                "wrap_to_interior_rms": s / i if i else None,
                "channels": detail}

    return {"width": width, "height": height, "mode": mode,
            "pixel_sha256": hashlib.sha256(data).hexdigest(),
            "metric": "encoded_uint8_adjacent_texel_difference",
            "horizontal": axis(True), "vertical": axis(False)}


def inspect_file(path: Path) -> dict:
    """Decode a single conventional 8-bit PNG; optional dependency Pillow."""
    try:
        from PIL import Image
    except ImportError as error:
        raise RuntimeError("PNG input requires Pillow; use inspect_pixels for stdlib-only input") from error
    # Check declared PNG depth/type before Pillow can silently reduce 16-bit RGB.
    with path.open("rb") as stream:
        header = stream.read(29)
        if (len(header) != 29 or header[:8] != b"\x89PNG\r\n\x1a\n"
                or header[8:16] != b"\x00\x00\x00\x0dIHDR"):
            raise ValueError("expected PNG")
        if header[24] != 8 or header[25] not in (0, 2, 4, 6):
            raise ValueError("expected 8-bit grayscale, RGB, LA or RGBA PNG")
        stream.seek(0)
        with Image.open(stream, formats=["PNG"]) as image:
            if image.width * image.height > MAX_PIXELS:
                raise ValueError("texture exceeds pixel budget")
            if image.mode not in MODES or getattr(image, "n_frames", 1) != 1:
                raise ValueError("expected a single 8-bit image, no animation or palette")
            if "transparency" in image.info:
                raise ValueError("PNG tRNS is unsupported; use explicit alpha instead")
            return inspect_pixels(image.tobytes(), image.width, image.height, image.mode)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("texture", type=Path)
    args = parser.parse_args(argv)
    try:
        result = inspect_file(args.texture)
    except (ValueError, RuntimeError, OSError) as error:
        parser.exit(2, f"texture quality: {error}\n")
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
