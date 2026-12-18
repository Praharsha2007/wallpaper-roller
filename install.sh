#!/usr/bin/env bash
# Install the Wallpaper Roller desktop entry for the current user.
set -euo pipefail

SRC_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
TARGET_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
TARGET_FILE="$TARGET_DIR/wallpaper-roller.desktop"

mkdir -p "$TARGET_DIR"

# Point the launcher at wherever this checkout actually lives.
sed "s|^Exec=.*|Exec=$SRC_DIR/wallpaper_roller_gui.py|" \
  "$SRC_DIR/wallpaper-roller.desktop" > "$TARGET_FILE"

echo "Installed $TARGET_FILE"

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$TARGET_DIR" >/dev/null 2>&1 || true
fi
