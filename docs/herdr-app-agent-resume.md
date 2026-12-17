# Resume agent sessions in the Herdr app

The Herdr desktop app keeps agents running while the window is closed. When a terminal is lost (reboot, WSL shutdown, core crash), the app restores the pane as a shell in its last folder and does not run the agent again. The TUI's `resume_agents_on_restore` setting in `herdr/.config/herdr/config.toml` does not apply to the app.

This repository adds per-pane resume for Claude Code and Pi, so two sessions in the same folder each come back to their own conversation.

## How it works

```mermaid
sequenceDiagram
    participant A as Agent (pane t4)
    participant F as ~/.local/state/herdr-app-resume/
    participant Z as zsh (restored pane t4)
    A->>F: on session start, write session ID, folder and session file
    Note over A: reboot or WSL shutdown
    Z->>F: read and delete the pane's record
    Z->>A: cd folder, then claude --resume ID or pi --session FILE
```

Both agents key their record on `HC_TERMINAL_ID`, which herdr-core sets in every terminal and keeps when it recovers a lost terminal. Claude writes `<terminal id>`; Pi writes `pi-<terminal id>`.

### Claude Code

- `claude/.claude/hooks/herdr-app-resume.sh` runs on `SessionStart` and `SessionEnd` (registered in `claude/.claude/settings.json`).
- `SessionStart` (startup, resume, `/clear`, compaction) overwrites the record, so it always holds the current session.
- `SessionEnd` deletes the record for every reason except `other`. A normal exit, `/clear` or `/resume` therefore does not resume after a restart. Signals from a shutdown report `other`, so the record stays.
- Subagent sessions are ignored.

### Pi

- `pi/.pi/agent/extensions/herdr-app-resume.ts` is a global extension that writes the record on `session_start` and deletes it on `session_shutdown` with reason `quit`.
- Pi reports `quit` for Ctrl+C, Ctrl+D and signals alike. The extension adds its own SIGTERM and SIGHUP listeners ahead of Pi's, marks the session as interrupted, and keeps the record in that case.
- Only the interactive TUI is tracked (`ctx.mode === "tui"`), so subagents that run Pi in other modes in the same terminal do not overwrite the record. Ephemeral sessions (`--no-session`) are skipped.

### zsh

- The end of `zsh/.zshrc` checks for a Claude record, then a Pi record, in an interactive shell that has `HC_TERMINAL_ID` set and is not inside Claude Code. It resumes the first one found.
- It deletes the record first, so a failed resume does not repeat.
- It skips sessions whose transcript or session file does not exist. Both agents write that file only after the first message, so an unused session cannot be resumed.
- Requires `jq`.

## Limits

- Other agents need their own hook or extension.
- Closing a pane while an agent runs may leave a record behind. It is used only if a later terminal gets the same ID.
