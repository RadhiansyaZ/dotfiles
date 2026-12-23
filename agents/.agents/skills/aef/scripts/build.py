"""Hand an approved Design Doc to an implementer, and verify the result."""

from __future__ import annotations

import os
import re
import shlex
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

from document import Design, read_design

# Files that bmad-build-auto writes while it works.
TOOL_PATHS = ["_bmad-output/", "_bmad/render/"]
FLAG = re.compile(r"\bASSUMPTION:\s*(.*)")
RULES = Path(__file__).resolve().parent.parent / "references" / "build-rules.md"


def git(root: Path, *args: str) -> str | None:
    result = subprocess.run(["git", *args], cwd=root, capture_output=True)
    return None if result.returncode else result.stdout.decode("utf-8", "replace")


def step_line(ticket: str, step: dict) -> str:
    return f"Aef-Step: {ticket} {step['id']} {step['fingerprint']}"


def build_steps(root: Path, ticket: str, design: Design) -> list[dict]:
    log = git(root, "log", "--fixed-strings", f"--grep=Aef-Step: {ticket} ", "--format=%B") or ""
    # A squash merge can turn message lines into list items.
    committed = {" ".join(line.lstrip(" \t*->").split()) for line in log.splitlines()}
    return [{"id": s["id"], "work": s["work"], "commit_line": step_line(ticket, s),
             "state": "done" if step_line(ticket, s) in committed else "pending"} for s in design.steps]


def find_base(root: Path, base: str | None) -> tuple[str | None, str | None]:
    """The commit to compare with, or the reason there is none."""
    if base:
        common = git(root, "merge-base", "HEAD", f"{base}^{{commit}}") if not base.startswith("-") else None
        return (common.strip(), None) if common else (None, f"--base {base} is not a commit related to this branch")
    remote = git(root, "symbolic-ref", "--quiet", "refs/remotes/origin/HEAD")
    head = git(root, "rev-parse", "--verify", "--quiet", "HEAD")
    branch = git(root, "symbolic-ref", "--quiet", "--short", "HEAD") or ""
    defaults = [remote.strip().removeprefix("refs/remotes/origin/")] if remote else ["main", "master"]
    for name in defaults:
        # The local and remote default branch can differ, so use the one nearest to HEAD.
        refs = [f"refs/heads/{name}", f"refs/remotes/origin/{name}"]
        commons = [c.strip() for c in (git(root, "merge-base", "HEAD", r) for r in refs) if c] if head else []
        if commons:
            if branch.strip() == name:
                return None, f"on the default branch '{name}'. Switch to a work branch or pass --base"
            return min(commons, key=lambda c: int(git(root, "rev-list", "--count", f"{c}..HEAD"))), None
    return None, "no default branch to compare with. Pass --base"


def path_list(output: str | None) -> list[str]:
    return [p for p in (output or "").split("\0") if p]


def changed_files(root: Path, base: str) -> tuple[list[str], list[str]]:
    """Files changed since base, and those of them that are not committed."""
    def diff(*args: str) -> list[str]:
        return path_list(git(root, "diff", "-z", "--name-only", "--no-renames", "--ignore-submodules=untracked", *args))

    dirty = diff("HEAD") + diff("--cached") + path_list(git(root, "ls-files", "-z", "--others", "--exclude-standard"))
    keep = lambda files: sorted({f for f in files if not matches(f, TOOL_PATHS)})
    return keep(diff(base, "HEAD") + dirty), keep(dirty)


def matches(path: str, patterns: list[str]) -> bool:
    """'*' stays inside one folder, '**' crosses folders, a folder name means everything below it."""
    for pattern in patterns:
        regex = ""
        for part in re.split(r"(\*\*/|\*\*|\*|\?)", pattern):
            regex += {"**/": "(?:.*/)?", "**": ".*", "*": "[^/]*", "?": "[^/]"}.get(part, re.escape(part))
        if pattern.endswith("/"):
            regex += ".*"
        elif not re.search(r"[*?][^/]*$", pattern):
            regex += "(?:/.*)?"
        if re.fullmatch(regex, path, re.S):
            return True
    return False


def stop_group(process: subprocess.Popen) -> None:
    if hasattr(os, "killpg"):
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    else:
        process.kill()
    process.wait()


