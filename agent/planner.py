"""Storyboard planner that builds a FilmSpec JSON.

Includes a ready-to-run demo film generator so the pipeline works completely
offline. Plug in your preferred LLM (Gemini, OpenAI, Anthropic) in
``plan_film_with_llm`` to convert free-text prompts into ``FilmSpec`` objects.
"""

from __future__ import annotations

import json
from pathlib import Path
from agent.schema import (
    AudioCue,
    CameraSpec,
    FilmSpec,
    KeyframeTransform,
    LightSpec,
    MaterialSpec,
    ObjectSpec,
    RenderConfig,
)


def create_demo_film(
    title: str = "Orbiting Studio Demo",
    slug: str = "orbiting_demo",
    resolution_x: int = 480,
    resolution_y: int = 270,
    fps: int = 12,
    duration_sec: int = 3,
    samples: int = 12,
    engine: str = "CYCLES",
) -> FilmSpec:
    """Create a lightweight 3D animated film spec ideal for CPU smoke tests."""
    frame_end = fps * duration_sec
    mid = max(1, frame_end // 2)

    return FilmSpec(
        title=title,
        slug=slug,
        synopsis="A glowing geometric core rises and rotates above a reflective stage while orbiting moons trace a cinematic arc.",
        render=RenderConfig(
            engine=engine,  # type: ignore[arg-type]
            samples=samples,
            resolution_x=resolution_x,
            resolution_y=resolution_y,
            fps=fps,
            frame_start=1,
            frame_end=frame_end,
            use_denoiser=False,
            background_color=(0.02, 0.03, 0.07, 1.0),
        ),
        camera=CameraSpec(
            name="HeroCamera",
            location=(7.5, -7.5, 4.2),
            target=(0.0, 0.0, 1.2),
            lens_mm=38.0,
            keyframes=[
                KeyframeTransform(frame=1, location=(7.5, -7.5, 4.2)),
                KeyframeTransform(frame=mid, location=(5.8, -6.2, 3.6)),
                KeyframeTransform(frame=frame_end, location=(4.5, -7.0, 3.8)),
            ],
        ),
        lights=[
            LightSpec(
                name="KeyLight",
                light_type="AREA",
                location=(4.5, -3.5, 6.0),
                rotation_euler_deg=(48.0, 0.0, 42.0),
                energy=850.0,
                color=(1.0, 0.94, 0.86),
                size=3.0,
            ),
            LightSpec(
                name="RimLight",
                light_type="AREA",
                location=(-5.0, 4.0, 4.5),
                rotation_euler_deg=(60.0, 0.0, -135.0),
                energy=650.0,
                color=(0.35, 0.65, 1.0),
                size=3.0,
            ),
        ],
        objects=[
            ObjectSpec(
                name="StageFloor",
                primitive="plane",
                location=(0.0, 0.0, 0.0),
                scale=(18.0, 18.0, 1.0),
                material=MaterialSpec(color=(0.07, 0.08, 0.12, 1.0), metallic=0.15, roughness=0.25),
            ),
            ObjectSpec(
                name="HeroCore",
                primitive="ico_sphere",
                location=(0.0, 0.0, 1.4),
                scale=(0.95, 0.95, 0.95),
                subdivisions=2,
                material=MaterialSpec(
                    color=(0.18, 0.72, 1.0, 1.0),
                    metallic=0.35,
                    roughness=0.15,
                    emission_color=(0.2, 0.75, 1.0, 1.0),
                    emission_strength=1.8,
                ),
                keyframes=[
                    KeyframeTransform(frame=1, location=(0.0, 0.0, 1.15), rotation_euler_deg=(0.0, 0.0, 0.0)),
                    KeyframeTransform(frame=mid, location=(0.0, 0.0, 1.75), rotation_euler_deg=(20.0, 45.0, 180.0)),
                    KeyframeTransform(frame=frame_end, location=(0.0, 0.0, 1.25), rotation_euler_deg=(0.0, 0.0, 360.0)),
                ],
            ),
            ObjectSpec(
                name="OrbitRing",
                primitive="torus",
                location=(0.0, 0.0, 1.4),
                rotation_euler_deg=(65.0, 0.0, 0.0),
                scale=(1.4, 1.4, 1.4),
                material=MaterialSpec(color=(0.95, 0.62, 0.18, 1.0), metallic=0.9, roughness=0.18),
                keyframes=[
                    KeyframeTransform(frame=1, rotation_euler_deg=(65.0, 0.0, 0.0)),
                    KeyframeTransform(frame=frame_end, rotation_euler_deg=(65.0, 180.0, 360.0)),
                ],
            ),
            ObjectSpec(
                name="Satellite",
                primitive="uv_sphere",
                location=(2.4, 0.0, 1.2),
                scale=(0.35, 0.35, 0.35),
                material=MaterialSpec(color=(0.95, 0.25, 0.45, 1.0), metallic=0.2, roughness=0.25),
                keyframes=[
                    KeyframeTransform(frame=1, location=(2.4, 0.0, 1.0)),
                    KeyframeTransform(frame=mid, location=(0.0, 2.4, 1.8)),
                    KeyframeTransform(frame=frame_end, location=(-2.4, 0.0, 1.1)),
                ],
            ),
        ],
        audio=AudioCue(
            narration="Welcome to your automated 3D film studio.",
            start_time_sec=0.2,
            voice="en",
            music_mood="ambient",
            music_volume=0.2,
        ),
    )


def save_film_spec(spec: FilmSpec, output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(spec.model_dump_json(indent=2), encoding="utf-8")
    return output_path


def load_film_spec(input_path: Path) -> FilmSpec:
    data = json.loads(input_path.read_text(encoding="utf-8"))
    return FilmSpec.model_validate(data)
