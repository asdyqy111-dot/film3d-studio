"""Pydantic schema defining a complete 3D animated film specification.

Any AI agent (LLM, LangGraph, MCP tool) can generate a JSON document matching
``FilmSpec`` and pass it directly to the headless Blender + FFmpeg pipeline.
"""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field


Vec3 = tuple[float, float, float]
RGBA = tuple[float, float, float, float]


class KeyframeTransform(BaseModel):
    frame: int = Field(..., ge=1)
    location: Optional[Vec3] = None
    rotation_euler_deg: Optional[Vec3] = None
    scale: Optional[Vec3] = None


class MaterialSpec(BaseModel):
    color: RGBA = (0.8, 0.2, 0.2, 1.0)
    metallic: float = Field(0.0, ge=0.0, le=1.0)
    roughness: float = Field(0.4, ge=0.0, le=1.0)
    emission_color: Optional[RGBA] = None
    emission_strength: float = Field(0.0, ge=0.0)


class ObjectSpec(BaseModel):
    name: str
    primitive: Literal["cube", "sphere", "uv_sphere", "ico_sphere", "cylinder", "cone", "torus", "plane"] = "cube"
    location: Vec3 = (0.0, 0.0, 0.0)
    rotation_euler_deg: Vec3 = (0.0, 0.0, 0.0)
    scale: Vec3 = (1.0, 1.0, 1.0)
    material: MaterialSpec = Field(default_factory=MaterialSpec)
    keyframes: list[KeyframeTransform] = Field(default_factory=list)
    subdivisions: int = Field(0, ge=0, le=3)


class LightSpec(BaseModel):
    name: str
    light_type: Literal["SUN", "POINT", "SPOT", "AREA"] = "AREA"
    location: Vec3 = (4.0, -4.0, 5.0)
    rotation_euler_deg: Vec3 = (45.0, 0.0, 45.0)
    energy: float = 500.0
    color: tuple[float, float, float] = (1.0, 1.0, 1.0)
    size: float = 2.0


class CameraSpec(BaseModel):
    name: str = "MainCamera"
    location: Vec3 = (7.0, -7.0, 4.0)
    target: Vec3 = (0.0, 0.0, 1.0)
    lens_mm: float = 35.0
    keyframes: list[KeyframeTransform] = Field(default_factory=list)


class AudioCue(BaseModel):
    narration: Optional[str] = None
    start_time_sec: float = Field(0.0, ge=0.0)
    voice: str = "en"
    music_mood: Literal["none", "ambient", "cinematic", "upbeat"] = "ambient"
    music_volume: float = Field(0.18, ge=0.0, le=1.0)


class RenderConfig(BaseModel):
    engine: Literal["CYCLES", "BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "BLENDER_WORKBENCH"] = "CYCLES"
    samples: int = Field(16, ge=1, le=4096)
    resolution_x: int = Field(640, ge=160, le=3840)
    resolution_y: int = Field(360, ge=90, le=2160)
    fps: int = Field(24, ge=1, le=120)
    frame_start: int = Field(1, ge=1)
    frame_end: int = Field(48, ge=1)
    use_denoiser: bool = False
    background_color: RGBA = (0.03, 0.04, 0.08, 1.0)


class FilmSpec(BaseModel):
    title: str
    slug: str
    synopsis: str = ""
    render: RenderConfig = Field(default_factory=RenderConfig)
    camera: CameraSpec = Field(default_factory=CameraSpec)
    lights: list[LightSpec] = Field(default_factory=list)
    objects: list[ObjectSpec] = Field(default_factory=list)
    audio: AudioCue = Field(default_factory=AudioCue)
