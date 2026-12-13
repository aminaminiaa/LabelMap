#!/usr/bin/env bash
set -e

EXT_DIR="$HOME/.local/share/nemo-python/extensions"
APP_DIR="$EXT_DIR/LabelMap"
DB_FILE="$APP_DIR/labelmap.db"

echo "=== Uninstalling LabelMap from Nemo ==="

rm -f "$EXT_DIR/labelmap.py"
rm -f "$APP_DIR/database.py" "$APP_DIR/ui.py" "$APP_DIR/__init__.py"
rm -rf "$APP_DIR/__pycache__"

if [ -f "$DB_FILE" ]; then
    read -r -p "Do you also want to delete your saved labels database ($DB_FILE)? [y/N]: " reply
    if [[ "$reply" =~ ^[Yy]$ ]]; then
        rm -rf "$APP_DIR"
        echo "Database and LabelMap folder removed."
    else
        echo "Database kept safely at: $DB_FILE"
    fi
else
    rm -rf "$APP_DIR"
fi

echo "Restarting Nemo..."
nemo -q || true

echo "=== LabelMap uninstalled successfully. ==="