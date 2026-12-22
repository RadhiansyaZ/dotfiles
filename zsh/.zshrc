# Claude Code and Codex source this file from a non-interactive shell and replay
# the result before each command. Load prompt, completion, and command overrides
# only for people. PATH and tool setup below must stay available to agents.
_human_shell=
[[ -o interactive && -z "$CLAUDECODE" && -z "$CODEX_CI" ]] && _human_shell=1

## History
HISTSIZE=2000
HISTFILE=~/.zsh_history
SAVEHIST=$HISTSIZE
HISTDUP=erase
setopt appendhistory
setopt sharehistory
setopt hist_ignore_space
setopt hist_ignore_all_dups
setopt hist_save_no_dups
setopt hist_ignore_dups
setopt hist_find_no_dups
setopt interactivecomments

# Docker CLI completions must be on fpath before compinit runs.
fpath=("$HOME/.docker/completions" $fpath)
fpath=("$HOME/.local/share/zsh/site-functions" $fpath)

## Load completions
# The full check is slow, so run it once a day. After adding completions, run
# `rm ~/.zcompdump` to pick them up sooner.
if [[ -n $_human_shell ]]; then
  autoload -Uz compinit
  _zcompdump_fresh=(~/.zcompdump(N.mh-24))
  if (( $#_zcompdump_fresh )); then
    compinit -C
  else
    compinit && touch ~/.zcompdump
  fi
  unset _zcompdump_fresh
fi

# Platform helpers
is_macos() { [[ "$(uname)" == "Darwin" ]]; }
is_linux() { [[ "$(uname)" == "Linux" ]]; }
is_wsl()   { [[ -n "${WSL_DISTRO_NAME:-}" ]] || grep -qi microsoft /proc/version 2>/dev/null; }

## Completion styling
zstyle ':completion:*' matcher-list 'm:{a-z}={A-Za-z}'
zstyle ':completion:*' list-colors "${(s.:.)LS_COLORS}"
zstyle ':completion:*' menu no
zstyle ':fzf-tab:complete:cd:*' fzf-preview 'ls --color $realpath'
zstyle ':fzf-tab:complete:__zoxide_z:*' fzf-preview 'ls --color $realpath'

## Keybindings
bindkey -e
# WezTerm sends Ctrl+Arrow/Delete as CSI sequences. Bind them in ZLE so they
# edit by word instead of inserting their trailing `5D`/`5C` text.
bindkey '^[[1;5D' backward-word
bindkey '^[[1;5C' forward-word
bindkey '^[[3;5~' kill-word
# bindkey -v

# CLI Alias

## Rust utility: bat eza fd fzf ripgrep tree zoxide
if [[ -n $_human_shell ]]; then
  alias cat="bat --style=plain"
  alias ls="eza"
fi
alias curltime="curl -o /dev/null -s -w 'Establish Connection: %{time_connect}s\nTTFB: %{time_starttransfer}s\nTotal: %{time_total}s\n'"
alias jqsanitize="jq -R . | jq -s . | jq -r 'join(\"\")'"
if is_macos && command -v pbpaste >/dev/null 2>&1; then
  alias pbpastejq="pbpaste | jq -R . | jq -s . | jq -r ."
fi
alias gcleanup="git branch | egrep -v \"(^\*|master|main)\" | xargs git branch -D"

# Experimental: glowm supports iTerm2 images and WezTerm implements that protocol.
# Keep the detection override scoped to this command.
glowm-wezterm() { TERM_PROGRAM=iTerm.app command glowm "$@"; }

# Function
# Clipboard helpers
copy_to_clipboard() {
  if is_macos && command -v pbcopy >/dev/null 2>&1; then
    pbcopy
  elif is_wsl && command -v clip.exe >/dev/null 2>&1; then
    clip.exe
  elif is_linux && command -v xclip >/dev/null 2>&1; then
    xclip -selection clipboard
  else
    return 1
  fi
}

disappointed() { echo -n " ಠ_ಠ " | tee /dev/tty | copy_to_clipboard; }

flip() { echo -n "（╯°□°）╯ ┻━┻" | tee /dev/tty | copy_to_clipboard; }

shrug() { echo -n "¯\\_(ツ)_/¯" | tee /dev/tty | copy_to_clipboard; }
gdiff() {
  git log --graph --color=always \
      --format="%C(auto)%h%d %s %C(black)%C(bold)%cr" "$@" \
  | fzf --ansi --preview "echo {} \
    | grep -o '[a-f0-9]\{7\}' \
    | head -1 \
    | xargs -I % sh -c 'git show --color=always %'" \
        --bind "enter:execute:
            (grep -o '[a-f0-9]\{7\}' \
                | head -1 \
                | xargs -I % sh -c 'git show --color=always % \
                | less -R') << 'FZF-EOF'
            {}
FZF-EOF"
}

kctx() {
  local ctx
  ctx=$(kubectl config get-contexts -o name | fzf --prompt='context> ' --height=40% --reverse) || return
  [[ -n "$ctx" ]] && kubectl config use-context "$ctx"
}


# XDG Base Directory Specification
export XDG_CACHE_HOME="$HOME/.cache"
export XDG_CONFIG_HOME="$HOME/.config"
export XDG_DATA_HOME="$HOME/.local/share"
export XDG_STATE_HOME="$HOME/.local/state"

export PATH=$PATH:/usr/local/bin/python3
if is_macos; then
  export PATH=/Library/Frameworks/Python.framework/Versions/3.13/bin:$PATH
fi

export PATH="$PATH:$HOME/go/bin"

# Added by Toolbox App
if is_macos && [[ -d "$HOME/Library/Application Support/JetBrains/Toolbox/scripts" ]]; then
  export PATH="$PATH:$HOME/Library/Application Support/JetBrains/Toolbox/scripts"
fi

# Added by ForgeCode installer
export PATH="$HOME/.local/bin:$PATH"

# kubectl plugin manager
export PATH="${KREW_ROOT:-$HOME/.krew}/bin:$PATH"

# Binary
export PATH=/usr/local/bin:$PATH
# complete -C '/usr/local/bin/aws_completer' aws

# Report cwd to the terminal via OSC 7 so new panes/tabs open in the current
# directory (e.g. WezTerm WSL splits land in ~ instead of /mnt/c/Users). Gated
# to terminals that consume it to avoid stray escapes elsewhere.
if [[ -n $_human_shell && ( -n "${WEZTERM_PANE:-}" || "${TERM_PROGRAM:-}" == (WezTerm|ghostty) ) ]]; then
  _osc7_report_cwd() {
    printf '\033]7;file://%s%s\033\\' "${HOST}" "${PWD// /%20}"
  }
  autoload -Uz add-zsh-hook
  add-zsh-hook chpwd _osc7_report_cwd
  _osc7_report_cwd
fi

# Shell Integration
[[ -f "$HOME/.homebrew.zshrc" ]] && source "$HOME/.homebrew.zshrc"

source $HOME/.gdt.zshrc

# >>> forge initialize >>>
# !! Contents within this block are managed by 'forge zsh setup' !!
# !! Do not edit manually - changes will be overwritten !!

# Add required zsh plugins if not already present
# if [[ ! " ${plugins[@]} " =~ " zsh-autosuggestions " ]]; then
#     plugins+=(zsh-autosuggestions)
# fi
# if [[ ! " ${plugins[@]} " =~ " zsh-syntax-highlighting " ]]; then
#     plugins+=(zsh-syntax-highlighting)
# fi
# ^ We are not using ohmyzsh, so we commented out the code above.

# Load forge shell plugin (commands, completions, keybindings) if not already loaded
# if [[ -z "$_FORGE_PLUGIN_LOADED" ]]; then
#     eval "$(forge zsh plugin)"
# fi

# Load forge shell theme (prompt with AI context) if not already loaded
# if [[ -z "$_FORGE_THEME_LOADED" ]]; then
#     eval "$(forge zsh theme)"
# fi
# <<< forge initialize <<<

# pnpm
export PNPM_HOME="$HOME/.local/share/pnpm"
case ":$PATH:" in
  *":$PNPM_HOME/bin:"*) ;;
  *) export PATH="$PNPM_HOME/bin:$PATH" ;;
