@echo off
setlocal
title media//play - instalacao
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\install.ps1" %*
set "INSTALL_EXIT_CODE=%ERRORLEVEL%"
if "%INSTALL_EXIT_CODE%"=="0" (
    echo.
    choice /c SN /n /m "Abrir o media//play agora? [S/N] "
    if errorlevel 2 goto :end
    call "%~dp0start.cmd"
    goto :end
)
echo.
pause
:end
exit /b %INSTALL_EXIT_CODE%
