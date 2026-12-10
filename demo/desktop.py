#!/usr/bin/env python3
"""Builds the demo backdrop wallpaper, fake app catalog with crisp icons,
demo file tree, fake plocate script, and seeded Robin profile (config,
usage history, and rich clipboard database)."""

import io
import json
import os
import shutil
import sqlite3
import stat
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1680, 1160
SCALE = 1.5

FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"


def _font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def make_desktop_backdrop(out_path: Path):
    """Subtle dark slate desktop wallpaper with a softly blurred code editor
    window in the background so Robin's dark frosted panel stands out."""
    img = Image.new("RGB", (W, H), (15, 20, 30))
    d = ImageDraw.Draw(img)

    # Soft radial-style layered gradient (deep navy -> subtle plum/teal glow)
    for y in range(H):
        t = y / H
        r = int(18 + 18 * t)
        g = int(26 + 10 * (1 - abs(2 * t - 1)))
        b = int(42 + 24 * t)
        d.line([(0, y), (W, y)], fill=(r, g, b))

    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((120, -140, 980, 620), fill=(35, 110, 145, 70))
    gd.ellipse((760, 420, 1780, 1260), fill=(155, 42, 72, 65))
    gd.ellipse((-120, 520, 660, 1200), fill=(52, 62, 130, 55))
    glow = glow.filter(ImageFilter.GaussianBlur(120))
    img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")

    # Subtle background desktop window (dimmed editor) for realism
    win = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    wd = ImageDraw.Draw(win)
    wx0, wy0, wx1, wy1 = 90, 70, W - 90, H - 70
    wd.rounded_rectangle((wx0, wy0, wx1, wy1), 16, fill=(13, 17, 25, 175), outline=(255, 255, 255, 22), width=2)
    wd.rounded_rectangle((wx0, wy0, wx1, wy0 + 42), 16, fill=(20, 25, 36, 200))
    wd.rectangle((wx0, wy0 + 26, wx1, wy0 + 42), fill=(20, 25, 36, 200))
    for i, col in enumerate(((235, 95, 87, 170), (242, 190, 79, 170), (96, 196, 84, 170))):
        cx = wx0 + 24 + i * 22
        cy = wy0 + 21
        wd.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill=col)

    # Sidebar & fake code lines in background window
    wd.rectangle((wx0, wy0 + 42, wx0 + 220, wy1), fill=(11, 14, 21, 165))
    f_mono = _font(FONT_MONO, 17)
    code_lines = [
        ("pub fn search(&mut self, raw: &str, usage: &Usage) -> Vec<Hit> {", (145, 185, 235, 95)),
        ("    let query = Query::parse(raw, &self.keywords);", (190, 205, 225, 80)),
        ("    let mut candidates = Vec::with_capacity(64);", (190, 205, 225, 80)),
        ("    for provider in &self.providers {", (160, 195, 230, 85)),
        ("        provider.search(&query, &mut ctx, &mut candidates);", (190, 205, 225, 80)),
        ("    }", (160, 195, 230, 85)),
        ("    rank::sort(&mut candidates, &query, usage, now_ms);", (230, 150, 165, 90)),
        ("    candidates.into_iter().take(limit).collect()", (190, 205, 225, 80)),
        ("}", (145, 185, 235, 95)),
    ]
    for idx in range(28):
        text, col = code_lines[idx % len(code_lines)]
        y = wy0 + 70 + idx * 32
        if y > wy1 - 36:
            break
        wd.text((wx0 + 255, y), f"{idx + 1:>2}   {text}", font=f_mono, fill=col)

    # Subtle top menu bar
    wd.rectangle((0, 0, W, 32), fill=(10, 13, 20, 190))
    f_ui = _font(FONT_BOLD, 14)
    wd.text((20, 8), "Workspace  ·  robin", font=f_ui, fill=(220, 228, 240, 140))
    wd.text((W - 140, 8), "Tue 10:42 AM", font=f_ui, fill=(220, 228, 240, 140))

    img = Image.alpha_composite(img.convert("RGBA"), win).convert("RGB")
    img.save(out_path)


