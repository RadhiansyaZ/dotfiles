#!/usr/bin/env python3
"""Add shortcuts from mods/*/keys.json to the Herdr app's machine-local keys.json."""
import json
import shutil
import sys
from pathlib import Path


def main():
    home = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / ".config/herdr-app"
    keys_path = home / "keys.json"
    # Creating a partial file here would hide the app's platform defaults.
    if not keys_path.exists():
        print(f"SKIPPED {keys_path}: open the Herdr app once, then run this again")
        return

    keys = json.loads(keys_path.read_text(encoding="utf-8"))
    changed = False
    for snippet in sorted(home.glob("mods/*/keys.json")):
        for section, bindings in json.loads(snippet.read_text(encoding="utf-8")).items():
            current = keys.setdefault(section, {})
            for key, action in bindings.items():
                if key not in current:
                    current[key] = action
                    changed = True
                elif current[key] != action:
                    print(f"CONFLICT {section} {key}: kept {current[key]!r}, wanted {action!r}")

    if not changed:
        print(f"OK {keys_path}")
        return
    backup = keys_path.with_name("keys.json.bak")
    if not backup.exists():
        shutil.copy2(keys_path, backup)
    keys_path.write_text(json.dumps(keys, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"CHANGED {keys_path}")


if __name__ == "__main__":
    main()
