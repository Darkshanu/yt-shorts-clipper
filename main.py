import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import yt_dlp


def parse_args():
    parser = argparse.ArgumentParser(
        description="Download a video and format one or more segments as 1080x1920 vertical shorts."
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
        default="short.mp4",
        help="Output file path (used as base name in batch mode, default: short.mp4)",
    )
    batch_group = parser.add_mutually_exclusive_group()
    batch_group.add_argument(
        "--clips",
        nargs="+",
        default=None,
        help="Batch clip ranges as START-END or START-END=OUTPUT (e.g. 00:00:10-00:00:30 00:01:00-00:01:20=clip2.mp4)",
    )
    batch_group.add_argument(
        "--batch",
        default=None,
        help="Path to a JSON file containing a list of clip definitions",
    )
    return parser.parse_args()


def check_ffmpeg():
    if shutil.which("ffmpeg") is None:
        raise RuntimeError(
            "FFmpeg is not installed or not found on PATH. "
            "Please install FFmpeg and ensure 'ffmpeg' is available in your terminal."
        )


def build_batch_output_path(base_output, index):
    stem, ext = os.path.splitext(base_output)
    ext = ext or ".mp4"
    return f"{stem}_{index}{ext}"


def resolve_clips(args):
    if args.batch:
        if not os.path.isfile(args.batch):
            raise FileNotFoundError(f"Batch JSON file not found: {args.batch}")
        with open(args.batch, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list) or not data:
            raise ValueError("Batch JSON file must contain a non-empty list of clip objects.")
        clips = []
        for idx, item in enumerate(data, start=1):
            if not isinstance(item, dict):
                raise ValueError(f"Batch item {idx} must be a JSON object.")
            if item.get("end") is not None and item.get("duration") is not None:
                raise ValueError(f"Batch item {idx} cannot specify both 'end' and 'duration'.")
            clips.append({
                "start": str(item.get("start", "00:00:00")),
                "end": str(item["end"]) if item.get("end") is not None else None,
                "duration": str(item["duration"]) if item.get("duration") is not None else None,
                "output": item.get("output") or build_batch_output_path(args.output, idx),
            })
        return clips

    if args.clips:
        clips = []
        for idx, spec in enumerate(args.clips, start=1):
            if "=" in spec:
                time_range, output = spec.split("=", 1)
            else:
                time_range, output = spec, build_batch_output_path(args.output, idx)
            if "-" not in time_range:
                raise ValueError(
                    f"Invalid clip range '{spec}'. Expected START-END or START-END=OUTPUT."
                )
            start, end = time_range.split("-", 1)
            start = start.strip()
            end = end.strip()
            if not start or not end:
                raise ValueError(
                    f"Invalid clip range '{spec}'. Both start and end timestamps are required."
                )
            clips.append({
                "start": start,
                "end": end,
                "duration": None,
                "output": output.strip() or build_batch_output_path(args.output, idx),
            })
        return clips

    return [{
        "start": args.start,
        "end": args.end,
        "duration": args.duration,
        "output": args.output,
    }]


def download_video(url, temp_dir):
    ydl_opts = {
        "format": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/bestvideo+bestaudio/best",
        "outtmpl": os.path.join(temp_dir, "source.%(ext)s"),
        "merge_output_format": "mp4",
        "quiet": False,
        "noplaylist": True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])

    mp4_path = os.path.join(temp_dir, "source.mp4")
    if os.path.isfile(mp4_path):
        return mp4_path

    candidates = sorted(glob.glob(os.path.join(temp_dir, "source.*")))
    if not candidates:
        raise FileNotFoundError("Downloaded source video file could not be found.")
    return candidates[0]


def create_short(input_path, start, end, duration, output_path):
    abs_output = os.path.abspath(output_path)
    output_dir = os.path.dirname(abs_output)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    cmd = ["ffmpeg", "-y", "-ss", str(start)]
    if end is not None:
        cmd.extend(["-to", str(end)])
    elif duration is not None:
        cmd.extend(["-t", str(duration)])

    cmd.extend([
        "-i",
        input_path,
        "-vf",
        "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "18",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        abs_output,
    ])
    subprocess.run(cmd, check=True)


def main():
    args = parse_args()
    try:
        check_ffmpeg()
        clips = resolve_clips(args)

        with tempfile.TemporaryDirectory() as temp_dir:
            print(f"Downloading video from {args.url}...")
            source_path = download_video(args.url, temp_dir)

            for idx, clip in enumerate(clips, start=1):
                print(
                    f"[{idx}/{len(clips)}] Creating vertical short -> {clip['output']}"
                )
                create_short(
                    input_path=source_path,
                    start=clip["start"],
                    end=clip["end"],
                    duration=clip["duration"],
                    output_path=clip["output"],
                )
        print("Done!")
    except (
        ValueError,
        FileNotFoundError,
        RuntimeError,
        json.JSONDecodeError,
        subprocess.CalledProcessError,
        yt_dlp.utils.DownloadError,
    ) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nCancelled by user.", file=sys.stderr)
        sys.exit(130)

if __name__ == "__main__":
    main()
