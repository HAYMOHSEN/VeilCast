<# Register a loose development copy in a disposable Windows profile with Developer Mode.
   -Remove removes only a development registration owned by this checkout. #>
[CmdletBinding(DefaultParameterSetName='Install')]
param(
    [Parameter(ParameterSetName='Install')][string]$FromMsix,
    [Parameter(Mandatory,ParameterSetName='Remove')][switch]$Remove
)
$ErrorActionPreference = 'Stop'
$build = Join-Path $PSScriptRoot 'build'
$existing = Get-AppxPackage -Name 'Jotech.VeilCast'
if ($Remove) {
    if (!$existing) { return }
    $prefix = [IO.Path]::GetFullPath($build) + '\'
    if (!$existing.IsDevelopmentMode -or !$existing.InstallLocation.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase)) {
        throw 'This installation belongs to another location. Use a disposable test account.'
    }
    Remove-AppxPackage -Package $existing.PackageFullName
    return
}
if ($existing) { throw 'VeilCast is already installed. Use a disposable test account to preserve its settings.' }
$folder = Join-Path $build 'msix'
if ($FromMsix) {
    $src = (Resolve-Path -LiteralPath $FromMsix).Path
    $sdk = Get-ChildItem "${env:ProgramFiles(x86)}\Windows Kits\10\bin\*\x64\makeappx.exe" | Sort-Object FullName -Descending | Select-Object -First 1
    if (!$sdk) { throw 'Install the Windows SDK packaging tools.' }
    $folder = Join-Path $build ('local-test-' + [guid]::NewGuid())
    & $sdk.FullName unpack /p $src /d $folder /no
    if ($LASTEXITCODE -ne 0) { throw 'SDK unpack failed.' }
}
$manifest = Join-Path $folder 'AppxManifest.xml'
[xml]$m = Get-Content -Raw -LiteralPath $manifest
if ($m.Package.Identity.Name -cne 'Jotech.VeilCast' -or $m.Package.Identity.Publisher -cne 'CN=73B709AB-BF94-4318-AE43-BAAA136F59D9') {
    throw 'Unexpected package identity.'
}
Add-AppxPackage -Register $manifest
Get-AppxPackage -Name 'Jotech.VeilCast' | Select-Object Name,Version,InstallLocation
