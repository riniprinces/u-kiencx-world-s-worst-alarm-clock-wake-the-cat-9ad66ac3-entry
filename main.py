#!/usr/bin/env python3
"""Wake-the-cat entry: hand the finished picture to the grader.

What the picture shows
----------------------
Morning light, one very smug orange cat asleep on its back with ear
plugs in and a drool bubble forming, one paw parked on an oversized red
snooze button. At its feet the little red alarm clock that was supposed
to wake it sits dizzy and sweating, tongue out, surrounded by everything
it already tried: trumpet, megaphone, feather, spilled water bucket,
confetti cannon and cymbals. Nothing worked. The cat wins.

What this program does
----------------------
The artwork ships in this repository as ``entry.png`` next to this file.
Running the program validates that file (PNG signature, IHDR dimensions
of exactly 1024x1024, size within the 1 MiB gate) and then writes an
identical copy to ``/output/entry.png`` for the judge. Only the Python
standard library is used, and no network access is needed.
"""

from __future__ import annotations

import os
import struct
import sys
from pathlib import Path

# Gate limits from the bounty rules.
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MAX_BYTES = 1_048_576  # 1 MiB

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
# After the 8-byte signature, the first chunk is IHDR: a 4-byte length,
# the literal chunk type b"IHDR", then width and height as big-endian
# 32-bit integers at byte offsets 16 and 20.
IHDR_TYPE_OFFSET = 12
WIDTH_OFFSET = 16
HEIGHT_OFFSET = 20
HEADER_BYTES = 24


class EntryError(RuntimeError):
    """Raised when the bundled picture cannot be delivered."""


def bundled_picture() -> Path:
    """Locate entry.png beside this program, wherever it is run from."""
    return Path(__file__).resolve().parent / "entry.png"


def read_picture(path: Path) -> bytes:
    """Read the whole picture, turning OS errors into clear messages."""
    try:
        return path.read_bytes()
    except FileNotFoundError:
        raise EntryError(f"bundled picture not found: {path}") from None
    except OSError as exc:
        raise EntryError(f"cannot read {path}: {exc}") from None


def check_picture(data: bytes) -> tuple[int, int]:
    """Validate signature, dimensions and size; return (width, height)."""
    if len(data) > MAX_BYTES:
        raise EntryError(
            f"picture is {len(data)} bytes, over the {MAX_BYTES}-byte gate"
        )
    if len(data) < HEADER_BYTES or not data.startswith(PNG_SIGNATURE):
        raise EntryError("entry.png does not start with a PNG signature")
    if data[IHDR_TYPE_OFFSET : IHDR_TYPE_OFFSET + 4] != b"IHDR":
        raise EntryError("entry.png has no IHDR chunk where one belongs")
    width = struct.unpack(">I", data[WIDTH_OFFSET : WIDTH_OFFSET + 4])[0]
    height = struct.unpack(">I", data[HEIGHT_OFFSET : HEIGHT_OFFSET + 4])[0]
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        raise EntryError(
            f"picture is {width}x{height}, expected "
            f"{EXPECTED_WIDTH}x{EXPECTED_HEIGHT}"
        )
    return width, height


def deliver(data: bytes, destination: Path) -> None:
    """Write the picture atomically so the grader never sees a half file."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    staging = destination.with_name(destination.name + ".tmp")
    staging.write_bytes(data)
    os.replace(staging, destination)


def main(argv: list[str]) -> int:
    destination = Path(argv[1]) if len(argv) > 1 else Path("/output/entry.png")
    try:
        data = read_picture(bundled_picture())
        width, height = check_picture(data)
        deliver(data, destination)
    except EntryError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"error: cannot write {destination}: {exc}", file=sys.stderr)
        return 1
    print(f"delivered {destination}: {width}x{height} PNG, {len(data)} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
