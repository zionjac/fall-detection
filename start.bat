@echo off
chcp 65001 >nul
echo ==========================================
echo   Fall Detection Remote Monitor v3.0
echo ==========================================
echo.
echo TIP: Use FallDetect_Launcher.bat for GUI!
echo.
echo Starting Python server...
cd /d "%~dp0"
python remote_monitor.py
echo.
pause
