"""Find state in the diagrams of a Design Doc, and check its state machines."""

from __future__ import annotations

import re

START = "[*]"
STATE_NAME = re.compile(r"(?i:(?:^|_)(?:status|state|stage|phase))$|[a-z0-9](?:Status|State|Stage|Phase)$")
ARROW = re.compile(r"(\[\*\]|[^\s:]+?)(?::::\w+)?\s*-->\s*(\[\*\]|[^\s:]+?)(?::::\w+)?\s*(?::\s*(.*))?")


def state_fields(source: str) -> list[str]:
    """ENTITY.field for each field of an erDiagram or classDiagram whose name says that it holds a state."""
    found, entity, is_class = [], "", source.startswith("classDiagram")
    for line in source.split("\n")[1:]:
        line = line.split('"')[0].strip() if entity else line
        opening = re.fullmatch(r'(?:class\s+)?"?([\w.-]+)"?(?:~.*~)?(?:\[.*\])?\s*\{', line)
        member = re.fullmatch(r"([\w.-]+)\s*:\s*(.+)", line) if is_class and not entity else None
        if opening:
            entity = opening[1]
        elif line == "}":
            entity = ""
        elif entity or member:
            owner, text = (entity, line) if entity else (member[1], member[2])
            words = re.findall(r"\w+", text.split(":")[0])
            if "(" in text or not words:
                continue
            name = words[-1] if is_class else words[min(1, len(words) - 1)]
            if STATE_NAME.search(name):
                found.append(f"{owner}.{name}")
    return list(dict.fromkeys(found))


def check_machine(source: str) -> list[str]:
    """What keeps a stateDiagram from being a complete and unambiguous state machine."""
    problems, arrows, scope, parent, silent, in_note = [], [], [], {}, set(), False
    for line in source.split("\n")[1:]:
        if in_note:
            in_note = line != "end note"
            continue
        declared = re.fullmatch(r'state\s+(?:".*"\s+as\s+)?([^\s{<"]+)\s*(<<\w+>>)?\s*(\{)?', line)
        if line.startswith("note "):
            in_note = ":" not in line
        elif declared:
            parent.setdefault(declared[1], scope[-1] if scope else None)
            if declared[2] in ("<<fork>>", "<<join>>"):
                silent.add(declared[1])
            if declared[3]:
                scope.append(declared[1])
        elif line == "}" and scope:
            scope.pop()
        elif "-->" in line:
            arrow = ARROW.fullmatch(line)
            if not arrow:
                problems.append(f"cannot read '{line}'. Write 'from --> to: event'")
                continue
            for name in [n for n in arrow.group(1, 2) if n != START]:
                parent[name] = parent.get(name) or (scope[-1] if scope else None)
            arrows.append((arrow[1], arrow[2], (arrow[3] or "").strip(), scope[-1] if scope else None))

    def with_parents(name: str) -> list[str]:
        found = []
        while name and name not in found:
            found.append(name)
            name = parent.get(name)
        return found

    has_start = any(a == START and not inside for a, _, _, inside in arrows)
    if not has_start:
        problems.append("has no start. Add '[*] --> first_state'")
    # Inside a composite state, [*] stands for the entry and exit of that state.
    reached, queue = set(), [b for a, b, _, inside in arrows if a == START and not inside]
    while queue:
        for name in with_parents(queue.pop()):
            if name not in reached:
                reached.add(name)
                queue += [b for a, b, _, inside in arrows if (inside if a == START else a) == name and b != START]
    leaves = {a for a, b, _, _ in arrows if a not in (START, b)}
    ends = {(inside, b) for _, b, _, inside in arrows}
    targets: dict[tuple[str, str], str] = {}
    for a, b, event, _ in arrows:
        if START not in (a, b) and not event and not {a, b} & silent:
            problems.append(f"'{a} --> {b}' names no event. Write '{a} --> {b}: event'")
        if a != START and event and a not in silent and targets.setdefault((a, event), b) != b:
            problems.append(f"'{event}' leads from {a} to both {targets[a, event]} and {b}. Add the condition to each label")
    for name in parent:
        if has_start and name not in reached:
            problems.append(f"state {name} cannot be reached from the start")
        elif not leaves & set(with_parents(name)) and (name not in parent.values() or (name, START) in ends):
            problems.append(f"state {name} has no way out. If it is final, add '{name} --> [*]'")
    return problems
