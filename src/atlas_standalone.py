"""Standalone RE1MON ATLAS false-color viewer using live screen capture."""

from __future__ import annotations

import base64
import io
import json
import threading
import tempfile
import time
from pathlib import Path

import mss
import webview
from PIL import Image, ImageGrab


ROOT = Path(__file__).resolve().parent
HTML = ROOT / "atlas_ui.html"
SCOPES_HTML = ROOT / "scopes_ui.html"
_selector_window = None
_main_window = None
_scopes_window = None
_closing = False
_capture_bbox = None
_desktop_bounds = None


class SelectorAPI:
    def __init__(self):
        self.bbox = None

    def set_region(self, left, top, right, bottom):
        if right - left >= 8 and bottom - top >= 8:
            self.bbox = (int(left), int(top), int(right), int(bottom))
        if _selector_window is not None:
            _selector_window.destroy()

    def cancel(self):
        if _selector_window is not None:
            _selector_window.destroy()


class DesktopAPI:
    def __init__(self):
        self.start_x = self.start_y = 0

    def close(self):
        global _closing
        _closing = True
        for window in (_scopes_window, _main_window):
            if window is not None:
                window.destroy()

    def open_scopes(self):
        global _scopes_window
        if _scopes_window is None:
            _scopes_window = webview.create_window(
                "RE1MON ATLAS Scopes", SCOPES_HTML.as_uri(), js_api=ScopeAPI(),
                width=900, height=360, min_size=(520, 260), resizable=True,
                frameless=True, easy_drag=False, shadow=False, on_top=True,
            )

    def begin_drag(self):
        if _main_window is not None:
            self.start_x, self.start_y = _main_window.x, _main_window.y

    def drag_window(self, dx, dy):
        if _main_window is not None:
            self.start_x += int(dx)
            self.start_y += int(dy)
            _main_window.move(self.start_x, self.start_y)


class ScopeAPI:
    def __init__(self):
        self.start_x = self.start_y = 0

    def close(self):
        global _scopes_window
        if _scopes_window is not None:
            _scopes_window.destroy()
            _scopes_window = None

    def begin_drag(self):
        if _scopes_window is not None:
            self.start_x, self.start_y = _scopes_window.x, _scopes_window.y

    def drag_window(self, dx, dy):
        if _scopes_window is not None:
            self.start_x += int(dx)
            self.start_y += int(dy)
            _scopes_window.move(self.start_x, self.start_y)


def select_region():
    with mss.MSS() as screen:
        monitor = screen.monitors[0]
        try:
            shot = screen.grab(monitor)
            image = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
        except Exception:
            image = ImageGrab.grab(all_screens=True)

    api = SelectorAPI()
    with tempfile.TemporaryDirectory(prefix="re1mon_selector_") as temp_dir:
        image_path = Path(temp_dir) / "screen.jpg"
        selector_path = Path(temp_dir) / "selector.html"
        image.save(image_path, format="JPEG", quality=88)
        image_data = base64.b64encode(image_path.read_bytes()).decode("ascii")
        selector_html = """<!doctype html><html><body style='margin:0;overflow:hidden;background:#000;cursor:crosshair'>
<img src='data:image/jpeg;base64,__IMAGE_DATA__' style='position:absolute;inset:0;width:100vw;height:100vh;object-fit:fill;user-select:none'>
<div id='instruction' style='position:fixed;left:50%;top:24px;transform:translateX(-50%);padding:14px 20px;background:#000d;color:#fff;font:24px/1.35 Segoe UI,sans-serif;letter-spacing:.08em;text-transform:uppercase;text-align:left;pointer-events:none;opacity:0'>Drag to select screen region<br><span style='font-size:18px;letter-spacing:.1em;opacity:.82'>Press Esc to cancel</span></div>
<div id='box' style='position:absolute;border:2px solid white;display:none;pointer-events:none'></div>
<script>
let start=null; const box=document.getElementById('box'),instruction=document.getElementById('instruction');
document.addEventListener('pointerdown',e=>{start=[e.clientX,e.clientY];instruction.style.opacity='0';box.style.display='block';});
document.addEventListener('pointermove',e=>{if(!start){instruction.style.opacity='1';instruction.style.left=(e.clientX+16)+'px';instruction.style.top=(e.clientY+16)+'px';instruction.style.transform='none';return}const x=Math.min(start[0],e.clientX),y=Math.min(start[1],e.clientY),w=Math.abs(e.clientX-start[0]),h=Math.abs(e.clientY-start[1]);Object.assign(box.style,{left:x+'px',top:y+'px',width:w+'px',height:h+'px'});});
document.addEventListener('pointerup',e=>{if(!start)return;const x=Math.min(start[0],e.clientX),y=Math.min(start[1],e.clientY),r=Math.max(start[0],e.clientX),b=Math.max(start[1],e.clientY);start=null;window.pywebview.api.set_region(x,y,r,b);});
document.addEventListener('keydown',e=>{if(e.key==='Escape')window.pywebview.api.cancel();});
</script></body></html>""".replace("__IMAGE_DATA__", image_data)
        selector_path.write_text(selector_html, encoding="utf-8")
        global _selector_window
        window = webview.create_window(
            "Select Screen Region", selector_path.as_uri(), js_api=api,
            x=monitor["left"], y=monitor["top"], width=monitor["width"],
            height=monitor["height"], frameless=True, resizable=False,
            shadow=False, hidden=True, focus=False, on_top=True,
            background_color="#000000",
        )
        window.events.loaded += lambda: window.show()
        _selector_window = window
        webview.start(gui="edgechromium")

    if api.bbox is None:
        return None
    left, top, right, bottom = api.bbox
    return (left + monitor["left"], top + monitor["top"], right + monitor["left"], bottom + monitor["top"])


