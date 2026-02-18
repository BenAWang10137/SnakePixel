param(
    [switch]$OneFile,
    [switch]$NoZip,
    [string]$Version = "1.1.0"
)

$ErrorActionPreference = "Stop"

function Get-PythonCommand {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        return @{ Exec = "py"; Args = @("-3") }
    }
    if (Get-Command python -ErrorAction SilentlyContinue) {
        return @{ Exec = "python"; Args = @() }
    }
    throw "Python launcher not found. Please install Python 3 first."
}

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptDir

if (-not (Test-Path "snake_levels.py")) {
    throw "Entry file snake_levels.py not found. Run this script inside the 游戏关卡 folder."
}

$python = Get-PythonCommand
$pyExec = $python.Exec
$pyArgs = $python.Args

Write-Host "[1/4] Installing/updating PyInstaller..."
& $pyExec @pyArgs -m pip install --upgrade pyinstaller

Write-Host "[2/4] Cleaning old build outputs..."
Remove-Item "build" -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item "dist" -Recurse -Force -ErrorAction SilentlyContinue

$mode = if ($OneFile) { "--onefile" } else { "--onedir" }

Write-Host "[3/4] Building executable ($mode)..."
& $pyExec @pyArgs -m PyInstaller --noconfirm $mode --windowed --name PixelSnake --add-data "music;music" snake_levels.py

if (-not $OneFile -and -not $NoZip) {
    Write-Host "[4/4] Creating zip package..."
    $zipName = "PixelSnake-win-v$Version.zip"
    $zipPath = Join-Path "dist" $zipName
    if (Test-Path $zipPath) {
        Remove-Item $zipPath -Force
    }
    Compress-Archive -Path "dist\PixelSnake\*" -DestinationPath $zipPath
    Write-Host "Zip created: $zipPath"
} else {
    Write-Host "[4/4] Skip zip packaging."
}

Write-Host "Build complete."
if ($OneFile) {
    Write-Host "EXE: dist\\PixelSnake.exe"
} else {
    Write-Host "App folder: dist\\PixelSnake"
}
Write-Host "If Inno Setup is installed, compile installer/PixelSnake.iss next."