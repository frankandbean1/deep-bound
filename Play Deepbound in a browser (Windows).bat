@echo off
rem Double-click this file to play Deepbound in your web browser on Windows.
cd /d "%~dp0"
title Deepbound (keep this window open while you play)

set PY=
py -3 -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>nul
if not errorlevel 1 (set "PY=py -3" & goto play)
python -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>nul
if not errorlevel 1 (set "PY=python" & goto play)

echo.
echo   Deepbound needs Python 3.11 or newer, and this computer doesn't have it yet.
echo.
echo   1. On the page that just opened, click the yellow "Download Python" button.
echo   2. Open the file it downloads. On the first screen of the installer, tick
echo      "Add python.exe to PATH", then click "Install Now".
echo   3. Double-click "Play Deepbound in a browser (Windows)" again.
echo.
start "" "https://www.python.org/downloads/"
pause
exit /b

:play
%PY% play.py --web
if errorlevel 1 (echo. & echo   Something went wrong - see above. & pause)
exit /b
