#!/usr/bin/env python3
"""Write the cat-keyboard entry image to the output directory.

Orange tabby sprawled on a keyboard, paw on Enter, other paw raised in
denial, keycaps stuck in its fur, gibberish and a sent-envelope icon
on the monitor behind.
"""

import os
import struct
import sys
from pathlib import Path

MAX_BYTES = 1_048_576  # 1 MiB gate
MAX_DIM = 1024


def jpeg_dimensions(data: bytes) -> tuple[int, int]:
    if len(data) < 4 or data[:2] != b"\xff\xd8":
        raise ValueError("entry.jpg is not a JPEG file")
    if data[-2:] != b"\xff\xd9":
        raise ValueError("entry.jpg is truncated: no end-of-image marker")
    i = 2
    while i + 9 < len(data):
        if data[i] != 0xFF:
            raise ValueError("corrupt JPEG marker stream")
        marker = data[i + 1]
        while marker == 0xFF:  # padding bytes before a marker are legal
            i += 1
            if i + 1 >= len(data):
                raise ValueError("truncated JPEG marker stream")
            marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):  # start of frame
            height, width = struct.unpack(">HH", data[i + 5 : i + 9])
            if width == 0 or height == 0:
                raise ValueError("entry.jpg declares a zero dimension")
            return width, height
        if marker == 0xD9 or marker == 0xDA:
            break
        if 0xD0 <= marker <= 0xD7 or marker == 0x01:
            i += 2  # standalone markers carry no length field
            continue
        length = struct.unpack(">H", data[i + 2 : i + 4])[0]
        if length < 2 or i + 2 + length > len(data):
            raise ValueError("corrupt JPEG segment length")
        i += 2 + length
    raise ValueError("no JPEG start-of-frame found")


def main() -> int:
    here = Path(__file__).resolve().parent
    data = (here / "entry.jpg").read_bytes()
    if len(data) > MAX_BYTES:
        raise ValueError(f"entry.jpg is {len(data)} bytes, over the 1 MiB gate")
    width, height = jpeg_dimensions(data)
    if width > MAX_DIM or height > MAX_DIM:
        raise ValueError(f"entry.jpg is {width}x{height}, over the 1024 gate")
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "entry.png").write_bytes(data)
    print(f"wrote {out_dir / 'entry.png'} ({width}x{height}, {len(data)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
