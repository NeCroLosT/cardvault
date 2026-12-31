@echo off
setlocal
cd /d "%~dp0"
title CARDVAULT Catalog Import
if not exist ".venv\Scripts\python.exe" (
  echo CARDVAULT Python environment not found. Open CARDVAULT once first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m pip install -r "requirements.txt"
if errorlevel 1 (
  echo Could not install catalog import dependencies.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" "scripts\Import-YGJSON-Catalog.py"
if errorlevel 1 echo Catalog import failed. Your previous catalogue/database transaction was not committed.
echo.
pause
endlocal
