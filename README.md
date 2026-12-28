# Robin

A fast keyboard launcher, clipboard history manager, snippet expander, and file finder for Windows and macOS, written in Rust with [GPUI](https://github.com/KevinWang15/gpui).

| | |
|---|---|
| **App search**: fuzzy, prefix & Chinese Pinyin matching, plus `Tab` actions<br>![App search](docs/demo/app-search.gif) | **Calculator**: instant math, functions & constants in the search bar<br>![Calculator](docs/demo/calculator.gif) |
| **Clipboard history**: text, images, files, private skips, prefix filters & highlighted search<br>![Clipboard history](docs/demo/clipboard-search.gif) | **Clipboard preview & actions**: select any substring to copy, `Ctrl/Cmd+P` to pin, `Tab` for actions<br>![Clipboard actions](docs/demo/clipboard-actions.gif) |
| **File search** (`f`): OS file index with multi-word & wildcard queries<br>![File search](docs/demo/file-search.gif) | **Folder browsing**: type a path (`~/`, `C:\`) to filter and drill into folders<br>![Folder browsing](docs/demo/folder-browse.gif) |
| **Snippets, web searches & quick links**: templates, keywords (`gh`, `g`, `b`, `bd`) & `{query}` links<br>![Snippets and web search](docs/demo/snippets-web.gif) | **Settings**: native GPUI window with live shortcut recorder & validation<br>![Settings](docs/demo/settings.gif) |

These are recorded from the real app by `demo/record.sh` (see
[Demo recordings](#demo-recordings)).

Press the hotkey (**Alt+Space** on Windows/Linux, **Option+Space** on macOS), then:

- **App search** opens to your most-used apps before you type a character, and narrows as you type:
  - exact, prefix, word-start, substring, fuzzy, and **Chinese Pinyin** matching (initials like `wx` → 微信, `wyy` → 网易云音乐, or full spelling like `weixin`).
  - **learned ranking** per query prefix (stored in `usage.db`), decaying over time so frequent picks rise to the top without getting stuck forever.
  - custom app **aliases**, **hidden apps**, and **extra app folders** configurable in Settings.
- **Quick run & actions**:
  - **Enter** runs the selected result; **Ctrl+2–9** (**⌘2–9** on macOS) runs visible rows 2 through 9 directly without arrowing down.
  - **Tab** (or **Ctrl/Cmd+K**) opens the action panel for the selected result (e.g. Open, Show in folder, Run as administrator, Copy name, Copy path).
  - **Esc** closes the action panel or dismisses the launcher; clicking outside or locking the session also hides it.
- **Calculator**: type an expression anywhere in the search bar (`(1920 * 1080) / 1000000`, `sqrt(2) * 100`, `2^16 - 1`, `pi * 12^2`) — supports `+ - * / % ^`, `x`/`×`/`÷`, thousands separators, constants `pi` and `e`, and functions `sqrt`, `abs`, `round`, `floor`, `ceil`, `sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `ln`, `log`, `log2`, `exp`. Press **Enter** to copy the result.
- **Clipboard history**: open directly with **Ctrl+Alt+C** (**Option+Cmd+C** on macOS) or type `cb ` in the launcher:
  - **every copy accounted for**: text (with HTML preserved when present), images (PNG/DIB/TIFF), and file lists are stored locally in SQLite + content-addressed blobs; copies skipped for a reason (private/concealed clipboard markers from password managers, transient items, size cap, or excluded apps) can appear dimmed with the exact reason so nothing disappears silently, and private markers can optionally be overridden in Settings (`clipboard.ignorePrivateMarkers`) when buggy software marks normal copies private by mistake.
  - **literal multi-word search** matches every word literally across text, filenames, and source app names, highlighting matches in both the list and the live preview pane.
  - **prefix filters**: `img:`, `file:`, and `url:` narrow by entry kind.
  - **selectable preview pane**: drag-select any part of a text entry and press **Ctrl/Cmd+C** (or right-click for **Copy**, **Select All**, **Copy All**) to copy just that slice without leaving the window.
  - **Enter** pastes into the previously focused app (on macOS, falls back to copy-only if Accessibility permission isn't granted), **Ctrl/Cmd+C** copies without pasting, **Ctrl/Cmd+P** pins/unpins to the top (pinned entries are exempt from retention pruning), **Ctrl+Delete** (**⌘⌫** on macOS) deletes, and **Tab** opens the entry's action panel.
- **File search** (`f <words>`): queries the native OS file index — **Everything** on Windows, **Spotlight** (`mdfind`) on macOS, and **plocate/locate** on Linux. Supports multi-word queries (`f report q3`) and wildcards (`f *.pdf`). Press **Enter** to open, **Ctrl/Cmd+Enter** to reveal in Explorer/Finder, or **Tab** for more actions.
- **Folder browsing**: type a path (`/`, `~/`, `C:\`, `\\server\`) to browse directories inline — filter by typing, press **Enter** on a folder to drill into it, **Ctrl/Cmd+Enter** to open the folder in the OS file manager, and start a name with `.` to reveal hidden dotfiles on demand.
- **Snippets**:
  - type `sn ` to browse and insert snippets from the launcher, or type a snippet's **trigger** (like `;sig`, `;meet`, `;date`) in any app to **expand as you type** (Windows keyboard hook / macOS `CGEventTap`, skipping password/secure fields and active CJK IME composition).
  - dynamic placeholders: `{{cursor}}` (places the caret after expansion), `{{date}}`, `{{time}}`, `{{datetime}}`, `{{date:FORMAT}}`, and `{{clipboard}}`.
- **Web searches & quick links**:
  - built-in search keywords **`g`** (Google), **`gh`** (GitHub), **`b`** (Bing), and **`bd`** (Baidu), plus custom web searches and fallback searches when nothing else matches.
  - **Quick Links** with optional `{query}` substitution (e.g. `linear ROB-42` → `https://linear.app/team/issue/ROB-42`).
  - bare URLs (`example.com`, `https://...`) open directly in the default browser.
- **Commands**: `Robin Settings`, `Reload Apps`, `About Robin`, `Quit Robin`, and OS system commands (Lock, Sleep, Sign Out, Restart, Shut Down — destructive commands ask for a second **Enter** to confirm).
- **Native GPUI Settings** (`Robin Settings`, tray/menu bar menu, or `robin settings`): six pages (**General**, **Search**, **Apps**, **Snippets**, **Clipboard**, **Advanced**) with a live global-shortcut recorder that suspends active hotkeys while recording and validates conflicts before saving.

Robin lives in the system tray (Windows/Linux) or menu bar (macOS) with no taskbar button or Dock icon, and supports **Start with Windows** / **Open at Login** (off by default).

### CLI & configuration

```text
robin                     start (or show the running instance)
robin toggle|show|settings|quit
                            control the running instance over local IPC
                            (bind `robin toggle` to a desktop shortcut on Wayland)
robin --background        start hidden (used by start-at-login)
robin --profile=DIR       store config, data, cache, and logs under DIR
robin --perf=FILE         append show/keystroke latency samples as JSONL
```

Settings live in `config.json` in the OS config directory (`%APPDATA%\robin\` on Windows, `~/Library/Application Support/robin/` on macOS, `~/.config/robin/` on Linux). Usage history (`usage.db`), clipboard history (`clipboard.db` + `clipboard/`), and logs (`logs/robin.log`, `logs/crash.log`) live in the OS local data directory.

## Layout

```
crates/
  core/       robin-core: pure Rust with no OS or UI code. Query parser, fuzzy +
              Chinese Pinyin matcher, usage-weighted ranking, expression calculator,
              SQLite usage & clipboard stores, snippet expansion engine, file/folder
              and web/command providers, config validation, and 10k-app search bench.
  platform/   robin-platform: all OS APIs behind platform modules.
              window.rs     pre-created frameless window show/hide/place/paint_now
              apps/         Windows AppsFolder, macOS .app bundles, Linux .desktop + icons
              clipboard/    Windows listener, macOS NSPasteboard poll, paste-into-target
              files/        Everything IPC (Windows), Spotlight mdfind (macOS), plocate (Linux)
              snippets/     Windows keyboard hook, macOS CGEventTap & Unicode insertion
              autostart.rs, instance.rs, open.rs, paths.rs, tray.rs
  app/        robin: the GPUI frontend.
              launcher/     search window, IME-aware query field, action panel, split
                            clipboard view with selectable text preview
              settings/     native GPUI settings window (6 pages + shortcut recorder)
              app.rs, hotkeys.rs, execute.rs, icons.rs, perf.rs, assets.rs
packaging/    app icons (.ico, .icns, PNGs) and macOS bundle / notarization scripts
docs/         design.md, clipboard.md, snippets.md, files.md, macos-linux-catch-up.md,
              and recorded demo GIFs in docs/demo/
demo/         reproducible Xvfb demo recorder (record.sh, record.py, desktop.py, scenes.py)
```

## Building

```sh
cargo run --release -p robin
```

- **Windows**: MSVC toolchain (the GPUI fork embeds precompiled Direct3D shaders, so cross-checking with `x86_64-pc-windows-gnu` also works from Linux). For instant file search (`f `), install [Everything](https://www.voidtools.com/) and keep it running in the background.
- **macOS**: Xcode (GPUI compiles Metal shaders; run `xcodebuild -downloadComponent MetalToolchain` if `xcrun metal` is missing). Use `packaging/macos/package.sh` to build `Robin.app` (`LSUIElement`, menu bar only).
  - **Accessibility permission**: needed on macOS for pasting clipboard items back into the previous app and for snippet insertion / expand-as-you-type. Without it, clipboard history still works in copy-only mode and Robin shows a hint in Settings.
- **Linux**: needs `libxkbcommon-x11-dev`, `libwayland-dev`, `libvulkan-dev`, `libfontconfig-dev`, `libfreetype-dev`, `libxcb1-dev`, `libx11-xcb-dev`, and `libssl-dev` (plus `plocate` for `f ` file search).

`cargo test --workspace --locked` runs all core, platform, and app unit/integration tests.
`RUST_LOG=robin=debug` writes detailed timings and lifecycle events to `<data>/logs/robin.log`.

### Demo recordings

`demo/record.sh [scene ...]` builds Robin and re-records the GIFs in `docs/demo/` (all 8 scenes by default, about 1.5 minutes). It runs on Linux and needs `Xvfb`, `xcompmgr`, `xdotool`, `xwininfo`, ImageMagick (`magick`), `ffmpeg`, and Python 3 with `Pillow`. Everything runs on a private virtual X11 display with an isolated `--profile` directory, fixture apps/files, stand-in `plocate`, and a seeded clipboard SQLite database, so it never touches your real desktop, clipboard, or Robin data. Scratch files go to `demo/out/`.

## Performance

The search window is created once at startup, kept hidden, and shown/hidden via OS window calls (`ShowWindow` + `DWMWA_CLOAK` on Windows, `NSPanel` alpha-cloak on macOS, X11 map/unmap on Linux) rather than recreated per hotkey (which costs 65–115 ms in GPUI). Both Windows and macOS paint synchronously right after input (`paint_now`) instead of waiting for the next vsync tick.

**Windows 11** (Intel iGPU, `--perf`):

| metric | p50 | p95 |
|---|---:|---:|
| hotkey → frame presented | 1.4 ms | 5.8 ms |
| keystroke → results frame (`paint_now`) | 0.8 ms | 3.6 ms |
| keystroke → results frame (stock GPUI vsync) | 6.3 ms | 9.8 ms |
| GPUI layout + paint | 0.5 ms | 1.0 ms |

**macOS** (Apple Silicon, release build, native blur enabled, 20 warm show/hide cycles):

| metric | p50 | p95 |
|---|---:|---:|
| show → frame presented (`paint_now`) | 0.92 ms | 1.30 ms |
| show results | 0.18 ms | 0.26 ms |
| GPUI layout + paint | 0.26 ms | 0.38 ms |
| GPUI layout + paint + present | 0.38 ms | 0.58 ms |

App scan on macOS (191 `.app` bundles): **50 ms** (cold first show: **11.9 ms**).

**Core search engine** (`cargo bench --locked -p robin-core --bench search` over **10,000** mixed Latin & Chinese apps, catalog built in 23.1 ms):

| query | p50 | p95 |
|---|---:|---:|
| `vsc` (fuzzy) | 0.12 ms | 0.15 ms |
| `studio` (prefix) | 0.18 ms | 0.21 ms |
| `yinyue` (full Pinyin) | 0.20 ms | 0.25 ms |
| `yy` (Pinyin initials) | 0.63 ms | 0.99 ms |
| `音乐` (Chinese) | 0.91 ms | 1.70 ms |

## Known limitations

- **Linux**: X11 works for the launcher, settings, app discovery, file search (`plocate`), and folder browsing, but clipboard capture/paste and snippet insertion/expansion are not implemented yet on Linux, and native Wayland window show/global hotkeys are not yet supported (bind `robin toggle` in your desktop shortcut settings on X11). See [docs/macos-linux-catch-up.md](docs/macos-linux-catch-up.md) for the full platform status matrix.
- **Windows file search**: `f ` requires [Everything](https://www.voidtools.com/) running in the background.
- **Default shortcut**: `Alt+Space` / `Option+Space` can conflict with system window menus or IME switchers in some setups; change it live in **Settings → General**.
