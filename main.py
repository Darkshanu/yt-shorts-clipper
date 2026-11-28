import argparse
import os
import subprocess
import sys
import tempfile
import yt_dlp


def parse_args():
    parser = argparse.ArgumentParser(
        description="Download a video segment and format it as a 1080x1920 vertical short."
    )
    parser.add_argument("--url", required=True, help="Source video URL")
    parser.add_argument(
        "--start", default="00:00:00", help="Start timestamp (default: 00:00:00)"
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--end", default=None, help="End timestamp (e.g. 00:00:30)")
    group.add_argument(
        "--duration", default=None, help="Clip duration in seconds or HH:MM:SS"
    )
    parser.add_argument(
        "--output",
        default="output/short.mp4",
        help="Output file path (default: output/short.mp4)",
    )
    return parser.parse_args()


def download_video(url: str, temp_dir: str) -> str:
    output_template = os.path.join(temp_dir, "source.%(ext)s")
    ydl_opts = {
        "format": "bestvideo+bestaudio/best",
        "outtmpl": output_template,
        "merge_output_format": "mp4",
        "quiet": False,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = ydl.prepare_filename(info)
        mp4_path = os.path.splitext(filename)[0] + ".mp4"
        if os.path.exists(mp4_path):
            return mp4_path
        return filename


def create_short(
    input_path: str,
    output_path: str,
    start: str,
    end: str | None = None,
    duration: str | None = None,
) -> None:
    output_dir = os.path.dirname(os.path.abspath(output_path))
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    filter_complex = (
        "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,setsar=1,gblur=sigma=25[bg];"
        "[0:v]scale=1080:1920:force_original_aspect_ratio=decrease,setsar=1[fg];"
        "[bg][fg]overlay=(W-w)/2:(H-h)/2[v]"
    )

    cmd = ["ffmpeg", "-y", "-ss", start]
    if end:
        cmd.extend(["-to", end])
    elif duration:
        cmd.extend(["-t", duration])

    cmd.extend(
        [
            "-i",
            input_path,
            "-filter_complex",
            filter_complex,
            "-map",
            "[v]",
            "-map",
            "0:a?",
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "23",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-movflags",
            "+faststart",
            output_path,
        ]
    )

    subprocess.run(cmd, check=True)


def main():
    args = parse_args()
    with tempfile.TemporaryDirectory() as temp_dir:
        print(f"Downloading video from {args.url}...")
        downloaded_path = download_video(args.url, temp_dir)
        print(f"Creating vertical short at {args.output}...")
        create_short(
            input_path=downloaded_path,
            output_path=args.output,
            start=args.start,
            end=args.end,
            duration=args.duration,
        )
        print(f"Done! Saved to {args.output}")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        print(f"ffmpeg failed with exit code {exc.returncode}", file=sys.stderr)
        sys.exit(exc.returncode)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
