#!/usr/bin/env python3
"""Convert one 1024x576 PNG image to a size-limited WebP file."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any

from PIL import Image, UnidentifiedImageError


CANVAS = (1024, 576)
DEFAULT_MAX_BYTES = 200 * 1024
DEFAULT_QUALITY = 95
MIN_QUALITY = 40
QUALITY_STEP = 5


class ExportError(RuntimeError):
    """A user-facing WebP export error."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_canvas(value: str) -> tuple[int, int]:
    try:
        width_raw, height_raw = value.lower().split("x", 1)
        width = int(width_raw)
        height = int(height_raw)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("canvas must be formatted as WIDTHxHEIGHT") from exc
    if width <= 0 or height <= 0:
        raise argparse.ArgumentTypeError("canvas dimensions must be positive")
    return width, height


def save_webp_under_limit(
    image: Image.Image,
    output_path: Path,
    quality: int,
    max_bytes: int,
) -> int:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(
        prefix=f".{output_path.name}.",
        suffix=".webp",
        dir=output_path.parent,
    )
    os.close(fd)
    try:
        for candidate_quality in range(quality, MIN_QUALITY - 1, -QUALITY_STEP):
            image.convert("RGB").save(
                temporary,
                "WEBP",
                quality=candidate_quality,
                method=6,
            )
            if Path(temporary).stat().st_size <= max_bytes:
                os.replace(temporary, output_path)
                return candidate_quality
        last_size = Path(temporary).stat().st_size
        raise ExportError(
            f"target exceeds max bytes at quality {MIN_QUALITY}: "
            f"{last_size} > {max_bytes}"
        )
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def export_webp(
    input_path: Path,
    output_path: Path,
    *,
    canvas: tuple[int, int],
    quality: int,
    max_bytes: int,
) -> dict[str, Any]:
    source = input_path.resolve()
    target = output_path.resolve()
    if not source.is_file():
        raise ExportError(f"input file is missing: {source}")
    if source.suffix.lower() != ".png":
        raise ExportError(f"input must be a .png file: {source}")
    if target.suffix.lower() != ".webp":
        raise ExportError(f"output must be a .webp file: {target}")

    try:
        with Image.open(source) as image:
            source_format = image.format
            source_size = image.size
            if source_format != "PNG":
                raise ExportError(f"input file is not PNG data: {source_format}")
            if source_size != canvas:
                raise ExportError(
                    f"input dimensions must be {canvas[0]}x{canvas[1]}: "
                    f"{source_size[0]}x{source_size[1]}"
                )
            used_quality = save_webp_under_limit(
                image,
                target,
                quality=quality,
                max_bytes=max_bytes,
            )
    except UnidentifiedImageError as exc:
        raise ExportError(f"input is not a readable image: {source}") from exc

    try:
        with Image.open(target) as verify:
            target_format = verify.format
            target_size = verify.size
    except UnidentifiedImageError as exc:
        raise ExportError(f"output is not a readable image: {target}") from exc

    if target_format != "WEBP":
        raise ExportError(f"output is not WEBP data: {target_format}")
    if target_size != canvas:
        raise ExportError(
            f"output dimensions must be {canvas[0]}x{canvas[1]}: "
            f"{target_size[0]}x{target_size[1]}"
        )
    target_bytes = target.stat().st_size
    if target_bytes > max_bytes:
        raise ExportError(f"output exceeds max bytes: {target_bytes} > {max_bytes}")

    return {
        "status": "PASS",
        "input": str(source),
        "output": str(target),
        "format": "WEBP",
        "dimensions": [target_size[0], target_size[1]],
        "bytes": target_bytes,
        "max_bytes": max_bytes,
        "quality": used_quality,
        "source_sha256": sha256_file(source),
        "target_sha256": sha256_file(target),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Convert one 1024x576 PNG image to WebP under a byte limit."
    )
    parser.add_argument("--input", required=True, type=Path, help="Source PNG path.")
    parser.add_argument("--output", required=True, type=Path, help="Target WebP path.")
    parser.add_argument(
        "--max-bytes",
        type=int,
        default=DEFAULT_MAX_BYTES,
        help=f"Maximum output size in bytes. Default: {DEFAULT_MAX_BYTES}.",
    )
    parser.add_argument(
        "--quality",
        type=int,
        default=DEFAULT_QUALITY,
        help=f"Starting WebP quality. Default: {DEFAULT_QUALITY}.",
    )
    parser.add_argument(
        "--canvas",
        type=parse_canvas,
        default=CANVAS,
        help="Required image dimensions. Default: 1024x576.",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.max_bytes <= 0:
        parser.error("--max-bytes must be positive")
    if not MIN_QUALITY <= args.quality <= 100:
        parser.error(f"--quality must be {MIN_QUALITY}-100")

    try:
        result = export_webp(
            args.input,
            args.output,
            canvas=args.canvas,
            quality=args.quality,
            max_bytes=args.max_bytes,
        )
    except ExportError as exc:
        print(
            json.dumps(
                {"status": "FAIL", "error": str(exc)},
                ensure_ascii=False,
            )
        )
        return 1

    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
