#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 ]]; then
    printf 'Usage: %s <path-to-Windows-herdr-app-AGENTS.md>\n' "$0" >&2
    exit 2
fi

repo_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
snapshot="$repo_root/herdr-app/.config/herdr-app/AGENTS.md"
temp="$(mktemp "${snapshot}.XXXXXX")"
trap 'rm -f -- "$temp"' EXIT

sed 's/\r$//' < "$1" > "$temp"
if ! grep -Fxq '<!-- Written by the Herdr app on every start. Edits here are overwritten. -->' "$temp"; then
    printf 'Source is not a generated Herdr app guide: %s\n' "$1" >&2
    exit 1
fi

if cmp -s -- "$temp" "$snapshot"; then
    printf 'Herdr app guide is unchanged.\n'
else
    chmod 644 "$temp"
    mv -fT -- "$temp" "$snapshot"
    printf 'Refreshed herdr-app/.config/herdr-app/AGENTS.md\n'
fi
