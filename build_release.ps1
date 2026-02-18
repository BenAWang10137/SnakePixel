param(
    [switch]$OneFile,
    [switch]$NoZip,
    [string]$Version = "1.1.0"
)

$ErrorActionPreference = "Stop"

function Get-PythonCommand {
    $condaPython = "C:\ProgramData\anaconda3\python.exe"
    if (Test-Path $condaPython) {
        return @{ Exec = $condaPython; Args = @() }
    }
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

$pythonBase = (& $pyExec @pyArgs -c "import sys; print(sys.base_prefix)").Trim()
$tkBinDir = Join-Path $pythonBase "Library\bin"
$tkLibDir = Join-Path $pythonBase "Library\lib"

$pyiArgs = @(
    "--noconfirm",
    $mode,
    "--windowed",
    "--name", "PixelSnake",
    "--add-data", "music;music"
)

$tclDll = Join-Path $tkBinDir "tcl86t.dll"
$tkDll = Join-Path $tkBinDir "tk86t.dll"
$tclDir = Join-Path $tkLibDir "tcl8.6"
$tkDir = Join-Path $tkLibDir "tk8.6"

if (Test-Path $tclDll) {
    $pyiArgs += @("--add-binary", "$tclDll;.")
}
if (Test-Path $tkDll) {
    $pyiArgs += @("--add-binary", "$tkDll;.")
}

$extraDlls = @(
    "libcrypto-3-x64.dll",
    "liblzma.dll",
    "libbz2.dll",
    "ffi.dll"
)
foreach ($dll in $extraDlls) {
    $dllPath = Join-Path $tkBinDir $dll
    if (Test-Path $dllPath) {
        $pyiArgs += @("--add-binary", "$dllPath;.")
    }
}

if (Test-Path $tclDir) {
    $pyiArgs += @("--add-data", "$tclDir;tcl8.6")
}
if (Test-Path $tkDir) {
    $pyiArgs += @("--add-data", "$tkDir;tk8.6")
}

$pyiArgs += "snake_levels.py"
& $pyExec @pyArgs -m PyInstaller @pyiArgs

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