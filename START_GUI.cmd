@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
  echo Desktop dependencies are not installed yet.
  echo Run SETUP_GUI.cmd once, or download the packaged Windows application.
  pause
  exit /b 1
)
start "" ".venv\Scripts\pythonw.exe" -m car_music_manager.gui
