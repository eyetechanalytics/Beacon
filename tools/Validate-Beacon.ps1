param(
    [string]$Root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
)

$ErrorActionPreference = "Stop"

$beaconPath = Join-Path $Root "Beacon.ahk"
$contentPath = Join-Path $Root "content.ahk"

$errors = New-Object System.Collections.Generic.List[string]
$warnings = New-Object System.Collections.Generic.List[string]

function Add-Error([string]$Message) {
    $script:errors.Add($Message)
}

function Add-Warning([string]$Message) {
    $script:warnings.Add($Message)
}

if (!(Test-Path -LiteralPath $beaconPath)) {
    Add-Error "Missing Beacon.ahk at $beaconPath"
}
if (!(Test-Path -LiteralPath $contentPath)) {
    Add-Error "Missing content.ahk at $contentPath"
}
if ($errors.Count -gt 0) {
    $errors | ForEach-Object { Write-Host "ERROR: $_" -ForegroundColor Red }
    exit 1
}

$beacon = Get-Content -Raw -LiteralPath $beaconPath
$content = Get-Content -Raw -LiteralPath $contentPath
$all = $beacon + "`n" + $content
$beaconLines = Get-Content -LiteralPath $beaconPath
$contentLines = Get-Content -LiteralPath $contentPath

$unsupportedShortcutPhrases = @(
    "Command Bar Key Tips (Windows 11 File Explorer",
    "Windows 11 Command Bar / New UI",
    "Activate the command bar (first Key Tip row)"
)
foreach ($phrase in $unsupportedShortcutPhrases) {
    if ($content.Contains($phrase)) {
        Add-Error "Unsupported/non-verifiable File Explorer command-bar Key Tip text remains: $phrase"
    }
}

if (!$beacon.Contains('`::Beacon_SendLiteralBacktick()')) {
    Add-Error "Missing legacy Backtick pass-through hotkey"
}
if (!$beacon.Contains('` & 1::Beacon_ShowKeyboardMenuFromBacktick()')) {
    Add-Error "Missing legacy Backtick+1 menu hotkey"
}
if (!$beacon.Contains('` & 2::Beacon_ShowContextualShortcutsFromBacktick()')) {
    Add-Error "Missing legacy Backtick+2 focused-app hotkey"
}
foreach ($fn in @(
    "Beacon_RelaunchWithUIAccessIfAvailable",
    "Beacon_FindUIAccessRuntime",
    "Beacon_WaitForBacktickRelease",
    "Beacon_SendLiteralBacktick",
    "Beacon_ShowKeyboardMenuFromBacktick",
    "Beacon_ShowContextualShortcutsFromBacktick"
)) {
    if ($beacon -notmatch "(?m)^$fn\(") {
        Add-Error "Missing backtick/UIAccess support function: $fn"
    }
}

if ($beacon -notmatch '(?m)^\#\+h::ShowKeyboardMenu\(\)') {
    Add-Error "Missing built-in menu hotkey: Windows+Shift+H"
}
if ($beacon -notmatch '(?m)^\#\+k::ShowContextualShortcuts\(\)') {
    Add-Error "Missing built-in focused-app hotkey: Windows+Shift+K"
}
if ($beacon -match '(?m)^\^!\+[bl]::') {
    Add-Error "Old Ctrl+Alt+Shift+B/L built-in hotkeys remain"
}

$guideKeyMatches = [regex]::Matches($beacon, 'ShortcutGuides\["([^"]+)"\]')
$guideKeys = $guideKeyMatches | ForEach-Object { $_.Groups[1].Value }
$guideKeySet = [System.Collections.Generic.HashSet[string]]::new()
foreach ($key in $guideKeys) { [void]$guideKeySet.Add($key) }

$duplicateGuides = $guideKeys | Group-Object | Where-Object Count -gt 1
foreach ($dup in $duplicateGuides) {
    Add-Error "Duplicate ShortcutGuides key: $($dup.Name)"
}

$callbacks = [regex]::Matches($beacon, '"contentCallback",\s*([A-Za-z_][A-Za-z0-9_]*)') |
    ForEach-Object { $_.Groups[1].Value } |
    Sort-Object -Unique
$functions = [regex]::Matches($all, '(?m)^([A-Za-z_][A-Za-z0-9_]*)\(\)\s*\{') |
    ForEach-Object { $_.Groups[1].Value } |
    Sort-Object -Unique
$functionSet = [System.Collections.Generic.HashSet[string]]::new()
foreach ($fn in $functions) { [void]$functionSet.Add($fn) }

foreach ($callback in $callbacks) {
    if (!$functionSet.Contains($callback)) {
        Add-Error "Missing content callback function: $callback"
    }
}

