# Task list

Read before adding, moving or closing a task. The task list is optional; a wiki without `tasks/` never reads this file.

## The pages

`tasks/` holds four plain markdown pages — no frontmatter, not in `index.md`, not wiki pages — each opening with a one-line intro that links the other three:

| Page | Holds |
|---|---|
| `ideas.md` | Undecided wishes: a line or two each, unnumbered. Nothing here is promised. |
| `tasks-opened.md` | Decided items nobody has started, **in the order they'll be built**. |
| `tasks-in-progress.md` | Items being worked on, or waiting on someone. |
| `tasks-closed.md` | Done items, shortened. Past about 16 KB, move the oldest into `tasks-closed-<YYYY>.md` and link it. |

Task pages link into the wiki like any page (per `link_style`); wiki pages may link to an item's heading.

## An item

```markdown
### 7. [Fix] Exported files lose their timestamps

**Status:** opened 2026-11-23 (Lastname Firstname, from <where it came up>).
**Problem:** what's wrong or missing, with the evidence.
**Fix:** the intended change, and what to check alongside it.
**Done when:** the observable result that closes it.
```

- **Label:** `[Fix]` (a bug), `[Feature]` (new functionality) or `[Chore]` (anything else: docs, tests, the build, measurements).
- **Number:** the next unused one. Numbers only go up and are never reused, so a commit message or a page can name an item (`#7`). Keep the highest number used so far in `tasks-opened.md`'s intro.
- **Status** grows as the item moves: who works on it, what it waits for — *"waits for <name>: a test on the render PC"*.
- **Details** go into the commits and the wiki, not here. An item stays a few lines.

## Moving an item

Cut it from one page and paste it **at the top** of the next, in the same change as the work. Started → `tasks-in-progress.md`, with who works on it. Done → `tasks-closed.md`, shortened to what changed, the commits, and anything left out on purpose. Something only a person can do (a decision, a test on their machine) stays in progress as *"waits for …"* until done. An idea becomes an item only when the user decides it should be built — say so, don't promote ideas on your own.

**Order** of `tasks-opened.md`: safety first (data loss, hardware, someone else's machine), then broken workflows, then correctness, then housekeeping. Re-sort when adding; say where the new item landed.

## Building an item

When the user says to build one, the orchestrator may hand it to a worker (rule 11): one item per worker, briefed with the item's text and the pages it touches, under version control on its own branch or worktree. The orchestrator checks the result against **Done when** before it closes the item. What the work taught about the project goes into the wiki's pages (Record a change), not into the closed item.

## Words that work

*"add a task: …"*, *"idea: …"*, *"what's open?"*, *"start #7"*, *"close #7"*, *"what waits for me?"* — no standing command; read this module and act.
