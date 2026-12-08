@echo off
rem Double-click this file to play Deepbound in a text window (a terminal) on Windows.
rem (Most players use "Play Deepbound (Windows)" instead, which opens in the web browser.)
cd /d "%~dp0.."
title Deepbound

set PY=
py -3 -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>nul
if not errorlevel 1 (set "PY=py -3" & goto havepython)
python -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>nul
if not errorlevel 1 (set "PY=python" & goto havepython)
goto nopython

:havepython
%PY% -c "import curses" >nul 2>nul
if not errorlevel 1 goto play
echo.
echo   Setting Deepbound up for the first time. This needs the internet and takes a moment...
echo.
%PY% -m pip install --user --quiet windows-curses
%PY% -c "import curses" >nul 2>nul
if errorlevel 1 goto nocurses

:play
%PY% play.py
if errorlevel 1 (echo. & echo   Something went wrong - see above. & pause)
exit /b

:nopython
echo.
echo   Deepbound needs Python 3.11 or newer, and this computer doesn't have it yet.
echo.
echo   1. On the page that just opened, click the yellow "Download Python" button.
echo   2. Open the file it downloads. On the first screen of the installer, tick
echo      "Add python.exe to PATH", then click "Install Now".
echo   3. Double-click "Play in a text window (Windows)" again.
echo.
start "" "https://www.python.org/downloads/"
pause
exit /b

:nocurses
echo.
echo   Couldn't download the add-on Deepbound needs on Windows (windows-curses).
echo   Check that you're connected to the internet, then double-click this file again.
echo.
pause
exit /b
