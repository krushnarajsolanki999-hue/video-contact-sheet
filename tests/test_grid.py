import pytest
from PIL import Image

from contact_sheet import build_sheet, format_timestamp, sample_times, validate_grid


@pytest.mark.parametrize("seconds, expected", [
    (0, "00:00"), (9.99, "00:09"), (60, "01:00"),
    (125.5, "02:05"), (3600, "60:00"),
])
def test_format_timestamp(seconds, expected):
    assert format_timestamp(seconds) == expected


def test_sample_times():
    assert sample_times(16, 8) == [0, 2, 4, 6, 8, 10, 12, 14]
    assert sample_times(2.5, 1) == [0]
    samples = sample_times(0.5, 8)
    assert samples == pytest.approx([i * 0.0625 for i in range(8)])
    assert samples[-1] < 0.5


@pytest.mark.parametrize("duration, count", [(0, 8), (-1, 8), (float("nan"), 8), (1, 0)])
def test_invalid_samples(duration, count):
    with pytest.raises(ValueError):
        sample_times(duration, count)


def test_default_grid_layout():
    colors = [(i * 30, 50, 80) for i in range(8)]
    frames = [Image.new("RGB", (160, 90), color) for color in colors]
    sheet = build_sheet(frames, sample_times(60, 8))

    assert sheet.size == (1280, 428)
    for index, color in enumerate(colors):
        row, col = divmod(index, 4)
        assert sheet.getpixel((col * 320 + 160, row * 214 + 90)) == color
    # Timestamp footer contains light text.
    assert sheet.crop((0, 180, 320, 214)).getchannel("R").getextrema()[1] > 200


def test_custom_grid_layout_and_aspect_ratio():
    frames = [Image.new("RGB", (90, 160), "red"), Image.new("RGB", (160, 90), "blue")]
    sheet = build_sheet(frames, [0, 1], cols=2, rows=1, width=201)
    assert sheet.width == 201
    assert sheet.getpixel((10, 50)) == (255, 0, 0)
    assert sheet.getpixel((150, 88)) == (0, 0, 255)
    assert sheet.getpixel((150, 5)) == (16, 18, 22)


@pytest.mark.parametrize("cols, rows, width", [(0, 2, 1280), (4, -1, 1280), (4, 2, 100)])
def test_invalid_grid(cols, rows, width):
    with pytest.raises(ValueError):
        validate_grid(cols, rows, width)


def test_frame_count_mismatch():
    with pytest.raises(ValueError, match="Frame count"):
        build_sheet([Image.new("RGB", (2, 2))], [0, 1], cols=2, rows=1)
