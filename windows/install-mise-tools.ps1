#Requires -Version 5.1
[CmdletBinding()]
param(
    [string] $RepoRoot = (Split-Path -Parent $PSScriptRoot)
)

$ErrorActionPreference = 'Stop'
$root = Join-Path $env:LOCALAPPDATA 'dotfiles-mise'
$mise = Join-Path $root 'mise.exe'
$bootstrap = Get-Content -LiteralPath (Join-Path $RepoRoot 'mise-bootstrap.json') -Raw | ConvertFrom-Json
$platform = switch ([Runtime.InteropServices.RuntimeInformation]::OSArchitecture) {
    X64 { 'windows-x64' }
    Arm64 { 'windows-arm64' }
    default { throw "Unsupported architecture for mise: $_" }
}
$checksum = $bootstrap.sha256.$platform

New-Item -ItemType Directory -Path $root -Force | Out-Null
if (-not (Test-Path -LiteralPath $mise) -or (Get-FileHash -LiteralPath $mise).Hash -ne $checksum) {
    $version = $bootstrap.version
    $download = Join-Path $root "mise-$([guid]::NewGuid()).download"
    $ProgressPreference = 'SilentlyContinue'
    try {
        Invoke-WebRequest -UseBasicParsing -TimeoutSec 120 -Uri "https://github.com/jdx/mise/releases/download/v$version/mise-v$version-$platform.exe" -OutFile $download
        if ((Get-FileHash -LiteralPath $download).Hash -ne $checksum) {
            throw "Checksum mismatch for mise $version ($platform)."
        }
        Move-Item -LiteralPath $download -Destination $mise -Force
    } finally {
        if (Test-Path -LiteralPath $download) { Remove-Item -LiteralPath $download -Force }
    }
}

$settings = @{
    MISE_GLOBAL_CONFIG_FILE = (Join-Path $RepoRoot 'mise.toml')
    MISE_SYSTEM_CONFIG_FILE = (Join-Path $root 'no-system.toml')
    MISE_CEILING_PATHS = (Split-Path -Parent $root)
    MISE_TRUSTED_CONFIG_PATHS = $RepoRoot
    MISE_DATA_DIR = (Join-Path $root 'data')
    MISE_CACHE_DIR = (Join-Path $root 'cache')
    MISE_STATE_DIR = (Join-Path $root 'state')
}
$previous = @{}
try {
    foreach ($key in $settings.Keys) {
        $previous[$key] = [Environment]::GetEnvironmentVariable($key)
        [Environment]::SetEnvironmentVariable($key, $settings[$key])
    }
    & $mise -C $root install --locked | Out-Host
    if ($LASTEXITCODE -ne 0) { throw "mise install --locked failed (exit $LASTEXITCODE)." }
    $binPaths = @(& $mise -C $root bin-paths)
    if ($LASTEXITCODE -ne 0) { throw "mise bin-paths failed (exit $LASTEXITCODE)." }
    $pathsFile = Join-Path $root 'bin-paths'
    [string[]] $savedPaths = if (Test-Path -LiteralPath $pathsFile) { Get-Content -LiteralPath $pathsFile -Encoding UTF8 }
    if (-not (Test-Path -LiteralPath $pathsFile) -or (($savedPaths -join "`n") -cne ($binPaths -join "`n"))) {
        [IO.File]::WriteAllLines($pathsFile, [string[]] $binPaths)
    }
} finally {
    foreach ($key in $previous.Keys) {
        [Environment]::SetEnvironmentVariable($key, $previous[$key])
    }
}
