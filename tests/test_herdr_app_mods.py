import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/merge-herdr-app-keys.py"


@unittest.skipUnless(shutil.which("stow"), "GNU Stow is unavailable")
class HerdrAppModsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        home = Path(temp.name)
        self.app = home / ".config/herdr-app"
        self.app.mkdir(parents=True)
        # The app writes these files itself, so the package must not claim them.
        for name in ("AGENTS.md", "settings.json"):
            (self.app / name).write_text("local", encoding="utf-8")
        subprocess.run(
            ["stow", "--no-folding", f"--target={home}", f"--dir={ROOT}", "--stow", "herdr-app-mods"],
            check=True, capture_output=True,
        )
        self.keys = self.app / "keys.json"

    def merge(self):
        return subprocess.run(
            [sys.executable, SCRIPT, self.app], check=True, capture_output=True, text=True
        ).stdout

    def test_adds_shortcuts_and_keeps_local_ones(self):
        original = '{"global": {"cmd-t": "tab.new"}}'
        self.keys.write_text(original, encoding="utf-8")
        self.assertIn("CHANGED", self.merge())
        keys = json.loads(self.keys.read_text(encoding="utf-8"))
        self.assertEqual(keys["global"], {"cmd-t": "tab.new", "ctrl-a": "mod.open:tmux-prefix"})
        self.assertEqual(keys["terminal"]["ctrl-a"], "mod.open:tmux-prefix")
        self.assertEqual(keys["mod:tmux-prefix"]["ctrl-a"], "tmux-prefix.send-prefix")
        self.assertEqual((self.app / "keys.json.bak").read_text(encoding="utf-8"), original)
        self.assertTrue(self.merge().startswith("OK "))

    def test_existing_shortcut_wins(self):
        self.keys.write_text('{"terminal": {"ctrl-a": "terminal"}}', encoding="utf-8")
        self.assertIn("CONFLICT terminal ctrl-a", self.merge())
        self.assertEqual(json.loads(self.keys.read_text(encoding="utf-8"))["terminal"]["ctrl-a"], "terminal")

    def test_missing_keys_file_is_not_created(self):
        self.assertIn("SKIPPED", self.merge())
        self.assertFalse(self.keys.exists())


if __name__ == "__main__":
    unittest.main()
