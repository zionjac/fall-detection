@echo off
cd /d "%~dp0"
python launcher.py
if errorlevel 1 (
    echo.
    echo [ERROR] Failed to start launcher!
    echo Please make sure Python is installed.
    echo.
    pause
)
