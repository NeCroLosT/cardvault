@echo off
setlocal
cd /d "%~dp0"
title CARDVAULT Control Panel
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\Control-CARDVAULT.ps1"
if errorlevel 1 (
  echo.
  echo CARDVAULT control panel closed with an error.
  pause
  exit /b 1
)
endlocal