def window_overlaps_source(window, bbox):
    try:
        left, top = int(window.x), int(window.y)
        right, bottom = left + int(window.width), top + int(window.height)
        return not (right <= bbox[0] or left >= bbox[2] or bottom <= bbox[1] or top >= bbox[3])
    except Exception:
        return False


def safe_window_position(bbox, desktop, width, height):
    left, top, right, bottom = bbox
    candidates = ((right + 16, max(desktop["top"], top)),
                  (left - width - 16, max(desktop["top"], top)),
                  (max(desktop["left"], left), bottom + 16),
                  (max(desktop["left"], left), top - height - 16))
    for x, y in candidates:
        if x >= desktop["left"] and y >= desktop["top"] and x + width <= desktop["left"] + desktop["width"] and y + height <= desktop["top"] + desktop["height"]:
            return x, y
    return None


def build_scope_data(image):
    pixels = image.convert("RGB")
    width, height = pixels.size
    data = {key: [] for key in ("luma", "red", "green", "blue")}
    for x in range(width):
        values = {key: [] for key in data}
        for y in range(0, height, 2):
            r, g, b = pixels.getpixel((x, y))
            values["red"].append(r / 255.0); values["green"].append(g / 255.0); values["blue"].append(b / 255.0)
            values["luma"].append((0.2126*r + 0.7152*g + 0.0722*b) / 255.0)
        for key, samples in values.items():
            samples.sort()
            data[key].append([round(samples[int((len(samples)-1)*q/8)], 4) for q in range(9)])
    data["width"] = width
    return data


def stream_capture(window, bbox):
    left, top, right, bottom = bbox
    previous = None
    last_scope = 0.0
    shown = False
    with mss.MSS() as screen:
        window.events.loaded.wait()
        while not _closing:
            shot = screen.grab({"left": left, "top": top, "width": right-left, "height": bottom-top})
            image = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
            previous = image.copy()
            image.thumbnail((960, 720), Image.Resampling.BILINEAR)
            buffer = io.BytesIO(); image.save(buffer, format="JPEG", quality=85)
            encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
            window.evaluate_js(f"window.setLiveFrame('data:image/jpeg;base64,{encoded}')")
            if not shown:
                window.show(); shown = True
            if _scopes_window is not None and time.perf_counter() - last_scope >= 0.28:
                scope = image.copy(); scope.thumbnail((240, 180), Image.Resampling.BILINEAR)
                _scopes_window.evaluate_js(f"window.setScopeData({json.dumps(build_scope_data(scope), separators=(',', ':'))})")
                last_scope = time.perf_counter()
            time.sleep(0.12)


def main():
    bbox = select_region()
    if bbox is None:
        return
    with mss.MSS() as screen:
        desktop = screen.monitors[0]
    aspect = (bbox[2]-bbox[0]) / max(1, bbox[3]-bbox[1])
    width = min(1056, desktop["width"] - 80)
    height = min(desktop["height"] - 190, max(220, round(width / aspect)))
    window_width, window_height = width + 44, height + 150
    position = safe_window_position(bbox, desktop, window_width, window_height) or (desktop["left"], desktop["top"])
    global _main_window, _capture_bbox, _desktop_bounds
    _capture_bbox, _desktop_bounds = bbox, desktop
    window = webview.create_window("RE1MON ATLAS False Color", HTML.as_uri(), js_api=DesktopAPI(),
        width=window_width, height=window_height, x=position[0], y=position[1], min_size=(520, 360),
        resizable=True, frameless=True, easy_drag=False, on_top=True, hidden=True, background_color="#000000")
    _main_window = window
    threading.Thread(target=stream_capture, args=(window, bbox), daemon=True).start()
    webview.start(gui="edgechromium", debug=False)


if __name__ == "__main__":
    main()
