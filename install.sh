#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
EXT_DIR="$HOME/.local/share/nemo-python/extensions"
APP_DIR="$EXT_DIR/LabelMap"

echo "=== Installing LabelMap for Nemo ==="

if ! command -v python3 >/dev/null 2>&1; then
    echo "Error: python3 is not installed."
    exit 1
fi

if ! dpkg -s python-nemo >/dev/null 2>&1; then
    echo "The 'python3-nemo' package is required for Nemo to load Python extensions."
    read -r -p "Install python3-nemo now using apt? [Y/n]: " reply
    reply=${reply:-Y}
    if [[ "$reply" =~ ^[Yy]$ ]]; then
        sudo apt-get update
        sudo apt-get install -y python-nemo
    else
        echo "Installation cancelled. Please install 'python3-nemo' and run install.sh again."
        exit 1
    fi
fi

mkdir -p "$APP_DIR"

cp "$SCRIPT_DIR/src/labelmap.py" "$EXT_DIR/labelmap.py"
cp "$SCRIPT_DIR/src/database.py" "$APP_DIR/database.py"
cp "$SCRIPT_DIR/src/ui.py" "$APP_DIR/ui.py"
touch "$APP_DIR/__init__.py"

echo "Files installed to:"
echo "  Entry point : $EXT_DIR/labelmap.py"
echo "  App folder  : $APP_DIR"
echo "  Database    : $APP_DIR/labelmap.db (created automatically when Nemo starts)"

echo "Restarting Nemo..."
nemo -q || true

echo "=== LabelMap installed successfully! ==="
echo "Open Nemo to start using LabelMap:"
echo "  - Add label    : Ctrl + Shift + A, then press A-Z or 0-9"
echo "  - Remove label : Ctrl + Shift + Q, then press A-Z or 0-9"