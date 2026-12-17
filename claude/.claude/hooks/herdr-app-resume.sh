#!/usr/bin/env bash
# Remember which Claude session runs in each Herdr app terminal, so zsh can
# resume it after the terminal is lost (reboot, WSL shutdown, core crash).
# Usage: herdr-app-resume.sh start|end, with the hook JSON on stdin.

set -euo pipefail

[ -n "${HC_TERMINAL_ID:-}" ] || exit 0
command -v jq >/dev/null 2>&1 || exit 0

input=$(cat)
[ -z "$(jq -r '.agent_id // empty' <<<"$input")" ] || exit 0

state_dir="${XDG_STATE_HOME:-$HOME/.local/state}/herdr-app-resume"
state_file="$state_dir/$HC_TERMINAL_ID"

case "${1:-}" in
  start)
    session_id=$(jq -r '.session_id // empty' <<<"$input")
    [ -n "$session_id" ] || exit 0
    mkdir -p -m 0700 "$state_dir"
    jq '{session_id, cwd, transcript_path}' <<<"$input" >"$state_file.tmp"
    mv "$state_file.tmp" "$state_file"
    ;;
  end)
    # "other" covers signals (shutdown, killed terminal): keep the record so
    # the session resumes. Every other reason is a deliberate exit or switch.
    [ "$(jq -r '.reason // empty' <<<"$input")" = "other" ] || rm -f "$state_file"
    ;;
esac
