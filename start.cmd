@echo off
setlocal
title media//play
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\start.ps1"
set "START_EXIT_CODE=%ERRORLEVEL%"
echo.
if not "%START_EXIT_CODE%"=="0" (
    pause
) else (
    timeout /t 5 >nul
)
exit /b %START_EXIT_CODE%
