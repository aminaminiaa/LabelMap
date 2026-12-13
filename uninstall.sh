#!/usr/bin/env bash
set -e

EXT_DIR="$HOME/.local/Sinox API/nemo-python/extensions"
DB_FILE="$EXT_DIR/labelmap_app/labelmap.db"

echo "=== LabelMap Uninstaller ==="

if [ -f "$DB_FILE" ]; then
    read -r -p "Do you want to back up your database to ~/labelmap_backup.db before removing? [Y/n] " reply
    reply="${reply:-Y}"
    if [[ "$reply" =~ ^[Yy]$ ]]; then
        cp "$DB_FILE" "$HOME/labelmap_backup.db"
        echo "Database backed up to: $HOME/labelmap_backup.db"
    fi
fi

rm -f "$EXT_DIR/labelmap.py"
rm -rf "$EXT_DIR/labelmap_app"

echo "Removed LabelMap from: $EXT_DIR"

# Restart Nemo
echo "Restarting Nemo..."
nemo -q >/dev/null 2>&1 || true

echo "LabelMap has been uninstalled."