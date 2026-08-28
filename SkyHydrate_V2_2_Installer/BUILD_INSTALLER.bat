@echo off
setlocal
cd /d "%~dp0"
python tools\build_windows.py
if errorlevel 1 (
    echo.
    echo Build failed. Read the error above; no completed installer is being claimed.
    pause
    exit /b 1
)
echo.
echo Build finished. See installer-output for the setup EXE.
pause
