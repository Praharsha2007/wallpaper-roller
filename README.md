# wallpaper-roller

A simple bash script that automatically changes your desktop wallpaper every 5 minutes by picking a random image from your wallpaper folder (`~/Pictures/Wallpapers`) and applying it with `ryogami`.

## Requirements

- `ryogami` (with the `ryogami` daemon running)
- `bash` and `find`

## Usage

Make the script executable (if not already):

```bash
chmod +x wallpaper-roller.sh
```

Run it in the foreground (changes wallpaper every 5 minutes / 300 seconds):

```bash
./wallpaper-roller.sh
```

### Options

- `-d, --dir <path>`: Use a custom wallpaper directory (default: `~/Pictures/Wallpapers`)
- `-i, --interval <sec>`: Change interval in seconds (default: `300`)
- `-1, --once`: Change the wallpaper once and exit
- `-h, --help`: Show help

Examples:

```bash
# Change once right now
./wallpaper-roller.sh --once

# Change every 10 minutes from a custom folder
./wallpaper-roller.sh -d ~/Pictures/MyWalls -i 600
```

## Running Automatically in the Background

You can run it as a background user service with `systemd`:

1. Create `~/.config/systemd/user/wallpaper-roller.service`:

```ini
[Unit]
Description=Automatic Wallpaper Roller
After=graphical-session.target

[Service]
ExecStart=/home/harsha/Desktop/opensource/wallpaper-roller/wallpaper-roller.sh
Restart=on-failure

[Install]
WantedBy=default.target
```

2. Enable and start it:

```bash
systemctl --user daemon-reload
systemctl --user enable --now wallpaper-roller.service
```
# wallpaper-roller
