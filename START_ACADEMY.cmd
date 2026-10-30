@echo off
setlocal
cd /d "%~dp0"
set "ACADEMY_PYTHON=python"
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if errorlevel 1 (
    py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
    if errorlevel 1 (
        echo Python 3.10 or later could not be started.
        echo Install Python with Add Python to PATH, then reopen this launcher.
        echo See docs\LEARNER_ACCESS.md for setup and troubleshooting.
        pause
        exit /b 1
    )
    set "ACADEMY_PYTHON=py -3"
)
echo Offline Data Science Academy
echo Once the server starts, open http://127.0.0.1:8000 in your browser.
echo Keep this window open while learning. Press Ctrl+C here to stop.
%ACADEMY_PYTHON% -m backend.app
if errorlevel 1 (
    echo Academy startup or execution failed. Read the message above.
    echo If port 8000 is occupied, check whether the Academy is already running.
    pause
    exit /b 1
)
endlocal
