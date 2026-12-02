# yt-shorts-clipper

Download YouTube videos and export `1080x1920` (`9:16`) vertical YouTube Shorts — now with an **easy Android Mobile App** (browser UI + 1-tap Termux launcher) as well as a fast CLI.

## 📱 Android & Phone App (Easiest Way)

No coding needed after setup. Runs locally on your Android phone via **Termux** (or on a PC over Wi-Fi) with a clean thumb-friendly mobile UI and auto-saves directly into `/sdcard/Download/yt-shorts`.

### One-Command Android Setup (Termux)
1. Install **[Termux](https://f-droid.org/en/packages/com.termux/)** (from F-Droid, not the outdated Play Store version).
2. Open Termux and run:
```bash
git clone https://github.com/Darkshanu/yt-shorts-clipper.git
cd yt-shorts-clipper
bash android_setup.sh
```
3. The app opens automatically in your phone browser (`http://127.0.0.1:8080`):
   - Tap **Paste** to insert any YouTube link
   - Pick **15s / 30s / 45s / 59s** (or custom Start & End times)
   - Tap **Create 9:16 Short** and download/save directly to your phone!

> **Tip (1-Tap Home Screen Icon):** `android_setup.sh` also creates `~/.shortcuts/YT-Shorts-App.sh`. Install **Termux:Widget** to add a 1-tap launch icon on your Android home screen.

### Run Mobile App on PC / Laptop (Accessible from Phone on Same Wi-Fi)
```bash
pip install -r requirements.txt
python mobile_app.py
```
Open the printed **Same Wi-Fi Phone URL** (e.g. `http://192.168.x.x:8080`) on your Android Chrome browser.

---

## 💻 CLI Prerequisites

- **Python** 3.9 or higher
- **[yt-dlp](https://github.com/yt-dlp/yt-dlp)** (installed via `requirements.txt`)
- **[FFmpeg](https://ffmpeg.org/download.html)** installed and available on your system `PATH`
  - **Android (Termux):** `pkg install ffmpeg`
  - **Windows:** `winget install Gyan.FFmpeg`
  - **macOS:** `brew install ffmpeg`
  - **Ubuntu/Debian:** `sudo apt update && sudo apt install ffmpeg`

## CLI Setup

```bash
git clone https://github.com/Darkshanu/yt-shorts-clipper.git
cd yt-shorts-clipper
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## CLI Usage

### 1. Single-Clip Mode
```bash
python main.py --url "https://www.youtube.com/watch?v=VIDEO_ID" --start 00:00:15 --end 00:00:45 --output my_short.mp4
```
Or using `--duration`:
```bash
python main.py --url "https://www.youtube.com/watch?v=VIDEO_ID" --start 00:01:10 --duration 30 --output output/clip.mp4
```

### 2. CLI Batch Mode (`--clips`)
```bash
python main.py --url "https://www.youtube.com/watch?v=VIDEO_ID" --clips 00:00:10-00:00:30 00:01:00-00:01:25=highlight.mp4
```

### 3. JSON Batch Mode (`--batch`)
Define clips in `clips.json`:
```json
[
  { "start": "00:00:10", "end": "00:00:35", "output": "output/intro.mp4" },
  { "start": "00:01:20", "duration": "30", "output": "output/tip1.mp4" }
]
```
```bash
python main.py --url "https://www.youtube.com/watch?v=VIDEO_ID" --batch clips.json
```

## License
MIT License — see [LICENSE](LICENSE).