esac
# pnpm end

export NVM_DIR="$HOME/.config/nvm"
# Sourcing nvm.sh is slow. Put the default Node on PATH directly and load nvm on
# first use. Keep a version inherited from the parent shell (`nvm use 24; claude`).
# If the default alias does not name an installed version, load nvm now.
if [[ -s "$NVM_DIR/nvm.sh" ]]; then
  _nvm_version=default
  while [[ -r "$NVM_DIR/alias/$_nvm_version" ]]; do
    _nvm_version=$(<"$NVM_DIR/alias/$_nvm_version")
  done
  if [[ -x "$NVM_DIR/versions/node/$_nvm_version/bin/node" ]]; then
    if [[ $PATH != *"$NVM_DIR/versions/node/"* ]]; then
      path=("$NVM_DIR/versions/node/$_nvm_version/bin" $path)
    fi
    nvm() {
      unset -f nvm
      # Agents may replay this function without the exported variables.
      export NVM_DIR="${NVM_DIR:-$HOME/.config/nvm}"
      source "$NVM_DIR/nvm.sh" --no-use
      [[ -o interactive && -s "$NVM_DIR/bash_completion" ]] && source "$NVM_DIR/bash_completion"
      nvm "$@"
    }
  else
    source "$NVM_DIR/nvm.sh"
  fi
  unset _nvm_version
