---
title: Configuration packages
source_files:
  - git/.gitconfig
  - zsh/.zshrc
  - tmux/.config/tmux/tmux.conf
  - psmux/.psmux.conf
  - herdr/.config/herdr/config.toml
  - nvim/.config/nvim/init.lua
  - starship/.config/starship.toml
  - wezterm/.config/wezterm/wezterm.lua
  - agents/.agents/.skill-lock.json
  - claude/.claude/settings.json
  - agents/.agents/skills/.gitignore
  - agents/.agents/skills/artifact-driven-development/SKILL.md
  - agents/.agents/skills/feature-map/SKILL.md
  - agents/.agents/skills/aef/SKILL.md
  - agents/.agents/skills/aef/scripts/aef.py
  - agents/.agents/skills/aef/scripts/machine.json
  - docs/package_management/ideas.md
  - docs/stow-packages.md
  - pi/.pi/agent/extensions/pi-lens.json
last_reviewed: 2026-12-24
---
# Configuration packages

Selected configuration directories are repository-managed Stow packages on macOS and Linux, including WSL. They include shell, Git, terminal, editor, agent, and application configuration such as [zsh](../../zsh/.zshrc), [tmux](../../tmux/.config/tmux/tmux.conf), [psmux](../../psmux/.psmux.conf), [Herdr](../../herdr/.config/herdr/config.toml), [Neovim](../../nvim/.config/nvim/init.lua), [Starship](../../starship/.config/starship.toml), [WezTerm](../../wezterm/.config/wezterm/wezterm.lua), [Zed](../../zed/.config/zed/settings.json), and [Claude Code](../../claude/.claude/settings.json).

Unix Stow delivers Starship to `~/.config/starship.toml`, Herdr to `~/.config/herdr/config.toml`, and WezTerm to `~/.config/wezterm/wezterm.lua`. [Shared Herdr app mods](synchronization.md#shared-herdr-app-mods) go to `~/.config/herdr-app/mods`. psmux is native-Windows-only: its configuration is linked by Windows setup and is not deployed in WSL.

The tracked Zed settings hold shared preferences only. They also list the `tsgo` and `oxc` extensions, which Zed installs automatically. Connection definitions and project history are application-local state and are excluded from canonical settings; see [synchronization](synchronization.md). Claude hook commands and the Zsh `obsidian` alias use quoted `$HOME`-relative paths. These references do not install the local hooks or application binary.

WezTerm uses one shared configuration across platforms. Unix hosts deploy it through GNU Stow, while Windows setup links it into the user configuration directory. The WSL:Debian default applies only to Windows target triples; macOS and Linux retain their native default domain. These are configuration delivery paths only – none installs the WezTerm application.

## Zsh and coding agents

Claude Code and Codex source `~/.zshrc` from a non-interactive shell and replay the captured aliases, functions, and `PATH` for each command. `zsh/.zshrc` therefore loads these only for interactive shells outside an agent: completion, the `cat` (bat) and `ls` (eza) aliases, the zoxide `cd` replacement, fzf, Starship, OSC 7 directory reporting, and Zsh plugins. `PATH`, nvm, pyenv, and the remaining aliases load everywhere. On Linux and WSL, Zsh loads the mise directories saved by setup before selecting the editor and initializing fzf, Starship and zoxide so older executable copies can stay on disk. `CLAUDECODE` and `CODEX_CI` identify agents that start `zsh -i`. Pi runs commands with Bash and inherits the environment of the shell that launched it; `shellCommandPrefix` in its settings exports `GIT_EDITOR=true` so Git never waits for an editor.

To keep startup fast, `zsh/.zshrc` puts the default nvm Node.js version on `PATH` and loads nvm on first use, runs the full completion check once a day, and skips the pyenv rehash. Run `rm ~/.zcompdump` or `pyenv rehash` when a new completion or Python command is missing.

## WezTerm Mermaid preview

`zsh/.zshrc` and the native Windows PowerShell profile provide `glowm-wezterm`. It is an experimental wrapper that makes `glowm` select its iTerm2 inline-image path, which WezTerm implements. It must be run directly in WezTerm and needs the provisioned Chrome or Chromium browser; use `glowm --pdf` if inline rendering fails.

## Pi lens

The Pi Stow package includes `extensions/pi-lens.json`, enabling deferred formatting
and disabling autofix and the experimental commit guard. Lens caches, logs, and tool
binaries remain machine-local. An existing `~/.pi-lens/config.json` takes precedence;
merge wanted settings and move it aside to use the tracked configuration.

## Constraints

The repository is canonical. On macOS and Linux, Stow is the only mechanism for linking repository files into the home directory; add a package directory instead of using `ln -s` or Ansible `state: link`. Application settings that cannot safely use a WSL-backed symlink are governed by [synchronization](synchronization.md), not Stow.

## Guidance

For the detailed cross-platform, difference-first tool inventory, use [machine tooling comparison](machine-tooling.md). Global agent guidance is canonical at [agents/.agents/AGENTS.md](../../agents/.agents/AGENTS.md), installed at `~/.agents/AGENTS.md`, imported by Claude Code, and linked into Pi's agent directory. Agent-skill lockfiles record third-party skill sources, including the Herdr control skill and BMAD v7 preview skills; restored third-party directories are not committed. See [BMAD shared skills](../bmad.md) for manual restoration, per-project setup, and stable-release transition guidance.

The allowlisted local [artifact-driven-development skill](../../agents/.agents/skills/artifact-driven-development/SKILL.md) provides alignment, design, and implementation prompt templates, explicit approval gates, manual model-routing guidance, and cache-aware handoffs. It has no API runner or automatic model switching. It is installed through the existing `agents` Stow package; Pi discovers `~/.agents/skills/` and can reload updated skills with `/reload`.

The allowlisted local [feature-map skill](../../agents/.agents/skills/feature-map/SKILL.md) builds a read-only, as-built feature map of one or more codebases: business journeys, technical call graphs cited to `file:line`, and one offline HTML. It runs an alignment gate, reads a `git archive` snapshot, and tiers subagents by task (Haiku, Sonnet, Opus) with a default of three at once. It bundles Python scripts plus vendored `marked` and `mermaid` (about 2.6 MB) so the HTML opens offline. It is installed through the `agents` package and exposed to Claude Code by the `claude/.claude/skills/feature-map` link; invoke it manually with `/feature-map`.

The allowlisted local [aef skill](../../agents/.agents/skills/aef/SKILL.md) guides a ticket from an RFC to an approved Design Doc, then prints a command for `/goal` or `bmad-build-auto`. Its [command-line tool](../../agents/.agents/skills/aef/scripts/aef.py) computes versions and refuses any state change that [machine.json](../../agents/.agents/skills/aef/scripts/machine.json) does not declare. It needs Python 3.10 or later and git. It is installed through the `agents` package and exposed to Claude Code by the `claude/.claude/skills/aef` link; invoke it manually with `/aef`. See the [design](../aetosky-engineering-framework-findings.md). Run its tests with `python3 -m unittest tests.test_aef`.
