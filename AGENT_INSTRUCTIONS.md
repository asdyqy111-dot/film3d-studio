# Agent Instructions: 3D Animated Film Studio

You are operating inside `/home/antigravity/film3d-studio`.

## How to Produce a 3D Animated Film

1. **Design the Film Specification (`FilmSpec`)**
   - Review the schema in `agent/schema.py`.
   - Write a valid JSON file to `projects/<slug>/film_spec.json`.
   - Include `title`, `slug`, `synopsis`, `render`, `camera` (with optional `keyframes`), `lights`, `objects` (primitives, PBR materials, emission, `keyframes`), and `audio` (narration text and music mood).

2. **Render & Assemble**
   ```bash
   source .venv/bin/activate
   python -m pipeline.run_pipeline --spec projects/<slug>/film_spec.json
   ```

3. **Verify Output**
   - Check the final video at `renders/final/<slug>.mp4`.
   - Inspect saved `.blend` files at `projects/<slug>/<slug>.blend` for further refinement or custom Python `bpy` extensions.

4. **Single-Frame Preview (Fast Check)**
   ```bash
   blender --background --python blender/render_film.py -- \
     --spec projects/<slug>/film_spec.json \
     --frames-dir renders/previews/<slug> \
     --single-frame 1
   ```
