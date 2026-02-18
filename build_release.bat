@echo off
setlocal
cd /d "%~dp0"

echo 正在构建 PixelSnake 发布包...
powershell -ExecutionPolicy Bypass -File "%~dp0build_release.ps1" %*
if errorlevel 1 (
  echo.
  echo 构建失败。
  pause
  exit /b 1
)

echo.
echo 构建成功。
pause