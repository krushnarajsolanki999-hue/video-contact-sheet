"""Generate a timestamped PNG contact sheet from a local video."""

import argparse
import io
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


class VideoError(Exception):
    """The input video could not be processed."""


def format_timestamp(seconds):
    """Format elapsed seconds as MM:SS, allowing minutes greater than 59."""
    minutes, seconds = divmod(int(seconds), 60)
    return f"{minutes:02d}:{seconds:02d}"


def sample_times(duration, count):
    """Sample the start of each of count equal intervals, before EOF."""
    if not math.isfinite(duration) or duration <= 0 or count <= 0:
        raise ValueError("Duration and frame count must be positive.")
    return [duration * (index / count) for index in range(count)]


def check_tools():
    missing = [name for name in ("ffmpeg", "ffprobe") if shutil.which(name) is None]
    if missing:
        raise VideoError(f"Missing {', '.join(missing)}. Install FFmpeg and add its bin directory to PATH.")


def run_command(args):
    result = subprocess.run(args, capture_output=True, check=False)
    if result.returncode:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise VideoError(f"{args[0]} could not read the video. {detail}")
    return result.stdout


def video_duration(video):
    output = run_command([
        "ffprobe", "-v", "error", "-select_streams", "V:0",
        "-show_entries", "stream=duration:format=duration",
        "-of", "json", str(video),
    ])
    metadata = json.loads(output)
    if not metadata.get("streams"):
        raise VideoError("Input does not contain a video stream.")

    stream = metadata["streams"][0]
    for value in (stream.get("duration"), metadata.get("format", {}).get("duration")):
        try:
            duration = float(value)
        except (TypeError, ValueError):
            continue
        if math.isfinite(duration) and duration > 0:
            return duration
    raise VideoError("Could not determine a positive video duration.")


def extract_frame(video, timestamp, max_width):
    """Seek to a sample position and decode one square-pixel PNG frame."""
    seek = ["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{timestamp:.9f}"]
    scale = (
        f"scale=w='max(1,min({max_width},round(iw*sar)))':"
        "h='max(1,round(ow/dar))',setsar=1"
    )
    output = [
        "-i", str(video), "-map", "0:V:0", "-vf", scale,
        "-frames:v", "1", "-c:v", "png", "-f", "image2pipe", "pipe:1",
    ]
    data = run_command(seek + output)
    if not data:
        # A short or low-frame-rate video may have no frame after this seek.
        data = run_command(seek + ["-noaccurate_seek"] + output)
    if not data:
        raise VideoError(f"No frame could be decoded near {format_timestamp(timestamp)}.")
    with Image.open(io.BytesIO(data)) as frame:
        return frame.convert("RGB")


def validate_grid(cols, rows, width):
    if cols <= 0 or rows <= 0:
        raise ValueError("Columns and rows must be positive integers.")
    if width < cols * 48:
        raise ValueError("Width must allow at least 48 pixels per column for timestamps.")


def build_sheet(frames, timestamps, cols=4, rows=2, width=1280):
    """Compose row-major thumbnails with centered timestamp labels."""
    validate_grid(cols, rows, width)
    if len(timestamps) != cols * rows:
        raise ValueError("Timestamp count must equal columns times rows.")

    frames = iter(frames)
    first = next(frames, None)
    if first is None:
        raise ValueError("No frames to compose.")

    cell_width = width // cols
    frame_height = max(1, round(cell_width * first.height / first.width))
    font_size = max(10, min(24, cell_width // 12))
    font = ImageFont.load_default(size=font_size)
    label_height = font_size + 10
    cell_height = frame_height + label_height
    sheet = Image.new("RGB", (width, rows * cell_height), "#101216")
    draw = ImageDraw.Draw(sheet)

    frame = first
    for index, timestamp in enumerate(timestamps):
        if frame is None:
            raise ValueError("Frame count must equal columns times rows.")
        row, col = divmod(index, cols)
        left = col * width // cols
        right = (col + 1) * width // cols
        top = row * cell_height
        thumbnail = ImageOps.contain(frame, (right - left, frame_height))
        sheet.paste(thumbnail, (
            left + (right - left - thumbnail.width) // 2,
            top + (frame_height - thumbnail.height) // 2,
        ))
        draw.text(
            ((left + right) // 2, top + frame_height + label_height // 2),
            format_timestamp(timestamp), font=font, fill="white", anchor="mm",
        )
        frame = next(frames, None)
    if frame is not None:
        raise ValueError("Frame count must equal columns times rows.")
    return sheet


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path, help="Input video file")
    parser.add_argument("--cols", type=int, default=4, help="Columns (default: 4)")
    parser.add_argument("--rows", type=int, default=2, help="Rows (default: 2)")
    parser.add_argument("--width", type=int, default=1280, help="PNG width in pixels (default: 1280)")
    parser.add_argument("--out", type=Path, help="Output PNG (default: <video>_sheet.png)")
    args = parser.parse_args(argv)

    video = args.video.resolve()
    output = args.out or args.video.with_name(f"{args.video.stem}_sheet.png")
    try:
        validate_grid(args.cols, args.rows, args.width)
        check_tools()
        if not video.is_file():
            raise VideoError(f"Input video file does not exist: {video}")
        if output.resolve() == video:
            raise VideoError("Output path must be different from the input video.")
        timestamps = sample_times(video_duration(video), args.cols * args.rows)
        frames = (extract_frame(video, timestamp, args.width // args.cols) for timestamp in timestamps)
        sheet = build_sheet(frames, timestamps, args.cols, args.rows, args.width)
        sheet.save(output, format="PNG")
    except (VideoError, OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(f"Saved {output} ({sheet.width}x{sheet.height}, {len(timestamps)} frames)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
