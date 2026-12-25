import json
import re
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "agents/.agents/skills/aef"
SCRIPTS = SKILL / "scripts"
FIXTURES = ROOT / "tests/fixtures/aef"
DOC = ROOT / "docs/aetosky-engineering-framework-findings.md"
MACHINE = json.loads((SCRIPTS / "machine.json").read_text(encoding="utf-8"))
COMMANDS = sorted({t["command"] for t in MACHINE["transitions"]})
INPUTS = {
    "new": ["--title", "Title"],
    "repin": ["--by", "Ann"],
    "submit": ["--sanity", "passed"],
    "request-changes": ["--by", "Ann", "--comment", "Fix this"],
    "approve": ["--by", "Ann"],
    "addend": ["--by", "Ann", "--note", "Extra"],
    "revise": ["--note", "Reason"],
}


sys.path.insert(0, str(SCRIPTS))
import build  # noqa: E402
import document  # noqa: E402
import states  # noqa: E402


class AefTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.git("init", "-q")
        self.git("config", "user.name", "Eng")
        self.git("config", "user.email", "eng@example.com")
        self.git("config", "commit.gpgsign", "false")

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "work", "--allow-empty")

    def aef(self, *args):
        return subprocess.run([sys.executable, SCRIPTS / "aef.py", *args],
                              cwd=self.root, text=True, capture_output=True)

    def ok(self, *args):
        result = self.aef(*args)
        self.assertEqual(result.returncode, 0, f"{args}: {result.stderr}{result.stdout}")
        return result.stdout

    def refused(self, *args, reason):
        before = {p: p.read_bytes() for p in self.root.glob("artifacts/**/*.md")}
        result = self.aef(*args)
        self.assertEqual(result.returncode, 1, f"{args}: {result.stdout}")
        self.assertIn(reason, result.stderr)
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.glob("artifacts/**/*.md")})

    def write_text(self, target, text):
        """Replace the text below the frontmatter."""
        ticket, kind = target.split("/")
        path = self.root / "artifacts" / ticket / f"{kind.upper()}.md"
        head = path.read_text(encoding="utf-8").split("\n---\n", 1)[0]
        path.write_text(f"{head}\n---\n\n{text}", encoding="utf-8")

    def run_command(self, command, target, *extra):
        ticket, kind = target.split("/")
        path = self.root / "artifacts" / ticket / f"{kind.upper()}.md"
        if command == "submit" and path.exists():
            text = path.read_text(encoding="utf-8")
            path.write_text(re.sub(r"^(\| .+ \|) \|$", r"\1 Done |", text, flags=re.M), encoding="utf-8")
        output = self.ok(command, target, *INPUTS[command], *extra)
        if command == "new":
            self.write_text(target, (FIXTURES / f"{kind}.md").read_text(encoding="utf-8"))
        return output

    def ready(self, design=None):
        """A repository on a work branch with an approved, committed RFC and Design Doc."""
        self.git("checkout", "-qb", "main")
        self.write("README.md", "A file outside the Change Boundary.\n")
        self.commit()
        self.git("checkout", "-qb", "work")
        self.approve("T-1/rfc")
        self.run_command("new", "T-1/design")
        if design:
            self.write_text("T-1/design", design)
        self.run_command("submit", "T-1/design")
        self.run_command("approve", "T-1/design")
        self.commit()

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def build(self, step, message="{line}"):
        """Commit the fixture's build step."""
        name, word = {"S1": ("greet", "Hello"), "S2": ("bye", "Bye")}[step]
        self.write(f"src/{name}.sh", f'printf "{word}, %s\\n" "$1"\n')
        self.git("add", "-A")
        self.git("commit", "-qm", f"Build {step}\n\n" + message.format(line=self.steps()[step]["commit_line"]))

    def steps(self):
        return {s["id"]: s for s in self.status()["build_steps"]}

    def approve(self, target):
        for command in ("new", "submit", "approve"):
            self.run_command(command, target)
        self.commit()

    def status(self, ticket="T-1"):
        return json.loads(self.ok("status", ticket, "--json"))[0]

    def version(self, kind="rfc", ticket="T-1"):
        info = self.status(ticket)["artifacts"][kind]
        return info["version"], info["state"]

    def edit(self, name, old, new, ticket="T-1"):
        path = self.root / "artifacts" / ticket / name
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new, 1), encoding="utf-8")

    def check_every_command_from(self, state, path):
        table = {t["command"]: t["to"] for t in MACHINE["transitions"] if t["from"] == state}
        self.approve("dep/rfc")
        for command in COMMANDS:
            with self.subTest(command=command):
                target = f"{command}/rfc"
                for step in path:
                    self.run_command(step, target)
                self.commit()
                # A new pin makes repin meaningful; other commands reject --pin.
                pin = ["--pin", "dep/rfc"] if command == "repin" else []
                if command in table:
                    self.run_command(command, target, *pin)
                    self.assertEqual(self.version(ticket=command)[1], table[command])
                    self.ok("check")
                else:
                    self.refused(command, target, *INPUTS[command], *pin, reason="not allowed from state")

    def test_every_command_from_none(self):
        self.check_every_command_from("none", [])

    def test_every_command_from_draft(self):
        self.check_every_command_from("draft", ["new"])

    def test_every_command_from_in_review(self):
        self.check_every_command_from("in_review", ["new", "submit"])

    def test_every_command_from_approved(self):
        self.check_every_command_from("approved", ["new", "submit", "approve"])

    def test_every_state_is_covered(self):
        states = {t["from"] for t in MACHINE["transitions"]} | {t["to"] for t in MACHINE["transitions"]}
        self.assertEqual(states, {"none", "draft", "in_review", "approved"})

    def test_version_rule(self):
        expected = [("new", "0.1"), ("submit", "0.1"), ("request-changes", "0.2"), ("submit", "0.2"),
                    ("approve", "1.0"), ("addend", "1.1"), ("revise", "1.2"), ("submit", "1.2"), ("approve", "2.0")]
        for command, version in expected:
            self.run_command(command, "T-1/rfc")
            self.assertEqual(self.version()[0], version, command)
            self.commit()
        self.assertEqual([p.name for p in (self.root / "artifacts/T-1").iterdir()], ["RFC.md"])

    def test_stages_and_optional_artifacts(self):
        self.assertEqual(self.status()["stage"], "align")
        self.refused("new", "T-1/design", "--title", "D", reason="does not exist")
        self.approve("T-1/rfc")
        self.assertEqual(self.status()["stage"], "plan")
        self.refused("new", "T-1/verify", "--title", "V", reason="T-1/design does not exist")
        self.approve("T-1/design")
        self.assertEqual(self.status()["stage"], "ready")
        self.run_command("new", "T-1/impl")
        self.approve("T-1/verify")
        self.assertEqual(self.status()["stage"], "ready")

    def test_rfc_change_returns_ticket_to_plan_until_repin(self):
        self.approve("T-1/rfc")
        self.approve("T-1/design")
        self.run_command("addend", "T-1/rfc")
        self.commit()
        self.assertEqual(self.status()["stage"], "plan")
        self.assertIn("pin T-1/rfc: 1.0 -> 1.1", self.run_command("repin", "T-1/design"))
        self.assertEqual(self.version("design"), ("1.1", "approved"))
        self.assertEqual(self.status()["stage"], "ready")
        self.commit()
        self.run_command("revise", "T-1/rfc")
        self.assertEqual(self.status()["stage"], "align")
        self.refused("repin", "T-1/design", "--by", "Ann", reason="T-1/rfc is draft")

    def test_out_of_date_pin_blocks_submit_and_approve(self):
        self.approve("T-1/rfc")
        self.run_command("new", "T-1/design")
        self.run_command("addend", "T-1/rfc")
        self.commit()
        self.refused("submit", "T-1/design", "--sanity", "passed", reason="is now 1.1, pinned at 1.0")
        self.ok("repin", "T-1/design")
        self.assertEqual(self.version("design"), ("0.1", "draft"))
        self.run_command("submit", "T-1/design")
        self.run_command("addend", "T-1/rfc")
        self.refused("approve", "T-1/design", "--by", "Ann", reason="is now 1.2, pinned at 1.1")

    def test_repin_with_nothing_to_change_is_refused(self):
        self.approve("T-1/rfc")
        self.approve("T-1/design")
        self.refused("repin", "T-1/design", "--by", "Ann", reason="every pin is current")

    def test_design_needs_an_rfc_with_current_pins(self):
        self.approve("P/rfc")
        self.run_command("new", "T-1/rfc", "--pin", "P/rfc")
        self.run_command("submit", "T-1/rfc")
        self.run_command("approve", "T-1/rfc")
        self.run_command("addend", "P/rfc")
        self.assertEqual(self.status()["stage"], "align")
        self.refused("new", "T-1/design", "--title", "D", reason="T-1/rfc has an out-of-date pin")

    def test_pin_covers_the_text_as_well_as_the_version(self):
        self.approve("P/rfc")
        self.approve("P/design")
        self.approve("T-1/rfc")
        self.git("checkout", "-qb", "one")
        self.ok("addend", "P/design", "--by", "Ann", "--note", "Limit 9999")
        self.commit()
        self.git("checkout", "-qb", "two", "HEAD~1")
        self.ok("addend", "P/design", "--by", "Ann", "--note", "Limit 10")
        self.ok("repin", "T-1/rfc", "--by", "Ann", "--pin", "P/design")
        self.commit()
        self.assertEqual(self.status()["stage"], "plan")
        # Same version number with other text, as after a merge that keeps the other branch's file.
        self.git("checkout", "-q", "one", "--", "artifacts/P")
        self.assertIn("text of P/design differs", self.status()["reason"])
        self.git("checkout", "-q", "two", "--", "artifacts/P")
        self.edit("DESIGN.md", "Two scripts.", "Three scripts.", ticket="P")
        self.assertIn("text of P/design differs", self.status()["reason"])

    def test_pin_to_a_cancelled_ticket_can_be_removed(self):
        self.approve("P/rfc")
        self.approve("T-1/rfc")
        self.ok("repin", "T-1/rfc", "--by", "Ann", "--pin", "P/rfc")
        self.approve("T-1/design")
        for path in (self.root / "artifacts/P").iterdir():
            path.unlink()
        self.ok("index")
        self.commit()
        self.assertEqual(self.status()["stage"], "align")
        self.refused("repin", "T-1/rfc", "--by", "Ann", reason="--unpin")
        self.ok("repin", "T-1/rfc", "--by", "Ann", "--unpin", "P/rfc")
        self.assertEqual(self.status()["stage"], "plan")
        self.commit()
        self.refused("repin", "T-1/design", "--by", "Ann", "--unpin", "T-1/rfc", reason="always pinned")
        self.refused("repin", "T-1/design", "--by", "Ann", "--unpin", "P/rfc", reason="is not pinned")
        self.refused("revise", "T-1/design", "--note", "x", "--unpin", "T-1/rfc", reason="only with 'repin'")

    def test_windows_line_endings(self):
        self.approve("T-1/rfc")
        self.ok("addend", "T-1/rfc", "--by", "Ann", "--note", "one\r\ntwo\rthree")
        self.commit()
        path = self.root / "artifacts/T-1/RFC.md"
        path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
        self.assertEqual(self.status()["errors"], [])
        self.run_command("revise", "T-1/rfc")
        self.run_command("submit", "T-1/rfc")

    def test_file_that_is_not_utf8(self):
        self.approve("T-1/rfc")
        path = self.root / "artifacts/T-1/RFC.md"
        path.write_bytes(path.read_bytes() + b"\xff")
        self.assertEqual(self.status()["stage"], "invalid")
        self.run_command("new", "T-2/rfc")
        self.refused("revise", "T-1/rfc", "--note", "x", reason="RFC.md")

    def test_pins_cannot_form_a_loop(self):
        self.approve("A/rfc")
        self.run_command("new", "B/rfc", "--pin", "A/rfc")
        self.run_command("submit", "B/rfc")
        self.run_command("approve", "B/rfc")
        self.refused("repin", "A/rfc", "--by", "Ann", "--pin", "B/rfc", reason="leads back")

    def test_text_edited_after_review_or_approval(self):
        self.run_command("new", "T-1/rfc")
        self.run_command("submit", "T-1/rfc")
        self.edit("RFC.md", "\n# Title", "\n# Other")
        self.assertEqual(self.status()["stage"], "invalid")
        self.refused("approve", "T-1/rfc", "--by", "Ann", reason="text changed while in_review")
        self.run_command("request-changes", "T-1/rfc")
        self.run_command("submit", "T-1/rfc")
        self.run_command("approve", "T-1/rfc")
        self.commit()
        self.edit("RFC.md", "# Other", "# Third")
        self.assertEqual(self.aef("check").returncode, 1)
        self.refused("addend", "T-1/rfc", "--by", "Ann", "--note", "x", reason="text changed while approved")
        self.run_command("revise", "T-1/rfc")
        self.ok("check")

    def test_hand_edited_frontmatter_is_reported(self):
        self.run_command("new", "T-1/rfc")
        self.edit("RFC.md", 'state: "draft"', 'state: "approved"')
        self.assertEqual(self.status()["stage"], "invalid")
        self.refused("addend", "T-1/rfc", "--by", "Ann", "--note", "x", reason="history gives 'draft'")
        self.edit("RFC.md", 'state: "approved"', "state: draft")
        self.assertEqual(self.status()["artifacts"]["rfc"]["state"], "unreadable")
        self.refused("submit", "T-1/rfc", "--sanity", "passed", reason="not written by aef")

    def test_every_frontmatter_field_is_protected(self):
        self.approve("T-1/rfc")
        self.approve("T-1/design")
        path = self.root / "artifacts/T-1/DESIGN.md"
        original = path.read_text(encoding="utf-8")
        head = original.split("\n---\n")[0]
        for old, new in [('"passed"\ncontent', '"skipped"\ncontent'), ('approver: "Ann"', 'approver: "Bob"'),
                         ('"artifact": "rfc", "version": "1.0"', '"artifact": "rfc", "version": "1.1"'),
                         ('version: "1.0"', 'version: "3.0"'), ('ticket: "T-1"', 'ticket: "T-2"'),
                         ('pins:\n', 'pins:\n  - {"ticket": "../..", "artifact": "rfc", "version": "1.0", "content_hash": "x"}\n'),
                         ('pins:\n', 'pins:\n  - 5\n'), ('history:\n', 'history:\n  - {"event": "new"}\n'),
                         ('history:\n', 'history: 3\nx:\n'), ('title: "Title"', "title: 5"),
                         ('title: "Title"', 'title: "Other"'), ('"event": "submit", "version": "0.1", "by": "Eng"', '"event": "submit", "version": "0.1", "by": "Bob"'), ('version: "1.0"', "version: null")]:
            with self.subTest(new):
                self.assertIn(old, head)
                path.write_text(original.replace(old, new, 1), encoding="utf-8")
                self.assertEqual(self.status()["stage"], "invalid")
                result = self.aef("check")
                self.assertEqual((result.returncode, result.stderr), (1, ""))
                self.assertNotIn("Traceback", self.aef("addend", "T-1/design", "--by", "Ann", "--note", "x").stderr)

    def test_approved_version_must_be_committed_before_it_changes(self):
        for command in ("new", "submit", "approve"):
            self.run_command(command, "T-1/rfc")
        for command in ("addend", "revise"):
            self.refused(command, "T-1/rfc", *INPUTS[command], reason="not committed yet")

    def test_decisions_need_a_named_human(self):
        self.run_command("new", "T-1/rfc")
        self.run_command("submit", "T-1/rfc")
        self.refused("approve", "T-1/rfc", reason="--by")
        self.refused("approve", "T-1/rfc", "--by", "  ", reason="--by")
        self.refused("request-changes", "T-1/rfc", "--comment", "x", reason="--by")

    def test_sections_written_by_commands(self):
        self.run_command("new", "T-1/rfc")
        self.run_command("submit", "T-1/rfc")
        self.ok("request-changes", "T-1/rfc", "--by", "Ann", "--comment", "a | b\nc")
        self.run_command("submit", "T-1/rfc")
        self.run_command("approve", "T-1/rfc")
        self.commit()
        self.ok("addend", "T-1/rfc", "--by", "Ann", "--note", "first")
        self.commit()
        self.ok("addend", "T-1/rfc", "--by", "Ann", "--note", "second")
        text = (self.root / "artifacts/T-1/RFC.md").read_text(encoding="utf-8")
        self.assertIn("| a \\| b<br>c | Done |", text)
        self.assertEqual(text.count("## Addenda\n"), 1)
        self.assertLess(text.index("\nfirst\n"), text.index("\nsecond\n"))

    def test_index_and_extra_copies(self):
        self.run_command("new", "T-1/rfc")
        self.write("artifacts/T-1/design-review.md", "A supporting file.")
        self.ok("check")
        for name in ("RFC-v2.md", "rfc_v2.md", "DESIGN2.md", "RFC copy.md", "DESIGN-T-1-slug-v1.0.approved.md"):
            copy = self.root / "artifacts/T-1" / name
            copy.write_text("copy", encoding="utf-8")
            self.assertIn("extra copy", self.aef("check").stdout)
            copy.unlink()
        self.ok("check")
        index = self.root / "artifacts/ARTIFACTS.md"
        index.write_text(index.read_text(encoding="utf-8") + "edit\n", encoding="utf-8")
        self.assertIn("out of date", self.aef("check").stdout)
        self.ok("index")
        self.ok("check")

    def test_moved_ticket_folder_is_reported(self):
        self.approve("T-1/rfc")
        (self.root / "artifacts/T-1").rename(self.root / "artifacts/T-2")
        self.assertIn("frontmatter names T-1/rfc", self.aef("check").stdout)

    def test_input_that_would_break_the_document(self):
        self.approve("T-1/rfc")
        self.refused("addend", "T-1/rfc", "--by", "Ann", "--note", "a\n## New", reason="--note cannot contain")
        self.ok("new", "T-2/rfc", "--title", " a\r\nb ", "--by", "Ann\nLee")
        self.assertIn('title: "a b"', (self.root / "artifacts/T-2/RFC.md").read_text(encoding="utf-8"))
        self.run_command("revise", "T-1/rfc")
        self.run_command("submit", "T-1/rfc")
        self.ok("request-changes", "T-1/rfc", "--by", "Ann", "--comment", "remove <!-- this", "--comment", "and -->")
        self.assertIn("no resolution for 'and -->'", self.aef("lint", "T-1/rfc").stdout)

    def test_legacy_artifacts_are_left_alone(self):
        old = self.root / "artifacts/active/T-0"
        old.mkdir(parents=True)
        (old / "RFC.md").write_text("old", encoding="utf-8")
        (self.root / "artifacts/ARTIFACTS.md").write_text("# Hand-written\n", encoding="utf-8")
        self.refused("new", "T-1/rfc", "--title", "x", reason="Rename it to ARTIFACTS-legacy.md")
        self.assertFalse((self.root / "artifacts/T-1").exists())
        self.assertEqual(json.loads(self.ok("status", "--json")), [])
        self.refused("new", "../x/rfc", "--title", "x", reason="is not TICKET/")
        self.refused("new", "active/rfc", "--title", "x", reason="is not TICKET/")

    def lint_design(self, old, new):
        text = (FIXTURES / "design.md").read_text(encoding="utf-8")
        self.assertIn(old, text)
        return document.lint("design", text.replace(old, new, 1))

    def test_fixtures_pass_lint_and_empty_templates_fail(self):
        for kind in MACHINE["artifacts"]:
            self.assertEqual(document.lint(kind, (FIXTURES / f"{kind}.md").read_text(encoding="utf-8")), [])
            template = (SKILL / "templates" / f"{kind}.md").read_text(encoding="utf-8")
            self.assertTrue(any("is empty" in p for p in document.lint(kind, template)))

    def test_each_lint_rule(self):
        cases = [
            ("## Deployment Considerations\n\nNone\n", "", "Deployment Considerations: section is missing"),
            ("## Deployment Considerations\n\nNone\n", "## Deployment Considerations\n", "Deployment Considerations: section is empty"),
            ("## Deployment Considerations\n\nNone\n", "## Deployment Considerations\n\n<!-- later -->\n", "Deployment Considerations: section is empty"),
            ("## Deployment Considerations\n", "## Deployment Considerations\n\nx\n\n## Deployment Considerations\n", "Deployment Considerations: section appears more than once"),
            ("## Dependencies\n\nNone\n", "", "Dependencies: section is missing"),
            ("## Open Questions\n\nNone", "## Open Questions\n\nWhich port?", "Open Questions: answer every question"),
            ("### I2: Farewell", "### Farewell", "'Farewell' is not a valid ID"),
            ("### I2: Farewell", "### I1: Farewell", "Interfaces: I1 is used more than once"),
            ("| C2 | S2 | I2 |", "| C2 | S2 | - |", "Interfaces: I2 has no Acceptance Check"),
            ("| C2 | S2 | I2 |", "| C2 | S1 | I2 |", "Build Order: S2 has no Acceptance Check of its own"),
            ("| C2 | S2 | I2 |", "| C2 | S9 | I2 |", "C2 names unknown step S9"),
            ("| C2 | S2 | I2 |", "| C1 | S2 | I2 |", "Acceptance Checks: C1 is used more than once"),
            ("| C2 | S2 | I2 |", "| C2 | S2 | I7 |", "C2 covers unknown interface or state machine I7"),
            ("script | I2 | S1 |", "script | I2 | S2 |", "S2 depends on S2, which is not an earlier step"),
            ("script | I2 | S1 |", "script | I2 | |", "Build Order: row 'S2' has an empty cell"),
            ("| Python script | A shell script is enough |\n", "", "Tradeoffs Considered and Rejected: needs a table"),
            ("Ann \\| grep", "Ann | grep", "row 'C2' has 5 cells instead of 4"),
            ("| C3 | all | - | `test -d src` |", "|", "row '' has 1 cells instead of 4"),
            ("| C3 | all | - | `test -d src` |", "More text", "row 'More text' has 1 cells instead of 4"),
            ("| C3 | all |", "\n| C3 | all |", "is not part of the table"),
            ("| C3 | all |", "#| C3 | all |", "row '#' has 5 cells"),
            ("| C3 | all |", "# Note\n| C3 | all |", "exactly one level 1 heading"),
            ("# Title\n", "", "exactly one level 1 heading"),
            ("| C3 | all |", "## \n| C3 | all |", "a heading has no title"),
            ("## Open Questions", "## More\n\n| Check | Step | Covers | Command |\n|---|---|---|---|\n| C4 | all | - | `false` |\n\n## Open Questions", "belongs in Acceptance Checks"),
            ("| Scripts |", "| Scr\n\nipts |", "'ipts |' is not part of the table"),
            ("| C3 | all |", "<!-- suites -->\n| C3 | all |", "is not part of the table"),
            ("## Open Questions", "| Check | Shell |\n|---|---|\n| C4 | `false` |\n\n## Open Questions", "is not part of the table"),
            ("`test -d src`", "`test -d src` and `false`", "the command of C3 must be a single code span"),
            *(("| `src/**` |", f"| {path} |", "must be one path from the repository root") for path in
              ("`src/a.sh`, `src/b.sh`", "src/a.sh, src/b.sh", "`./src/**`", "`/src/**`", "`src/{a,b}.sh`", "`src/**` (scripts)", "`../x`", "`.`",
               "src/a.sh and src/b.sh", "src/a.sh<br>src/b.sh", "src/** (scripts)")),
            ("| C3 | all | - | `test -d src` |", "\nC3 | all | - | `false`", "is not part of the table"),
            ("| `src/**` | Scripts |\n", "", "Change Boundary: needs a table"),
            ("| Print text | `printf` in the shell |\n", "", "Discovery Record: needs a table"),
            ("| `src/greet.sh` | The greeting | The farewell |\n| `src/bye.sh` | The farewell | The greeting |\n", "",
             "Components and Responsibilities: needs a table"),
            ("flowchart LR", "sequenceDiagram", "System Architecture: needs a Mermaid diagram of type flowchart or graph"),
            ("```mermaid\nflowchart", "```\nflowchart", "System Architecture: needs a Mermaid diagram"),
            ("    user[User] -->|I1 NAME| greet[src/greet.sh]\n    user -->|I2 NAME| bye[src/bye.sh]\n", "    %% later\n",
             "System Architecture: needs a Mermaid diagram"),
            ("Two scripts.\n\n```mermaid", "None: two scripts.\n\n```text", "System Architecture: needs a Mermaid diagram"),
            ("None: the scripts pass one string.", "None", "Data Model: needs a Mermaid diagram of type erDiagram or classDiagram"),
            ("None: the scripts pass one string.", "One string.", "Data Model: needs a Mermaid diagram"),
            ("    User->>bye.sh: I2 NAME", "    %% I2\n    User->>bye.sh: NAME", "Data Flow: no sequence diagram shows I2"),
            ("    User->>bye.sh: I2 NAME", "    User->>bye.sh: I2 or I22", "a sequence diagram shows unknown interface I22"),
        ]
        for old, new, expected in cases:
            with self.subTest(expected):
                problems = self.lint_design(old, new)
                self.assertTrue(any(expected in p for p in problems), problems)
        swapped = self.lint_design("## Dependencies\n\nNone\n\n", "")
        self.assertIn("Dependencies: section is missing", swapped)
        text = (FIXTURES / "rfc.md").read_text(encoding="utf-8")
        text = text.replace("## Constraints", "## X").replace("## Success Criteria", "## Constraints").replace("## X", "## Success Criteria")
        self.assertIn("out of order", document.lint("rfc", text)[0])

    def test_other_tables_and_unusual_fences_are_accepted(self):
        cases = [("| Python script | A shell script is enough |\n", "| Python script | A shell script is enough |\n\n| Option | Startup |\n|---|---|\n| Python | 30 ms |\n"),
                 ("## Deployment Considerations\n\nNone", "## Deployment Considerations\n\n- ```sh\n  # comment\n  ```\n"),
                 ("## Deployment Considerations\n\nNone", "## Deployment Considerations\n\n```a``` is inline"),
                 ("## Deployment Considerations\n\nNone", "## Deployment Considerations\n\n1. Step\n\n    ~~~\n# comment\n    ~~~\n")]
        for old, new in cases:
            with self.subTest(new):
                self.assertEqual(self.lint_design(old, new), [])

    def test_data_flow_needs_a_diagram_when_there_are_interfaces(self):
        text = (FIXTURES / "design.md").read_text(encoding="utf-8")
        start, end = text.index("## Data Flow"), text.index("## Tradeoffs")
        text = text[:start] + "## Data Flow\n\nNone: one call.\n\n" + text[end:]
        self.assertEqual([p.split(",")[0] for p in document.lint("design", text)],
                         ["Data Flow: needs a Mermaid diagram of type sequenceDiagram"])
        start, end = text.index("### I1"), text.index("## Dependencies")
        text = (text[:start] + "None\n\n" + text[end:]).replace("| I1 |", "| - |").replace("| I2 |", "| - |")
        self.assertEqual(document.lint("design", text), [])

    def test_diagram_forms(self):
        for text, count in (("```mermaid\nerDiagram\n  A ||--o{ B : has\n```", 1),
                            ("- ```mermaid\n  flowchart LR\n  a --> b\n  ```", 1),
                            ("~~~mermaid\n---\ntitle: X\n---\n%%{init: {}}%%\n\nerDiagram\nA {\n}\n~~~", 1),
                            ("```mermaid\nerDiagram\nA\n```\n\n```mermaid\nflowchart LR;\na\n```", 2),
                            ("```mermaid\nerDiagram\n```", 0), ("```mermaid\n```", 0),
                            ("```mermaid\nerDiagramX\na\n```", 0), ("```mermaid\nerDiagram\nA", 0), ("erDiagram\nA", 0)):
            with self.subTest(text):
                self.assertEqual(len(document.diagrams(text, ("erDiagram", "flowchart"))), count)

    def test_changed_diagrams_make_steps_pending(self):
        text = (FIXTURES / "design.md").read_text(encoding="utf-8")

        def changed(old, new):
            self.assertIn(old, text)
            before, after = (document.read_design(t)[0].steps for t in (text, text.replace(old, new)))
            return [a["id"] for a, b in zip(before, after) if a["fingerprint"] != b["fingerprint"]]

        self.assertEqual(changed("bye.sh-->>User: Bye, NAME", "bye.sh-->>User: Bye"), ["S2"])
        self.assertEqual(changed("None: the scripts pass one string.", "```mermaid\nerDiagram\n  A {\n    int id\n  }\n```"), ["S1", "S2"])
        self.assertEqual(changed("    user[User]", "    %% note\n    user[User]"), [])

    MACHINE = ("### M1: JOB.status\n\n```mermaid\nstateDiagram-v2\n    [*] --> queued\n    queued --> done: finished\n    done --> [*]\n```\n\n"
               "Other events raise an error.")

    def with_machine(self, machine=MACHINE, field="string status", covers="I1, M1"):
        text = (FIXTURES / "design.md").read_text(encoding="utf-8")
        model = f"```mermaid\nerDiagram\n  JOB {{\n    int id PK\n    {field} \"queued, done\"\n  }}\n```"
        for old, new in (("None: the scripts pass one string.", model), ("None: the scripts keep no state.", machine),
                         ("script | I1 |", f"script | {covers} |"), ("| C1 | S1 | I1 |", f"| C1 | S1 | {covers} |")):
            self.assertIn(old, text)
            text = text.replace(old, new)
        return text

    def test_state_machine_sections(self):
        none = "None: nothing changes state."
        self.assertEqual(document.lint("design", self.with_machine()), [])
        self.assertEqual(document.lint("design", self.with_machine(none, "string name", "I1")), [])
        self.assertEqual(document.lint("design", self.with_machine("### M1: JOB.status\n\nNone: a copy of a value from the vendor.", covers="I1")), [])
        for text, expected in (
            (self.with_machine(none, covers="I1"), "JOB.status in the data model looks like a state"),
            (self.with_machine(field="string run_state"), "JOB.run_state in the data model looks like a state"),
            *((self.with_machine(self.MACHINE.replace("JOB.status", other)), "JOB.status in the data model looks like a state")
              for other in ("BIG_JOB.status", "JOB.status_old")),
            (self.with_machine("Nothing.", "string name", "I1"), "State Machines: needs a heading"),
            (self.with_machine("None", "string name", "I1"), "State Machines: needs a heading"),
            (self.with_machine("### M1: JOB.status\n\nQueued, then done.", covers="I1"), "M1 needs a Mermaid diagram of type stateDiagram-v2"),
            (self.with_machine(self.MACHINE.replace("### M1", "### Job")), "'Job' is not a valid ID"),
            (self.with_machine(self.MACHINE.replace("### M1: JOB.status\n\n", "")), "a state diagram belongs under a heading"),
            (self.with_machine(none + "\n\n" + self.MACHINE.split("\n\n")[1], "string name", "I1"), "a state diagram belongs under a heading"),
            (self.with_machine().replace("Two scripts.", self.MACHINE.split("\n\n")[1]), "System Architecture: a state diagram belongs"),
            (self.with_machine(covers="I1"), "State Machines: M1 has no Acceptance Check"),
            (self.with_machine(covers="I1"), "State Machines: no build step covers M1"),
            (self.with_machine(self.MACHINE.replace(": finished", "")), "State Machines: M1 'queued --> done' names no event"),
        ):
            with self.subTest(expected):
                problems = document.lint("design", text)
                self.assertTrue(any(expected in p for p in problems), problems)

    def test_changed_state_machine_makes_its_step_pending(self):
        old, new = (document.read_design(t)[0].steps for t in (self.with_machine(), self.with_machine().replace("finished", "file written")))
        self.assertEqual([a["fingerprint"] == b["fingerprint"] for a, b in zip(old, new)], [False, True])

    def test_state_fields_in_the_data_model(self):
        for source, expected in (
            ('erDiagram\nA ||--o{ B : "has status"\nA {\nstring status PK "x state"\nstring estate\nint status_code\n}\n"C D"\nB[Label] {\nphase Phase\n}', ["A.status", "B.Phase"]),
            ("classDiagram\nclass Order {\n<<entity>>\n+String orderStatus\n-stage: Stage\n+state() State\n}\nOrder --> Item : status\nItem : +String state\nclass Box~T~ {\nT phase\n}",
             ["Order.orderStatus", "Order.stage", "Item.state", "Box.phase"]),
        ):
            self.assertEqual(states.state_fields(source), expected)

    def test_state_machine_rules(self):
        good = ["[*] --> a", "a --> b: go", "b --> [*]"]
        composite = ["[*] --> a", "a --> Busy: go", "state Busy {", "[*] --> x", "x --> y: next", "y --> x: back", "}", "Busy --> a: stop"]
        for lines, expected in (
            (good, None), (composite, None),
            ([*good, "direction LR", "classDef red fill:#f00", "note right of a : x --> y", "note left of b", "p --> q", "end note", "a : text"], None),
            (["[*] --> a", "a --> x: go", "state Busy {", "[*] --> x", "x --> y: next", "}", "Busy --> a: stop"], None),
            (["[*] --> a", 'state "Long name" as b', "a:::red --> b : go", "b --> a: back"], None),
            (["[*] --> f", "state f <<fork>>", "f --> a", "f --> b", "a --> [*]", "b --> [*]"], None),
            (["[*] --> a", "state c <<choice>>", "a --> c: paid", "c --> b: full amount", "c --> a: part", "b --> [*]"], None),
            (["[*] --> a", "a --> Busy: go", "state Busy {", "[*] --> x", "x --> [*]", "}"], "state Busy has no way out"),
            (["[*] --> a", "a --> Busy: go", "state Busy {", "x --> [*]", "}", "Busy --> a: stop"], "state x cannot be reached"),
            (["a --> b: go", "b --> [*]"], "has no start"),
            (["state X {", "[*] --> a", "a --> [*]", "}", "X --> [*]"], "has no start"),
            ([*good, "a --> c", "c --> [*]"], "'a --> c' names no event"),
            ([*good, "c --> b: go"], "state c cannot be reached"),
            ([*good, 'state "Lost" as lost'], "state lost cannot be reached"),
            (["[*] --> a", "a --> b: go", "b --> b: again"], "state b has no way out"),
            ([*good, "a --> c: go", "c --> [*]"], "'go' leads from a to both b and c"),
            ([*good, "a b --> c: go"], "cannot read 'a b --> c: go'"),
        ):
            with self.subTest(lines):
                problems = states.check_machine("\n".join(["stateDiagram-v2", *lines]))
                self.assertEqual(len(problems), 0 if expected is None else 1, problems)
                self.assertIn(expected or "", "".join(problems))

    def test_comments_inside_code_are_kept(self):
        text = (FIXTURES / "design.md").read_text(encoding="utf-8")
        text = text.replace("`test -d src`", '`grep -q "<!-- x -->" src/a`').replace(
            "Two scripts.", "Use `<!--` here.\n\n```mermaid\nA --> B\n```\n\n<!-- gone -->")
        self.assertEqual(document.lint("design", text), [])
        design, _ = document.read_design(text)
        self.assertEqual(design.checks[2]["command"], 'grep -q "<!-- x -->" src/a')
        self.assertNotIn("gone", document.strip_comments(text))

    def test_text_shared_by_all_interfaces_is_part_of_each_step(self):
        text = (FIXTURES / "design.md").read_text(encoding="utf-8")
        shared = [text.replace("### I1", f"Exit {code} on errors.\n\n### I1") for code in (2, 7)]
        prints = [[s["fingerprint"] for s in document.read_design(t)[0].steps] for t in shared]
        self.assertTrue(all(a != b for a, b in zip(*prints)))

    def test_headings_and_tables_in_code_fences_are_text(self):
        fenced = "## Deployment Considerations\n\n````sh\n```\n## Deployment Considerations\n### I9\n````\n"
        self.assertEqual(self.lint_design("## Deployment Considerations\n\nNone\n", fenced), [])
        body = "# T\n\n## Addenda\n\n```\n## not a section\n```\n\n## Last\n\nend\n"
        result = document.append_to_section(body, "Addenda", "new")
        self.assertLess(result.index("not a section"), result.index("new"))
        self.assertLess(result.index("new"), result.index("## Last"))

    def test_submit_needs_complete_content_and_resolved_comments(self):
        self.ok("new", "T-1/rfc", "--title", "T")
        self.refused("submit", "T-1/rfc", "--sanity", "passed", reason="Problem Statement: section is empty")
        self.assertEqual(self.aef("lint", "T-1/rfc").returncode, 1)
        self.write_text("T-1/rfc", (FIXTURES / "rfc.md").read_text(encoding="utf-8"))
        self.ok("lint", "T-1/rfc")
        self.run_command("submit", "T-1/rfc")
        self.run_command("request-changes", "T-1/rfc")
        self.refused("submit", "T-1/rfc", "--sanity", "passed", reason="no resolution for 'Fix this'")
        self.run_command("submit", "T-1/rfc")

    def test_build_from_handoff_to_verified(self):
        self.ready()
        self.refused("handoff", "T-1", "--to", "bmad", reason="no _bmad/")
        goal = self.ok("handoff", "T-1", "--to", "goal")
        self.assertTrue(goal.startswith("/goal ") and len(goal) < 4000, len(goal))
        for step in self.steps().values():
            self.assertEqual(step["state"], "pending")
            self.assertIn(step["commit_line"], goal)
        failed = self.aef("verify", "T-1")
        self.assertEqual(failed.returncode, 1)
        self.assertTrue(failed.stdout.endswith("AEF VERIFY T-1: FAIL\n"))
        self.build("S1")
        self.assertTrue(self.ok("verify", "T-1", "--step", "S1").endswith("AEF VERIFY T-1 S1: PASS\n"))
        self.assertIn("pending: S2", self.aef("verify", "T-1").stdout)
        (self.root / "_bmad").mkdir()
        bmad = self.ok("handoff", "T-1", "--to", "bmad")
        self.assertIn("step S2 of", bmad)
        self.assertNotIn("step S1", bmad)
        self.build("S2", "    {line}\n\nCo-Authored-By: X <x@example.com>")
        self.assertTrue(self.ok("verify", "T-1").endswith("AEF VERIFY T-1: PASS\n"))
        self.refused("handoff", "T-1", "--to", "goal", reason="every build step is committed")

    def test_verify_reports_stray_files_dirty_tree_and_flags(self):
        self.ready()
        self.build("S1")
        self.build("S2")
        self.write("src/note.sh", "; ASSUMPTION: I1 has no locale. Using C.\n  ASSUMPTION: guess\n")
        output = self.aef("verify", "T-1").stdout
        self.assertIn("uncommitted: src/note.sh", output)
        self.assertIn("src/note.sh:1: I1 has no locale. Using C.\n", output)
        self.assertIn("src/note.sh:2: guess [no-section]", output)
        self.commit()
        self.assertIn("INFO 2 assumption flags", self.ok("verify", "T-1"))
        self.ok("addend", "T-1/design", "--by", "Ann", "--note", "ASSUMPTION: guess is accepted")
        self.commit()
        self.assertIn("INFO 2 assumption flags", self.ok("verify", "T-1"))
        self.write("other file.txt", "x")
        self.write("_bmad-output/plan.md", "x")
        self.write("_bmad/render/plan.md", "x")
        output = self.aef("verify", "T-1", "--step", "S1").stdout
        self.assertIn("outside: other file.txt", output)
        self.assertNotIn("plan.md", output)

    def verify_fails_only_on(self, *expected):
        result = self.aef("verify", "T-1")
        failed = [line for line in result.stdout.splitlines() if line.startswith("FAIL ")]
        self.assertEqual(len(failed), len(expected), result.stdout)
        for line, text in zip(failed, expected):
            self.assertIn(text, line)
        self.assertEqual(result.returncode, 1)
        self.assertTrue(result.stdout.endswith("AEF VERIFY T-1: FAIL\n"))
        return result.stdout

    def test_each_verify_condition_alone_causes_fail(self):
        self.ready()
        self.build("S1")
        self.build("S2")
        self.ok("verify", "T-1")
        self.write("src/bye.sh", "echo wrong; exit 3\n")
        self.git("commit", "-qam", "Break S2")
        self.assertIn("exit 1", self.verify_fails_only_on("C2 (S2)"))
        self.git("reset", "-q", "--keep", "HEAD~1")
        self.write("src/extra.sh", "")
        self.verify_fails_only_on("Working tree clean")
        self.git("add", "-A")
        self.verify_fails_only_on("Working tree clean")
        self.git("commit", "-qm", "Extra")
        self.ok("verify", "T-1")
        self.git("mv", "README.md", "src/README.md")
        self.git("commit", "-qm", "Move a file into the boundary")
        self.assertIn("outside: README.md", self.verify_fails_only_on("Change Boundary"))
        self.git("reset", "-q", "--keep", "HEAD~1")
        self.write("na\u00efve \u2013 file.txt", "x")
        self.commit()
        self.assertIn("outside: na\u00efve \u2013 file.txt", self.verify_fails_only_on("Change Boundary"))

    def test_verify_sees_files_written_by_checks(self):
        text = (FIXTURES / "design.md").read_text(encoding="utf-8")
        self.ready(text.replace("`test -d src`", "`echo x > stray.txt`"))
        self.build("S1")
        self.build("S2")
        self.assertIn("outside: stray.txt", self.verify_fails_only_on("Change Boundary", "Working tree clean"))

    def test_verify_reports_uncommitted_artifacts_and_staged_files(self):
        self.ready()
        self.build("S1")
        self.build("S2")
        self.run_command("addend", "T-1/design")
        self.assertIn("uncommitted: artifacts/T-1/DESIGN.md", self.verify_fails_only_on("Working tree clean"))
        self.commit()
        self.ok("verify", "T-1")
        self.write("src/temp.sh", "")
        self.git("add", "-A")
        (self.root / "src/temp.sh").unlink()
        self.assertIn("uncommitted: src/temp.sh", self.verify_fails_only_on("Working tree clean"))

    def test_verify_needs_something_to_compare(self):
        self.ready()
        self.build("S1")
        self.build("S2")
        self.git("branch", "-f", "main", "work")
        self.refused("verify", "T-1", reason="nothing to compare")
        self.refused("verify", "T-1", "--base", "main", reason="nothing to compare")
        self.git("checkout", "-q", "--detach", "main")
        self.refused("verify", "T-1", reason="nothing to compare")
        self.assertIn("PASS", self.ok("verify", "T-1", "--base", "HEAD~2"))

    def test_squash_merge_keeps_steps_done(self):
        self.ready()
        lines = [s["commit_line"] for s in self.steps().values()]
        self.git("commit", "-q", "--allow-empty", "-m", f"Squash\n\n* {lines[0]}\n\n- {lines[1]}")
        self.assertEqual({s["state"] for s in self.steps().values()}, {"done"})

    def test_verify_fails_when_only_a_commit_line_is_missing(self):
        self.ready()
        self.build("S1")
        self.build("S2", "No line")
        self.verify_fails_only_on("Build steps committed")

    def test_changed_step_is_pending_again(self):
        self.ready()
        self.build("S1")
        self.build("S2")
        self.run_command("revise", "T-1/design")
        self.edit("DESIGN.md", "prints `Bye, NAME`.", "prints `Bye, NAME`. An empty name is an error.")
        self.run_command("submit", "T-1/design")
        self.run_command("approve", "T-1/design")
        self.assertEqual({i: s["state"] for i, s in self.steps().items()}, {"S1": "done", "S2": "pending"})
        self.refused("handoff", "T-1", "--to", "goal", reason="T-1/design: version 2.0 is not committed yet")

    def test_verify_and_handoff_need_a_ready_ticket_and_a_base(self):
        self.refused("verify", "T-1", reason="stage 'align'")
        self.ready()
        self.refused("verify", "T-1", "--step", "S9", reason="no build step S9")
        self.refused("verify", "T-1", "--base", "nope", reason="not a commit")
        self.git("checkout", "-q", "main")
        self.git("merge", "-q", "work")
        self.refused("handoff", "T-1", "--to", "goal", reason="on the default branch 'main'")
        self.assertIn("--base work", self.ok("handoff", "T-1", "--to", "goal", "--base", "work"))
        self.edit("DESIGN.md", "Two scripts.", "Three scripts.")
        self.refused("verify", "T-1", "--base", "work", reason="stage 'invalid'")

    def test_check_that_hangs_is_stopped(self):
        text = (FIXTURES / "design.md").read_text(encoding="utf-8")
        self.ready(text.replace("`test -d src`", "`echo started; (sleep 3; touch late) & sleep 60`"))
        output = self.aef("verify", "T-1", "--step", "S1", "--timeout", "1").stdout
        time.sleep(3)
        self.assertFalse((self.root / "late").exists(), "background processes of the check are stopped too")
        self.assertIn("[no result after 1 s]", output)
        self.assertIn("    started", output)

    def test_background_process_of_a_passing_check_is_stopped(self):
        text = (FIXTURES / "design.md").read_text(encoding="utf-8")
        self.ready(text.replace("`test -d src`", "`(sleep 2; touch late) & true`"))
        self.build("S1")
        self.ok("verify", "T-1", "--step", "S1")
        time.sleep(2.2)
        self.assertFalse((self.root / "late").exists())

    def test_submodule_changes(self):
        self.ready()
        vendor = self.root / "vendor"
        subprocess.run(["git", "init", "-q", vendor], check=True)
        for args in (["config", "user.name", "E"], ["config", "user.email", "e@example.com"],
                     ["commit", "-q", "--allow-empty", "-m", "x"]):
            subprocess.run(["git", *args], cwd=vendor, check=True)
        self.git("add", "vendor")
        self.git("commit", "-qm", "Add submodule")
        self.build("S1")
        base = ("--base", "HEAD~1")
        (vendor / "out.o").write_text("x", encoding="utf-8")
        self.ok("verify", "T-1", "--step", "S1", *base)
        subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "y"], cwd=vendor, check=True)
        self.assertIn("outside: vendor", self.aef("verify", "T-1", "--step", "S1", *base).stdout)

    def test_interrupt_stops_the_check(self):
        text = (FIXTURES / "design.md").read_text(encoding="utf-8")
        self.ready(text.replace("`test -d src`", "`touch started; sleep 2; touch late`"))
        self.build("S1")
        process = subprocess.Popen([sys.executable, SCRIPTS / "aef.py", "verify", "T-1", "--step", "S1"],
                                   cwd=self.root, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                                   # Shells make background jobs ignore SIGINT.
                                   preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_DFL))
        deadline = time.monotonic() + 10
        while not (self.root / "started").exists() and time.monotonic() < deadline:
            time.sleep(0.05)
        time.sleep(0.3)  # The shell can create the file before aef starts to wait for it.
        process.send_signal(signal.SIGINT)
        self.assertNotIn(b"Traceback", process.communicate()[1])
        time.sleep(2.2)
        self.assertTrue((self.root / "started").exists())
        self.assertFalse((self.root / "late").exists())

    def test_base_is_the_nearest_default_branch(self):
        self.ready()
        first = subprocess.run(["git", "rev-parse", "main"], cwd=self.root, text=True, capture_output=True).stdout.strip()
        self.git("update-ref", "refs/remotes/origin/main", first)
        self.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
        self.git("checkout", "-q", "main")
        self.write("unpushed.txt", "x")
        self.commit()
        self.git("checkout", "-q", "work")
        self.git("merge", "-q", "main")
        self.build("S1")
        self.ok("verify", "T-1", "--step", "S1")
        self.assertIn("outside: unpushed.txt", self.aef("verify", "T-1", "--step", "S1", "--base", first).stdout)

    def test_table_forms(self):
        expected = [["C1", "a | b"], ["C2", "c"]]
        for table in ("| X | Y |\n|---|---|\n| C1 | a \\| b |\n| C2 | c |", "X | Y\n:-- | --:\nC1 | a \\| b\nC2 | c",
                      "  | X | Y |\n  |:-:|-|\n  | C1 | a \\| b |\n  | C2 | c |\n\nText | here",
                      "```\n| X | Y |\n|---|---|\n| no | no |\n```\n\n| X | Y |\n|---|---|\n| C1 | a \\| b |\n| C2 | c |"):
            with self.subTest(table):
                self.assertEqual(document.rows(table, ["X", "Y"])[0], expected)
        self.assertEqual(document.rows("| X | Z |\n|---|---|\n| 1 | 2 |", ["X", "Y"])[0], [])

    def test_inline_code(self):
        for text, expected in [("`a`", "a"), ("a", "a"), ("`` echo `date` ``", "echo `date`"), ("`a` `b`", None), ("`a` b", None),
                               ("`a`, `b`", None)]:
            self.assertEqual(document.code(text), expected)

    def test_path_patterns(self):
        cases = [("src/a.py", "src/*", True), ("src/b/a.py", "src/*", False), ("src/b/a.py", "src/**", True),
                 ("src/b/a.py", "src/", True), ("srcs/a.py", "src/", False),
                 ("src/b/a.py", "src", True), ("srcs/a.py", "src", False), ("a/src/b.py", "**/src", True), ("a.py", "**/*.py", True),
                 ("x/y/a.py", "**/*.py", True), ("a+b.txt", "a+b.txt", True), ("aab.txt", "a+b.txt", False)]
        for path, pattern, expected in cases:
            self.assertEqual(build.matches(path, [pattern]), expected, (path, pattern))

    def test_skill_text_names_real_files_and_commands(self):
        commands = {t["command"] for t in MACHINE["transitions"]} | {"status", "lint", "handoff", "verify", "check", "index"}
        files = [SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md"))]
        text = "".join(f.read_text(encoding="utf-8") for f in files)
        for used in re.findall(r"`aef ([a-z-]+)", text):
            self.assertIn(used, commands)
        linked = {SKILL / "SKILL.md"}
        for file in files:
            for link in re.findall(r"\]\(([^)#:]+)\)", file.read_text(encoding="utf-8")):
                self.assertTrue((file.parent / link).is_file(), f"{file.name}: {link}")
                linked.add((file.parent / link).resolve())
        self.assertEqual(linked, {f.resolve() for f in files}, "every reference is linked from somewhere")

    def test_document_matches_machine(self):
        words = {"initial": "0.1", "unchanged": "unchanged", "minor": "minor +1", "major": "major +1, minor 0"}
        machine = {(t["from"], t["command"], t["to"], words[t["version"]]) for t in MACHINE["transitions"]}
        text = DOC.read_text(encoding="utf-8")
        table = set(re.findall(r"^\| (\w+) \| `([\w-]+)` \| (\w+) \| ([^|]+?) \|", text, re.M))
        self.assertEqual(table, machine)
        diagram = set(re.findall(r"^    (\S+) --> (\w+): ([\w-]+)$", text, re.M))
        self.assertEqual({("[*]" if f == "none" else f, to, c) for f, c, to, _ in machine}, diagram)


if __name__ == "__main__":
    unittest.main()