$menuTargets = New-Object System.Collections.Generic.List[string]
for ($i = 0; $i -lt $beaconLines.Count; $i++) {
    $line = $beaconLines[$i]
    if ($line.TrimStart().StartsWith(";")) { continue }
    $match = [regex]::Match($line, '\["[^"]+",\s*"([A-Za-z0-9_]+)"\]')
    if ($match.Success) {
        $target = $match.Groups[1].Value
        if ($target -eq "BeaconSettings") { continue }
        $menuTargets.Add($target)
        if (!$guideKeySet.Contains($target)) {
            Add-Error "Menu target '$target' has no ShortcutGuides entry (Beacon.ahk:$($i + 1))"
        }
    }
}

$duplicateMenuTargets = $menuTargets |
    Where-Object { $guideKeySet.Contains($_) } |
    Group-Object |
    Where-Object Count -gt 1
foreach ($dup in $duplicateMenuTargets) {
    Add-Warning "Guide '$($dup.Name)' appears $($dup.Count) times in MenuStructure"
}

$directAtKeys = [regex]::Matches($beacon, '\["([A-Za-z0-9_]+)"\]\s*:=\s*Get[A-Za-z0-9_]+ATContent') |
    ForEach-Object { $_.Groups[1].Value }
$loopAtKeys = [regex]::Matches($beacon, 'for\s+\w+\s+in\s+\[(.*?)\]\s*\{', 'Singleline') |
    ForEach-Object {
        [regex]::Matches($_.Groups[1].Value, '"([A-Za-z0-9_]+)"') |
            ForEach-Object { $_.Groups[1].Value }
    }
$atKeys = @($directAtKeys) + @($loopAtKeys) | Sort-Object -Unique
foreach ($key in $atKeys) {
    if ($key -ne "_general" -and !$guideKeySet.Contains($key)) {
        Add-Error "AT overlay key '$key' has no ShortcutGuides entry"
    }
}

$detectedReturnKeys = New-Object System.Collections.Generic.List[string]
for ($i = 0; $i -lt $beaconLines.Count; $i++) {
    $line = $beaconLines[$i]
    if ($line.TrimStart().StartsWith(";")) { continue }
    $match = [regex]::Match($line, 'return\s+"([A-Za-z0-9_]+Shortcut)"')
    if ($match.Success) {
        $key = $match.Groups[1].Value
        $detectedReturnKeys.Add($key)
        if (!$guideKeySet.Contains($key)) {
            Add-Error "Detection return key '$key' has no ShortcutGuides entry (Beacon.ahk:$($i + 1))"
        }
    }
}

$atGuideMapMatch = [regex]::Match(
    $beacon,
    '(?ms)^Beacon_GetATGuideKey\(atName\)\s*\{(?<body>.*?)(?=^\})'
)
if ($atGuideMapMatch.Success) {
    $atGuideValues = [regex]::Matches(
        $atGuideMapMatch.Groups["body"].Value,
        '"[A-Za-z0-9_]+"\s*,\s*"([A-Za-z0-9_]+Shortcut)"'
    ) | ForEach-Object { $_.Groups[1].Value }
    foreach ($key in $atGuideValues) {
        if (!$guideKeySet.Contains($key)) {
            Add-Error "AT guide map value '$key' has no ShortcutGuides entry"
        }
    }
} else {
    Add-Warning "Beacon_GetATGuideKey was not found; focused accessibility-tool lookup may not be validated"
}

$shortcutContentFunctions = [regex]::Matches($content, '(?ms)^([A-Za-z_][A-Za-z0-9_]*ShortcutContent)\(\)\s*\{(?<body>.*?)(?=^\})')
foreach ($match in $shortcutContentFunctions) {
    $name = $match.Groups[1].Value
    $body = $match.Groups["body"].Value
    if ($body -notmatch 'FormatHeader\(') {
        Add-Warning "Shortcut content function lacks FormatHeader: $name"
    }
}

$braceOpen = ([regex]::Matches($beacon, '\{')).Count
$braceClose = ([regex]::Matches($beacon, '\}')).Count
if ($braceOpen -ne $braceClose) {
    Add-Error "Beacon.ahk brace count differs: open=$braceOpen close=$braceClose"
}

$contentBraceOpen = ([regex]::Matches($content, '\{')).Count
$contentBraceClose = ([regex]::Matches($content, '\}')).Count
if ($contentBraceOpen -ne $contentBraceClose) {
    Add-Error "content.ahk brace count differs: open=$contentBraceOpen close=$contentBraceClose"
}

Write-Host "Beacon validation summary"
Write-Host "  Guides:              $($guideKeySet.Count)"
Write-Host "  Content callbacks:   $($callbacks.Count)"
Write-Host "  Menu guide targets:  $($menuTargets.Count)"
Write-Host "  AT overlay keys:     $($atKeys.Count)"
Write-Host "  Detection returns:   $($detectedReturnKeys.Count)"
Write-Host "  Warnings:            $($warnings.Count)"
Write-Host "  Errors:              $($errors.Count)"

foreach ($warning in $warnings) {
    Write-Host "WARNING: $warning" -ForegroundColor Yellow
}
foreach ($errorItem in $errors) {
    Write-Host "ERROR: $errorItem" -ForegroundColor Red
}

if ($errors.Count -gt 0) {
    exit 1
}

Write-Host "Validation passed." -ForegroundColor Green
