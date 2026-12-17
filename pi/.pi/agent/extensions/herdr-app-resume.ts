// Remember which Pi session runs in each Herdr app terminal, so zsh can resume
// it after the terminal is lost (reboot, WSL shutdown, core crash).
// Pairs with the resume block at the end of ~/.zshrc.
// @ts-nocheck

import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const terminalId = process.env.HC_TERMINAL_ID;
const stateDir = path.join(
  process.env.XDG_STATE_HOME || path.join(os.homedir(), ".local", "state"),
  "herdr-app-resume",
);
const stateFile = terminalId ? path.join(stateDir, `pi-${terminalId}`) : undefined;

// Pi reports "quit" for Ctrl+C, Ctrl+D and signals alike. Run before Pi's own
// signal handlers so session_shutdown can tell a shutdown from a normal exit.
let interrupted = false;
for (const signal of ["SIGTERM", "SIGHUP"]) {
  process.prependListener(signal, () => {
    interrupted = true;
  });
}

export default function (pi) {
  if (!stateFile) return;

  pi.on("session_start", (_event, ctx) => {
    // Subagents run Pi in other modes in the same terminal; track only the TUI.
    if (ctx.mode !== "tui") return;
    const sessionFile = ctx.sessionManager.getSessionFile();
    if (!sessionFile) return;
    fs.mkdirSync(stateDir, { recursive: true, mode: 0o700 });
    const record = {
      session_id: ctx.sessionManager.getSessionId(),
      cwd: ctx.cwd,
      session_file: sessionFile,
    };
    fs.writeFileSync(`${stateFile}.tmp`, `${JSON.stringify(record, null, 2)}\n`);
    fs.renameSync(`${stateFile}.tmp`, stateFile);
  });

  pi.on("session_shutdown", (event, ctx) => {
    if (ctx.mode !== "tui") return;
    // reload/new/resume/fork start a session right after and rewrite the record.
    if (event.reason === "quit" && !interrupted) fs.rmSync(stateFile, { force: true });
  });
}
