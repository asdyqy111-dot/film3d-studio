"""FFmpeg video assembler for rendered PNG frame sequences and mixed audio."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path


def assemble_video(
    frames_dir: Path,
    audio_path: Path | None,
    output_mp4: Path,
    fps: int = 24,
    frame_pattern: str = "frame_%04d.png",
) -> Path:
    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-framerate",
        str(fps),
        "-i",
        str(frames_dir / frame_pattern),
    ]
    if audio_path and audio_path.exists():
        cmd.extend(["-i", str(audio_path)])

    cmd.extend(
        [
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-preset",
            "medium",
            "-crf",
            "20",
            "-movflags",
            "+faststart",
        ]
    )
    if audio_path and audio_path.exists():
        cmd.extend(["-c:a", "aac", "-b:a", "192k", "-shortest"])

    cmd.append(str(output_mp4))
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg failed:\n{res.stderr}")
    return output_mp4


def probe_video(video_path: Path) -> dict:
    cmd = [
        "ffprobe",
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(video_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"ffprobe failed:\n{res.stderr}")
    return json.loads(res.stdout)
