# yt-shorts-clipper

A lightweight CLI tool to download YouTube videos and export one or more segments in vertical YouTube Shorts format (`1080x1920`, `9:16` aspect ratio).

## Prerequisites

- **Python** 3.9 or higher
- **[yt-dlp](https://github.com/yt-dlp/yt-dlp)** (installed automatically via `requirements.txt`)
- **[FFmpeg](https://ffmpeg.org/download.html)** installed and available on your system `PATH`
  - **Windows:** `winget install Gyan.FFmpeg` (or download from ffmpeg.org and add `bin/` to `PATH`)
  - **macOS:** `brew install ffmpeg`
  - **Ubuntu/Debian:** `sudo apt update && sudo apt install ffmpeg`

Verify FFmpeg is available:

```bash
ffmpeg -version
```

## Setup

1. Clone the repository:

```bash
git clone https://github.com/Darkshanu/yt-shorts-clipper.git
cd yt-shorts-clipper
```

2. Create and activate a virtual environment (recommended):

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

## Usage

### 1. Single-Clip Mode

Clip a single segment using `--url`, `--start` (defaults to `00:00:00`), `--end` or `--duration`, and `--output` (defaults to `short.mp4`):

Using `--start` and `--end`:

```bash
python main.py --url "https://www.youtube.com/watch?v=VIDEO_ID" --start 00:00:15 --end 00:00:45 --output my_short.mp4
```

Using `--start` and `--duration` (in seconds or `HH:MM:SS`):

```bash
python main.py --url "https://www.youtube.com/watch?v=VIDEO_ID" --start 00:01:10 --duration 30 --output output/clip.mp4
```

### 2. CLI Batch Mode (`--clips`)

Create multiple clips from the same video in a single download using `--clips`. Pass space-separated `START-END` or `START-END=OUTPUT` pairs:

```bash
python main.py --url "https://www.youtube.com/watch?v=VIDEO_ID" --clips 00:00:10-00:00:30 00:01:00-00:01:25=highlight.mp4
```

- Ranges without `=OUTPUT` are automatically named using `--output` as a base name (e.g., `short_1.mp4`, `short_2.mp4`, or `output/clip_1.mp4` if `--output output/clip.mp4` is set).

### 3. JSON Batch Mode (`--batch`)

For larger or reusable clip lists, define them in a JSON file (e.g., `clips.json`):

```json
[
  {
    "start": "00:00:10",
    "end": "00:00:35",
    "output": "output/intro.mp4"
  },
  {
    "start": "00:01:20",
    "duration": "30",
    "output": "output/tip1.mp4"
  },
  {
    "start": "00:02:45",
    "end": "00:03:10"
  }
]
```

Run with `--batch`:

```bash
python main.py --url "https://www.youtube.com/watch?v=VIDEO_ID" --batch clips.json
```

- Each object supports `start` (defaults to `"00:00:00"`), either `end` or `duration` (not both), and an optional `output` path.

## Troubleshooting

- **`FFmpeg is not installed or not found on PATH`**: Install FFmpeg and restart your terminal so `ffmpeg -version` works.
- **Download fails or `yt-dlp` errors**: YouTube changes frequently—update `yt-dlp` with `pip install --upgrade yt-dlp` and verify the video URL is public and not age/region-restricted.
- **`Cannot use --end and --duration together` or `Cannot use --clips and --batch together`**: Use only one time-limit flag (`--end` or `--duration`) per clip, and only one batch mode (`--clips` or `--batch`) per run.
- **Invalid timestamp or clip range**: Use `HH:MM:SS` (e.g., `00:01:30`) or seconds, and ensure `--clips` entries follow `START-END` or `START-END=OUTPUT`.
- **Output directory issues**: Nested output paths like `output/clip.mp4` are created automatically; ensure you have write permissions in the target directory.
