"""WLED system-tray virtual button."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
import tkinter as tk
import urllib.error
import urllib.request
from pathlib import Path
from tkinter import messagebox, ttk

import pystray
from PIL import Image, ImageDraw

APP_DIR = Path(__file__).resolve().parent
CONFIG_PATH = APP_DIR / "config.json"
DEFAULT_CONFIG = {
    "ip": "10.0.0.112",
    "preset_id": 100,
    "api_command": "",
    "startup_enabled": True,
}

_icon: pystray.Icon | None = None
_settings_open = False
_preset_cache: dict[str, tuple[float, dict]] = {}
PRESET_CACHE_TTL = 60.0
STARTUP_SHORTCUT_NAME = "WLED Button.lnk"


def load_config() -> dict:
    if CONFIG_PATH.exists():
        try:
            with CONFIG_PATH.open(encoding="utf-8") as fh:
                data = json.load(fh)
            return {**DEFAULT_CONFIG, **data}
        except (json.JSONDecodeError, OSError):
            pass
    return dict(DEFAULT_CONFIG)


def save_config(config: dict) -> None:
    with CONFIG_PATH.open("w", encoding="utf-8") as fh:
        json.dump(config, fh, indent=2)
        fh.write("\n")


def startup_shortcut_path() -> Path:
    appdata = os.environ.get("APPDATA", "")
    return (
        Path(appdata)
        / "Microsoft"
        / "Windows"
        / "Start Menu"
        / "Programs"
        / "Startup"
        / STARTUP_SHORTCUT_NAME
    )


def apply_startup_setting(enabled: bool) -> None:
    shortcut = startup_shortcut_path()
    if enabled:
        pythonw = APP_DIR / "venv" / "Scripts" / "pythonw.exe"
        script = APP_DIR / "wled_button.py"
        ps_script = APP_DIR / "create_startup_shortcut.ps1"
        if not pythonw.exists():
            raise FileNotFoundError(
                "Python environment not found. Run setup.bat first."
            )
        flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(ps_script),
                "-AppDir",
                str(APP_DIR),
                "-Pythonw",
                str(pythonw),
                "-Script",
                str(script),
                "-ShortcutPath",
                str(shortcut),
            ],
            check=True,
            creationflags=flags,
        )
    elif shortcut.exists():
        shortcut.unlink()


def create_icon_image() -> Image.Image:
    size = 64
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.ellipse((4, 4, size - 4, size - 4), fill=(255, 140, 0, 255))
    draw.ellipse((18, 14, 46, 42), fill=(255, 220, 120, 255))
    return image


def tray_title(config: dict | None = None) -> str:
    cfg = config or load_config()
    return f"WLED Button — {cfg['ip']} (preset {cfg['preset_id']})"


def update_tray_title(config: dict | None = None) -> None:
    if _icon is not None:
        _icon.title = tray_title(config)


def http_get(ip: str, path: str, timeout: float = 3) -> bytes:
    request = urllib.request.Request(f"http://{ip}{path}", method="GET")
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def http_post_json(ip: str, payload: dict | str, timeout: float = 3) -> None:
    if isinstance(payload, dict):
        body = json.dumps(payload).encode("utf-8")
    else:
        body = payload.encode("utf-8")
    request = urllib.request.Request(
        f"http://{ip}/json/state",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        response.read()


def fetch_presets(ip: str) -> dict:
    now = time.monotonic()
    cached = _preset_cache.get(ip)
    if cached and now - cached[0] < PRESET_CACHE_TTL:
        return cached[1]

    raw = http_get(ip, "/presets.json")
    presets = json.loads(raw.decode("utf-8"))
    if not isinstance(presets, dict):
        raise ValueError("Unexpected presets.json format")
    _preset_cache[ip] = (now, presets)
    return presets


def resolve_preset_command(ip: str, preset_id: int, api_command: str) -> str | dict | None:
    override = api_command.strip()
    if override:
        if override.startswith("{"):
            return json.loads(override)
        return override

    presets = fetch_presets(ip)
    entry = presets.get(str(preset_id))
    if not isinstance(entry, dict):
        return None

    win = entry.get("win")
    if isinstance(win, str) and win.strip() and not win.startswith("Please refresh"):
        return win.strip()

    # Some presets store JSON API commands as nested objects instead of win.
    for key in ("playlist", "on", "seg", "bri"):
        if key in entry:
            return None
    return None


def execute_wled_command(ip: str, command: str | dict) -> None:
    if isinstance(command, dict):
        http_post_json(ip, command)
        return

    text = command.strip()
    if text.startswith("{"):
        http_post_json(ip, json.loads(text))
        return

    # Run the preset's HTTP API command directly so it fires every click.
    http_post_json(ip, {"win": text.lstrip("&")})


def trigger_wled(_icon: pystray.Icon | None = None, _item: pystray.MenuItem | None = None) -> None:
    config = load_config()
    ip = config["ip"].strip()
    preset_id = int(config["preset_id"])
    api_command = str(config.get("api_command", ""))

    def _request() -> None:
        try:
            command = resolve_preset_command(ip, preset_id, api_command)
            if command is not None:
                execute_wled_command(ip, command)
                return

            # State-based presets: load by ID (may not re-apply if already active).
            http_get(ip, f"/win&PL={preset_id}")
        except (urllib.error.URLError, json.JSONDecodeError, ValueError, KeyError, OSError):
            pass

    threading.Thread(target=_request, daemon=True).start()


def show_settings(_icon: pystray.Icon | None = None, _item: pystray.MenuItem | None = None) -> None:
    global _settings_open
    if _settings_open:
        return
    threading.Thread(target=_settings_dialog, daemon=True).start()


def _settings_dialog() -> None:
    global _settings_open
    _settings_open = True
    config = load_config()

    root = tk.Tk()
    root.title("WLED Button Settings")
    root.resizable(False, False)
    root.attributes("-topmost", True)

    frame = ttk.Frame(root, padding=12)
    frame.grid(row=0, column=0, sticky="nsew")

    ttk.Label(frame, text="WLED IP address:").grid(row=0, column=0, sticky="w", pady=(0, 4))
    ip_var = tk.StringVar(value=config["ip"])
    ip_entry = ttk.Entry(frame, textvariable=ip_var, width=28)
    ip_entry.grid(row=1, column=0, sticky="ew", pady=(0, 10))

    ttk.Label(
        frame,
        text="Preset / virtual button ID:",
    ).grid(row=2, column=0, sticky="w", pady=(0, 4))
    preset_var = tk.StringVar(value=str(config["preset_id"]))
    preset_entry = ttk.Entry(frame, textvariable=preset_var, width=28)
    preset_entry.grid(row=3, column=0, sticky="ew", pady=(0, 10))

    ttk.Label(
        frame,
        text="API command override (optional):",
    ).grid(row=4, column=0, sticky="w", pady=(0, 4))
    command_var = tk.StringVar(value=str(config.get("api_command", "")))
    command_entry = ttk.Entry(frame, textvariable=command_var, width=28)
    command_entry.grid(row=5, column=0, sticky="ew", pady=(0, 10))

    startup_var = tk.BooleanVar(value=bool(config.get("startup_enabled", True)))
    startup_check = ttk.Checkbutton(
        frame,
        text="Run automatically when Windows starts",
        variable=startup_var,
    )
    startup_check.grid(row=6, column=0, sticky="w", pady=(0, 10))

    ttk.Label(
        frame,
        text="Leave command empty to auto-load from the WLED preset.\n"
        "Left-click tray icon → trigger  |  Right-click → menu",
        wraplength=280,
        foreground="#555555",
    ).grid(row=7, column=0, sticky="w", pady=(0, 12))

    button_row = ttk.Frame(frame)
    button_row.grid(row=8, column=0, sticky="e")

    def on_save() -> None:
        ip = ip_var.get().strip()
        preset_text = preset_var.get().strip()
        if not ip:
            messagebox.showerror("WLED Button", "IP address is required.", parent=root)
            return
        try:
            preset_id = int(preset_text)
        except ValueError:
            messagebox.showerror("WLED Button", "Preset ID must be a number.", parent=root)
            return
        if not 1 <= preset_id <= 250:
            messagebox.showerror("WLED Button", "Preset ID must be between 1 and 250.", parent=root)
            return

        saved = {
            "ip": ip,
            "preset_id": preset_id,
            "api_command": command_var.get().strip(),
            "startup_enabled": startup_var.get(),
        }
        try:
            apply_startup_setting(saved["startup_enabled"])
        except (FileNotFoundError, subprocess.CalledProcessError, OSError) as exc:
            messagebox.showerror(
                "WLED Button",
                f"Could not update startup setting:\n{exc}",
                parent=root,
            )
            return

        save_config(saved)
        _preset_cache.pop(ip, None)
        update_tray_title(saved)
        root.destroy()

    def on_close() -> None:
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)
    ttk.Button(button_row, text="Cancel", command=on_close).grid(row=0, column=0, padx=(0, 8))
    ttk.Button(button_row, text="Save", command=on_save).grid(row=0, column=1)

    ip_entry.focus_set()
    root.mainloop()
    _settings_open = False


def quit_app(_icon: pystray.Icon, _item: pystray.MenuItem) -> None:
    _icon.stop()


def main() -> None:
    global _icon

    config = load_config()

    menu = pystray.Menu(
        pystray.MenuItem("Trigger preset", trigger_wled, default=True),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Settings...", show_settings),
        pystray.MenuItem("Quit", quit_app),
    )

    _icon = pystray.Icon(
        "wled-button",
        create_icon_image(),
        tray_title(config),
        menu,
    )
    _icon.run()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
