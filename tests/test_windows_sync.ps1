#Requires -Version 5.1
[CmdletBinding()]
param()

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Assert-True([bool] $Condition, [string] $Message) {
    if (-not $Condition) { throw $Message }
}

function Assert-Equal($Actual, $Expected, [string] $Message) {
    if ($Actual -cne $Expected) { throw $Message }
}

function Assert-Log([string[]] $Actual, [string[]] $Expected) {
    Assert-Equal $Actual.Count $Expected.Count "Unexpected wrapper helper count"
    for ($index = 0; $index -lt $Expected.Count; $index++) {
        Assert-Equal $Actual[$index] $Expected[$index] "Unexpected wrapper helper or source direction"
    }
}

$repoRoot = Split-Path -Parent $PSScriptRoot
$helper = Join-Path $repoRoot "windows/sync-zed-settings.ps1"
$wrapperSource = Join-Path $repoRoot "sync-win.ps1"
$work = Join-Path ([IO.Path]::GetTempPath()) ([Guid]::NewGuid().ToString("N"))
$oldLog = $env:PRV_SYNC_FIXTURE_LOG

try {
    $source = Join-Path $work "canonical/settings.json"
    $destination = Join-Path $work "windows-local/Zed/settings.json"
    New-Item -ItemType Directory -Path (Split-Path -Parent $source) -Force | Out-Null
    New-Item -ItemType Directory -Path (Split-Path -Parent $destination) -Force | Out-Null
    $sourceText = "{`n  `"theme`": `"Dark`",`n  `"shared`": true,`n}`n"
    [IO.File]::WriteAllText($source, $sourceText, [Text.UTF8Encoding]::new($false))
    [IO.File]::WriteAllText($destination, "local-before-first-sync", [Text.UTF8Encoding]::new($false))

    & $helper -Source $source -Dest $destination | Out-Null
    Assert-Equal ([IO.File]::ReadAllText($destination)) $sourceText "Canonical settings were not copied forward"
    Assert-Equal ([IO.File]::ReadAllText("$destination.bak")) "local-before-first-sync" "First destination backup was not preserved"
    Assert-Equal ([IO.File]::ReadAllText($source)) $sourceText "Sync modified its canonical source"

    $firstWrite = (Get-Item -LiteralPath $destination).LastWriteTimeUtc
    $repeatOutput = @(& $helper -Source $source -Dest $destination)
    $isStable = @($repeatOutput | Where-Object { $_ -match '^OK ' }).Count -gt 0
    Assert-True $isStable "Identical repeat sync was not stable"
    Assert-Equal (Get-Item -LiteralPath $destination).LastWriteTimeUtc $firstWrite "Identical repeat sync rewrote the destination"
    Assert-Equal ([IO.File]::ReadAllText("$destination.bak")) "local-before-first-sync" "Existing backup was overwritten"

    [IO.File]::WriteAllText($destination, "later-local-edit", [Text.UTF8Encoding]::new($false))
    & $helper -Source $source -Dest $destination | Out-Null
    Assert-Equal ([IO.File]::ReadAllText($destination)) $sourceText "Changed destination did not return to canonical content"
    Assert-Equal ([IO.File]::ReadAllText("$destination.bak")) "local-before-first-sync" "Later sync replaced the first backup"
    Assert-Equal ([IO.File]::ReadAllText($source)) $sourceText "Sync modified its canonical source"

    $piSource = Join-Path $work "pi-canonical"
    $piDest = Join-Path $work "pi-local"
    New-Item -ItemType Directory -Path (Join-Path $piSource "extensions") -Force | Out-Null
    $lensText = '{"autofix":{"enabled":false},"format":{"enabled":true,"mode":"deferred"}}'
    [IO.File]::WriteAllText((Join-Path $piSource "extensions/pi-lens.json"), $lensText)
    $piHelper = Join-Path $repoRoot "windows/sync-pi-settings.ps1"
    & $piHelper -SourceDir $piSource -DestDir $piDest | Out-Null
    $lensDest = Join-Path $piDest "extensions/pi-lens.json"
    Assert-Equal ([IO.File]::ReadAllText($lensDest)) $lensText "Lens configuration was not copied"
    $lensWrite = (Get-Item -LiteralPath $lensDest).LastWriteTimeUtc
    & $piHelper -SourceDir $piSource -DestDir $piDest | Out-Null
    Assert-Equal (Get-Item -LiteralPath $lensDest).LastWriteTimeUtc $lensWrite "Repeat lens sync rewrote the destination"
    Assert-True (-not (Test-Path (Join-Path $piDest "auth.json"))) "Pi sync created authentication state"

    $herdrSource = Join-Path $repoRoot "herdr-app-mods/.config/herdr-app"
    $herdrDest = Join-Path $work "herdr-app-local"
    $herdrKeys = Join-Path $herdrDest "keys.json"
    $herdrHelper = Join-Path $repoRoot "windows/sync-herdr-app.ps1"
    New-Item -ItemType Directory -Path (Join-Path $herdrDest "mods/other") -Force | Out-Null
    [IO.File]::WriteAllText((Join-Path $herdrDest "mods/other/main.js"), "local-mod")

    & $herdrHelper -SourceDir $herdrSource -DestDir $herdrDest -WarningAction SilentlyContinue | Out-Null
    Assert-True (-not (Test-Path -LiteralPath $herdrKeys)) "Herdr app sync created a partial keys file"
    foreach ($file in @("main.js", "mod.json", "keys.json")) {
        $relative = "mods/tmux-prefix/$file"
        Assert-Equal ([IO.File]::ReadAllText((Join-Path $herdrDest $relative))) ([IO.File]::ReadAllText((Join-Path $herdrSource $relative))) "Herdr app mod was not copied: $file"
    }
    Assert-Equal ([IO.File]::ReadAllText((Join-Path $herdrDest "mods/other/main.js"))) "local-mod" "Herdr app sync changed another mod"

    $localKeys = '{"global":{"alt-1":"space.select:1"},"terminal":{"ctrl-a":"terminal","ctrl-left":"send:\u001bb"}}'
    [IO.File]::WriteAllText($herdrKeys, $localKeys)
    & $herdrHelper -SourceDir $herdrSource -DestDir $herdrDest -WarningAction SilentlyContinue | Out-Null
    $merged = [IO.File]::ReadAllText($herdrKeys) | ConvertFrom-Json
    Assert-Equal $merged.global."alt-1" "space.select:1" "Herdr app sync lost a local shortcut"
    Assert-Equal $merged.global."ctrl-a" "mod.open:tmux-prefix" "Herdr app prefix was not added"
    Assert-Equal $merged."mod:tmux-prefix"."ctrl-a" "tmux-prefix.send-prefix" "Herdr app mod shortcut was not added"
    Assert-Equal $merged.terminal."ctrl-a" "terminal" "Herdr app sync replaced an existing shortcut"
    Assert-Equal $merged.terminal."ctrl-left" ("send:" + [char]27 + "b") "Herdr app sync changed an escape sequence"
    Assert-Equal ([IO.File]::ReadAllText("$herdrKeys.bak")) $localKeys "Herdr app keys were not backed up"
    $herdrRepeat = @(& $herdrHelper -SourceDir $herdrSource -DestDir $herdrDest -WarningAction SilentlyContinue)
    Assert-True (@($herdrRepeat | Where-Object { $_ -notmatch '^OK ' }).Count -eq 0) "Repeat Herdr app sync was not stable"

    $wrapperRoot = Join-Path $work "wrapper"
    $mockDir = Join-Path $wrapperRoot "windows"
    New-Item -ItemType Directory -Path $mockDir -Force | Out-Null
    New-Item -ItemType Directory -Path (Join-Path $wrapperRoot "zed/.config/zed") -Force | Out-Null
    New-Item -ItemType Directory -Path (Join-Path $wrapperRoot "pi/.pi/agent") -Force | Out-Null
    Copy-Item -LiteralPath $wrapperSource -Destination (Join-Path $wrapperRoot "sync-win.ps1")
    $log = Join-Path $work "wrapper.log"
    $env:PRV_SYNC_FIXTURE_LOG = $log
    Set-Content -LiteralPath (Join-Path $mockDir "sync-zed-settings.ps1") -NoNewline -Value @'
param([string] $Source)
Add-Content -LiteralPath $env:PRV_SYNC_FIXTURE_LOG -Value ("zed|" + $Source)
'@
    Set-Content -LiteralPath (Join-Path $mockDir "sync-pi-settings.ps1") -NoNewline -Value @'
param([string] $SourceDir)
Add-Content -LiteralPath $env:PRV_SYNC_FIXTURE_LOG -Value ("pi|" + $SourceDir)
'@
    Set-Content -LiteralPath (Join-Path $mockDir "sync-herdr-app.ps1") -NoNewline -Value @'
param([string] $SourceDir)
Add-Content -LiteralPath $env:PRV_SYNC_FIXTURE_LOG -Value ("herdr-app|" + $SourceDir)
'@
    $wrapper = Join-Path $wrapperRoot "sync-win.ps1"
    $expectedZed = "zed|" + (Join-Path $wrapperRoot "zed/.config/zed/settings.json")
    $expectedPi = "pi|" + (Join-Path $wrapperRoot "pi/.pi/agent")
    $expectedHerdr = "herdr-app|" + (Join-Path $wrapperRoot "herdr-app-mods/.config/herdr-app")

    Remove-Item -LiteralPath $log -ErrorAction SilentlyContinue
    & $wrapper -SourceRoot $wrapperRoot
    Assert-Log ([IO.File]::ReadAllLines($log)) @($expectedZed, $expectedPi, $expectedHerdr)

    Remove-Item -LiteralPath $log
    & $wrapper -SourceRoot $wrapperRoot -SkipPi
    Assert-Log ([IO.File]::ReadAllLines($log)) @($expectedZed, $expectedHerdr)

    Remove-Item -LiteralPath $log
    & $wrapper -SourceRoot $wrapperRoot -SkipZed
    Assert-Log ([IO.File]::ReadAllLines($log)) @($expectedPi, $expectedHerdr)

    Remove-Item -LiteralPath $log
    & $wrapper -SourceRoot $wrapperRoot -SkipHerdrApp
    Assert-Log ([IO.File]::ReadAllLines($log)) @($expectedZed, $expectedPi)

    Write-Output "Windows sync fixtures passed"
}
finally {
    if ($null -eq $oldLog) { Remove-Item Env:PRV_SYNC_FIXTURE_LOG -ErrorAction SilentlyContinue }
    else { $env:PRV_SYNC_FIXTURE_LOG = $oldLog }
    Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue
}
