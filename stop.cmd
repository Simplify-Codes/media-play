@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\stop.ps1"
set "STOP_EXIT_CODE=%ERRORLEVEL%"
exit /b %STOP_EXIT_CODE%
