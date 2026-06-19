# WLED Button

A small Windows system-tray app that triggers a WLED preset from your PC — like pressing a virtual button on the controller.

Useful when you have a WLED preset set up as an API macro (for example `P1=1&P2=2&PL=~` to cycle modes) and want one-click access from the taskbar without opening the WLED app.

## Requirements

- Windows 10/11
- [Python 3](https://python.org) (with **Add to PATH** enabled during install)
- WLED on the same local network

## Quick start

1. Double-click **`setup.bat`**
2. It creates a virtual environment, installs dependencies, adds a startup shortcut, and launches the app
3. Look for the orange tray icon near the clock

To run manually later, use **`run.bat`**.

## Usage

| Action | Result |
|--------|--------|
| **Left-click** tray icon | Trigger the configured WLED preset |
| **Right-click** tray icon | Open menu (Settings, Quit) |

In **Settings**, the **Run automatically when Windows starts** checkbox is on by default. Uncheck it to run only for the current session — after a reboot, the app will not start until you run `run.bat` or `setup.bat` again.

The app runs silently — no toast notifications on each click.

## Configuration

Settings are stored in `config.json` and can be edited from the tray menu (**Settings...**) or directly in the file.

```json
{
  "ip": "10.0.0.112",
  "preset_id": 100,
  "api_command": "",
  "startup_enabled": true
}
```

| Field | Description |
|-------|-------------|
| `ip` | WLED controller IP on your LAN |
| `preset_id` | Preset / virtual button ID in WLED (1–250) |
| `api_command` | Optional override. Leave empty to auto-load the command from WLED |
| `startup_enabled` | When `true`, app starts automatically at Windows login (default) |

### API-command presets

If your preset is an **API command** (not “use current state”), the app reads `/presets.json` from WLED and runs the `win` command directly each click. That way actions like `P1=1&P2=2&PL=~` fire every time, not just the first time.

If auto-load fails, set `api_command` manually to match what’s in WLED, for example:

```text
P1=1&P2=2&PL=~
```

## WLED setup (example)

1. In WLED, create a preset (e.g. ID **100**)
2. Uncheck **Use current state**
3. Enter your API command, e.g. `P1=1&P2=2&PL=~`
4. Point this app at that preset ID in Settings

See the [WLED HTTP API docs](https://kno.wled.ge/interfaces/http-api/) for more commands.

## Files

| File | Purpose |
|------|---------|
| `wled_button.py` | Tray application |
| `setup.bat` | First-time install + enable startup |
| `run.bat` | Start the app (no console window) |
| `run-debug.bat` | Start with console visible (for troubleshooting) |
| `uninstall.bat` | Remove the startup shortcut |
| `config.json` | Your IP and preset settings |

## Remove startup

1. Run **`uninstall.bat`** to remove the login shortcut
2. Right-click the tray icon → **Quit**

## Troubleshooting

**Tray icon doesn’t appear**  
Run `setup.bat` again, or use `run-debug.bat` to see errors in a console window.

**Works once, then stops**  
Your preset is probably an API macro. Leave `api_command` empty so the app auto-loads it, or paste the command into Settings manually.

**Can’t reach WLED**  
Check that the IP is correct, WLED is powered on, and your PC is on the same network.

**Python not found**  
Install Python 3 and enable “Add python.exe to PATH”, then run `setup.bat` again.

## License

MIT — use and modify freely.
