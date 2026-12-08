#!/usr/bin/env python3

import ast
import json
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import unquote, urlparse


def setting(schema, key):
    return ast.literal_eval(
        subprocess.check_output(["gsettings", "get", schema, key], text=True).strip()
    )


def wallpaper():
    schema = "org.gnome.desktop.background"
    key = "picture-uri"
    if setting("org.gnome.desktop.interface", "color-scheme") == "prefer-dark":
        key = "picture-uri-dark"
    uri = urlparse(setting(schema, key))
    if uri.scheme != "file" or uri.netloc not in ("", "localhost"):
        raise ValueError("The active wallpaper is not a local file")
    path = Path(unquote(uri.path))
    if not path.is_file():
        raise ValueError("The active wallpaper is unavailable")
    return path


def make_lock_image(image, destination):
    outputs = json.loads(subprocess.check_output(["i3-msg", "-t", "get_outputs"]))
    monitors = [output["rect"] for output in outputs if output["active"]]
    if not monitors:
        raise ValueError("No active monitors found")
    width = max(monitor["x"] + monitor["width"] for monitor in monitors)
    height = max(monitor["y"] + monitor["height"] for monitor in monitors)
    command = ["convert", "-size", f"{width}x{height}", "xc:black"]
    # shortcut: use zoom for all wallpaper styles; honor other styles if needed.
    for monitor in monitors:
        size = f'{monitor["width"]}x{monitor["height"]}'
        position = f'+{monitor["x"]}+{monitor["y"]}'
        command.extend(
            [
                "(", str(image), "-resize", f"{size}^", "-gravity", "center",
                "-extent", size, ")", "-gravity", "northwest",
                "-geometry", position, "-composite",
            ]
        )
    command.extend(["-depth", "8", f"PNG24:{destination}"])
    subprocess.run(command, check=True)


def main():
    try:
        with tempfile.TemporaryDirectory(prefix="regolith-lock-") as directory:
            image = Path(directory) / "wallpaper.png"
            make_lock_image(wallpaper(), image)
            subprocess.run(["i3lock", "--nofork", "-i", str(image)], check=True)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        try:
            subprocess.run(
                ["notify-send", "--urgency=critical", "Lock screen", str(error)],
                check=False,
            )
        except OSError:
            pass
        subprocess.run(["i3lock", "--nofork", "--color=000000"], check=True)


if __name__ == "__main__":
    main()
