@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
where pnpm >nul 2>nul
if errorlevel 1 (
  echo 请先安装 Node.js 22.12+ 和 pnpm 11，再运行本脚本。
  exit /b 1
)
call pnpm --dir frontend install --frozen-lockfile
if errorlevel 1 exit /b 1
call pnpm --dir frontend build
if errorlevel 1 exit /b 1
python main.py check
exit /b %errorlevel%
