@echo off
setlocal EnableExtensions
cd /d "%~dp0"

title WLED Button — Setup

echo.
echo  WLED Button — Setup
echo  ===================
echo.

where python >nul 2>&1
if errorlevel 1 (
    echo Python was not found. Install Python 3 from https://python.org
    echo Enable "Add python.exe to PATH" during install, then run this again.
    echo.
    pause
    exit /b 1
)

if not exist "venv\Scripts\python.exe" (
    echo Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo Failed to create virtual environment.
        pause
        exit /b 1
    )
)

echo Installing dependencies...
"venv\Scripts\python.exe" -m pip install --upgrade pip >nul
"venv\Scripts\pip.exe" install -r requirements.txt
if errorlevel 1 (
    echo Failed to install dependencies.
    pause
    exit /b 1
)

set "APP_DIR=%CD%"
set "PYTHONW=%APP_DIR%\venv\Scripts\pythonw.exe"
set "SCRIPT=%APP_DIR%\wled_button.py"
set "STARTUP=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "SHORTCUT=%STARTUP%\WLED Button.lnk"

echo Adding startup shortcut...
powershell -NoProfile -ExecutionPolicy Bypass -File "%APP_DIR%\create_startup_shortcut.ps1" -AppDir "%APP_DIR%" -Pythonw "%PYTHONW%" -Script "%SCRIPT%" -ShortcutPath "%SHORTCUT%"

if errorlevel 1 (
    echo Failed to create startup shortcut.
    pause
    exit /b 1
)

echo.
echo  Done!
echo  - Startup shortcut: %SHORTCUT%
echo  - Left-click tray icon  = trigger WLED preset
echo  - Right-click tray icon = Settings / Quit
echo.
echo  Starting WLED Button now...
start "" "%PYTHONW%" "%SCRIPT%"

echo.
echo  You can close this window. The app is running in the system tray.
echo.
pause
