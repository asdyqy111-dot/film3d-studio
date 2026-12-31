"""End-to-end CLI pipeline: FilmSpec JSON -> Audio -> Blender Render -> MP4."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from agent.planner import create_demo_film, load_film_spec, save_film_spec
from audio.synthesizer import build_film_audio
from pipeline.assemble import assemble_video, probe_video

STUDIO_ROOT = Path(__file__).resolve().parent.parent


def run_film_pipeline(spec_path: Path | None = None, demo: bool = False) -> Path:
    if demo or spec_path is None:
        spec = create_demo_film()
        spec_path = STUDIO_ROOT / "projects" / spec.slug / "film_spec.json"
        save_film_spec(spec, spec_path)
    else:
        spec = load_film_spec(spec_path)

    project_dir = STUDIO_ROOT / "projects" / spec.slug
    frames_dir = STUDIO_ROOT / "renders" / "frames" / spec.slug
    blend_out = project_dir / f"{spec.slug}.blend"
    audio_out = project_dir / f"{spec.slug}.wav"
    final_mp4 = STUDIO_ROOT / "renders" / "final" / f"{spec.slug}.mp4"

    # Clean old frames for deterministic output
    if frames_dir.exists():
        shutil.rmtree(frames_dir)
    frames_dir.mkdir(parents=True, exist_ok=True)

    duration_sec = max(
        0.5, (spec.render.frame_end - spec.render.frame_start + 1) / float(spec.render.fps)
    )

    print(f"[1/4] Generating audio ({duration_sec:.2f}s) -> {audio_out}")
    build_film_audio(
        out_wav=audio_out,
        duration_sec=duration_sec,
        narration=spec.audio.narration,
        start_time_sec=spec.audio.start_time_sec,
        voice=spec.audio.voice,
        music_mood=spec.audio.music_mood,
        music_volume=spec.audio.music_volume,
    )

    print(f"[2/4] Rendering 3D animation with Blender -> {frames_dir}")
    blender_cmd = [
        "blender",
        "--background",
        "--python",
        str(STUDIO_ROOT / "blender" / "render_film.py"),
        "--",
        "--spec",
        str(spec_path),
        "--frames-dir",
        str(frames_dir),
        "--blend-out",
        str(blend_out),
    ]
    res = subprocess.run(blender_cmd, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"Blender render failed with exit code {res.returncode}")

    print(f"[3/4] Assembling final MP4 with FFmpeg -> {final_mp4}")
    assemble_video(
        frames_dir=frames_dir,
        audio_path=audio_out,
        output_mp4=final_mp4,
        fps=spec.render.fps,
    )

    print(f"[4/4] Verifying output video with ffprobe")
    info = probe_video(final_mp4)
    fmt = info.get("format", {})
    streams = [f"{s.get('codec_type')}:{s.get('codec_name')}" for s in info.get("streams", [])]
    print(
        f"DONE: {final_mp4} | duration={fmt.get('duration')}s | "
        f"size={int(fmt.get('size', 0)) // 1024} KB | streams={streams}"
    )
    return final_mp4


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the 3D animated film AI agent pipeline.")
    parser.add_argument("--spec", type=Path, help="Path to a FilmSpec JSON file")
    parser.add_argument("--demo", action="store_true", help="Generate and render the built-in demo film")
    args = parser.parse_args()
    run_film_pipeline(spec_path=args.spec, demo=args.demo or args.spec is None)
    return 0


if __name__ == "__main__":
    sys.exit(main())
