#Requires -Version 5.1
<#
.SYNOPSIS
    Sync shared Herdr app mods to Windows and add their shortcuts.

.DESCRIPTION
    Copies mods one way into the Herdr app home, then adds shortcuts from each shared mod's
    keys.json to the machine-local keys.json. Existing shortcuts always win. The first changed
    keys.json is backed up to keys.json.bak. Other mods and app state are left alone.
#>
[CmdletBinding()]
param(
    [string] $SourceDir = (Join-Path (Split-Path -Parent $PSScriptRoot) "herdr-app-mods\.config\herdr-app"),
    [string] $DestDir   = (Join-Path $env:USERPROFILE ".config\herdr-app")
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$SourceDir = (Get-Item -LiteralPath $SourceDir -Force).FullName
$modsDir = Join-Path $SourceDir "mods"

foreach ($file in Get-ChildItem -LiteralPath $modsDir -Recurse -File) {
    $dest = Join-Path $DestDir $file.FullName.Substring($SourceDir.Length).TrimStart("\", "/")
    if ((Test-Path -LiteralPath $dest) -and
        (Get-FileHash -LiteralPath $file.FullName).Hash -eq (Get-FileHash -LiteralPath $dest).Hash) {
        Write-Output "OK $dest"
        continue
    }
    New-Item -ItemType Directory -Path (Split-Path -Parent $dest) -Force | Out-Null
    Copy-Item -LiteralPath $file.FullName -Destination $dest -Force
    Write-Output "CHANGED $dest"
}

$keysPath = Join-Path $DestDir "keys.json"
# Creating a partial file here would hide the app's platform defaults.
if (-not (Test-Path -LiteralPath $keysPath)) {
    Write-Warning "$keysPath not found: open the Herdr app once, then run this again"
    return
}

$keys = [IO.File]::ReadAllText($keysPath) | ConvertFrom-Json
$changed = $false
foreach ($snippet in Get-ChildItem -Path (Join-Path $modsDir "*/keys.json")) {
    foreach ($section in ([IO.File]::ReadAllText($snippet.FullName) | ConvertFrom-Json).PSObject.Properties) {
        if (-not $keys.PSObject.Properties[$section.Name]) {
            $keys | Add-Member -NotePropertyName $section.Name -NotePropertyValue ([pscustomobject]@{})
        }
        $current = $keys.PSObject.Properties[$section.Name].Value
        foreach ($binding in $section.Value.PSObject.Properties) {
            $existing = $current.PSObject.Properties[$binding.Name]
            if (-not $existing) {
                $current | Add-Member -NotePropertyName $binding.Name -NotePropertyValue $binding.Value
                $changed = $true
            } elseif (($existing.Value | ConvertTo-Json -Compress -Depth 10) -cne ($binding.Value | ConvertTo-Json -Compress -Depth 10)) {
                Write-Warning "Kept existing shortcut $($section.Name) $($binding.Name)"
            }
        }
    }
}

if (-not $changed) {
    Write-Output "OK $keysPath"
    return
}
if (-not (Test-Path -LiteralPath "$keysPath.bak")) {
    Copy-Item -LiteralPath $keysPath -Destination "$keysPath.bak"
}
[IO.File]::WriteAllText($keysPath, ($keys | ConvertTo-Json -Depth 10) + "`n", [Text.UTF8Encoding]::new($false))
Write-Output "CHANGED $keysPath"
