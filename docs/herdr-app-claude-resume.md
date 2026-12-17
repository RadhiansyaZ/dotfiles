# Resume Claude sessions in the Herdr app

The Herdr desktop app keeps agents running while the window is closed. When a terminal is lost (reboot, WSL shutdown, core crash), the app restores the pane as a shell in its last folder and does not run the agent again. The TUI's `resume_agents_on_restore` setting in `herdr/.config/herdr/config.toml` does not apply to the app.

This repository adds per-pane resume for Claude Code, so two Claude sessions in the same folder each come back to their own conversation.

## How it works

```mermaid
sequenceDiagram
    participant C as Claude Code (pane t4)
    participant H as herdr-app-resume.sh
    participant F as ~/.local/state/herdr-app-resume/t4
    participant Z as zsh (restored pane t4)
    C->>H: SessionStart (session_id, cwd)
    H->>F: write session_id, cwd, transcript_path
    Note over C: reboot or WSL shutdown
    Z->>F: read and delete record
    Z->>C: cd cwd; claude --resume session_id
```

- `claude/.claude/hooks/herdr-app-resume.sh` runs on `SessionStart` and `SessionEnd` (registered in `claude/.claude/settings.json`). It keys the record on `HC_TERMINAL_ID`, which herdr-core sets in every terminal and keeps when it recovers a lost terminal.
- `SessionStart` (startup, resume, `/clear`, compaction) overwrites the record, so it always holds the current session.
- `SessionEnd` deletes the record for every reason except `other`. A normal exit, `/clear` or `/resume` therefore does not resume after a restart. Signals from a shutdown report `other`, so the record stays.
- The end of `zsh/.zshrc` resumes the session automatically in an interactive shell that has `HC_TERMINAL_ID` set and is not inside Claude Code. It deletes the record first, so a failed resume does not repeat. It skips sessions whose transcript file does not exist: Claude writes the transcript only after the first message, so an unused session cannot be resumed.
- Subagent sessions are ignored. The hook requires `jq`.

## Limits

- Only Claude Code is covered. Other agents need their own hook.
- Closing a pane while Claude runs may leave a record behind. It is used only if a later terminal gets the same ID.
