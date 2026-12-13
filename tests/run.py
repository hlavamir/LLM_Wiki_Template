#!/usr/bin/env python3
"""
Run tools/wiki.py on the fixture wiki and compare its output with tests/expected.txt.

    python3 tests/run.py            compare; exit 1 and show a diff when anything changed
    python3 tests/run.py --update   rewrite expected.txt after an intended change

The fixture (tests/fixture-wiki/) exercises per-wiki settings (`categories:` with a
multi-type folder and a dropped one, `page_max_kb:`, `size_exempt:`, `log_ops:`,
`check_skip:`), a `frozen: true` page, a *.local.md file, a tasks/ folder and a slug with a
version. Standard library only, like tools/.
"""

import difflib
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIXTURE = HERE / "fixture-wiki"
WIKI_PY = HERE.parent / "tools" / "wiki.py"
EXPECTED = HERE / "expected.txt"
COMMANDS = [["check", "--full"], ["scope", "--all"], ["scope", "--since", "2026-12-05"]]


def output():
    parts = []
    for command in COMMANDS:
        result = subprocess.run([sys.executable, str(WIKI_PY), "--root", str(FIXTURE)] + command,
                                capture_output=True, text=True, encoding="utf-8")
        text = (result.stdout + result.stderr).replace(str(FIXTURE), "<fixture>")
        parts.append(f"$ wiki.py {' '.join(command)}   (exit {result.returncode})\n{text}")
    return "\n".join(parts)


def main():
    actual = output()
    if "--update" in sys.argv:
        EXPECTED.write_text(actual, encoding="utf-8", newline="\n")
        print(f"updated {EXPECTED.name}")
        return 0
    expected = EXPECTED.read_text(encoding="utf-8")
    if actual == expected:
        print("ok — output matches expected.txt")
        return 0
    sys.stdout.writelines(difflib.unified_diff(expected.splitlines(True), actual.splitlines(True),
                                               "expected.txt", "actual"))
    return 1


if __name__ == "__main__":
    sys.exit(main())
