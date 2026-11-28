# yt-shorts-clipper

A lightweight tool to clip, crop, and export YouTube videos into vertical YouTube Shorts format (9:16).

## Setup

### Prerequisites
- Python 3.9 or higher
- [FFmpeg](https://ffmpeg.org/download.html) installed and available in your system PATH

### Installation
1. Clone the repository:
   ```bash
   git clone https://github.com/Darkshanu/yt-shorts-clipper.git
   cd yt-shorts-clipper
   ```
2. Create and activate a virtual environment (recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

Run the clipper by providing a YouTube URL, start time, and end time:

```bash
python main.py --url "https://www.youtube.com/watch?v=VIDEO_ID" --start 00:01:10 --end 00:01:55
```

### Options
- `--url`: Source YouTube video URL (required)
- `--start`: Start timestamp in `HH:MM:SS` format
- `--end`: End timestamp in `HH:MM:SS` format
- `--output`: Output file path (default: `output/short.mp4`)

## License
MIT
