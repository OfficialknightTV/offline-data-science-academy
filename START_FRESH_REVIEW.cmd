@echo off
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 goto use_launcher
python scripts\fresh_review.py
goto finished
:use_launcher
py -3 scripts\fresh_review.py
:finished
pause
