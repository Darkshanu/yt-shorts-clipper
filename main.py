import argparse
import json
import os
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
    parser.add_argument(
        "--clips",
        nargs="+",
        default=None,
        help="Batch clip ranges as START-END or START-END=OUTPUT (e.g. 00:00:10-00:00:30 00:01:00-00:01:20=clip2.mp4)",
    )
    parser.add_argument(
        "--batch",
        default=None,
        help='Path to a JSON file containing a list of clip objects with "start", "end"/"duration", and optional "output"',
    )
    return parser.parse_args()


def build_batch_output_path(base_output, index):
    root, ext = os.path.splitext(base_output)
    if not ext:
        ext = ".mp4"
    return f"{root}_{index}{ext}"


def resolve_clips(args):
    if args.clips and args.batch:
        raise ValueError("Use either --clips or --batch, not both.")

    if args.batch:
        with open(args.batch, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, list) or not data:
            raise ValueError("Batch JSON file must contain a non-empty list of clip objects.")
        clips = []
        for idx, item in enumerate(data, start=1):
            if not isinstance(item, dict):
                raise ValueError(f"Clip entry #{idx} must be a JSON object.")
            start = item.get("start", "00:00:00")
            end = item.get("end")
            duration = item.get("duration")
            if end is not None and duration is not None:
                raise ValueError(f"Clip entry #{idx} cannot specify both 'end' and 'duration'.")
            output = item.get("output") or build_batch_output_path(args.output, idx)
            clips.append({
                "start": str(start),
                "end": str(end) if end is not None else None,
                "duration": str(duration) if duration is not None else None,
                "output": output,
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
                raise ValueError(f"Invalid clip range '{spec}'. Expected START-END or START-END=OUTPUT.")
            start, end = time_range.split("-", 1)
            start = start.strip()
            end = end.strip()
            if not start or not end:
                raise ValueError(f"Invalid clip range '{spec}'. Both start and end timestamps are required.")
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
    output_template = os.path.join(temp_dir, "source.%(ext)s")
    ydl_opts = {
        "format": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "outtmpl": output_template,
        "merge_output_format": "mp4",
        "quiet": True,
        "no_warnings": True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = ydl.prepare_filename(info)
        base, _ = os.path.splitext(filename)
        mp4_path = f"{base}.mp4"
        if os.path.exists(mp4_path):
            return mp4_path
        return filename


def create_short(input_path, output_path, start, end, duration):
    output_dir = os.path.dirname(os.path.abspath(output_path))
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    filter_complex = (
        "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,"
        "boxblur=luma_radius=25:luma_power=2:chroma_radius=25:chroma_power=2[bg];"
        "[0:v]scale=1080:1920:force_original_aspect_ratio=decrease[fg];"
        "[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1[v]"
    )

    cmd = [
        "ffmpeg",
        "-y",
        "-ss",
        start,
    ]
    if end is not None:
        cmd.extend(["-to", end])
    elif duration is not None:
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
    clips = resolve_clips(args)
    with tempfile.TemporaryDirectory() as temp_dir:
        print(f"Downloading video from {args.url}...")
        downloaded_path = download_video(args.url, temp_dir)
        total = len(clips)
        for idx, clip in enumerate(clips, start=1):
            print(f"[{idx}/{total}] Creating vertical short at {clip['output']}...")
            create_short(
                input_path=downloaded_path,
                output_path=clip["output"],
                start=clip["start"],
                end=clip["end"],
                duration=clip["duration"],
            )
            print(f"[{idx}/{total}] Done! Saved to {clip['output']}")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        print(f"ffmpeg failed with exit code {exc.returncode}", file=sys.stderr)
        sys.exit(exc.returncode)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
