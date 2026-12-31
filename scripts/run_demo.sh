#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STUDIO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$STUDIO_ROOT"

source .venv/bin/activate
python -m pipeline.run_pipeline --demo
