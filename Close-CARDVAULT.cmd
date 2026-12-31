@echo off
setlocal
cd /d "%~dp0"
title CARDVAULT - Close services
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\Stop-CARDVAULT.ps1"
if errorlevel 1 (
  echo.
  echo CARDVAULT could not be stopped cleanly. See the message above.
  pause
  exit /b 1
)
echo.
echo CARDVAULT services have been stopped.
timeout /t 2 /nobreak >nul
endlocal