fi

export PYENV_ROOT="$HOME/.pyenv"
[[ -d "$PYENV_ROOT/bin" ]] && export PATH="$PYENV_ROOT/bin:$PATH"
if command -v pyenv >/dev/null 2>&1; then
  # pip installs trigger a rehash themselves; run `pyenv rehash` if a shim is missing.
  eval "$(pyenv init - --no-rehash zsh)"
fi

if [[ -f "$HOME/.local/bin/env" ]]; then
  source "$HOME/.local/bin/env"
fi

# Load the installed dotfiles tools before any older binaries on PATH.
if is_linux && [[ -r "$XDG_DATA_HOME/dotfiles-mise/bin-paths" ]]; then
  typeset -U path
  path=("${(@f)$(<"$XDG_DATA_HOME/dotfiles-mise/bin-paths")}" $path)
fi
# Prefer zed when present (keeps prior behavior); fall back to nvim on hosts without zed (e.g. WSL/Linux).
if command -v zed >/dev/null 2>&1; then
  export EDITOR="zed --wait"
elif command -v nvim >/dev/null 2>&1; then
  export EDITOR="nvim"
fi

if [[ -n $_human_shell ]]; then
  eval "$(fzf --zsh)"
  eval "$(starship init zsh)"

  ZSH_PLUGIN_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/zsh/plugins"

  if [[ -f "$ZSH_PLUGIN_DIR/zsh-autosuggestions/zsh-autosuggestions.zsh" ]]; then
    source "$ZSH_PLUGIN_DIR/zsh-autosuggestions/zsh-autosuggestions.zsh"
  fi

  if [[ -f "$ZSH_PLUGIN_DIR/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh" ]]; then
    source "$ZSH_PLUGIN_DIR/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh"
  fi
fi

if [[ -n $_human_shell ]]; then
  eval "$(zoxide init zsh --cmd cd)"
fi

alias obsidian='"$HOME/.local/bin/obsidian.AppImage"'
alias k='kubectl1.32'
alias h='helm3'

# Keep the Unix Pi launcher ahead of Windows npm shims inherited by WSL.
[[ -x "$HOME/.pi/agent/bin/pi" ]] && export PATH="$HOME/.pi/agent/bin:$PATH"

# Resume a Claude or Pi session that was interrupted in this Herdr app terminal.
# Records come from ~/.claude/hooks/herdr-app-resume.sh and
# ~/.pi/agent/extensions/herdr-app-resume.ts. One-shot: the record is deleted
# first, so a failed resume does not loop.
if [[ -n $_human_shell && -n "$HC_TERMINAL_ID" ]] && command -v jq >/dev/null 2>&1; then
  _herdr_resume_dir="${XDG_STATE_HOME:-$HOME/.local/state}/herdr-app-resume"
  for _herdr_resume_agent in claude pi; do
    if [[ $_herdr_resume_agent == claude ]]; then
      _herdr_resume_file="$_herdr_resume_dir/$HC_TERMINAL_ID"
    else
      _herdr_resume_file="$_herdr_resume_dir/pi-$HC_TERMINAL_ID"
    fi
    [[ -f "$_herdr_resume_file" ]] || continue
    _herdr_resume_id=$(jq -r '.session_id // empty' "$_herdr_resume_file")
    _herdr_resume_cwd=$(jq -r '.cwd // empty' "$_herdr_resume_file")
    _herdr_resume_log=$(jq -r '.transcript_path // .session_file // empty' "$_herdr_resume_file")
    rm -f "$_herdr_resume_file"
    # A session with no messages has no file yet and cannot be resumed.
    [[ -n "$_herdr_resume_id" && -f "$_herdr_resume_log" ]] || continue
    [[ -d "$_herdr_resume_cwd" ]] && cd "$_herdr_resume_cwd"
    if [[ $_herdr_resume_agent == claude ]]; then
      claude --resume "$_herdr_resume_id"
    else
      pi --session "$_herdr_resume_log"
    fi
    break
  done
  unset _herdr_resume_dir _herdr_resume_agent _herdr_resume_file _herdr_resume_id _herdr_resume_cwd _herdr_resume_log
fi
unset _human_shell
