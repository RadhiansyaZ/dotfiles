---
title: Windows synchronization
source_files:
  - sync-win.ps1
  - windows/sync-pi-settings.ps1
  - windows/sync-zed-settings.ps1
  - windows/sync-herdr-app.ps1
  - scripts/merge-herdr-app-keys.py
  - herdr-app-mods/.config/herdr-app/mods/tmux-prefix/main.js
  - herdr-app-mods/.config/herdr-app/mods/tmux-prefix/keys.json
  - copy-ssh-from-windows.sh
  - scripts/refresh-herdr-guide.sh
  - herdr-app/.config/herdr-app/AGENTS.md
  - herdr-app/LICENSE
  - pi/.pi/agent/settings.json
  - pi/.pi/agent/extensions/pi-lens.json
  - zed/.config/zed/settings.json
last_reviewed: 2026-12-23
---
# Windows synchronization

[`sync-win.ps1`](../../sync-win.ps1) copies canonical Pi and Zed settings, plus shared Herdr app mods, to Windows-local application locations through the helpers in [windows/](../../windows/). It is intended to be invoked from PowerShell through the repository's WSL UNC path when WSL is canonical.

The Pi helper copies `settings.json`, `mcp.json`, and `extensions/pi-lens.json`,
creating the destination extensions directory when needed. Other Pi files remain
machine-local. A Windows-local `~/.pi-lens/config.json` overrides the copied lens
configuration; merge wanted settings and move it aside to use the shared defaults.

## Safety boundary

Pi and Zed settings flow one way, from the repository to Windows. They are copied rather than symlinked because the applications write their settings and UNC-backed symlinks are unsuitable. New Windows-to-WSL imports require an explicit conflict-resolution policy.

Zed connections and project history can contain machine-local metadata, so they remain in Zed's local state and are excluded from canonical settings. The Zed sync replaces differing Windows settings from the repository copy. It backs up an existing destination once and does not overwrite an existing backup; it does not merge or automatically preserve later Windows-local edits.

## Shared Herdr app mods

The [herdr-app-mods package](../../herdr-app-mods/.config/herdr-app/mods/) holds mods for the Herdr desktop app on every machine. Setup delivers it to `~/.config/herdr-app/mods` through Stow on macOS and Linux, and through a copy on Windows. The package contains only mods, because the app writes its own settings and guide in the same home directory.

To add another shared mod, put it in `herdr-app-mods/.config/herdr-app/mods/<name>/`, with an optional `keys.json` for its shortcuts. Setup adds those shortcuts to the machine's own `keys.json` with [merge-herdr-app-keys.py](../../scripts/merge-herdr-app-keys.py) on macOS and Linux, and with [sync-herdr-app.ps1](../../windows/sync-herdr-app.ps1) on Windows. Existing shortcuts win, and conflicts are reported. The first changed file is saved once as `keys.json.bak`. If the app has never been opened, `keys.json` does not exist and the shortcuts are skipped: open the app once, then rerun setup or the script.

Removing or changing a shortcut in the repository does not update the entry already added on a machine. Edit that machine's `keys.json` as well. On Windows, synced mod files are replaced without a backup, and a mod removed from the repository stays until deleted.

The [tmux prefix mod](https://herdr.dev/mods/herdrdev/tmux-prefix) opens a shortcut list with Ctrl+A. Press Ctrl+A twice to send it to the terminal program, such as a shell, tmux, or psmux. The mod runs `hc`, the Herdr core command, to send that key. Its [license](../../herdr-app-mods/LICENSE) is tracked with the source.

`herdr-app check` writes type files into the folder it checks. Run it on the installed copy, or delete those files from the package afterward.

## Herdr app guide snapshot

The Windows Herdr desktop app regenerates `%USERPROFILE%\.config\herdr-app\AGENTS.md` on startup. After updating, launch the app once and run from WSL. At the prompt, enter the absolute WSL path to your Windows profile directory.

```sh
printf 'Windows profile directory (WSL path): '
IFS= read -r windows_profile
bash scripts/refresh-herdr-guide.sh "$windows_profile/.config/herdr-app/AGENTS.md"
```

For restoring agent sessions in the Herdr app, see [per-pane agent resume](../herdr-app-agent-resume.md).

The app's generated copy replaces the [repository snapshot](../../herdr-app/.config/herdr-app/AGENTS.md) when the text changes. The script normalizes Windows line endings and leaves an identical snapshot alone. Keep personal notes out of the snapshot. The script changes only the snapshot, leaves Windows files alone, and does not stage, commit, or push. Review the diff before committing. The [upstream license](../../herdr-app/LICENSE) is included alongside the Herdr app files.

## Guidance

Use `-SkipPi`, `-SkipZed`, and `-SkipHerdrApp` to leave out individual applications. [`copy-ssh-from-windows.sh`](../../copy-ssh-from-windows.sh) is a separate one-way SSH import helper; it does not replace the Stow-managed SSH configuration.

Native Windows CLI provisioning uses the shared mise manifest and lockfile from the canonical checkout, with installation and cache directories local to Windows. See [Windows provisioning](windows-provisioning.md).
