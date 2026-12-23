#Requires -Version 5.1
<#
.SYNOPSIS
    Sync all Windows-local copies from the canonical dotfiles repository.

.DESCRIPTION
    Runs every copy-based Windows sync in windows/. Symlinked configuration does not need
    syncing. Pi and Zed settings are copied because those applications write their settings
    and cannot reliably use a UNC-backed symlink. Shared Herdr app mods are copied
    into its Windows home and their shortcuts are added to its keys.json.

    Invoke this script through the repository's WSL UNC path when WSL is canonical, for example:
      & "\\wsl$\Debian\home\me\dotfiles\sync-win.ps1"
#>
[CmdletBinding()]
param(
    [string] $SourceRoot = $PSScriptRoot,
    [switch] $SkipPi,
    [switch] $SkipZed,
    [switch] $SkipHerdrApp
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $SourceRoot)) {
    throw "Dotfiles source root not found: $SourceRoot"
}

$SourceRoot = (Resolve-Path -LiteralPath $SourceRoot).Path
$syncDir = Join-Path $PSScriptRoot "windows"

if (-not $SkipZed) {
    & (Join-Path $syncDir "sync-zed-settings.ps1") `
        -Source (Join-Path $SourceRoot "zed\.config\zed\settings.json")
}

if (-not $SkipPi) {
    & (Join-Path $syncDir "sync-pi-settings.ps1") `
        -SourceDir (Join-Path $SourceRoot "pi\.pi\agent")
}

if (-not $SkipHerdrApp) {
    & (Join-Path $syncDir "sync-herdr-app.ps1") `
        -SourceDir (Join-Path $SourceRoot "herdr-app-mods\.config\herdr-app")
}
