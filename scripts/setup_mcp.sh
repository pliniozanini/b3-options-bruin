#!/usr/bin/env bash
set -euo pipefail

# Function to print messages
log() {
    echo "[setup_mcp] $*"
}

# Activate virtual environment if present
if [[ -f ".venv/bin/activate" ]]; then
    log "Activating virtual environment"
    source .venv/bin/activate
fi

# Ensure required Python packages are installed
log "Ensuring required Python packages are installed"
pip install --quiet mcp duckdb

# Determine the absolute path to the MCP server script
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MCP_SERVER_PATH="${SCRIPT_DIR}/../mcp_duckdb_server.py"
log "MCP server path: ${MCP_SERVER_PATH}"

# Determine opencode config path
OPENCODE_CONFIG="${HOME}/.config/opencode/opencode.json"
if [[ -z "${XDG_CONFIG_HOME:-}" ]]; then
    if [[ -d "${HOME}/.config" ]]; then
        OPENCODE_CONFIG="${HOME}/.config/opencode/opencode.json"
    fi
else
    OPENCODE_CONFIG="${XDG_CONFIG_HOME}/opencode/opencode.json"
fi
log "Opencode config path: ${OPENCODE_CONFIG}"

# Create config directory if it doesn't exist
mkdir -p "$(dirname "${OPENCODE_CONFIG}")"

# Initialize config if it doesn't exist
if [[ ! -f "${OPENCODE_CONFIG}" ]]; then
    log "Creating new opencode config"
    echo '{}' > "${OPENCODE_CONFIG}"
fi

# Read existing config
CONFIG=$(cat "${OPENCODE_CONFIG}")

# Check if duckdb MCP is already configured
if echo "${CONFIG}" | grep -q '"duckdb"'; then
    log "DuckDB MCP already configured. Skipping."
    exit 0
fi

# Prepare the new MCP entry
# We need to insert it into the JSON. Using jq would be ideal but we don't want to depend on it.
# Instead, we'll do a simple sed-like replacement by adding a new key.
# However, to avoid JSON formatting issues, we'll use Python to manipulate the JSON.
log "Adding DuckDB MCP configuration"
python3 - <<'END' "${OPENCODE_CONFIG}" "${MCP_SERVER_PATH}"
import json
import sys
config_path = sys.argv[1]
mcp_server_path = sys.argv[2]
with open(config_path, 'r') as f:
    config = json.load(f)
if 'duckdb' not in config:
    config['duckdb'] = {
        "command": "python",
        "args": [mcp_server_path],
        "env": {
            "DUCKDB_PATH": "data/local.duckdb"
        }
    }
    with open(config_path, 'w') as f:
        json.dump(config, f, indent=2)
    print("DuckDB MCP configured successfully.")
else:
    print("DuckDB MCP already exists.")
END

log "Setup complete. Please restart your AI assistant for the MCP to take effect."