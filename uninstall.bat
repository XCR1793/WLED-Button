@echo off
setlocal
cd /d "%~dp0"

set "SHORTCUT=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\WLED Button.lnk"

if exist "%SHORTCUT%" (
    del "%SHORTCUT%"
    echo Removed startup shortcut.
) else (
    echo No startup shortcut found.
)

echo.
echo WLED Button may still be running in the tray.
echo Right-click the tray icon and choose Quit to stop it.
echo.
pause
