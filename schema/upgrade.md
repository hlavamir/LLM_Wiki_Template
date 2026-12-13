# Upgrade — bring an existing wiki up to the latest template

Read this from a **fresh copy of the template**, never from a wiki: the update prompt in the template's README sends you here. `<wiki>` is the wiki being upgraded (the folder the session runs in), `<tpl>` a temporary clone of the template (`git clone <url> <temporary folder>` — a full clone, so `git log` works; no git → download the files listed in `<tpl>/AGENTS.md`'s "Bootstrapping from a link"). This file and `schema/first-run.md` are never copied into a wiki.

The goal: as much of the template's current state as makes sense for this wiki, without undoing what its owner chose. Mechanical improvements go in silently; anything that changes how the wiki behaves for its people is adopted only if the wiki shows they'd want it, or they say so.

## How to talk

As in `schema/first-run.md`'s "How to talk during setup": plain words, short messages, one question at a time — with your question tool when you have one, your recommendation first — and no narration of mechanical work. The owner wrote some of this wiki's rules; treat them as decisions, not drift.

## 1. Identify

1. Read `<wiki>/AGENTS.md`'s frontmatter: `schema_version` (missing → `1.0.0`) and `mode`. No `AGENTS.md`, or one still holding `{{…}}` placeholders → this isn't a set-up wiki; stop and say so.
2. The target is `<tpl>/AGENTS.md`'s `schema_version` (personal wikis: `<tpl>/personal-template/AGENTS.md`'s). Equal → tell the user the wiki is current, delete `<tpl>`, stop.
3. **`mode: personal`** → this wiki takes its schema from its shared wiki (path in `wiki-shared-link.md`), not from GitHub. Compare `<shared>/personal-template/AGENTS.md`'s `schema_version` with the target:
   - shared is behind → the shared wiki must be upgraded first: tell the user to run this same update prompt in a session in the shared wiki's folder (or ask whoever looks after it), then say `pull` here. Stop.
   - shared is current and this wiki is `1.2.0` or later → say `pull`; its schema propagation does the upgrade. Offer to run it now. Stop.
   - this wiki is older than `1.2.0` → its Pull can't upgrade itself: do step 5 of Pull in `<shared>/personal-template/schema/sync.md` by hand, then continue at step 5 below (Maintain).

## 2. Find out what changed

Read diffs, not whole files twice (rule 11).

- **Release notes:** the "Schema versioning" line in `<tpl>/AGENTS.md`'s Notes names what each version brought; take every entry after the wiki's version. `git -C <tpl> log --oneline` adds detail when a line is too terse.
- **Diff** `<wiki>/AGENTS.md` against `<tpl>/AGENTS.md` as first-run would have pruned it for this wiki's mode (template-only sections and the `TEMPLATE FILE` comment gone, the other mode's marker spans gone, markers removed) — otherwise every marker shows up as a difference. Then diff `schema/lock.md`, `lint.md`, `maintain.md` (and `shared.md` for a shared wiki), `tools/`, `CLAUDE.md` and, for a shared wiki, `personal-template/`.
- **Sort every difference into one of three piles:**
  - **Local** — in the wiki, not in the template: frontmatter values, **About this wiki**, sections or rules the owner added, wording they changed, a rule they deleted. These stay.
  - **Machinery** — `tools/`, fixes, clarified wording, token savings that change nothing the user notices. Taken without asking, unless it collides with something local.
  - **Features** — anything that changes what the agent does or what people see: a new or changed standing command or rule, a page or log convention, a frontmatter field, a new folder, a changed default. Each is a decision (step 3).

## 3. Decide — ask only what the wiki hasn't answered

For each feature, look for an earlier decision first, cheapest first:

1. **`## Local decisions`** at the end of `<wiki>/AGENTS.md` — what earlier upgrades recorded as kept or declined.
2. **The wiki's own rules** — a rule it added that replaces or contradicts the feature, or a template section it deleted or rewrote (a wiki that dropped "Offer to capture" doesn't want a stronger version of it).
3. **Its records** — `rg` the feature's key terms in `wiki-maintenance.md`, `log/` and `wiki/concepts/` (a page recording "we read it in Obsidian only" settles a link question). Search; don't read files whole.

