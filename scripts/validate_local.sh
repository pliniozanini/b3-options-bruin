#!/bin/bash
# Validates the B3 Options Intelligence pipeline structure and dependencies.
set -euo pipefail

# Get the script's directory and move to repo root
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(dirname "$SCRIPT_DIR")"
cd "$REPO_ROOT"

echo "--- Initializing Local Validation ---"

# Activate virtual environment
if [ -d ".venv" ]; then
    source .venv/bin/activate
else
    echo "Error: .venv not found."
    exit 1
fi

# Detect bruin
BRUIN_BIN=$(which bruin || echo "$HOME/.local/bin/bruin")

if ! command -v "$BRUIN_BIN" &> /dev/null; then
    echo "Error: bruin CLI not found."
    exit 1
fi

echo "Validating pipeline with bruin at: $BRUIN_BIN"
"$BRUIN_BIN" validate .

echo "--- Validation Completed ---"
