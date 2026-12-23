---
title: Setup and verification
source_files:
  - README.md
  - docs/herdr-android-windows-wsl.md
  - setup.sh
  - setup-windows.ps1
  - ansible/playbook.yml
  - ansible/tasks/common.yml
  - ansible/tasks/verify.yml
  - mise-bootstrap.json
  - ansible/group_vars/all.yml
  - docs/wiki/machine-tooling.md
last_reviewed: 2026-12-23
---
# Setup and verification

Run [`./setup.sh`](../../setup.sh) as a normal user on macOS, Debian/Ubuntu, or inside WSL. It invokes the [Ansible playbook](../../ansible/playbook.yml). For native Windows, run the PowerShell entry point described in [README.md](../../README.md).

## Verification

The Unix playbook supports Darwin and Debian-family Linux. It rejects other operating systems and non-Debian Linux before provisioning, including tagged runs. Setup dry-runs Stow, then probes `zsh`, `stow`, `herdr`, `nvim`, and `pyenv` with `--version`, and `tmux` with `-V`. These non-mutating probes also run in Ansible check mode; one final failure reports every missing command and each failed probe's diagnostic. Manually check with `command -v zsh stow tmux herdr nvim pyenv`. Native Windows setup installs locked CLI tools through mise and reports shell-tool availability; manually use `Get-Command starship, fzf, zoxide, git, nvim, eza, bat, psmux, glowm, herdr` from PowerShell. In WezTerm, run `glowm-wezterm <file.md>` against a file containing Mermaid and use `glowm --pdf <file.md>` as the fallback. The cross-platform, difference-first tooling inventory is [machine tooling comparison](machine-tooling.md).

The [locked CLI rollout and verification steps](../../README.md#locked-cli-tools) cover mise on Debian/Ubuntu, WSL, and native Windows. Setup checks the mise executable against the pinned release checksums in [mise-bootstrap.json](../../mise-bootstrap.json), then uses the locked artifact for each platform. Check the version and resolved executable path of managed tools in a fresh shell. On Linux, verification prepends the saved mise directories even before a new Zsh session.

Setup also installs the [shared Herdr app mods](synchronization.md#shared-herdr-app-mods). Open the Herdr desktop app once before setup so their shortcuts can be added. If setup skipped them, open the app and run setup again.

After updating and launching the Windows Herdr desktop app, follow the [manual guide refresh](synchronization.md#herdr-app-guide-snapshot) to update its snapshot from WSL.

To reach Debian WSL terminals from Android, follow the [Herdr Android setup guide](../herdr-android-windows-wsl.md) after provisioning. It covers the SSH server in Debian, the Windows Tailscale forward, and the checks for each connection.

## BMAD setup after provisioning

Provisioning does not download BMAD skills. After deploying the `agents` package,
follow [BMAD shared skills](../bmad.md) to restore them manually, then run
`bmad setup` in each target project. The guide includes a small-change workflow,
official references, and checks for moving from the preview to stable v7.

## Engineering artifacts skill

Setup installs the `aef` skill described in [README.md](../../README.md) with the `agents` and
`claude` packages. It needs no other download. To check it after setup, run `/aef` in Claude Code.

## Stow conflict handling

For configured regular-file conflicts, Ansible preserves the file at `<target>.pre-stow` with its permissions before Stow runs. If a regular backup already exists, setup preserves it and saves the new backup in a private `<target>.pre-stow.<suffix>` directory. A symlink or other non-regular file at the backup path stops setup. Symlink conflicts are not removed by this backup path. Stow uses `--stow` to leave existing correct links in place; package paths removed later are not automatically pruned.

## Constraints

Do not run `./setup.sh` with `sudo`. On macOS, Homebrew installs Herdr. On Debian/Ubuntu, WSL, and native Windows, mise installs Herdr with the other locked CLI tools. On macOS, Debian/Ubuntu, and WSL, shared tasks provision Krew from its matching latest-release archive after checking for Git and an existing executable installation. The task removes temporary extraction files even when installation fails. Krew requires externally installed `kubectl` v1.12+ for use; setup does not install kubectl or Krew on native Windows. Krew is not part of the final critical-command probes. On Linux and WSL, remaining upstream installers check for existing commands; mise installs the pinned versions. Use the relevant setup path or targeted Ansible tags after provisioning changes. Third-party agent skills are restored from the tracked lockfile; add a local skill only after explicitly allowlisting it in `agents/.agents/skills/.gitignore`.