Then:

- **Decided** → follow it; name it in the plan in half a line ("kept your own lint rule").
- **Not decided, optional** → ask, one feature per question: what it changes for them in one plain sentence, your recommendation (usually: take it), and the alternative (keep things as they are).
- **Not optional** — other parts depend on it (a log format the tools read, a frontmatter field `check` requires) → don't ask whether; say it comes with the update, and ask only *how* if there's a real choice.

Never ask about machinery, wording or fixes. Group closely related features into one question rather than asking three times.

## 4. Plan, confirm, apply

1. **Show the plan** in a few plain lines: what's new for them, what stays as they had it (and why, in half a line each), what they declined. Ask once for the go-ahead; nothing is written before it.
2. **Lock** `<wiki>` (op `maintain`; old tools or no Python → `schema/lock.md`, read from `<tpl>`) and hold it to the end.
3. **Back up** `AGENTS.md`, `CLAUDE.md`, `schema/`, `tools/` (and `personal-template/`): a git wiki with a clean working tree needs nothing more; otherwise copy them into a folder outside the wiki, tell the user where, and that they can delete it once they're happy.
4. **Rebuild `AGENTS.md`:** start from `<tpl>/AGENTS.md`; refill it from the wiki's current values (`project`, `mode`, owner fields, `repo_path`, `link_style`, `python`, `created`, **About this wiki**); prune it as `schema/first-run.md` step 5 does for this mode; carry over every local section, rule and deliberate wording; leave out what the user declined (or keep their old wording for it). Set `schema_version` to the target and `modified` to today. Add or extend **`## Local decisions`** at the end: one line per feature asked about or settled from the wiki's records, e.g. `- 2026-12-13 1.3.1: declined offer-to-capture (rule 8)`. Keep it terse — every session reads it.
5. **Copy machinery:** `schema/lock.md`, `lint.md`, `maintain.md` (and `shared.md` for a shared wiki) over the wiki's copies — merging, not overwriting, where the wiki changed them on purpose; never `first-run.md` or `upgrade.md`. Every `tools/*.py` over the wiki's; delete wiki `tools/*.py` files the template no longer has; leave other files in `tools/` alone. `CLAUDE.md` → the template's pointer, keeping any lines the wiki added.
6. **Shared wiki:** replace `personal-template/` with the template's, filled as first-run step 6 does (`{{PROJECT_NAME}}`, `{{PROJECT_ONE_LINE}}`, `{{wikilinks|markdown}}` from this wiki; other placeholders left). Carry over rules the team added to the old `personal-template/AGENTS.md` and the decisions above that apply to personal wikis too. Its new `schema_version` is what makes every personal wiki update on its next `pull`.
7. **Python:** find `<python>` as `AGENTS.md`'s Tools section says; solo wikis update `python:` if it changed.
8. **Log and release:** `<python> tools/wiki.py log maintain "schema <old> → <new>"`, release the lock, delete `<tpl>`.

Pages are not rewritten: each keeps its `schema_version` until its next real edit (Notes in `AGENTS.md`).

## 5. Bring the pages in line

Run `<python> tools/wiki.py check`. Findings are expected when the new version changed page, index or log conventions — they are Maintain's job, not this run's. Older wikis have version-specific migrations: from `1.1.0` or older, Maintain starts with `migrate-log` (see "Upgrading" in `schema/maintain.md`). Offer to run **`maintain`** now; on a big wiki say it may take a few runs, cheapest tasks first.

## 6. Report — one short message

From which version to which; what's new for them, as two to five plain bullets (what they can say or will notice, not file names); what was kept or declined; the next step (`maintain`, if `check` found anything). **Shared:** tell them each teammate should say `pull` in their personal wiki to pick up the update — and that a personal wiki older than `1.2.0` instead needs, once: *"Upgrade this wiki's schema from `<shared>/personal-template/`, following step 5 of Pull in its `schema/sync.md`."*
