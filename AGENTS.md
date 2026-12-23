# Agent Guide

## 1. Goal and motivations

This repository makes personal dotfiles reproducible across macOS, Debian/Ubuntu Linux, WSL (Debian), and native Windows. Unix-like hosts are provisioned with Ansible and GNU Stow; Debian/Ubuntu, WSL, and native Windows share locked CLI tools through mise. Native Windows uses PowerShell, winget, symlinks, and copy-based sync for application settings that cannot safely be symlinked from WSL.

Preserve that separation: repository files are canonical; Pi and Zed settings, plus shared Herdr app mods, are copied to Windows through `sync-win.ps1`; do not introduce Windows-to-WSL copying without an explicit conflict-resolution policy. On macOS and Linux (including WSL), every symlink from a repository file into the home directory must be created by GNU Stow through a package directory; do not use `ln -s`, Ansible `state: link`, or other ad hoc links for repository files. Resolve existing targets before stowing and choose package scope as described in `docs/stow-packages.md`. Do not commit credentials or machine-local state.

## 2. Setup and verification

- **macOS / Debian / Ubuntu:** from a normal user account, run `./setup.sh`. It bootstraps Ansible (a repository-local virtual environment on macOS; `apt` on Debian/Ubuntu) and runs `ansible/playbook.yml`. Do not run it with `sudo`.
- **WSL:** from elevated Windows PowerShell, run `Set-ExecutionPolicy -Scope Process Bypass -Force; ./setup.ps1` to ensure WSL2 and Debian exist, then clone/open this repository inside the distro and run `./setup.sh` there. Use `./setup-wsl.ps1` when only the WSL stage is required.
- **Native Windows:** from elevated PowerShell, run `Set-ExecutionPolicy -Scope Process Bypass -Force; ./setup.ps1`; it runs the WSL and Windows stages. For only native provisioning, run `./setup-windows.ps1`; use `-SkipPackages` only when winget and mise installation are intentionally skipped. Open a new PowerShell session afterward.
- **Verification:** the Unix playbook rejects unsupported operating systems and non-Debian Linux before provisioning, including tagged runs. It dry-runs Stow and probes `zsh`, `stow`, `herdr`, `nvim`, and `pyenv` with `--version`, plus `tmux` with `-V`. These non-mutating probes also run in Ansible check mode, before one aggregate failure reports missing commands and diagnostics. On Windows, `setup-windows.ps1` reports whether `starship`, `fzf`, `zoxide`, `git`, `nvim`, `eza`, `bat`, `psmux`, `glowm`, and `herdr` resolve. Manually check with `Get-Command starship, fzf, zoxide, git, nvim, eza, bat, psmux, glowm, herdr` or `command -v zsh stow tmux herdr nvim pyenv` as applicable. Before committing, run the relevant setup path or targeted Ansible tags and `git diff --check`.

## 3. Documentation index

- `README.md` — user-facing bootstrap, Windows sync, skills, and layout reference.
- `CHECKPOINT.md` — current setup-refactor checkpoint and follow-up constraints.
- `ansible/playbook.yml` and `ansible/tasks/` — provisioner behavior and tags.
- `setup.sh`, `setup.ps1`, `setup-wsl.ps1`, `setup-windows.ps1`, and `sync-win.ps1` — executable setup and synchronization contracts.
- `docs/stow-packages.md` — Stow conflict resolution and package-scope rules for macOS and Linux.
- `herdr-app-mods/` – Herdr desktop app mods shared by all machines. To add one, put it in `herdr-app-mods/.config/herdr-app/mods/<name>/`, with an optional `keys.json` for its shortcuts. See `docs/wiki/synchronization.md`.
- `docs/herdr-android-windows-wsl.md` – connect Herdr on Android to Debian WSL through Windows Tailscale and troubleshoot SSH sign-in.
- `docs/herdr-app-agent-resume.md` – per-pane Claude Code and Pi session resume after the Herdr app loses its terminals.
- `docs/claude-chat-preferences.md` – paste-ready claude.ai preferences derived from the global agent guidance.
- `docs/bmad.md` – BMAD preview shared-skill installation, restoration, and per-project usage.
- `docs/package_management/ideas.md` – package lifecycle proposal, structured catalogue options, and reproducibility trade-offs.
- `docs/package_management/dotfile-manager-comparison.md` – Windows dotfile deployment options and repository fit.
- `docs/package_management/cross-platform-dotfiles-context.md` – maintainer goals, historical mise pilots, and open decisions.
- `docs/codemode-vs-context-mode.md` – Pi codemode, Claude Code plugin options, and what replacing context-mode would cover.
- `docs/aetosky-engineering-framework-findings.md` – design of the `aef` skill (`agents/.agents/skills/aef/`), a deterministic version of the Aetosky engineering framework: state machines, commands, and handoff from an approved Design Doc to implementation.
- `docs/` — detailed documentation, including `docs/wiki/machine-tooling.md` for cross-platform package and tooling inventory.
- `docs/wiki/` — source-backed operational wiki; use `python3 scripts/wiki_check.py check --base origin/main --head HEAD` and `python3 scripts/wiki_check.py audit` after source changes.

## 4. AI-agent documentation housekeeping

Keep this file a short routing guide with only these four sections. Put new or expanded documentation in `docs/`, use descriptive kebab-case names, and add each document to the index above. When setup behavior, supported platforms, sync direction, or verification changes, update the relevant user-facing documentation in the same change and validate all referenced paths and commands. Do not record secrets, private hostnames, user-specific paths, generated output, or transient investigation notes in tracked documentation.
