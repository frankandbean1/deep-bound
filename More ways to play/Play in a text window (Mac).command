#!/bin/bash
# Double-click this file to play Deepbound in a text window (Terminal) on a Mac.
# (Most players use "Play Deepbound (Mac)" instead, which opens in the web browser.)
cd "$(dirname "$0")/.." || exit 1
printf '\e[8;40;120t'                       # make the window big enough for the game

PY=""
for c in /Library/Frameworks/Python.framework/Versions/3.*/bin/python3 /opt/homebrew/bin/python3 \
         /usr/local/bin/python3 python3.14 python3.13 python3.12 python3.11 python3; do
    p=$(command -v "$c" 2>/dev/null) || continue
    [ "$p" = /usr/bin/python3 ] && continue  # (Apple's built-in one is too old, and asks to install tools)
    if "$p" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
        PY="$p"; break
    fi
done

if [ -z "$PY" ]; then
    echo
    echo "  Deepbound needs Python 3.11 or newer, and this Mac doesn't have it yet."
    echo
    echo "  1. On the page that just opened, click the yellow 'Download Python' button."
    echo "  2. Open the file it downloads and click through the installer."
    echo "  3. Double-click 'Play in a text window (Mac)' again."
    echo
    open "https://www.python.org/downloads/"
    read -n 1 -s -r -p "  Press any key to close this window."
    exit 1
fi

"$PY" play.py || { echo; read -n 1 -s -r -p "  Something went wrong (see above). Press any key to close."; }