def make_app_icon(path: Path, bg_top, bg_bot, glyph, fg=(255, 255, 255), font_size=56):
    """Generates a crisp 128x128 rounded-square app icon PNG."""
    size = 128
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    grad = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(size):
        t = y / (size - 1)
        c = tuple(int(bg_top[i] * (1 - t) + bg_bot[i] * t) for i in range(3)) + (255,)
        gd.line([(0, y), (size, y)], fill=c)

    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle((6, 6, size - 7, size - 7), 28, fill=255)
    img.paste(grad, (0, 0), mask)

    d = ImageDraw.Draw(img)
    d.rounded_rectangle((6, 6, size - 7, size - 7), 28, outline=(255, 255, 255, 55), width=2)
    f = _font(FONT_BOLD, font_size)
    bbox = d.textbbox((0, 0), glyph, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text(((size - tw) / 2 - bbox[0], (size - th) / 2 - bbox[1] - 2), glyph, font=f, fill=fg + (255,))
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)


def make_clipboard_sample_png() -> tuple[bytes, int, int]:
    """Creates a clean 520x300 chart/card PNG for the clipboard image preview."""
    w, h = 520, 300
    img = Image.new("RGBA", (w, h), (18, 24, 38, 255))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((12, 12, w - 12, h - 12), 14, fill=(24, 32, 48, 255), outline=(65, 82, 112, 255), width=2)
    f_title = _font(FONT_BOLD, 18)
    f_sub = _font(FONT_REG, 13)
    d.text((32, 28), "Launcher Latency (p95, ms)", font=f_title, fill=(240, 244, 252, 255))
    d.text((32, 54), "Warm show -> painted frame across 20 runs", font=f_sub, fill=(148, 163, 184, 255))

    bars = [
        ("macOS", 1.3, (232, 52, 78)),
        ("Windows", 5.8, (59, 130, 246)),
        ("Keystroke", 3.6, (34, 197, 94)),
        ("Search 10k", 1.2, (168, 85, 247)),
    ]
    base_y = 248
    for i, (label, val, col) in enumerate(bars):
        x0 = 46 + i * 112
        bh = int(val * 24)
        d.rounded_rectangle((x0, base_y - bh, x0 + 68, base_y), 8, fill=col + (255,))
        d.text((x0 + 12, base_y - bh - 22), f"{val:.1f}ms", font=f_sub, fill=(226, 232, 240, 255))
        d.text((x0 + 4, base_y + 10), label, font=f_sub, fill=(175, 188, 208, 255))

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue(), w, h


def build_apps(xdg_data: Path):
    apps_dir = xdg_data / "applications"
    icons_dir = xdg_data / "icons" / "hicolor" / "128x128" / "apps"
    apps_dir.mkdir(parents=True, exist_ok=True)
    icons_dir.mkdir(parents=True, exist_ok=True)

    catalog = [
        ("vscode", "Visual Studio Code", "Code Editor", "code;editor;ide;vsc;", (0, 122, 204), (0, 90, 165), "</>", 46),
        ("firefox", "Firefox", "Web Browser", "browser;web;internet;", (255, 113, 57), (229, 46, 113), "FF", 50),
        ("terminal", "Terminal", "Command Line Shell", "shell;console;bash;zsh;", (34, 42, 56), (17, 22, 30), ">_", 52),
        ("figma", "Figma", "Interface Design Tool", "design;ui;vector;", (162, 89, 255), (242, 78, 30), "Fg", 52),
        ("slack", "Slack", "Team Messaging", "chat;team;messages;", (74, 21, 75), (54, 197, 240), "#", 64),
        ("obsidian", "Obsidian", "Knowledge Base & Notes", "notes;markdown;wiki;", (124, 58, 237), (76, 29, 149), "Ob", 50),
        ("spotify", "Spotify", "Music & Podcasts", "music;audio;songs;", (30, 215, 96), (20, 150, 68), "Sp", 50),
        ("wechat", "微信", "WeChat · Messaging", "wechat;wx;chat;messaging;", (7, 193, 96), (5, 150, 74), "W", 58),
        ("netease-music", "网易云音乐", "NetEase Cloud Music", "music;wyy;cloudmusic;", (220, 38, 38), (165, 22, 28), "♪", 60),
        ("docker", "Docker Desktop", "Containers & Kubernetes", "containers;devops;", (29, 99, 237), (14, 65, 180), "Dk", 50),
        ("mail", "Mail", "Email Client", "email;inbox;messages;", (37, 99, 235), (29, 78, 216), "@", 62),
        ("files", "Files", "File Manager", "explorer;finder;folders;", (245, 158, 11), (217, 119, 6), "Fl", 50),
    ]

    for key, name, comment, keywords, top, bot, glyph, fsz in catalog:
        icon_name = f"demo-{key}"
        make_app_icon(icons_dir / f"{icon_name}.png", top, bot, glyph, font_size=fsz)
        desktop_file = (
            "[Desktop Entry]\n"
            "Type=Application\n"
            f"Name={name}\n"
            f"Comment={comment}\n"
            f"Keywords={keywords}\n"
            f"Icon={icon_name}\n"
            f"Exec=/bin/true {key}\n"
        )
        (apps_dir / f"{key}.desktop").write_text(desktop_file, encoding="utf-8")