def run_check(root: Path, command: str, timeout: int) -> tuple[str | None, str]:
    """The failure reason, or None, and the last lines of output."""
    with tempfile.TemporaryFile() as output:
        process = subprocess.Popen(command, shell=True, cwd=root, stdin=subprocess.DEVNULL,
                                   stdout=output, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            code = process.wait(timeout)
            reason = f"exit {code}" if code else None
        except subprocess.TimeoutExpired:
            reason = f"no result after {timeout} s"
        finally:
            # Also after success: a server left running would answer the next check with old code.
            stop_group(process)
        output.seek(0)
        tail = output.read().decode("utf-8", "replace").splitlines()[-20:]
    return reason, "\n".join(f"    {line}" for line in tail)


def flags(root: Path, files: list[str]) -> list[str]:
    found = []
    for name in files:
        path = root / name
        if not path.is_file():
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if match := FLAG.search(line):
                section = "" if re.search(r"\b[IS]\d+\b", match[1]) else " [no-section]"
                found.append(f"{name}:{number}: {match[1].strip()}{section}")
    return found


def verify(root: Path, ticket: str, body: str, step: str | None, base: str, timeout: int) -> bool:
    design, _ = read_design(body)
    failures = 0

    def report(passed: bool, text: str) -> None:
        nonlocal failures
        failures += not passed
        print(f"{'PASS' if passed else 'FAIL'} {text}", flush=True)

    for check in design.checks:
        if step in (None, check["step"]) or check["step"] == "all":
            reason, tail = run_check(root, check["command"], timeout)
            report(not reason, f"{check['id']} ({check['step']}): {check['command']}" + (f" [{reason}]" if reason else ""))
            if reason and tail:
                print(tail)
    # Read after the checks, because a check can change files too.
    changed, dirty = changed_files(root, base)
    outside = [f for f in changed if not matches(f, [*design.boundary, "artifacts/"])]
    report(not outside, "Change Boundary" + "".join(f"\n    outside: {f}" for f in outside))
    if not step:
        pending = [s for s in build_steps(root, ticket, design) if s["state"] == "pending"]
        report(not pending, "Build steps committed" + "".join(
            f"\n    pending: {s['id']}, expected commit line: {s['commit_line']}" for s in pending))
        report(not dirty, "Working tree clean" + "".join(f"\n    uncommitted: {f}" for f in dirty))
    found = flags(root, [f for f in changed if not f.startswith("artifacts/")])
    print(f"INFO {len(found)} assumption flags" + "".join(f"\n    {f}" for f in found))
    print(f"AEF VERIFY {ticket}{' ' + step if step else ''}: {'FAIL' if failures else 'PASS'}")
    return not failures


def handoff(ticket: str, pending: list[dict], target: str, base: str | None) -> str:
    aef = f"python3 {shlex.quote(str(Path(sys.argv[0]).absolute()))}"
    option = f" --base {shlex.quote(base)}" if base else ""
    design = f"artifacts/{ticket}/DESIGN.md"
    if target == "bmad":
        step = pending[0]
        return (
            f"/bmad-build-auto full Implement step {step['id']} of {design}. Do only this step: {step['work']}\n"
            f"Read {RULES} first and follow it. Change only files in the Change Boundary of {design}.\n"
            f"Never edit files in artifacts/{ticket}/.\n"
            f"Before finishing, run `{aef} verify {ticket} --step {step['id']}{option}` and make it pass.\n"
            f"The final commit message must contain this exact line: {step['commit_line']}")
    lines = "\n".join(f"- {s['id']}: {s['commit_line']}" for s in pending)
    if len(lines) > 2000:
        lines = f"- run `{aef} status {ticket}` to list each step's line"
    return (
        f"/goal Implement {design} in Build Order, one or more commits per step.\n"
        f"Read {RULES} first and follow it. Never edit files in artifacts/{ticket}/.\n"
        f"Each step's last commit message must contain its exact line:\n{lines}\n"
        f"Done when the latest output of `{aef} verify {ticket}{option}` shown in this conversation ends with "
        f"\"AEF VERIFY {ticket}: PASS\" and no file changed after that run. "
        f"Also done when a line starting with \"AEF BLOCKED:\" states which Design Doc contract cannot be met and why. "
        f"Stop after 40 turns.")
