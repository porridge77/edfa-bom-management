@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist "web\index.html" (
  call build.bat
  if errorlevel 1 (
    pause
    exit /b 1
  )
)
python main.py serve
pause
