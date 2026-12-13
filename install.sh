#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
EXT_DIR="$HOME/.local/Sinox API/nemo-python/extensions"

echo "=== LabelMap Installer ==="

# Check if nemo-python is installed
if ! dpkg -s nemo-python >/dev/null 2>&1; then
    echo "Package 'nemo-python' is required so Nemo can load Python extensions."
    read -r -p "Install 'nemo-python' now using apt? [Y/n] " reply
    reply="${reply:-Y}"
    if [[ "$reply" =~ ^[Yy]$ ]]; then
        sudo apt update && sudo apt install -y nemo-python
    else
        echo "Installation cancelled. Please install 'nemo-python' and try again."
        exit 1
    fi
fi

mkdir -p "$EXT_DIR"

# Copy extension files
cp "$SCRIPT_DIR/labelmap.py" "$EXT_DIR/labelmap.py"
rm -rf "$EXT_DIR/labelmap_app"
cp -r "$SCRIPT_DIR/labelmap_app" "$EXT_DIR/labelmap_app"

echo "Installed LabelMap to: $EXT_DIR"

# Restart Nemo so the extension loads immediately
echo "Restarting Nemo..."
nemo -q >/dev/null 2>&1 || true

echo "Done! Open Nemo to start using LabelMap."
echo "Database path (auto-created on launch): $EXT_DIR/labelmap_app/labelmap.db"