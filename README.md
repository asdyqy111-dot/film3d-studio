# 3D Film AI Agent Studio

A complete, headless Linux environment for an AI agent to produce 3D animated films end-to-end:
**Storyboard JSON → Audio/TTS & Music → Headless Blender Render → FFmpeg MP4 Assembly**.

## Directory Structure

```text
film3d-studio/
├── agent/
│   ├── schema.py          # Pydantic FilmSpec JSON contract for AI agents
│   └── planner.py         # Demo storyboard builder & loader/saver
├── blender/
│   └── render_film.py     # Headless Blender (bpy) scene builder & renderer
├── audio/
│   └── synthesizer.py     # Offline TTS (espeak-ng) + procedural music bed
├── pipeline/
│   ├── assemble.py        # FFmpeg PNG-to-MP4 assembler & ffprobe verifier
│   └── run_pipeline.py    # End-to-end CLI entrypoint
├── assets/                # Reusable models, textures, HDRIs, audio
├── projects/              # Per-film FilmSpec JSON, .blend, and .wav files
├── renders/
│   ├── frames/            # Rendered PNG sequences
│   ├── previews/          # Low-res stills & contact sheets
│   └── final/             # Final H.264/AAC MP4 films
├── scripts/
│   ├── verify_env.sh      # Environment health check
│   └── run_demo.sh        # One-command smoke test film
├── .env.example           # API keys & CPU render defaults template
├── requirements.txt       # Python dependencies
└── AGENT_INSTRUCTIONS.md  # Guide for AI agents operating this studio
```

## Quick Start

```bash
source .venv/bin/activate
./scripts/verify_env.sh
./scripts/run_demo.sh
```

Or run a custom film specification JSON:

```bash
python -m pipeline.run_pipeline --spec projects/my_film/film_spec.json
```

## Rendering Notes (CPU Environment)

This environment runs on a CPU-only Linux VM (4 vCPUs, 15 GB RAM).
- Recommended preview settings: `CYCLES` with `12–16` samples, `480x270` or `640x360`, `12–24 fps`.
- `xvfb-run` and Mesa software GL are installed if you need virtual display rendering.
- Configure optional AI provider keys (`GEMINI_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `ELEVENLABS_API_KEY`, `MESHY_API_KEY`, `TRIPO_API_KEY`) by copying `.env.example` to `.env`.
