@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

where py >nul 2>nul
if not errorlevel 1 (
  py -3 app.py
  exit /b %errorlevel%
)

where python >nul 2>nul
if not errorlevel 1 (
  python app.py
  exit /b %errorlevel%
)

echo 未找到Python 3，请先安装Python 3.10或更新版本。
pause
