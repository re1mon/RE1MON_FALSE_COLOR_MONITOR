# RE1MON ATLAS False Color Monitor

Live screen analysis for exposure, contrast, and composition.

RE1MON ATLAS False Color Monitor is a portable Windows tool that lets you select any region of your screen and view it as live false color. It is designed for quick cinematography, lighting, look-development, and viewport checks without changing the source application.

## Features

- Live screen-region capture
- False color exposure visualization with an IRE reference gradient
- Notan view for simplified value and composition checks
- Optional floating Luma, RGB, and RGB Parade scopes
- Borderless, resizable windows
- Portable Windows release with no installer

## Use

1. Download the latest portable ZIP from the [Releases](https://github.com/re1mon/RE1MON_FALSE_COLOR_MONITOR/releases/latest) page.
2. Extract it anywhere.
3. Run `RE1MON_ATLAS_FALSE_COLOR.exe`.
4. Drag a rectangle around the screen region you want to monitor.
5. Move or resize the monitor window as needed.

The monitor samples the screen region live. It does not record or save the captured screen content.

## Source layout

```text
src/       Application Python code and HTML interfaces
assets/    Application icon
build/     Portable Windows build script
dist/      Local PyInstaller output, excluded from Git
```

## Build from source

From the project root in PowerShell:

```powershell
python -m pip install -r requirements.txt
powershell -ExecutionPolicy Bypass -File .\build\build_atlas_portable.ps1
```

The portable application is generated in `dist/RE1MON_ATLAS_FALSE_COLOR/`.

## License

The project code is released under the [MIT License](LICENSE). Third-party dependencies retain their own licenses; see [THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt).
