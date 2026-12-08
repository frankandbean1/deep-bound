"""Build Deepbound as a single program that runs without Python installed.

    python3 tools/build_app.py            # makes dist/Deepbound (Deepbound.exe on Windows)
    python3 tools/build_app.py --zip      # ...and dist/Deepbound-<system>.zip, ready to hand out
    python3 tools/build_app.py --check    # run the built app's self-test

Needs PyInstaller (pip install pyinstaller), and on Windows windows-curses. Each system builds its own:
GitHub Actions builds the Windows and Mac versions (.github/workflows/build.yml).
"""
import os
import platform
import shutil
import subprocess
import sys
import zipfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")

PLAYER_NOTE = """DEEPBOUND
=========

Double-click "{exe}" to play. Nothing else needs installing.
The game opens in a tab in your web browser. A small window opens too: keep it open while you
play, because closing it stops the game.

The first time, your computer will probably warn you, because the game comes from the internet
and isn't signed by a big company:

  Windows: "Windows protected your PC" - click "More info", then "Run anyway".
  Mac:     "cannot be opened" - click "Done", then open System Settings > Privacy & Security,
           scroll down, and click "Open Anyway" next to Deepbound. Confirm, and it opens.

PLAYING
-------
Use the keyboard, or click: menu options, a spot on the map to walk there, a monster or person
to walk up to them. Right-click goes back.

  Arrow keys or W A S D ... move (walk into people and things to use them)
  Enter ................... choose     Esc ... go back
  o ....................... explore the floor automatically
  > ....................... go down the stairs
  ? ....................... the full help
  Q (capital) ............. save and quit

New players get a guided first floor, with tips as things happen.

Prefer a plain text window (a terminal)? Double-click "{text}" instead.

Your save lives in a hidden ".deepbound" folder in your user folder, so you can replace this
folder with a newer version without losing it.
"""


TEXT_LAUNCHER = {     # (Windows?) -> (file name, script): starts the app in a text window instead
    True: ("Play in a text window.bat", '@echo off\ntitle Deepbound\n"%~dp0Deepbound.exe" --terminal\n'
                                        'if errorlevel 1 pause\n'),
    False: ("Play in a text window.command", '#!/bin/bash\nprintf \'\\e[8;40;120t\'\n'
                                             '"$(dirname "$0")/Deepbound" --terminal\n'),
}


def system_name():
    s = {"Windows": "Windows", "Darwin": "Mac"}.get(platform.system(), platform.system())
    if s == "Mac":
        s += "-" + ("AppleSilicon" if platform.machine() == "arm64" else "Intel")
    return s


def build():
    sep = ";" if os.name == "nt" else ":"
    for d in ("build", os.path.join("dist", "Deepbound")):
        shutil.rmtree(os.path.join(ROOT, d), ignore_errors=True)
    subprocess.check_call([
        sys.executable, "-m", "PyInstaller", "--onefile", "--noconfirm", "--clean", "--name", "Deepbound",
        "--add-data", "%s%sdeepbound/data" % (os.path.abspath(os.path.join(ROOT, "deepbound", "data")), sep),
        "--collect-submodules", "deepbound",
        "--specpath", "build",
        "play.py"], cwd=ROOT)
    exe = "Deepbound.exe" if os.name == "nt" else "Deepbound"
    return os.path.join(ROOT, "dist", exe)


def package(exe):
    name = os.path.basename(exe)
    out = os.path.join(ROOT, "dist", "Deepbound-%s.zip" % system_name())
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        info = zipfile.ZipInfo("Deepbound/" + name)
        info.external_attr = 0o100755 << 16                     # keep it runnable when unzipped on a Mac
        info.compress_type = zipfile.ZIP_DEFLATED
        with open(exe, "rb") as fh:
            z.writestr(info, fh.read())
        text, script = TEXT_LAUNCHER[os.name == "nt"]
        info = zipfile.ZipInfo("Deepbound/" + text)
        info.external_attr = 0o100755 << 16
        z.writestr(info, script.replace("\n", "\r\n") if os.name == "nt" else script)
        note = PLAYER_NOTE.format(exe=name, text=text)
        z.writestr("Deepbound/START HERE.txt", note.replace("\n", "\r\n") if os.name == "nt" else note)
    return out


def check():
    exe = os.path.join(ROOT, "dist", "Deepbound.exe" if os.name == "nt" else "Deepbound")
    out = subprocess.run([exe, "--self-test"], capture_output=True, text=True, timeout=600)
    print(out.stdout + out.stderr)
    if out.returncode != 0 or "self-test OK" not in out.stdout:
        sys.exit("the built app failed its self-test")


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
        sys.exit()
    exe = build()
    print("built", exe)
    if "--zip" in sys.argv:
        print("packaged", package(exe))
