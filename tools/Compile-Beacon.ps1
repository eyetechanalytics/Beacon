param(
    [string]$OutputPath,
    [string]$IconPath,
    [switch]$NoBackup
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..")).Path
$source = Join-Path $root "Beacon.ahk"

if ([string]::IsNullOrWhiteSpace($IconPath)) {
    $IconPath = Join-Path $root "lighthouse_icon_full.ico"
} elseif (-not [System.IO.Path]::IsPathRooted($IconPath)) {
    $IconPath = Join-Path $root $IconPath
}

if ([string]::IsNullOrWhiteSpace($OutputPath)) {
    $OutputPath = Join-Path $root "Beacon.exe"
} elseif (-not [System.IO.Path]::IsPathRooted($OutputPath)) {
    $OutputPath = Join-Path $root $OutputPath
}

$compilerCandidates = @(
    (Join-Path $root ".build-tools\Ahk2Exe\Ahk2Exe.exe"),
    "C:\Program Files\AutoHotkey\Compiler\Ahk2Exe.exe",
    "C:\Program Files\AutoHotkey\v2\Compiler\Ahk2Exe.exe",
    "$env:LOCALAPPDATA\Programs\AutoHotkey\Compiler\Ahk2Exe.exe"
)

$baseCandidates = @(
    "C:\Program Files\AutoHotkey\v2\AutoHotkey64.exe",
    "C:\Program Files\AutoHotkey\AutoHotkey64.exe",
    "$env:LOCALAPPDATA\Programs\AutoHotkey\v2\AutoHotkey64.exe",
    "$env:LOCALAPPDATA\Programs\AutoHotkey\AutoHotkey64.exe"
)

$compiler = $compilerCandidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
$base = $baseCandidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1

if (!$compiler) {
    throw "Ahk2Exe.exe was not found. Expected project-local compiler at .build-tools\Ahk2Exe\Ahk2Exe.exe or a standard AutoHotkey compiler install."
}

if (!$base) {
    throw "AutoHotkey v2 64-bit base executable was not found."
}

if (!(Test-Path -LiteralPath $source)) {
    throw "Beacon source file was not found: $source"
}

if (!(Test-Path -LiteralPath $IconPath)) {
    throw "Beacon icon file was not found: $IconPath"
}

$validate = Start-Process -FilePath $base -ArgumentList @("/ErrorStdOut", "/Validate", $source) -Wait -PassThru -NoNewWindow
if ($validate.ExitCode -ne 0) {
    throw "AutoHotkey validation failed with exit code $($validate.ExitCode)."
}

$timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
$tempBuild = Join-Path $env:TEMP "Beacon-compile-$timestamp"
New-Item -ItemType Directory -Path $tempBuild -Force | Out-Null

$tempOutput = Join-Path $tempBuild "Beacon.exe"
$global:LASTEXITCODE = $null
& $compiler /in $source /out $tempOutput /base $base /icon $IconPath /silent verbose
if (($null -ne $LASTEXITCODE) -and ($LASTEXITCODE -ne 0)) {
    throw "Ahk2Exe failed with exit code $LASTEXITCODE."
}

$deadline = (Get-Date).AddSeconds(10)
while (!(Test-Path -LiteralPath $tempOutput) -and (Get-Date) -lt $deadline) {
    Start-Sleep -Milliseconds 250
}
if (!(Test-Path -LiteralPath $tempOutput)) {
    throw "Ahk2Exe reported completion, but no output file was found at $tempOutput"
}

$outputDir = Split-Path -Parent $OutputPath
if (!(Test-Path -LiteralPath $outputDir)) {
    New-Item -ItemType Directory -Path $outputDir -Force | Out-Null
}

if ((Test-Path -LiteralPath $OutputPath) -and !$NoBackup) {
    $backupRoot = Join-Path $root "New folder"
    if (!(Test-Path -LiteralPath $backupRoot)) {
        New-Item -ItemType Directory -Path $backupRoot -Force | Out-Null
    }

    $backupDir = Join-Path $backupRoot "backup-$timestamp-before-compile"
    New-Item -ItemType Directory -Path $backupDir -Force | Out-Null
    Copy-Item -LiteralPath $OutputPath -Destination (Join-Path $backupDir (Split-Path -Leaf $OutputPath)) -Force
}

Copy-Item -LiteralPath $tempOutput -Destination $OutputPath -Force

$compiled = Get-Item -LiteralPath $OutputPath
$hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $OutputPath).Hash.ToLowerInvariant()

[PSCustomObject]@{
    Source = $source
    Output = $compiled.FullName
    Icon = $IconPath
    Compiler = $compiler
    Base = $base
    Length = $compiled.Length
    LastWriteTime = $compiled.LastWriteTime
    Sha256 = $hash
}
