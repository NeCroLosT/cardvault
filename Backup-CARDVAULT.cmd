@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\Backup-CARDVAULT.ps1"
set "CARDVAULT_EXIT=%ERRORLEVEL%"
echo.
pause
exit /b %CARDVAULT_EXIT%
