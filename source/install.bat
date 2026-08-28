@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
echo Setup complete. Run run.bat to start SkyHydrate.
pause
exit /b 0
:failed
echo Setup failed. Install Python 3.12 with Add Python to PATH, then retry.
pause
exit /b 1
