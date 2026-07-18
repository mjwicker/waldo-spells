#!/usr/bin/env bash
# Install Firefox native-messaging host for Waldo Spells (Linux + macOS).
# One-time per machine. Extension id must match: waldo-spells@waldo.local
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
HOST_PY="$ROOT/native_host/waldo_spells_host.py"
TEMPLATE="$ROOT/native_host/waldo_spells_host.json.in"
CONFIG="$ROOT/native_host/host_config.json"

if [[ ! -f "$HOST_PY" ]]; then
  echo "ERROR: host script missing at $HOST_PY" >&2
  exit 1
fi

chmod +x "$HOST_PY"

# Prefer project venv python when present
if [[ -x "$ROOT/venv/bin/python" ]]; then
  PYTHON="$ROOT/venv/bin/python"
elif [[ -x "$ROOT/.venv/bin/python" ]]; then
  PYTHON="$ROOT/.venv/bin/python"
else
  PYTHON="$(command -v python3)"
fi

# Writable launcher with absolute shebang-style exec (Firefox wants absolute path)
LAUNCHER="$ROOT/native_host/waldo_spells_host"
cat > "$LAUNCHER" <<EOF
#!/usr/bin/env bash
exec "$PYTHON" "$HOST_PY" "\$@"
EOF
chmod +x "$LAUNCHER"

printf '%s\n' "{\"python\": \"${PYTHON//\\/\\\\}\", \"repo\": \"${ROOT//\\/\\\\}\"}" > "$CONFIG"

# Firefox native-messaging-hosts directory
if [[ "$(uname -s)" == "Darwin" ]]; then
  NMH_DIR="${HOME}/Library/Application Support/Mozilla/NativeMessagingHosts"
else
  NMH_DIR="${HOME}/.mozilla/native-messaging-hosts"
fi
mkdir -p "$NMH_DIR"

# Escape path for JSON
json_escape() {
  python3 -c 'import json,sys; print(json.dumps(sys.argv[1]))' "$1"
}
HOST_PATH_JSON=$(json_escape "$LAUNCHER")
# Strip surrounding quotes for sed replacement of @HOST_PATH@
HOST_PATH_ESC=${HOST_PATH_JSON:1:-1}

sed "s|@HOST_PATH@|${HOST_PATH_ESC}|g" "$TEMPLATE" > "$NMH_DIR/waldo_spells_host.json"

echo "Installed native host manifest:"
echo "  $NMH_DIR/waldo_spells_host.json"
echo "Host launcher:"
echo "  $LAUNCHER"
echo "Python:"
echo "  $PYTHON"
echo
echo "Smoke:"
"$LAUNCHER" --ping
echo
echo "Reload the Waldo Spells extension in about:debugging if already loaded."
