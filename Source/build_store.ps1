<#
.SYNOPSIS
  Builds VeilCast on Windows and creates the Microsoft Store package (.msix).

.DESCRIPTION
  1. Creates .venv with Python 3.12 and installs requirements.txt
  2. Runs the tests (skip with -SkipTests)
  3. Builds dist\VeilCast\VeilCast.exe with PyInstaller
  4. Stages the package folder (build\msix) and checks it
  5. Packs Release\VeilCast_<version>_x64.msix with MakeAppx from the Windows SDK

  The .msix is NOT signed: upload it to Partner Center as it is (the Store signs it).
  To try the package on this PC first, use .\Install-LocalTest.ps1.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File .\build_store.ps1
#>
param(
  [string]$IdentityName = "Jotech.VeilCast",
  [string]$Publisher = "CN=73B709AB-BF94-4318-AE43-BAAA136F59D9",
  [string]$PublisherDisplayName = "Jotech",
  [string]$DisplayName = "VeilCast",
  [string]$Version = "1.0.0.0",
  [switch]$SkipTests,
  [switch]$SkipBuild,
  [switch]$HighDpiAssets
)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

function Step($t) { Write-Host "`n=== $t ===" -ForegroundColor Cyan }


Step "Python environment"
$pyCmd = $null; $pyArgs = @()
if (Get-Command py -ErrorAction SilentlyContinue) {
  & py -3.12 --version *> $null
  if ($LASTEXITCODE -eq 0) { $pyCmd = "py"; $pyArgs = @("-3.12") }
}
if (-not $pyCmd -and (Get-Command python -ErrorAction SilentlyContinue)) { $pyCmd = "python" }
if (-not $pyCmd) { throw "Python 3.12 (64-bit) is required. Install it from python.org, then run this script again." }
if (-not (Test-Path .venv)) { & $pyCmd @pyArgs -m venv .venv }
$vpy = ".\.venv\Scripts\python.exe"
& $vpy -c "import struct,sys; sys.exit(0 if sys.version_info[:2] == (3,12) and struct.calcsize('P') == 8 else 1)"
if ($LASTEXITCODE -ne 0) { throw "Use a Python 3.12 x64 virtual environment." }
& $vpy -m pip install -r requirements-windows-lock.txt
if ($LASTEXITCODE -ne 0) { throw "pip install failed" }

if (-not $SkipTests) {
  Step "Tests"

  & $vpy -m pytest -q tests --ignore=tests\test_e2e_x11.py
  if ($LASTEXITCODE -ne 0) { throw "Tests failed - fix them before packaging (or use -SkipTests)." }
}

if (-not $SkipBuild) {
  Step "PyInstaller build"
  & $vpy -m PyInstaller VeilCast.spec --noconfirm --clean
  if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }
}
if (-not (Test-Path dist\VeilCast\VeilCast.exe)) { throw "dist\VeilCast\VeilCast.exe not found" }

Step "Stage package"
$stageArgs = @("tools\stage_msix.py", "dist\VeilCast", "packaging\Assets", "build\msix",
               "--identity-name", $IdentityName, "--publisher", $Publisher,
               "--publisher-display-name", $PublisherDisplayName, "--display-name", $DisplayName, "--version", $Version)
if ($HighDpiAssets) { $stageArgs += "--hidpi" }
& $vpy @stageArgs
if ($LASTEXITCODE -ne 0) { throw "Package folder check failed (see PROBLEM lines above)" }

Step "Find Windows SDK tools"
$kits = "${env:ProgramFiles(x86)}\Windows Kits\10\bin"
$makeappx = Get-ChildItem "$kits\*\x64\makeappx.exe" -ErrorAction SilentlyContinue | Sort-Object FullName -Descending | Select-Object -First 1
if (-not $makeappx) { throw "MakeAppx.exe not found. Install the Windows 10/11 SDK (App packaging tools) from Visual Studio Installer or developer.microsoft.com/windows/downloads/windows-sdk." }
Write-Host "MakeAppx: $($makeappx.FullName)"

if ($HighDpiAssets) {
  Step "Resource index (high-DPI tiles)"
  $makepri = Join-Path $makeappx.DirectoryName "makepri.exe"
  try {
    & $makepri createconfig /cf build\priconfig.xml /dq en-US /pv 10.0.0 /o | Out-Null
    & $makepri new /pr build\msix /cf build\priconfig.xml /of build\msix\resources.pri /o
    if ($LASTEXITCODE -ne 0) { throw "makepri failed" }
  } catch {
    Write-Warning "makepri failed ($_). Falling back to the standard (unscaled) tiles."
    & $vpy @($stageArgs | Where-Object { $_ -ne "--hidpi" })
  }
}

Step "Pack"
New-Item -ItemType Directory -Force Release | Out-Null
$out = "Release\VeilCast_$($Version)_x64.msix"
& $makeappx.FullName pack /d build\msix /p $out /o
if ($LASTEXITCODE -ne 0) { throw "MakeAppx pack failed" }
Write-Host "`nDone: $out" -ForegroundColor Green
Write-Host "Upload this file in Partner Center > Packages. It is unsigned on purpose; the Store signs it."


