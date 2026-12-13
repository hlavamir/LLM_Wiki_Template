# Tests for tools/

`python3 tests/run.py` runs `check` and `scope` on `fixture-wiki/` and compares the output with `expected.txt`. After an intended change to the tools, check the diff, then `python3 tests/run.py --update`.

The fixture is a tiny wiki that uses the per-wiki settings (`categories:`, `page_max_kb:`, `size_exempt:`, `log_ops:`, `check_skip:`), a `frozen: true` page, a `*.local.md` file, a `tasks/` folder and a versioned slug. Every finding in `expected.txt` is intended; each page says why.

This folder belongs to the template repository only — it is not part of a wiki.
