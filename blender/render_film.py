"""Headless Blender (bpy) script to build and render a film from FilmSpec JSON.

Usage:
    blender --background --python blender/render_film.py -- \
        --spec projects/orbiting_demo/film_spec.json \
        --frames-dir renders/frames/orbiting_demo \
        --blend-out projects/orbiting_demo/scene.blend
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def parse_args() -> argparse.Namespace:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    parser = argparse.ArgumentParser(description="Render a FilmSpec JSON with Blender.")
    parser.add_argument("--spec", required=True, help="Path to film_spec.json")
    parser.add_argument("--frames-dir", required=True, help="Output directory for PNG frames")
    parser.add_argument("--blend-out", default="", help="Optional path to save .blend file")
    parser.add_argument("--single-frame", type=int, default=0, help="If >0, render only this frame")
    return parser.parse_args(argv)


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def deg_to_rad(vec: list[float] | tuple[float, float, float]) -> tuple[float, float, float]:
    return (math.radians(vec[0]), math.radians(vec[1]), math.radians(vec[2]))


def build_material(name: str, mat_spec: dict) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")

    bsdf.inputs["Base Color"].default_value = tuple(mat_spec.get("color", [0.8, 0.8, 0.8, 1.0]))
    if "Metallic" in bsdf.inputs:
        bsdf.inputs["Metallic"].default_value = float(mat_spec.get("metallic", 0.0))
    if "Roughness" in bsdf.inputs:
        bsdf.inputs["Roughness"].default_value = float(mat_spec.get("roughness", 0.4))

    emission_color = mat_spec.get("emission_color")
    emission_strength = float(mat_spec.get("emission_strength", 0.0))
    if emission_color and emission_strength > 0.0:
        for sock_name in ("Emission Color", "Emission"):
            if sock_name in bsdf.inputs:
                bsdf.inputs[sock_name].default_value = tuple(emission_color)
                break
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def create_primitive(obj_spec: dict) -> bpy.types.Object:
    prim = obj_spec.get("primitive", "cube")
    subdiv = int(obj_spec.get("subdivisions", 0))
    loc = tuple(obj_spec.get("location", [0, 0, 0]))
    rot = deg_to_rad(obj_spec.get("rotation_euler_deg", [0, 0, 0]))
    scale = tuple(obj_spec.get("scale", [1, 1, 1]))

    if prim == "cube":
        bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    elif prim in ("sphere", "uv_sphere"):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, location=loc, rotation=rot)
    elif prim == "ico_sphere":
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=max(1, subdiv or 2), location=loc, rotation=rot)
    elif prim == "cylinder":
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, location=loc, rotation=rot)
    elif prim == "cone":
        bpy.ops.mesh.primitive_cone_add(vertices=32, location=loc, rotation=rot)
    elif prim == "torus":
        bpy.ops.mesh.primitive_torus_add(
            major_segments=48, minor_segments=16, major_radius=1.35, minor_radius=0.14, location=loc, rotation=rot
        )
    elif prim == "plane":
        bpy.ops.mesh.primitive_plane_add(location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)

    obj = bpy.context.active_object
    obj.name = obj_spec["name"]
    obj.scale = scale

    if prim != "plane" and obj.type == "MESH":
        for poly in obj.data.polygons:
            poly.use_smooth = True

    mat = build_material(f"{obj.name}_Mat", obj_spec.get("material", {}))
    obj.data.materials.append(mat)

    for kf in obj_spec.get("keyframes", []):
        frame = int(kf["frame"])
        if kf.get("location") is not None:
            obj.location = tuple(kf["location"])
            obj.keyframe_insert(data_path="location", frame=frame)
        if kf.get("rotation_euler_deg") is not None:
            obj.rotation_euler = deg_to_rad(kf["rotation_euler_deg"])
            obj.keyframe_insert(data_path="rotation_euler", frame=frame)
        if kf.get("scale") is not None:
            obj.scale = tuple(kf["scale"])
            obj.keyframe_insert(data_path="scale", frame=frame)

    return obj


def add_light(light_spec: dict) -> bpy.types.Object:
    light_type = light_spec.get("light_type", "AREA")
    light_data = bpy.data.lights.new(name=light_spec["name"], type=light_type)
    light_data.energy = float(light_spec.get("energy", 500.0))
    light_data.color = tuple(light_spec.get("color", [1.0, 1.0, 1.0]))
    if light_type == "AREA":
        light_data.size = float(light_spec.get("size", 2.0))

    light_obj = bpy.data.objects.new(name=light_spec["name"], object_data=light_data)
    bpy.context.collection.objects.link(light_obj)
    light_obj.location = tuple(light_spec.get("location", [4, -4, 5]))
    light_obj.rotation_euler = deg_to_rad(light_spec.get("rotation_euler_deg", [45, 0, 45]))
    return light_obj


def add_camera(cam_spec: dict) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new(cam_spec.get("name", "MainCamera"))
    cam_data.lens = float(cam_spec.get("lens_mm", 35.0))
    cam_obj = bpy.data.objects.new(cam_spec.get("name", "MainCamera"), cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = tuple(cam_spec.get("location", [7, -7, 4]))

    target_empty = bpy.data.objects.new("CameraTarget", None)
    bpy.context.collection.objects.link(target_empty)
    target_empty.location = tuple(cam_spec.get("target", [0, 0, 1]))

    track = cam_obj.constraints.new(type="TRACK_TO")
    track.target = target_empty
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    for kf in cam_spec.get("keyframes", []):
        frame = int(kf["frame"])
        if kf.get("location") is not None:
            cam_obj.location = tuple(kf["location"])
            cam_obj.keyframe_insert(data_path="location", frame=frame)

    bpy.context.scene.camera = cam_obj
    return cam_obj


def configure_world(bg_color: list[float] | tuple[float, float, float, float]) -> None:
    world = bpy.data.worlds.new("StudioWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg_node = world.node_tree.nodes.get("Background")
    if bg_node:
        bg_node.inputs[0].default_value = tuple(bg_color)
        bg_node.inputs[1].default_value = 0.6


def configure_render(render_cfg: dict, frames_dir: Path) -> None:
    scene = bpy.context.scene
    requested_engine = render_cfg.get("engine", "CYCLES")

    # Select engine with safe fallback for Blender 3.x / 4.x
    available = [e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items]
    if requested_engine in available:
        scene.render.engine = requested_engine
    elif requested_engine == "BLENDER_EEVEE_NEXT" and "BLENDER_EEVEE" in available:
        scene.render.engine = "BLENDER_EEVEE"
    else:
        scene.render.engine = "CYCLES"

    scene.render.resolution_x = int(render_cfg.get("resolution_x", 640))
    scene.render.resolution_y = int(render_cfg.get("resolution_y", 360))
    scene.render.resolution_percentage = 100
    scene.render.fps = int(render_cfg.get("fps", 24))
    scene.frame_start = int(render_cfg.get("frame_start", 1))
    scene.frame_end = int(render_cfg.get("frame_end", 48))

    scene.render.image_settings.file_format = "PNG"
    frames_dir.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(frames_dir / "frame_")

    if scene.render.engine == "CYCLES":
        scene.cycles.device = "CPU"
        scene.cycles.samples = int(render_cfg.get("samples", 16))
        scene.cycles.use_denoising = bool(render_cfg.get("use_denoiser", False))
        scene.cycles.max_bounces = 4
        scene.cycles.diffuse_bounces = 2
        scene.cycles.glossy_bounces = 2
        scene.render.threads_mode = "AUTO"
        if hasattr(scene.cycles, "use_adaptive_sampling"):
            scene.cycles.use_adaptive_sampling = True
            scene.cycles.adaptive_threshold = 0.05

    # Ensure nice color management if AgX/Filmic is available
    try:
        scene.view_settings.view_transform = "Filmic"
    except Exception:
        pass


def main() -> None:
    args = parse_args()
    spec_path = Path(args.spec).resolve()
    frames_dir = Path(args.frames_dir).resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))

    clear_scene()
    render_cfg = spec.get("render", {})
    configure_world(render_cfg.get("background_color", [0.02, 0.03, 0.07, 1.0]))
    configure_render(render_cfg, frames_dir)

    for obj_spec in spec.get("objects", []):
        create_primitive(obj_spec)

    for light_spec in spec.get("lights", []):
        add_light(light_spec)

    add_camera(spec.get("camera", {}))

    if args.blend_out:
        blend_path = Path(args.blend_out).resolve()
        blend_path.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
        print(f"[blender] Saved scene to {blend_path}")

    if args.single_frame > 0:
        bpy.context.scene.frame_set(args.single_frame)
        bpy.context.scene.render.filepath = str(frames_dir / f"frame_{args.single_frame:04d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"[blender] Rendered single frame {args.single_frame}")
    else:
        print(
            f"[blender] Rendering frames {bpy.context.scene.frame_start}..{bpy.context.scene.frame_end} "
            f"at {bpy.context.scene.render.resolution_x}x{bpy.context.scene.render.resolution_y} "
            f"using {bpy.context.scene.render.engine}"
        )
        bpy.ops.render.render(animation=True)
        print(f"[blender] Finished rendering to {frames_dir}")


if __name__ == "__main__":
    main()
