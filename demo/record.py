#!/usr/bin/env python3
"""Records Robin's README demo GIFs by driving the real app on a private Xvfb display.

Run `demo/record.sh [scene ...]` (or `python3 demo/record.py [scene ...]`) on Linux
with Xvfb, xcompmgr, xdotool, xwininfo, ImageMagick, ffmpeg, and Python 3 with
Pillow. Everything runs on a private virtual X11 display with an isolated
`--profile` directory and demo fixture apps/files/clipboard database, so it never
touches the user's real desktop, clipboard, or Robin data.
"""

import hashlib
import math
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
import backdrop  # noqa: E402
import desktop  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "demo" / "out"
OUT = ROOT / "docs" / "demo"
BIN = Path(os.environ.get("ROBIN_BIN", ROOT / "target" / "debug" / "robin"))
SCALE = desktop.SCALE
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def private_display(backdrop_png: Path):
    """Starts Xvfb + xcompmgr + desktop backdrop on a free private X display."""
    n = next(
        n
        for n in range(90, 200)
        if not Path(f"/tmp/.X11-unix/X{n}").exists() and not Path(f"/tmp/.X{n}-lock").exists()
    )
    proc = subprocess.Popen(
        ["Xvfb", f":{n}", "-screen", "0", f"{desktop.W}x{desktop.H}x24", "-nolisten", "tcp"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    for _ in range(50):
        if Path(f"/tmp/.X11-unix/X{n}").exists():
            break
        time.sleep(0.1)
    os.environ["DISPLAY"] = f":{n}"
    os.environ.pop("WAYLAND_DISPLAY", None)
    os.environ["XDG_SESSION_TYPE"] = "x11"
    lavapipe = Path("/usr/share/vulkan/icd.d/lvp_icd.json")
    if lavapipe.exists():
        os.environ.setdefault("VK_ICD_FILENAMES", str(lavapipe))
    procs = [proc]
    backdrop.set_root_pixmap(f":{n}", str(backdrop_png))
    if shutil.which("xcompmgr"):
        procs.append(
            subprocess.Popen(["xcompmgr"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        )
    time.sleep(0.5)
    return procs


def run(*args, **kw):
    return subprocess.run(
        [str(a) for a in args], check=True, capture_output=True, text=True, **kw
    ).stdout


class Win:
    """An X11 window: id, title, absolute position and size in device pixels."""

    def __init__(self, wid, name, x, y, w, h):
        self.id, self.name, self.x, self.y, self.w, self.h = wid, name, x, y, w, h

    def __repr__(self):
        return f"Win({self.id}, {self.name!r}, {self.x},{self.y} {self.w}x{self.h})"


def top_level():
    tree = run("xwininfo", "-root", "-children")
    return [line.split()[0] for line in tree.splitlines() if line.strip().startswith("0x")]


def window_info(wid):
    info = run("xwininfo", "-id", wid)
    field = lambda label: int(info.split(label)[1].split()[0])  # noqa: E731
    name = info.split('"')[1] if info.count('"') >= 2 else ""
    mapped = "Map State: IsViewable" in info
    return (
        Win(
            wid,
            name,
            field("Absolute upper-left X:"),
            field("Absolute upper-left Y:"),
            field("Width:"),
            field("Height:"),
        ),
        mapped,
    )


def wait_window(pred, known, timeout=20.0):
    end = time.time() + timeout
    while time.time() < end:
        for wid in top_level():
            if wid not in known:
                try:
                    w, mapped = window_info(wid)
                except subprocess.CalledProcessError:
                    continue
                if mapped and pred(w):
                    return w
        time.sleep(0.15)
    raise RuntimeError("window did not appear in time")


class App:
    """Runs the real `robin` binary against an isolated demo profile."""

    running = []

    def __init__(self, fixtures: dict):
        self.fixtures = fixtures
        # Rebuild clean seeded profile before each scene so pins/usage/history stay crisp.
        desktop.build_profile(fixtures["profile_dir"], fixtures["home_dir"])
        self.profile = fixtures["profile_dir"]
        self.env = dict(
            os.environ,
            GPUI_X11_SCALE_FACTOR=str(SCALE),
            HOME=str(fixtures["home_dir"]),
            XDG_DATA_HOME=str(fixtures["xdg_data"]),
            XDG_DATA_DIRS=str(fixtures["xdg_data"]),
            PATH=f"{fixtures['bin_dir']}:{os.environ.get('PATH', '')}",
            RUST_LOG="robin=info",
        )
        self.known = set(top_level())
        self.log = open(WORK / "app.log", "w")
        self.proc = subprocess.Popen(
            [str(BIN), f"--profile={self.profile}"],
            env=self.env,
            stdout=self.log,
            stderr=subprocess.STDOUT,
        )
        App.running.append(self)
        self.launcher = wait_window(lambda w: 600 <= w.w <= 1300 and 350 <= w.h <= 900, self.known)
        # Allow app scan + icons + first frame to settle.
        time.sleep(1.0)
        # Refresh window info in case placement moved after initial map.
        self.launcher, _ = window_info(self.launcher.id)

    def open_settings(self) -> Win:
        known = set(top_level())
        subprocess.run(
            [str(BIN), f"--profile={self.profile}", "settings"],
            env=self.env,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        win = wait_window(lambda w: w.w >= 900 and w.h >= 600, known, timeout=15.0)
        time.sleep(0.7)
        win, _ = window_info(win.id)
        return win

    @classmethod
    def close_all(cls):
        for app in list(cls.running):
            app.close()

    def close(self):
        if self not in App.running:
            return
        App.running.remove(self)
        self.proc.terminate()
        try:
            self.proc.wait(5)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        self.log.close()


def ease(t):
    return 0.5 - math.cos(math.pi * t) / 2


class Rec:
    """Drives Robin and captures composed root frames around `win`."""

    def __init__(self, win: Win, name: str, show_cursor=False):
        self.win = win
        self.name = name
        self.dir = WORK / "frames" / name
        shutil.rmtree(self.dir, ignore_errors=True)
        self.dir.mkdir(parents=True)
        self.frames = []
        self.show_cursor = show_cursor
        self.pos = (win.w * 0.85, win.h * 0.85)
        self.text = None
        self.settle = 0.08
        if not show_cursor:
            # Park pointer outside the launcher so no row shows a hover state.
            run("xdotool", "mousemove", "2", "2")

    def lp(self, lx: float, ly: float):
        """Logical coordinates inside `win` -> device pixels relative to `win`."""
        return (lx * SCALE, ly * SCALE)

    def mouse(self, p):
        run("xdotool", "mousemove", self.win.x + int(p[0]), self.win.y + int(p[1]))
        self.pos = p

    def frame(self, ms: int):
        time.sleep(self.settle)
        path = self.dir / f"{len(self.frames):04d}.bmp"
        run("magick", "import", "-window", "root", f"bmp:{path}")
        absolute = (self.pos[0] + self.win.x, self.pos[1] + self.win.y)
        self.frames.append(
            dict(
                path=path,
                ms=ms,
                at=absolute,
                show_cursor=self.show_cursor,
                caption=self.text,
            )
        )

    def pause(self, ms: int):
        self.frame(ms)

    def caption(self, text):
        self.text = text

    def goto(self, p, ms=420):
        self.show_cursor = True
        start = self.pos
        steps = max(1, ms // 40)
        for i in range(1, steps + 1):
            t = ease(i / steps)
            self.mouse((start[0] + (p[0] - start[0]) * t, start[1] + (p[1] - start[1]) * t))
            self.frame(40)

    def click(self, p=None, ms=360):
        self.show_cursor = True
        if p is not None:
            self.goto(p, ms)
        run("xdotool", "mousedown", "1")
        time.sleep(0.05)
        run("xdotool", "mouseup", "1")
        self.frame(200)

    def right_click(self, p=None, ms=360):
        self.show_cursor = True
        if p is not None:
            self.goto(p, ms)
        run("xdotool", "mousedown", "3")
        time.sleep(0.05)
        run("xdotool", "mouseup", "3")
        self.frame(260)

    def drag(self, a, b, ms=520):
        self.show_cursor = True
        self.goto(a, 320)
        run("xdotool", "mousedown", "1")
        self.frame(80)
        self.goto(b, ms)
        run("xdotool", "mouseup", "1")
        self.frame(220)

    def key(self, name: str, ms=260):
        run("xdotool", "key", name)
        self.frame(ms)

    def type(self, text: str, per_char=85):
        special = {":": "shift+semicolon"}
        for ch in text:
            if ch in special:
                run("xdotool", "key", special[ch])
            else:
                run("xdotool", "type", "--delay", "0", ch)
            self.frame(per_char)

    def clear_query(self, ms=220):
        run("xdotool", "key", "ctrl+a")
        time.sleep(0.04)
        run("xdotool", "key", "BackSpace")
        self.frame(ms)

    def save(self, pad_x=56, pad_top=44, pad_bottom=82, width=840):
        x0 = max(0, int(self.win.x - pad_x))
        y0 = max(0, int(self.win.y - pad_top))
        x1 = min(desktop.W, int(self.win.x + self.win.w + pad_x))
        y1 = min(desktop.H, int(self.win.y + self.win.h + pad_bottom))
        w, h = x1 - x0, y1 - y0

        out_w = min(width, w) // 2 * 2
        out_h = round(h * out_w / w) // 2 * 2
        arrow, (hx, hy) = cursor_sprite()

        frames_dir = self.dir / "png"
        frames_dir.mkdir()
        entries, last_hash = [], None
        for f in self.frames:
            img = Image.open(f["path"]).convert("RGB")
            if f["show_cursor"]:
                img.paste(arrow, (int(f["at"][0] - hx), int(f["at"][1] - hy)), arrow)
            img = img.crop((x0, y0, x1, y1)).resize((out_w, out_h), Image.LANCZOS)
            if f["caption"]:
                draw_caption(img, f["caption"])
            digest = hashlib.md5(img.tobytes()).hexdigest()
            if digest == last_hash:
                entries[-1][1] += f["ms"]
                continue
            last_hash = digest
            path = frames_dir / f"{len(entries):04d}.png"
            img.save(path)
            entries.append([path, f["ms"]])

        listing = self.dir / "frames.txt"
        with open(listing, "w") as fh:
            fh.write("ffconcat version 1.0\n")
            for path, ms in entries:
                fh.write(f"file '{path}'\nduration {ms / 1000:.3f}\n")
            fh.write(f"file '{entries[-1][0]}'\n")

        OUT.mkdir(parents=True, exist_ok=True)
        gif = OUT / f"{self.name}.gif"
        palette = (
            "split[a][b];"
            "[a]palettegen=stats_mode=diff:max_colors=255[p];"
            "[b][p]paletteuse=dither=sierra2_4a:diff_mode=rectangle"
        )
        run(
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            listing,
            "-vf",
            palette,
            "-loop",
            "0",
            gif,
        )
        print(f"{gif.relative_to(ROOT)}: {out_w}x{out_h}, {len(entries)} frames, {gif.stat().st_size / 1e6:.2f} MB")


def cursor_sprite():
    s = SCALE
    pts = [(0, 0), (0, 17), (4, 13), (7, 20), (9.5, 19), (6.5, 12), (12, 12)]
    img = Image.new("RGBA", (int(16 * s), int(24 * s)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    poly = [(1.5 * s + x * s, 1.5 * s + y * s) for x, y in pts]
    d.polygon(poly, fill=(20, 20, 20, 255), outline=(255, 255, 255, 255), width=int(1.4 * s))
    return img, (int(1.5 * s), int(1.5 * s))


def draw_caption(img, text):
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, max(14, img.width // 54))
    tw = d.textlength(text, font=f)
    pad_x, pad_y = f.size * 0.9, f.size * 0.5
    w, h = tw + 2 * pad_x, f.size + 2 * pad_y
    x, y = (img.width - w) / 2, img.height - h - f.size * 0.65
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(overlay).rounded_rectangle(
        (x, y, x + w, y + h), h / 2, fill=(12, 15, 22, 220), outline=(255, 255, 255, 36), width=1
    )
    img.paste(overlay, (0, 0), overlay)
    d.text((x + pad_x, y + pad_y - f.size * 0.08), text, font=f, fill=(248, 250, 252))


if __name__ == "__main__":
    import scenes

    WORK.mkdir(parents=True, exist_ok=True)
    fixtures = desktop.build_all(WORK)
    wanted = sys.argv[1:] or list(scenes.ALL)
    display = private_display(fixtures["desktop_png"])
    try:
        for name in wanted:
            print(f"recording {name}...", flush=True)
            scenes.ALL[name](fixtures)
    finally:
        App.close_all()
        for proc in reversed(display):
            proc.terminate()
