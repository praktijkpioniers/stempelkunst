#!/usr/bin/env bash
# Verifica virtualenv et exsequitur mandatum cum Python e venv.
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$SCRIPT_DIR/.venv"
VENV_PYTHON="$VENV_DIR/bin/python"

if [ ! -f "$VENV_PYTHON" ]; then
    echo "Error: virtual environment not found. Run ./setup_venv.sh first." >&2
    exit 1
fi

# Verifica requisita installata esse.
"$VENV_PYTHON" -c "import PIL, numpy, scipy, trimesh" 2>/dev/null || {
    echo "Error: missing dependencies. Run ./setup_venv.sh to install." >&2
    exit 1
}

exec "$VENV_PYTHON" "$@"
