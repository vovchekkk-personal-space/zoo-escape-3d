@echo off
cd /d "%~dp0"
if exist "..\Sidee\.venv\Scripts\python.exe" (
  "..\Sidee\.venv\Scripts\python.exe" install_to_tv.py %*
) else (
  python install_to_tv.py %*
)
pause
