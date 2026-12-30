@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
  echo Python 3.11+ is required for source setup.
  echo Install Python from https://www.python.org/downloads/windows/
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" py -3 -m venv .venv
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip install -e .
if errorlevel 1 goto fail
where ffmpeg >nul 2>&1
if errorlevel 1 (
  echo FFmpeg is required for audio conversion.
  echo Install FFmpeg using winget: winget install --id Gyan.FFmpeg --exact
)
echo Setup complete. Double-click START_GUI.cmd to open the app.
pause
exit /b 0
:fail
echo Setup failed. See the error above.
pause
exit /b 1
