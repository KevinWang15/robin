"""The README demo scenes for Robin (recorded by demo/record.py)."""

from record import App, Rec


def app_search(fixtures):
    app = App(fixtures)
    try:
        r = Rec(app.launcher, "app-search")
        r.caption("Most used apps on open")
        r.pause(950)

        r.caption("Fuzzy & prefix app search")
        r.type("vsc", per_char=110)
        r.pause(700)

        r.clear_query()
        r.caption("Chinese Pinyin initials & full spelling")
        r.type("wx", per_char=120)
        r.pause(750)

        r.clear_query()
        r.type("wyy", per_char=110)
        r.pause(750)

        r.clear_query()
        r.caption("Tab opens the action panel")
        r.type("fig", per_char=100)
        r.pause(350)
        r.key("Tab", ms=550)
        r.key("Down", ms=420)
        r.key("Down", ms=420)
        r.pause(750)
        r.key("Escape", ms=350)
        r.save()
    finally:
        app.close()


def calculator(fixtures):
    app = App(fixtures)
    try:
        r = Rec(app.launcher, "calculator")
        r.caption("Instant math in the search bar")
        r.type("(1920 * 1080) / 1000000", per_char=70)
        r.pause(900)

        r.clear_query()
        r.caption("Functions & constants: sqrt, pi, ^")
        r.type("sqrt(2) * 100", per_char=80)
        r.pause(850)

        r.clear_query()
        r.type("2^16 - 1", per_char=95)
        r.pause(850)

        r.clear_query()
        r.type("pi * 12^2", per_char=90)
        r.pause(1100)
        r.save()
    finally:
        app.close()


def clipboard_search(fixtures):
    app = App(fixtures)
    try:
        r = Rec(app.launcher, "clipboard-search")
        r.caption("cb opens clipboard history with live preview")
        r.type("cb ", per_char=110)
        r.pause(800)

        r.caption("Text, images, files, and private skips — all accounted for")
        r.key("Down", ms=700)  # deploy text
        r.key("Down", ms=850)  # image preview
        r.key("Down", ms=600)  # URL
        r.key("Down", ms=650)  # file list
        r.key("Down", ms=800)  # 1Password skipped entry

        r.caption("Prefix filters: img:, url:, file:")
        r.type("img:", per_char=95)
        r.pause(900)

        for _ in range(4):
            r.key("BackSpace", ms=55)
        r.type("url:", per_char=95)
        r.pause(850)

        for _ in range(4):
            r.key("BackSpace", ms=55)
        r.caption("Literal word search highlights matches in list & preview")
        r.type("deploy", per_char=90)
        r.pause(1150)
        r.save()
    finally:
        app.close()


def clipboard_actions(fixtures):
    app = App(fixtures)
    try:
        r = Rec(app.launcher, "clipboard-actions", show_cursor=True)
        r.caption("Select and copy any part of the preview")
        r.type("cb ", per_char=95)
        r.key("Down", ms=550)  # multi-line deploy config entry

        # Drag across the URL on line 2 of the preview pane
        r.drag(r.lp(468, 122), r.lp(684, 122), ms=560)
        r.pause(550)
        # Ctrl+C copies the selection and flashes "Copied" in the preview footer
        r.key("ctrl+c", ms=900)

        r.caption("Ctrl+P pins entries to the top")
        # Return focus to the list via the search bar, then pin
        r.click(r.lp(220, 44), ms=260)
        r.show_cursor = False
        r.key("ctrl+p", ms=950)

        r.caption("Tab opens Paste, Copy, Pin, Delete")
        r.key("Tab", ms=550)
        r.key("Down", ms=380)
        r.key("Down", ms=380)
        r.pause(900)
        r.save()
    finally:
        app.close()


def file_search(fixtures):
    app = App(fixtures)
    try:
        r = Rec(app.launcher, "file-search")
        r.caption("f searches the OS file index (Everything / Spotlight / plocate)")
        r.type("f ", per_char=110)
        r.pause(650)

        r.type("report q3", per_char=90)
        r.pause(850)
        r.key("Down", ms=420)
        r.key("Tab", ms=550)
        r.key("Down", ms=380)
        r.pause(700)
        r.key("Escape", ms=260)

        r.clear_query()
        r.caption("Wildcards work too: f *.pdf")
        r.type("f *.pdf", per_char=90)
        r.pause(1100)
        r.save()
    finally:
        app.close()


def folder_browse(fixtures):
    app = App(fixtures)
    try:
        r = Rec(app.launcher, "folder-browse")
        r.caption("Type a path to browse folders instantly")
        r.type("~/", per_char=120)
        r.pause(750)

        r.caption("Filter entries and press Enter to drill down")
        r.type("proj", per_char=100)
        r.pause(450)
        r.key("Return", ms=750)

        r.type("rob", per_char=100)
        r.pause(450)
        r.key("Return", ms=750)

        r.caption("Hidden dotfiles appear on demand")
        r.type(".g", per_char=110)
        r.pause(1050)
        r.save()
    finally:
        app.close()


def snippets_web(fixtures):
    app = App(fixtures)
    try:
        r = Rec(app.launcher, "snippets-web")
        r.caption("sn searches snippets with triggers & dynamic templates")
        r.type("sn ", per_char=105)
        r.pause(650)
        r.key("Down", ms=500)
        r.key("Down", ms=500)
        r.pause(550)

        r.clear_query()
        r.caption("Web search keywords: gh, g, b, bd")
        r.type("gh rust gpui", per_char=85)
        r.pause(800)

        r.clear_query()
        r.type("g rust traits", per_char=85)
        r.pause(750)

        r.clear_query()
        r.caption("Custom quick links with optional {query}")
        r.type("linear ROB-42", per_char=85)
        r.pause(1050)
        r.save()
    finally:
        app.close()


def settings_window(fixtures):
    app = App(fixtures)
    try:
        # Hide the launcher first so Settings sits cleanly over the desktop backdrop.
        import subprocess, time
        subprocess.run(["xdotool", "key", "Escape"], capture_output=True)
        time.sleep(0.25)
        win = app.open_settings()
        r = Rec(win, "settings", show_cursor=True)
        r.caption("Native GPUI Settings — General")
        r.pause(900)

        # Sidebar tabs (width 210, titlebar 38, header ~60, items spaced ~36px)
        tabs = [
            ("Search — providers, web searches & quick links", 156),
            ("Apps — aliases, hidden apps & folders", 192),
            ("Snippets — expand as you type & templates", 228),
            ("Clipboard — retention, exclusions & skips", 264),
            ("Advanced — data folders, logs & usage", 300),
        ]
        for label, ly in tabs:
            r.caption(label)
            r.click(r.lp(95, ly), ms=360)
            r.pause(850)

        r.save(pad_x=44, pad_top=36, pad_bottom=72, width=840)
    finally:
        app.close()


ALL = {
    "app-search": app_search,
    "calculator": calculator,
    "clipboard-search": clipboard_search,
    "clipboard-actions": clipboard_actions,
    "file-search": file_search,
    "folder-browse": folder_browse,
    "snippets-web": snippets_web,
    "settings": settings_window,
}
