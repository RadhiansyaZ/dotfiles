---
title: Windows provisioning
source_files:
  - setup.ps1
  - setup-wsl.ps1
  - setup-windows.ps1
  - windows/install-mise-tools.ps1
  - windows/packages/packages.winget.json
  - windows/powershell/Microsoft.PowerShell_profile.ps1
  - mise.toml
  - mise.lock
last_reviewed: 2026-12-22
---
# Windows provisioning

[`setup.ps1`](../../setup.ps1) is the elevated Windows entry point. It ensures the WSL stage and runs [`setup-windows.ps1`](../../setup-windows.ps1) for native packages, configuration links, copy-based settings synchronization, and command checks. The Windows package manifest is [packages.winget.json](../../windows/packages/packages.winget.json). Native Windows setup installs psmux, links its [configuration](../../psmux/.psmux.conf) to `%USERPROFILE%\.psmux.conf`, and bootstraps PPM (the psmux plugin manager). psmux is native-Windows-only and is not provisioned in WSL. Start `psmux`, then press `C-a` followed by `I` to install the configured plugins. Setup links Starship from [its canonical configuration](../../starship/.config/starship.toml) to `%USERPROFILE%\.config\starship.toml`. WezTerm is configuration-only: setup links its shared config but does not install the application; the config selects WSL:Debian only on Windows.

The manifest installs Google Chrome and setup installs `glowm` through the provisioned Go toolchain. Mise installs Herdr and setup links its configuration to `%USERPROFILE%\.config\herdr\config.toml`. In WezTerm, use `glowm-wezterm <file.md>` for the experimental inline-Mermaid path; the PowerShell wrapper scopes its iTerm2 terminal-detection override to that command.

## Guidance

Use `setup-wsl.ps1` only for the WSL stage and `setup-windows.ps1` only for native provisioning. Use `-SkipPackages` only when deliberately skipping winget and mise installation on a repeat run.

[The native mise installer](../../windows/install-mise-tools.ps1) reads the shared manifest and lockfile from the canonical checkout, including over the WSL network path. It installs tools and saves their directories under `%LOCALAPPDATA%\dotfiles-mise`. The PowerShell 7 profile prepends those directories before initializing shell tools, so old WinGet executables can stay installed. Setup also uses these paths before compiling glowm and reporting command availability. The [mise manifest](../../mise.toml) is the CLI inventory, while WinGet handles desktop applications, Git, PowerShell, Python and NVM for Windows.

## Verification

Open a new PowerShell session after setup, then follow [setup and verification](setup-and-verification.md).
