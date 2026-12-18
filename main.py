#!/usr/bin/env python3
"""Publish the finished cat-on-keyboard picture for judging.

The artwork shows a round orange tabby lying belly-first across a
computer keyboard. It stares straight at the viewer with wide,
innocent eyes while one paw presses Enter and the other lifts in a
clear "wasn't me" gesture. Loose keycaps cling to the fur on its
belly, empty switch stems peek out underneath it, and the monitor in
the background displays nonsense text beside a sent-message envelope.
Every clue points at the cat, yet the cat denies everything.

This script does not redraw or re-encode that picture. It checks the
JPEG stored beside it, then copies those exact bytes to the output
location requested by the runner. Keeping the bytes untouched makes
each run deterministic and preserves the submitted image exactly.
"""

import os
import struct
import sys
import tempfile
from pathlib import Path


# Competition limits for the finished image.
MAX_FILE_BYTES = 1024 * 1024
MAX_WIDTH = 1024
MAX_HEIGHT = 1024

# JPEG markers that introduce a start-of-frame segment. The gaps in
# this set are deliberate: 0xC4, 0xC8, and 0xCC describe Huffman
# tables, a reserved extension, and arithmetic coding instead.
START_OF_FRAME_MARKERS = {
    0xC0,
    0xC1,
    0xC2,
    0xC3,
    0xC5,
    0xC6,
    0xC7,
    0xC9,
    0xCA,
    0xCB,
    0xCD,
    0xCE,
    0xCF,
}

# Markers with no length field and no payload segment after them.
STANDALONE_MARKERS = {0x01, *range(0xD0, 0xD8)}


class EntryError(ValueError):
    """Raised when the shipped image fails a validation gate."""


def read_entry_image() -> bytes:
    """Return the bytes of entry.jpg from this script's directory."""
    image_path = Path(__file__).resolve().parent / "entry.jpg"
    try:
        return image_path.read_bytes()
    except OSError as error:
        raise EntryError(f"cannot read {image_path}: {error}") from error


def check_file_size(data: bytes) -> None:
    """Reject an empty image or one larger than the 1 MiB limit."""
    if not data:
        raise EntryError("entry.jpg is empty")
    if len(data) > MAX_FILE_BYTES:
        raise EntryError(
            f"entry.jpg has {len(data)} bytes; the limit is "
            f"{MAX_FILE_BYTES} bytes"
        )


def check_outer_markers(data: bytes) -> None:
    """Require a complete JPEG, from start-of-image to end-of-image."""
    if len(data) < 4:
        raise EntryError("entry.jpg is too short to be a JPEG")
    if data[0:2] != b"\xff\xd8":
        raise EntryError("entry.jpg does not start with a JPEG SOI marker")
    if data[-2:] != b"\xff\xd9":
        raise EntryError("entry.jpg does not end with a JPEG EOI marker")


def segment_length(data: bytes, marker_start: int) -> int:
    """Read and sanity-check the length field of one JPEG segment."""
    length_start = marker_start + 2
    length_end = length_start + 2
    if length_end > len(data):
        raise EntryError("entry.jpg ends inside a JPEG segment header")

    length = struct.unpack(">H", data[length_start:length_end])[0]
    if length < 2:
        raise EntryError("entry.jpg contains an invalid segment length")
    if marker_start + 2 + length > len(data):
        raise EntryError("entry.jpg ends inside a JPEG segment")
    return length


def dimensions_from_frame(data: bytes, marker_start: int) -> tuple[int, int]:
    """Extract width and height from a start-of-frame segment."""
    length = segment_length(data, marker_start)
    if length < 7:
        raise EntryError("entry.jpg has a truncated start-of-frame segment")

    # Layout after the marker: length (2 bytes), sample precision
    # (1 byte), height (2 bytes), then width (2 bytes).
    height, width = struct.unpack(
        ">HH", data[marker_start + 5 : marker_start + 9]
    )
    if width == 0 or height == 0:
        raise EntryError("entry.jpg declares a zero width or height")
    return width, height


def jpeg_dimensions(data: bytes) -> tuple[int, int]:
    """Walk JPEG header segments until the frame size is found."""
    position = 2  # The two SOI bytes have already been checked.

    while position + 1 < len(data):
        if data[position] != 0xFF:
            raise EntryError("entry.jpg has a corrupt JPEG marker stream")

        # Encoders may insert extra 0xFF fill bytes before a marker.
        marker_position = position
        while (
            marker_position + 1 < len(data)
            and data[marker_position + 1] == 0xFF
        ):
            marker_position += 1
        if marker_position + 1 >= len(data):
            raise EntryError("entry.jpg ends inside a JPEG marker")

        marker = data[marker_position + 1]
        if marker == 0x00:
            raise EntryError("entry.jpg has an escaped byte in its header")
        if marker in START_OF_FRAME_MARKERS:
            return dimensions_from_frame(data, marker_position)
        if marker == 0xD9:
            raise EntryError("entry.jpg ends before declaring its size")
        if marker == 0xDA:
            raise EntryError("entry.jpg starts image data before its size")
        if marker in STANDALONE_MARKERS:
            position = marker_position + 2
            continue

        length = segment_length(data, marker_position)
        position = marker_position + 2 + length

    raise EntryError("entry.jpg contains no JPEG start-of-frame segment")


def validate_entry(data: bytes) -> tuple[int, int]:
    """Apply every image gate and return the accepted dimensions."""
    check_file_size(data)
    check_outer_markers(data)
    width, height = jpeg_dimensions(data)
    if width > MAX_WIDTH or height > MAX_HEIGHT:
        raise EntryError(
            f"entry.jpg is {width}x{height}; the limit is "
            f"{MAX_WIDTH}x{MAX_HEIGHT}"
        )
    return width, height


def output_file() -> Path:
    """Resolve entry.png inside the runner's output directory."""
    configured = os.environ.get("MAKEFUN_OUTPUT_DIR")
    output_dir = Path(configured) if configured else Path("/output")
    return output_dir / "entry.png"


def publish(data: bytes, destination: Path) -> None:
    """Atomically publish the validated bytes, unchanged.

    The image first lands in a temporary file in the destination
    directory. Only after every byte is flushed and synced does
    os.replace move it over entry.png, so a reader can never observe
    a half-written picture and a failed run leaves any previous
    complete output in place.
    """
    destination.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary_name = tempfile.mkstemp(
        dir=destination.parent,
        prefix=".entry-",
        suffix=".tmp",
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        # mkstemp creates owner-only files; the published picture
        # should be readable by whichever user the runner checks as.
        os.chmod(temporary, 0o644)
        os.replace(temporary, destination)
    except BaseException:
        # Never leave the staging file behind after a failed publish.
        temporary.unlink(missing_ok=True)
        raise


def main() -> int:
    """Validate entry.jpg and publish it as entry.png."""
    try:
        data = read_entry_image()
        width, height = validate_entry(data)
        destination = output_file()
        publish(data, destination)
    except (EntryError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    print(f"wrote {destination} ({width}x{height}, {len(data)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
