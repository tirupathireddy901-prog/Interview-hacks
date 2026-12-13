# GhostMirror

A lightweight Android screen-mirroring overlay for Windows, built on [scrcpy](https://github.com/Genymobile/scrcpy). It wraps scrcpy's window into a borderless, always-on-top overlay that is excluded from screen capture, so it can sit on top of other apps during a screen share or recording without appearing in it.

## Features

- **Capture-excluded overlay** — uses the Windows `SetWindowDisplayAffinity` / `WDA_EXCLUDEFROMCAPTURE` API so the mirror window doesn't show up in screen shares, recordings or screenshots (Windows 10 2004+).
- **USB and Wi-Fi mirroring** — connect over USB, or switch the phone to wireless adb with one click.
- **Quality profiles** — lowest-latency, gaming (60fps), balanced and battery-friendly presets, tuned separately for USB and Wi-Fi.
- **Panic hide** — `Ctrl+Alt+H` instantly hides the overlay and the control window; press again to bring them back.
- **Resizable, frameless overlay** — drag to move, drag the edges to resize, adjustable opacity.
- **Sound passthrough** — plays the phone's audio on the PC, with an option to mute the phone's own speaker.
- **Gemini quick-tap keys** — `1` / `2` tap Gemini's mic and send buttons on the phone screen, located automatically by color so they still work if the keyboard shifts the layout.
- **Diagnostics dialog** — one click collects adb/scrcpy status and recent logs for troubleshooting.

### Keyboard shortcuts

| Keys | Action |
|---|---|
| `Ctrl+Alt+H` | Hide / show everything instantly |
| `Ctrl+Alt+L` | Landscape on / off |
| `Ctrl+Alt+Up` / `Down` | Opacity |
| `Ctrl+Alt+Q` | Stop mirroring |
| `1` / `2` | Gemini mic / send |
| `Ctrl+Alt+V` | Turn keys `1`/`2` on or off |
| `Ctrl+Alt+Drag` | Move the overlay anywhere |

## Requirements

- Windows 10 (build 19041+) or Windows 11
- Python 3.10+ (only needed if running/building from source)
- [scrcpy](https://github.com/Genymobile/scrcpy/releases) for Windows (bundles `adb.exe`)

## Getting started

**Run from source:**
```
install_dependencies.bat   # installs PySide6, one time
run_ghostmirror.bat
```

**Build a standalone .exe:**
```
build_exe.bat
```
This produces `dist\GhostMirror.exe`. Keep the `scrcpy` folder (with `scrcpy.exe` and `adb.exe`) next to it, or have scrcpy/adb on your `PATH`.

Either way, connect your phone over USB with USB debugging enabled (or set up Wi-Fi mirroring from the Connect tab), then press **START MIRROR**.

## How the capture exclusion works

Windows only lets a process apply `WDA_EXCLUDEFROMCAPTURE` to its own windows. Since scrcpy runs as a separate process, GhostMirror creates its own host window, re-parents scrcpy's window inside it, and applies the exclusion to that host — so the embedded phone mirror inherits the protection.

## Disclaimer

This project is for mirroring and controlling **your own device**. Screen-capture exclusion is a Windows feature meant for legitimate uses like DRM-protected content or password managers — don't use this to hide activity from people you're in a call or screen share with without their knowledge. You're responsible for complying with the policies of any platform, exam, or workplace you use this alongside.

## License

No license gate in this build — see the project owner for terms on redistribution.
