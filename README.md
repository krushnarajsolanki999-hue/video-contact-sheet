# Video Contact Sheet

Create a timestamped PNG of evenly spaced frames from a local video. Review Instagram Reels, pick thumbnails, or check Blender animation and render previews at a glance. Works offline with FFmpeg, Python and Pillow.

## Installation

Install Python 3.10 or newer and FFmpeg (including `ffprobe`).

Windows (PowerShell):

```powershell
winget install --id Gyan.FFmpeg -e
```

macOS (Homebrew):

```bash
brew install ffmpeg
```

Ubuntu/Debian:

```bash
sudo apt install ffmpeg
```

Open a new terminal if needed, verify both commands are on your PATH, and install the Python dependencies:

```bash
ffmpeg -version
ffprobe -version
git clone https://github.com/krushnarajsolanki999-hue/video-contact-sheet.git
cd video-contact-sheet
python -m pip install -r requirements.txt
```

On systems where Python 3 is named `python3`, use that command in place of `python`.

## Usage

```bash
python contact_sheet.py "my-video.mp4"
python contact_sheet.py "reel.mov" --cols 3 --rows 3 --width 900 --out "reel-preview.png"
python contact_sheet.py "blender-render.mp4" --cols 5 --rows 2 --width 1600
```

The default output is `my-video_sheet.png` beside the input video, with 8 frames in a 4×2 grid.

| Option | Default | Description |
| --- | --- | --- |
| `--cols` | `4` | Number of columns |
| `--rows` | `2` | Number of rows |
| `--width` | `1280` | Exact output width in pixels |
| `--out` | `<video>_sheet.png` | Path to the generated PNG |

The frame count is `cols × rows`. Sample positions are evenly spaced from zero, at the start of each equal-duration interval. Each thumbnail preserves its aspect ratio, and its label shows the requested elapsed position (`MM:SS`). FFmpeg seeks to a decodable frame near each position, so short or low-frame-rate videos can show repeated frames. The sheet height adapts to the video and grid.

## Tests

```bash
python -m py_compile contact_sheet.py tests/test_grid.py
python -m pytest
```

Tests cover timestamp formatting, sampling math, grid sizing, frame placement, and invalid arguments.

## License

MIT © 2026 Krushnaraj Solanki.
