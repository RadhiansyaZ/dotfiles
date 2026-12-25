"""Read and check the Markdown text of an artifact."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path

from states import check_machine, state_fields

TEMPLATES = Path(__file__).resolve().parent.parent / "templates"
STEP_COLUMNS = ["Step", "Work", "Covers", "Depends on"]
CHECK_COLUMNS = ["Check", "Step", "Covers", "Command"]
BOUNDARY_COLUMNS = ["Path", "Reason"]
TRADEOFF_COLUMNS = ["Option", "Rejected because"]
COMPONENT_COLUMNS = ["Component", "Owns", "Does not own"]
DISCOVERY_COLUMNS = ["Need", "Existing thing to build on"]
NOTE_COLUMNS = ["Comment", "Resolution"]
# A fence can start on a list item line. Text such as ```a``` on one line is not a fence.
FENCE = r"(?:[ \t]*(?:[-*+]|\d+[.)])[ \t]+)?[ \t]*(?P<fence>`{3,}(?=[^`\n]*$)|~{3,})"
BUILD, CHECKS, BOUNDARY = "Build Order", "Acceptance Checks", "Change Boundary"
ARCHITECTURE, MODEL, MACHINES, FLOW = "System Architecture", "Data Model", "State Machines", "Data Flow"
STATE_DIAGRAMS = ("stateDiagram-v2", "stateDiagram")
NO_DIAGRAM = r"None: *\S"
DIAGRAMS = {ARCHITECTURE: ("flowchart", "graph"), MODEL: ("erDiagram", "classDiagram"), FLOW: ("sequenceDiagram",)}


@dataclass
class Block:
    title: str
    start: int
    text_start: int
    end: int


def lines_outside_fences(text: str) -> list[tuple[int, str]]:
    """Every line with its offset. Lines in code fences are returned empty."""
    found, fence, offset = [], "", 0
    for line in re.findall(r"[^\n]*\n|[^\n]+$", text):
        opening = None if fence else re.match(FENCE, line, re.M)
        found.append((offset, "" if fence or opening else line.rstrip("\n")))
        if opening:
            fence = opening["fence"]
        elif fence and re.fullmatch(rf"{re.escape(fence)}{fence[0]}*", line.strip()):
            fence = ""
        offset += len(line)
    return found


def diagrams(text: str, kinds: tuple[str, ...]) -> list[str]:
    """Source of each Mermaid diagram of these kinds that has content, without its comments."""
    found, fence, source = [], "", []
    for line in text.split("\n"):
        opening = None if fence else re.match(FENCE, line)
        if opening:
            fence, info, source = opening["fence"], line[opening.end():].split(), []
        elif fence and re.fullmatch(rf"{re.escape(fence)}{fence[0]}*", line.strip()):
            fence = ""
            diagram = re.sub(r"\A---\n.*?\n---(\n|\Z)", "", "\n".join(source), flags=re.S).split("\n")
            if info[:1] == ["mermaid"] and len(diagram) > 1 and re.match(r"[\w-]*", diagram[0])[0] in kinds:
                found.append("\n".join(diagram))
        elif fence and line.strip() and not line.strip().startswith("%%"):
            source.append(line.strip())
    return found


def blocks(text: str, level: int) -> list[Block]:
    """Headings of one level with the span of their text."""
    found: list[Block] = []
    for offset, line in lines_outside_fences(text):
        heading = re.match(r"(#{1,6})[ \t]+(.*?)[ \t]*#*[ \t]*$", line)
        if heading and len(heading[1]) <= level:
            if found and found[-1].end < 0:
                found[-1].end = offset
            if len(heading[1]) == level:
                found.append(Block(heading[2], offset, min(offset + len(line) + 1, len(text)), -1))
    if found and found[-1].end < 0:
        found[-1].end = len(text)
    return found


def cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", "<br>").replace("<!--", "&lt;!--")


def append_to_section(body: str, heading: str, entry: str) -> str:
    """Append to the end of a level-2 section, creating it last when absent."""
    body = body.rstrip("\n") + "\n"
    section = next((b for b in blocks(body, 2) if b.title == heading), None)
    if not section:
        return f"{body}\n## {heading}\n\n{entry}\n"
    rest = body[section.end:]
    return f"{body[:section.end].rstrip()}\n\n{entry}\n" + (f"\n{rest}" if rest else "")


def strip_comments(text: str) -> str:
    """Remove HTML comments, except where they are part of code."""
    fence = rf"^{FENCE}[^\n]*\n.*?(?:^[ \t]*(?P=fence)[`~]*[ \t]*$|\Z)"
    span = r"(?<!`)(?P<span>`+)(?!`)[^\n]*?(?<!`)(?P=span)(?!`)"
    return re.sub(rf"{fence}|{span}|<!--.*?-->",
                  lambda m: m[0] if m["fence"] or m["span"] else "", text, flags=re.S | re.M)


def sections(body: str) -> list[tuple[str, str]]:
    text = strip_comments(body)
    return [(b.title, text[b.text_start:b.end].strip()) for b in blocks(text, 2)]


def split_row(line: str) -> list[str]:
    line = re.sub(r"^\||(?<!\\)\|$", "", line.strip())
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line)]


def rows(text: str, columns: list[str]) -> tuple[list[list[str]], list[str]]:
    """Rows of every table with exactly these columns, and table lines that belong to no such table."""
    found, stray, active, after_header = [], [], False, False
    lines = [line for _, line in lines_outside_fences(text)]
    for line, following in zip(lines, [*lines[1:], ""]):
        rule = r"\s*\|?[\s:|-]*-[\s:|-]*"
        if not line.strip() or re.match(r"#{1,6}\s", line):
            active = False
        elif active:
            if not after_header:
                found.append(split_row(line))
            after_header = False
        elif split_row(line) == columns and re.fullmatch(rule, following):
            active = after_header = True
        elif re.search(r"^\s*\||\|\s*$", line) or len(split_row(line)) == len(columns):
            stray.append(line.strip())
    return found, stray


def code(text: str) -> str | None:
    """The content of a cell that is one code span or has no backticks. None for anything else."""
    span = re.fullmatch(r"(`+)(?!`)(.*)(?<!`)\1", text)
    if span and span[1] not in re.findall(r"`+", span[2]):
        return span[2].strip()
    return None if "`" in text else text


def names(text: str) -> list[str]:
    return [n for n in re.split(r"[,\s]+", text) if n and n != "-"]


@dataclass
class Design:
    boundary: list[str] = field(default_factory=list)
    steps: list[dict] = field(default_factory=list)
    checks: list[dict] = field(default_factory=list)


def read_design(body: str) -> tuple[Design, list[str]]:
    """The machine-readable parts of a Design Doc, and what is wrong with them."""
    text = dict(sections(body))
    design, problems = Design(), []

    def table(section: str, columns: list[str]) -> list[list[str]]:
        found, stray = rows(text.get(section, ""), columns)
        # Other sections can hold more tables, because nothing runs from them.
        for line in stray if section in (BUILD, CHECKS, BOUNDARY) else []:
            problems.append(f"{section}: '{line}' is not part of the table with columns {' | '.join(columns)}. Keep the "
                            "rows of that table together, and move any other table to another section")
        if not found:
            problems.append(f"{section}: needs a table with columns {' | '.join(columns)} and at least one row")
        for row in found:
            if len(row) != len(columns):
                problems.append(f"{section}: row '{row[0]}' has {len(row)} cells instead of {len(columns)}. "
                                "Write '|' inside a cell as '\\|'")
            elif not all(row):
                problems.append(f"{section}: row '{row[0]}' has an empty cell. Use '-' for none")
        return [row for row in found if len(row) == len(columns)]

    for title, content in sections(body):
        for section, columns in ((BUILD, STEP_COLUMNS), (CHECKS, CHECK_COLUMNS), (BOUNDARY, BOUNDARY_COLUMNS)):
            if title != section and rows(content, columns)[0]:
                problems.append(f"{title}: a table with columns {' | '.join(columns)} belongs in {section}")

    def unique(section: str, values: list[str], pattern: str) -> None:
        for value in dict.fromkeys(values):
            if not re.fullmatch(pattern, value):
                problems.append(f"{section}: '{value}' is not a valid ID. Expected the form {pattern.replace(chr(92) + 'd+', '1')}")
            if values.count(value) > 1:
                problems.append(f"{section}: {value} is used more than once")

    interfaces_text = text.get("Interfaces", "")
    headings = blocks(interfaces_text, 3)
    titles = [re.split(r"[:\s]", b.title)[0] for b in headings]
    # Text above the first interface applies to all of them, so it is part of each one.
    shared = interfaces_text[:headings[0].start] if headings else ""
    interfaces = {t: shared + interfaces_text[b.start:b.end] for t, b in zip(titles, headings)}
    drawn = {section: diagrams(text.get(section, ""), kinds) for section, kinds in DIAGRAMS.items()}
    shown = [set(re.findall(r"\bI\d+\b", source)) for source in drawn[FLOW]]
    for section, kinds in DIAGRAMS.items():
        reason = section != ARCHITECTURE and re.match(NO_DIAGRAM, text.get(section, ""))
        if drawn[section] or reason and not (section == FLOW and interfaces):
            continue
        other = {MODEL: ", or 'None: ' and the reason", FLOW: ", or 'None: ' and the reason when there are no interfaces"}
        problems.append(f"{section}: needs a Mermaid diagram of type {' or '.join(kinds)}{other.get(section, '')}")
    if drawn[FLOW]:
        for name in [i for i in interfaces if not any(i in ids for ids in shown)]:
            problems.append(f"{FLOW}: no sequence diagram shows {name}. Put the ID in the label of its message")
        for name in sorted(set().union(*shown) - set(interfaces)):
            problems.append(f"{FLOW}: a sequence diagram shows unknown interface {name}")
    unique("Interfaces", titles, r"I\d+")
    if not titles and interfaces_text.rstrip(".").lower() != "none":
        problems.append("Interfaces: needs a heading such as '### I1: Name' per interface, or 'None'")

    machines_text = text.get(MACHINES, "")
    machine_blocks = blocks(machines_text, 3)
    machine_ids = [re.split(r"[:\s]", b.title)[0] for b in machine_blocks]
    unique(MACHINES, machine_ids, r"M\d+")
    if not machine_blocks and not re.match(NO_DIAGRAM, machines_text):
        problems.append(f"{MACHINES}: needs a heading such as '### M1: ORDER.status' per state machine, or 'None: ' and the reason")
    machines = {}
    for name, block in zip(machine_ids, machine_blocks):
        content = machines_text[block.text_start:block.end].strip()
        found = diagrams(content, STATE_DIAGRAMS)
        if found:
            machines[name] = machines_text[block.start:block.end]
        elif not re.match(NO_DIAGRAM, content):
            problems.append(f"{MACHINES}: {name} needs a Mermaid diagram of type stateDiagram-v2, or 'None: ' and the reason")
        problems += [f"{MACHINES}: {name} {problem}" for source in found for problem in check_machine(source)]
    for name in dict.fromkeys(f for source in drawn[MODEL] for f in state_fields(source)):
        if not any(re.search(rf"(?<![\w.]){re.escape(name)}(?![\w.])", b.title) for b in machine_blocks):
            problems.append(f"{MACHINES}: {name} in the data model looks like a state. Add a heading such as "
                            f"'### M1: {name}' with its state diagram, or with 'None: ' and the reason")
    for title, content in sections(body):
        outside = content[:machine_blocks[0].start] if title == MACHINES and machine_blocks else content
        if diagrams(outside, STATE_DIAGRAMS):
            problems.append(f"{title}: a state diagram belongs under a heading such as '### M1: Name' in {MACHINES}")
    contracts = {**interfaces, **machines}

    for path, _ in table("Change Boundary", BOUNDARY_COLUMNS):
        design.boundary.append(code(path) or "")
        if (not code(path) or re.search(r"^(/|~|\.$|\./)|(^|/)\.\.(/|$)|[{},<>\\]", code(path))
                or " " in path and "`" not in path):
            problems.append(f"Change Boundary: {path} must be one path from the repository root, as a single code span, "
                            "with only '*', '**', and '?' as wildcards. Use '**' for the whole repository")
    table("Tradeoffs Considered and Rejected", TRADEOFF_COLUMNS)
    table("Discovery Record", DISCOVERY_COLUMNS)
    table("Components and Responsibilities", COMPONENT_COLUMNS)

    for step, work, covers, depends in table("Build Order", STEP_COLUMNS):
        content = " ".join([work, *names(covers), *(contracts.get(i, "") for i in names(covers)), *drawn[MODEL],
                            *(source for source, ids in zip(drawn[FLOW], shown) if ids & set(names(covers)))])
        design.steps.append({"id": step, "work": work, "covers": names(covers), "depends": names(depends),
                             "fingerprint": hashlib.sha256(" ".join(content.split()).encode()).hexdigest()[:8]})
    step_ids = [s["id"] for s in design.steps]
    unique("Build Order", step_ids, r"S\d+")
    for number, step in enumerate(design.steps):
        for other in step["depends"]:
            if other not in step_ids[:number]:
                problems.append(f"Build Order: {step['id']} depends on {other}, which is not an earlier step")

    for check, step, covers, command in table("Acceptance Checks", CHECK_COLUMNS):
        design.checks.append({"id": check, "step": step, "covers": names(covers), "command": code(command) or ""})
        if not code(command):
            problems.append(f"Acceptance Checks: the command of {check} must be a single code span")
        if step != "all" and step not in step_ids:
            problems.append(f"Acceptance Checks: {check} names unknown step {step}")
    unique("Acceptance Checks", [c["id"] for c in design.checks], r"C\d+")

    for section, items in (("Build Order", design.steps), ("Acceptance Checks", design.checks)):
        for item in items:
            for name in item["covers"]:
                if name not in contracts:
                    problems.append(f"{section}: {item['id']} covers unknown interface or state machine {name}")
    for step in step_ids:
        if not any(c["step"] == step for c in design.checks):
            problems.append(f"Build Order: {step} has no Acceptance Check of its own")
    for name in contracts:
        if not any(name in c["covers"] for c in design.checks):
            problems.append(f"{MACHINES if name in machines else 'Interfaces'}: {name} has no Acceptance Check")
    for name in machines:
        if not any(name in s["covers"] for s in design.steps):
            problems.append(f"{MACHINES}: no build step covers {name}")
    return design, problems


def lint(kind: str, body: str) -> list[str]:
    template = (TEMPLATES / f"{kind}.md").read_text(encoding="utf-8")
    required = [title for title, _ in sections(template)]
    found = sections(body)
    titles = [title for title, _ in found]
    problems = [f"{t}: section is missing" for t in required if t not in titles]
    problems += [f"{t}: section appears more than once" for t in required if titles.count(t) > 1]
    present = [t for t in dict.fromkeys(titles) if t in required]
    if present != [t for t in required if t in titles]:
        problems.append(f"sections are out of order. Expected: {', '.join(required)}")
    top = [b.start for b in blocks(strip_comments(body), 1)]
    first = next((b.start for b in blocks(strip_comments(body), 2)), len(body))
    if len(top) != 1 or top[0] > first:
        problems.append("needs exactly one level 1 heading ('# Title'), above every section")
    if any(not block.title for level in (1, 2, 3) for block in blocks(strip_comments(body), level)):
        problems.append("a heading has no title")
    problems += [f"{title}: section is empty" for title, text in found if title in required and not text]
    text = dict(found)
    for row in rows(text.get("Revision Notes", ""), NOTE_COLUMNS)[0]:
        if not any(row[1:]):
            problems.append(f"Revision Notes: no resolution for '{row[0]}'")
    if kind == "design":
        questions = text.get("Open Questions", "")
        if questions and questions.rstrip(".").lower() != "none":
            problems.append("Open Questions: answer every question, then write 'None'")
        problems += read_design(body)[1]
    return problems
