# dotfiles

Personal dotfiles for macOS, Debian/Ubuntu Linux, WSL (Debian), and native Windows.
Unix-like systems use Ansible and GNU Stow; native Windows uses PowerShell, winget, and
symlinks.

## Quick start

### macOS, Debian/Ubuntu, or WSL

Clone the repository on the target system and run this as your normal user:

```sh
./setup.sh
```

The script installs Ansible when necessary (a local virtual environment on macOS, `apt` on
Debian/Ubuntu) and applies `ansible/playbook.yml`: packages, Stow links, fonts, tmux/TPM,
and Go tooling. On Debian/Ubuntu and WSL, mise installs the shared locked CLI tools.
The other upstream installers leave tools already on `PATH` in place. Do not run it with `sudo`.

### Native Windows

From an elevated PowerShell in the repository:

```powershell
Set-ExecutionPolicy -Scope Process Bypass -Force
./setup.ps1
```

This ensures WSL2 and Debian are available, then provisions native Windows. It imports the
winget manifest, installs locked CLI tools with mise and Herdr with its official PowerShell
installer, creates configuration links, copies Pi and Zed settings, and checks the shell tools. Open a new PowerShell session
when it completes.

Use `./setup-wsl.ps1` for only the WSL stage, or `./setup-windows.ps1` for only native
Windows. `setup-windows.ps1 -SkipPackages` skips winget, mise, and Herdr installation on a
repeat run. Configuration linking, synchronization, and verification still run.

> To configure the WSL distribution after `setup.ps1`, clone this repository inside WSL and
> run `./setup.sh` there. Native Windows does not support tmux or Ghostty; psmux provides the
> native PowerShell terminal-multiplexer setup.

## Locked CLI tools

Mise owns zoxide on Debian/Ubuntu, Debian WSL, and native Windows. Homebrew still owns it
on macOS. Linux and WSL reuse the same Ansible tasks; the Windows process can read the
same checkout over its WSL network path and keeps its executables on the Windows drive.

For an existing installation, rerun setup with packages enabled and open a fresh Zsh or
PowerShell 7 session. A Unix checkout already deployed with Stow can refresh just the
locked tools with `ansible-playbook -i ansible/inventory.ini ansible/playbook.yml --tags mise`.
Run `zoxide --version` and check `command -v zoxide` in Zsh or `(Get-Command zoxide).Source`
in PowerShell. On the migrated platforms, the path should be under
`~/.local/share/dotfiles-mise/data/installs` or `%LOCALAPPDATA%\dotfiles-mise\data\installs`,
respectively. Setup leaves the old executable and the zoxide database in place. The first
run of zoxide 0.11 migrates an existing `db.zo` to `db.txt`; back up the database before
first use if you may need to roll back to an older version.

To add a supported CLI, use a mise version compatible with the lockfile (the bootstrap
version is in [mise-bootstrap.json](mise-bootstrap.json)). From the reviewed checkout, run
`mise use --pin aqua:sharkdp/hyperfine` as an example, then:

```sh
mise lock --platform linux-x64,linux-arm64,windows-x64,windows-arm64
```

Review and commit only [mise.toml](mise.toml) and [mise.lock](mise.lock) for a routine
addition. Check that every target has a download URL and checksum, then rerun setup to
install the tool and refresh the list of directories the shell loads. The zoxide entry
limits mise ownership to Linux and Windows; leave that restriction in place during the
staged rollout.

## Verify and synchronize

- Unix setup rejects unsupported operating systems and non-Debian Linux before provisioning,
  including tagged playbook runs. It dry-runs Stow, then probes `zsh`, `stow`, `nvim`, and
  `pyenv` with `--version`, and `tmux` with `-V`. These non-mutating probes also run in Ansible
  check mode; one aggregate failure reports all missing commands and probe diagnostics. To check
  manually:
  ```sh
  command -v zsh stow tmux nvim pyenv
  ```
- Windows setup reports missing tools. To check manually:
  ```powershell
  Get-Command starship, fzf, zoxide, git, nvim, eza, bat, psmux, glowm
  ```
- After setup, run `psmux`, then press `C-a` followed by `I` to install its configured plugins.
- `sync-win.ps1` refreshes the Windows-local copies of Pi and Zed settings. When the WSL
  repository is canonical, invoke it from PowerShell through its `\\wsl$` path:
  ```powershell
  & "\\wsl$\Debian\home\<user>\dotfiles\sync-win.ps1"
  ```
  Use `-SkipPi` or `-SkipZed` to synchronize only one application.