def build_home_and_plocate(home_dir: Path, bin_dir: Path):
    """Creates a realistic demo home directory and a stand-in `plocate` script
    that searches it (exercising Robin's real Linux file-search backend)."""
    files_to_create = {
        "Desktop/launch-notes.md": "# Launch checklist\n",
        "Documents/Q3-Revenue-Report.pdf": "%PDF-1.4 demo\n",
        "Documents/Product-Roadmap-2026.pdf": "%PDF-1.4 demo\n",
        "Documents/Architecture-Notes.md": "# Architecture\n",
        "Documents/Budget-Summary.xlsx": "demo\n",
        "Downloads/Robin-1.0.0-macos.zip": "PK demo\n",
        "Downloads/invoice-2026-11.pdf": "%PDF-1.4 demo\n",
        "projects/robin/Cargo.toml": "[workspace]\n",
        "projects/robin/README.md": "# Robin\n",
        "projects/robin/.gitignore": "/target/\n",
        "projects/robin/src/main.rs": "fn main() {}\n",
        "projects/bluesnap/Cargo.toml": "[workspace]\n",
        "projects/bluesnap/README.md": "# BlueSnap\n",
        "projects/design-docs/q3-engineering-report.md": "# Q3 Engineering Report\n",
        "projects/design-docs/report-q3-notes.txt": "Q3 report notes\n",
    }
    for rel, content in files_to_create.items():
        p = home_dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")

    bin_dir.mkdir(parents=True, exist_ok=True)
    plocate = bin_dir / "plocate"
    plocate.write_text(
        f"""#!/usr/bin/env python3
import fnmatch, os, sys

root = {str(home_dir)!r}
args = sys.argv[1:]
limit = 200
if "-l" in args:
    i = args.index("-l")
    limit = int(args[i + 1])
words = args[args.index("--") + 1:] if "--" in args else [a for a in args if not a.startswith("-")]

matches = []
for dirpath, dirnames, filenames in os.walk(root):
    for name in sorted(dirnames) + sorted(filenames):
        low = name.lower()
        ok = True
        for w in words:
            wl = w.lower()
            if any(ch in wl for ch in "*?["):
                if not fnmatch.fnmatch(low, wl):
                    ok = False
                    break
            elif wl not in low:
                ok = False
                break
        if ok:
            matches.append(os.path.join(dirpath, name))
            if len(matches) >= limit:
                break
    if len(matches) >= limit:
        break

if not matches:
    sys.exit(1)
sys.stdout.buffer.write(b"\\0".join(m.encode("utf-8") for m in matches) + b"\\0")
""",
        encoding="utf-8",
    )
    plocate.chmod(plocate.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def build_profile(profile_dir: Path, home_dir: Path):
    cfg_dir = profile_dir / "config"
    data_dir = profile_dir / "data"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    data_dir.mkdir(parents=True, exist_ok=True)

    config = {
        "version": 1,
        "hotkey": "Alt+Space",
        "startAtLogin": False,
        "rows": 5,
        "providers": {
            "apps": True,
            "calculator": True,
            "webSearches": True,
            "quickLinks": True,
            "open": True,
            "commands": True,
            "systemCommands": True,
            "files": True,
        },
        "webSearches": [
            {"id": "google", "name": "Google", "keyword": "g", "url": "https://www.google.com/search?q={query}"},
            {"id": "github", "name": "GitHub", "keyword": "gh", "url": "https://github.com/search?q={query}"},
            {"id": "bing", "name": "Bing", "keyword": "b", "url": "https://www.bing.com/search?q={query}"},
            {"id": "baidu", "name": "Baidu", "keyword": "bd", "url": "https://www.baidu.com/s?wd={query}"},
        ],
        "quickLinks": [
            {"id": "docs", "name": "Team Docs", "keyword": "docs", "url": "https://docs.robin.dev"},
            {"id": "linear", "name": "Linear Issue", "keyword": "linear", "url": "https://linear.app/team/issue/{query}"},
            {"id": "prs", "name": "Open Pull Requests", "keyword": "prs", "url": "https://github.com/pulls"},
        ],
        "appAliases": {},
        "hiddenApps": [],
        "extraAppFolders": [],
        "clipboard": {
            "enabled": True,
            "hotkey": "Ctrl+Alt+C",
            "keepDays": 30,
            "maxEntries": 5000,
            "excludedApps": ["1Password", "KeePassXC"],
            "showSkipped": True,
        },
        "snippets": {
            "expandAsYouType": True,
            "excludedApps": ["1Password"],
            "items": [
                {"id": "sig", "name": "Email signature", "trigger": ";sig", "text": "Best regards,\nAlex Chen · Engineering", "autoExpand": True},
                {"id": "meet", "name": "Meeting notes", "trigger": ";meet", "text": "# Meeting ({{date}})\n\n- Attendees: {{cursor}}\n- Action items:", "autoExpand": True},
                {"id": "pr", "name": "PR checklist", "trigger": ";pr", "text": "## Summary\n{{cursor}}\n\n- [ ] cargo test --workspace", "autoExpand": True},
                {"id": "date", "name": "Today's date", "trigger": ";date", "text": "{{date}}", "autoExpand": True},
                {"id": "now", "name": "Date and time", "trigger": ";now", "text": "{{datetime}}", "autoExpand": True},
            ],
        },
    }
    (cfg_dir / "config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")

    now = int(time.time() * 1000)

    # Seed usage.db so empty-query launcher displays a natural top-5 app list
    usage_db = data_dir / "usage.db"
    if usage_db.exists():
        usage_db.unlink()
    conn = sqlite3.connect(usage_db)
    conn.executescript(
        """
        PRAGMA journal_mode = WAL;
        PRAGMA user_version = 1;
        CREATE TABLE item_use (
            item_id TEXT PRIMARY KEY,
            count INTEGER NOT NULL,
            last_used INTEGER NOT NULL
        ) WITHOUT ROWID;
        CREATE TABLE query_pick (
            query_prefix TEXT NOT NULL,
            item_id TEXT NOT NULL,
            count INTEGER NOT NULL,
            last_used INTEGER NOT NULL,
            PRIMARY KEY (query_prefix, item_id)
        ) WITHOUT ROWID;
        CREATE INDEX query_pick_last_used ON query_pick (last_used);
        """
    )
    top_apps = [
        ("app:vscode.desktop", 18, now - 60_000),
        ("app:terminal.desktop", 15, now - 120_000),
        ("app:firefox.desktop", 12, now - 240_000),
        ("app:figma.desktop", 9, now - 360_000),
        ("app:obsidian.desktop", 7, now - 480_000),
        ("app:slack.desktop", 5, now - 600_000),
    ]
    conn.executemany("INSERT INTO item_use (item_id, count, last_used) VALUES (?, ?, ?)", top_apps)
    conn.commit()
    conn.close()

    # Seed clipboard.db with rich text, image, URL, file list, pinned, and skipped entries
    clip_db = data_dir / "clipboard.db"
    if clip_db.exists():
        clip_db.unlink()
    conn = sqlite3.connect(clip_db)
    conn.executescript(
        """
        PRAGMA journal_mode = WAL;
        PRAGMA user_version = 1;
        CREATE TABLE clip (
            id TEXT PRIMARY KEY,
            kind INTEGER NOT NULL,
            dedup_key TEXT,
            created_at INTEGER NOT NULL,
            last_copied_at INTEGER NOT NULL,
            source_app TEXT,
            pinned INTEGER NOT NULL DEFAULT 0,
            text TEXT NOT NULL,
            html TEXT,
            image_png BLOB,
            image_width INTEGER,
            image_height INTEGER,
            files TEXT,
            size_bytes INTEGER NOT NULL
        );
        CREATE UNIQUE INDEX clip_dedup ON clip (dedup_key) WHERE dedup_key IS NOT NULL;
        CREATE INDEX clip_last_copied ON clip (last_copied_at);
        """
    )

    deploy_text = (
        "# Production deploy config (v1.0.0)\n"
        "Endpoint: https://api.robin.dev/v1/deploy\n"
        "Region: us-west-2 (canary 10% -> 100%)\n"
        "\n"
        "{\n"
        '  "release": "v1.0.0",\n'
        '  "notarized": true,\n'
        '  "targets": ["macos-arm64", "windows-x64"]\n'
        "}\n"
        "\n"
        "Verify with: curl -fsS https://api.robin.dev/health"
    )
    pinned_cmd = "cargo test --workspace --locked && cargo clippy --all-targets"
    staging_cmd = "scripts/deploy.sh --env staging --region us-west-2 --wait"
    release_url = "https://github.com/KevinWang15/robin/releases"
    docs_url = "https://docs.rs/gpui/latest/gpui/"
    png_bytes, pw, ph = make_clipboard_sample_png()
    doc_files = [
        str(home_dir / "Documents" / "Q3-Revenue-Report.pdf"),
        str(home_dir / "Documents" / "Product-Roadmap-2026.pdf"),
    ]

    entries = [
        # (id, kind, dedup_key, at, source_app, pinned, text, html, png, w, h, files, size_bytes)
        ("clip-pin-1", 0, f"t:{pinned_cmd}", now - 900_000, "Terminal", 1, pinned_cmd, None, None, None, None, None, len(pinned_cmd)),
        ("clip-txt-1", 0, f"t:{deploy_text}", now - 120_000, "VS Code", 0, deploy_text, None, None, None, None, None, len(deploy_text)),
        ("clip-img-1", 1, "i:demo000000000001", now - 300_000, "BlueSnap", 0, f"Image {pw}×{ph}", None, png_bytes, pw, ph, None, len(png_bytes)),
        ("clip-url-1", 0, f"t:{release_url}", now - 540_000, "Firefox", 0, release_url, None, None, None, None, None, len(release_url)),
        ("clip-file-1", 2, "f:" + "\x01".join(doc_files), now - 780_000, "Files", 0, "\n".join(doc_files), None, None, None, None, json.dumps(doc_files), sum(len(x) for x in doc_files)),
        ("clip-skip-1", 3, None, now - 1_200_000, "1Password", 0, "marked private by the app (org.nspasteboard.ConcealedType)", None, None, None, None, None, 0),
        ("clip-txt-2", 0, f"t:{staging_cmd}", now - 1_600_000, "Terminal", 0, staging_cmd, None, None, None, None, None, len(staging_cmd)),
        ("clip-url-2", 0, f"t:{docs_url}", now - 2_400_000, "Firefox", 0, docs_url, None, None, None, None, None, len(docs_url)),
    ]
    conn.executemany(
        """
        INSERT INTO clip (id, kind, dedup_key, created_at, last_copied_at, source_app, pinned, text, html, image_png, image_width, image_height, files, size_bytes)
        VALUES (?1, ?2, ?3, ?4, ?4, ?5, ?6, ?7, ?8, ?9, ?10, ?11, ?12, ?13)
        """,
        entries,
    )
    conn.commit()
    conn.close()


def build_all(work_dir: Path) -> dict:
    # Keep the fake HOME and profile at a clean, checkout-independent path so
    # recorded GIFs never expose the host repo path or username.
    env_dir = Path(os.environ.get("ROBIN_DEMO_ENV", "/tmp/robin-demo"))
    shutil.rmtree(env_dir, ignore_errors=True)
    env_dir.mkdir(parents=True, exist_ok=True)

    desktop_png = work_dir / "desktop.png"
    make_desktop_backdrop(desktop_png)

    xdg_data = env_dir / "xdg"
    home_dir = env_dir / "home"
    bin_dir = env_dir / "bin"
    profile_dir = env_dir / "profile"

    build_apps(xdg_data)
    build_home_and_plocate(home_dir, bin_dir)
    build_profile(profile_dir, home_dir)

    return {
        "desktop_png": desktop_png,
        "xdg_data": xdg_data,
        "home_dir": home_dir,
        "bin_dir": bin_dir,
        "profile_dir": profile_dir,
    }


if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "out"
    out.mkdir(parents=True, exist_ok=True)
    build_all(out)
    print("Built demo fixtures in", out)
