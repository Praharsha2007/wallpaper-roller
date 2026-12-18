#!/usr/bin/env bash
set -euo pipefail

WALLPAPER_DIR="${WALLPAPER_DIR:-$HOME/Pictures/Wallpapers}"
INTERVAL="${INTERVAL:-300}"
ONCE=false
NETWORK=false
NETWORK_REPO="https://github.com/dharmx/walls.git"
NETWORK_CACHE_DIR="${XDG_CACHE_HOME:-$HOME/.cache}/wallpaper-roller/walls"

usage() {
  cat <<EOF
Usage: $(basename "$0") [OPTIONS]

Randomly cycles through images in a wallpaper folder or from dharmx/walls using ryogami.

Options:
  -d, --dir <path>       Wallpaper directory (default: \$HOME/Pictures/Wallpapers)
  -i, --interval <sec>   Seconds between changes (default: 300)
  -n, --network          Use wallpapers from the internet (dharmx/walls repo)
  -1, --once             Change wallpaper once and exit
  -h, --help             Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    -d|--dir)
      if [[ $# -lt 2 ]]; then
        echo "Error: $1 requires a directory path." >&2
        exit 1
      fi
      WALLPAPER_DIR="$2"
      shift 2
      ;;
    -i|--interval)
      if [[ $# -lt 2 ]]; then
        echo "Error: $1 requires a number of seconds." >&2
        exit 1
      fi
      INTERVAL="$2"
      shift 2
      ;;
    -1|--once)
      ONCE=true
      shift
      ;;
    -n|--network)
      NETWORK=true
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
done

if ! [[ "$INTERVAL" =~ ^[0-9]+$ ]] || (( 10#$INTERVAL < 1 )); then
  echo "Error: --interval must be a positive integer number of seconds (got: $INTERVAL)." >&2
  exit 1
fi
INTERVAL=$(( 10#$INTERVAL ))

sync_network_walls() {
  if ! command -v git >/dev/null 2>&1; then
    echo "Error: 'git' command not found in PATH." >&2
    exit 1
  fi

  mkdir -p "$(dirname "$NETWORK_CACHE_DIR")"
  if [[ -d "$NETWORK_CACHE_DIR/.git" ]]; then
    echo "Updating dharmx/walls in $NETWORK_CACHE_DIR..."
    git -C "$NETWORK_CACHE_DIR" pull --ff-only || echo "Warning: git pull failed, using cached wallpapers." >&2
  else
    echo "Cloning dharmx/walls into $NETWORK_CACHE_DIR..."
    git clone --depth 1 "$NETWORK_REPO" "$NETWORK_CACHE_DIR"
  fi
  WALLPAPER_DIR="$NETWORK_CACHE_DIR"
}

if [[ "$NETWORK" == true ]]; then
  sync_network_walls
elif [[ ! -d "$WALLPAPER_DIR" ]]; then
  echo "Error: Wallpaper directory not found: $WALLPAPER_DIR" >&2
  exit 1
fi

if ! command -v ryogami >/dev/null 2>&1; then
  echo "Error: 'ryogami' command not found in PATH." >&2
  exit 1
fi

last_wallpaper=""

pick_and_set() {
  local -a images=()
  while IFS= read -r -d '' file; do
    images+=("$file")
  done < <(find "$WALLPAPER_DIR" -path "*/.git" -prune -o -type f \
    \( -iname "*.jpg" -o -iname "*.jpeg" -o -iname "*.png" -o -iname "*.webp" -o -iname "*.bmp" -o -iname "*.gif" \) \
    -print0)

  if [[ ${#images[@]} -eq 0 ]]; then
    echo "Error: No images found in $WALLPAPER_DIR" >&2
    return 1
  fi

  local chosen
  if [[ ${#images[@]} -eq 1 ]]; then
    chosen="${images[0]}"
  else
    while true; do
      chosen="${images[RANDOM % ${#images[@]}]}"
      [[ "$chosen" != "$last_wallpaper" ]] && break
    done
  fi

  if ryogami wallpaper set "$chosen"; then
    last_wallpaper="$chosen"
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] Set wallpaper: $chosen"
  else
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] Failed to set wallpaper: $chosen" >&2
    return 1
  fi
}

if [[ "$ONCE" == true ]]; then
  pick_and_set
  exit $?
fi

echo "Starting wallpaper-roller (dir: $WALLPAPER_DIR, interval: ${INTERVAL}s)"
while true; do
  pick_and_set || true
  sleep "$INTERVAL"
done