- To reach Debian WSL terminals from Herdr on Android, follow the [Herdr Android setup guide](docs/herdr-android-windows-wsl.md).
- To refresh the tracked Herdr app guide after updating and launching the Windows app, run from WSL:
  ```sh
  bash scripts/refresh-herdr-guide.sh '/mnt/c/Users/<Windows-user>/.config/herdr-app/AGENTS.md'
  ```
  Replace `<Windows-user>` with your Windows profile folder name. Review the snapshot before committing.
- To import SSH keys from the Windows profile into WSL, run `./copy-ssh-from-windows.sh`.
  It copies keys and `known_hosts`, leaves `config` to Stow, and is safe to rerun.

## Wiki validation

The source-backed [repository wiki](docs/wiki/README.md) documents operational behavior. After a source change, run:

```sh
python3 scripts/wiki_check.py check --base origin/main --head HEAD
python3 scripts/wiki_check.py audit
git diff --check
```

Update the responsible wiki page when the impact is known. If it needs human resolution, add a public-safe record under `docs/wiki/pending/` instead of guessing.

## Agent skills

The `agents` Stow package installs global agent guidance at `~/.agents/AGENTS.md`, skills
under `~/.agents/skills`, and keeps the skills CLI lockfile at
`~/.local/state/skills/.skill-lock.json`. These are Stow links to the tracked package, so
shared guidance and the dependency list stay consistent across machines. Claude Code imports
the global guidance from `~/.claude/CLAUDE.md`; Pi receives a linked copy at
`~/.pi/agent/AGENTS.md`.

- **Local skills:** add hand-written skills under `agents/.agents/skills/` and allowlist them
  in `agents/.agents/skills/.gitignore` before committing.
- **Artifact-driven development:** the local
  [`artifact-driven-development`](agents/.agents/skills/artifact-driven-development/SKILL.md)
  skill guides approved alignment → design → output with editable prompts, manual model
  selection, and cache-aware handoffs. In Pi, run `/skill:artifact-driven-development`
  with your request and artifact directory; use `/reload` after installing or editing it.
  It includes templates and approval gates, with no API runner or automatic model switching.
- **Feature map:** the local [`feature-map`](agents/.agents/skills/feature-map/SKILL.md)
  skill builds a read-only, as-built feature map of one or more codebases – business journeys
  and technical call graphs cited to `file:line` – rendered into one offline HTML. In Claude
  Code, run `/feature-map <dir> [<dir>...] [--ref <prd>] [--parallel N]`.
- **BMAD preview:** shared v7 preview skills are recorded in the global lockfile.
  See [BMAD setup and usage](docs/bmad.md) to restore them on another machine and
  initialize BMAD in a separate project. Installation is a manual step after dotfiles setup.
- **Third-party skills:** ignored after installation. Their Git source, path, and folder hash
  are recorded in `.skill-lock.json`. After setup on a new machine, load the global lockfile:
  ```sh
  cd ~/.agents
  npx skills experimental_install
  ```
  This restores the third-party skills into the global skills directory.
- **Syncing third-party skills:** run `npx skills update --global --yes`, then review and
  commit the resulting lockfile change. Do not commit the restored skill directories.
- **Durability:** vendor a third-party skill when its upstream source might disappear; a
  lockfile cannot restore a deleted or moved repository.

## Pi lens

Pi settings declare `npm:pi-lens`; Pi restores the package on startup. The tracked
`pi/.pi/agent/extensions/pi-lens.json` enables deferred formatting and disables
autofix and the experimental commit guard. Unix setup deploys it through Stow;
Windows setup and `sync-win.ps1` copy it with the other Pi settings.

An existing `~/.pi-lens/config.json` overrides this file. Merge wanted settings and
move that file aside to use the shared configuration. Project configuration can
re-enable autofix; launch `pi --no-autofix` to enforce disabling it. Restart Pi or
run `/reload` after changing the configuration.

## Repository map

| Path | Purpose |
|---|---|
| `AGENTS.md` | Maintainer and AI-agent guidance |
| `ansible/` | Unix provisioning playbook and tasks |
| `setup.sh` | macOS/Linux/WSL bootstrap |
| `setup.ps1` | Windows wrapper: WSL stage then native Windows stage |
| `setup-wsl.ps1`, `setup-windows.ps1` | Individual Windows setup stages |
| `sync-win.ps1` | Copies canonical Pi and Zed settings to Windows |
| `windows/` | PowerShell profile, package manifest, and Windows sync scripts |
| `agents/` | Global agent guidance, agent-skill Stow package, and tracked lockfile |
| `CHECKPOINT.md` | Current setup-refactor notes and constraints |
| `docs/wiki/` | Source-backed repository wiki and pending-review queue |
| `scripts/wiki_check.py` | Wiki audit and changed-path validator |
