#!/bin/bash
set -euo pipefail

# Get the script's directory and move to repo root
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(dirname "$SCRIPT_DIR")"
cd "$REPO_ROOT"

echo "--- Initializing Local Run ---"

# Activate virtual environment
if [ -d ".venv" ]; then
    source .venv/bin/activate
else
    echo "Error: .venv not found. Please run setup first."
    exit 1
fi

# Detect bruin
BRUIN_BIN=$(which bruin || echo "$HOME/.local/bin/bruin")

if ! command -v "$BRUIN_BIN" &> /dev/null; then
    echo "Error: bruin CLI not found."
    exit 1
fi

echo "Using bruin at: $BRUIN_BIN"

# Validate
echo "Validating pipeline..."
"$BRUIN_BIN" validate .

# Run
echo "Executing pipeline..."
"$BRUIN_BIN" run .

echo "--- Run Completed Successfully ---"
