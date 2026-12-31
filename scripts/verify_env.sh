#!/usr/bin/env bash
set -euo pipefail

echo "=== 3D Film AI Agent Studio: Environment Check ==="
for cmd in blender ffmpeg ffprobe convert xvfb-run espeak-ng python3; do
  if command -v "$cmd" >/dev/null 2>&1; then
    echo "[OK] $cmd -> $(command -v "$cmd")"
  else
    echo "[MISSING] $cmd"
  fi
done

echo ""
echo "--- Blender ---"
blender --version | head -n 2

echo "--- FFmpeg ---"
ffmpeg -version | head -n 1

echo "--- Python Venv ---"
if [[ -x ".venv/bin/python" ]]; then
  .venv/bin/python -c "import numpy, PIL, pydantic, scipy, soundfile; print('[OK] Core Python libs imported successfully')"
else
  echo "[WARN] .venv not created yet"
fi

echo "--- Hardware ---"
echo "CPUs: $(nproc)"
free -h | awk 'NR==2{print "RAM: "$2" total, "$7" available"}'
if command -v nvidia-smi >/dev/null 2>&1; then
  nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
else
  echo "GPU: None (CPU Cycles / software rendering mode)"
fi
