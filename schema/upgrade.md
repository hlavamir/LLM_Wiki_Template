# Upgrade — bring an existing wiki up to the latest template

Read this from a **fresh copy of the template**, never from a wiki: the update prompt in the template's README sends you here. `<wiki>` is the wiki being upgraded (the folder the session runs in), `<tpl>` a temporary clone of the template (`git clone <url> <temporary folder>` — a full clone, so `git log` works; no git → download the files listed in `<tpl>/AGENTS.md`'s "Bootstrapping from a link"). This file and `schema/first-run.md` are never copied into a wiki.

The goal: as much of the template's current state as makes sense for this wiki, without undoing what its owner chose. Mechanical improvements go in silently; anything that changes how the wiki behaves for its people is adopted only if the wiki shows they'd want it, or they say so.

## How to talk

As in `schema/first-run.md`'s "How to talk during setup": plain words, short messages, one question at a time — with your question tool when you have one, your recommendation first — and no narration of mechanical work. The owner wrote some of this wiki's rules; treat them as decisions, not drift.

## 1. Identify

1. **Find the wiki's schema file** — `<schema>` below: normally `AGENTS.md`. Wikis set up before the `AGENTS.md`/`CLAUDE.md` split keep it in `CLAUDE.md` (or `SCHEMA.md`): the file that spells out the wiki's conventions, not a one-line pointer. Read its frontmatter: `schema_version` (missing → `1.0.0`; a wiki that copied pieces of the template by hand usually says so in its text — count those as already there) and `mode` (missing → `solo`). Fields an old wiki lacks (`project`, owner fields, `repo_path`, `python`, `created`) → propose values from what you can see (git user, the schema's heading, the oldest log entry) and show them in the plan; ask only what you can't propose. No schema file, or one still holding `{{…}}` placeholders → this isn't a set-up wiki; stop and say so.
2. The target is `<tpl>/AGENTS.md`'s `schema_version` (personal wikis: `<tpl>/personal-template/AGENTS.md`'s). Equal → tell the user the wiki is current, delete `<tpl>`, stop.
3. **`mode: personal`** → this wiki takes its schema from its shared wiki (path in `wiki-shared-link.md`), not from GitHub. Compare `<shared>/personal-template/AGENTS.md`'s `schema_version` with the target:
   - shared is behind → the shared wiki must be upgraded first: tell the user to run this same update prompt in a session in the shared wiki's folder (or ask whoever looks after it), then say `pull` here. Stop.
   - shared is current and this wiki is `1.2.0` or later → say `pull`; its schema propagation does the upgrade. Offer to run it now. Stop.
   - this wiki is older than `1.2.0` → its Pull can't upgrade itself: do step 5 of Pull in `<shared>/personal-template/schema/sync.md` by hand, then continue at step 5 below (Maintain).

## 2. Find out what changed

Read diffs, not whole files twice (rule 11).

- **Release notes:** the "Schema versioning" line in `<tpl>/AGENTS.md`'s Notes names what each version brought; take every entry after the wiki's version. `git -C <tpl> log --oneline` adds detail when a line is too terse.
- **Diff** `<schema>` against `<tpl>/AGENTS.md` as first-run would have pruned it for this wiki's mode (template-only sections and the `TEMPLATE FILE` comment gone, the other mode's marker spans gone, markers removed) — otherwise every marker shows up as a difference. Then diff `schema/lock.md`, `lint.md`, `maintain.md` (and `shared.md` for a shared wiki), `tools/`, `CLAUDE.md` and, for a shared wiki, `personal-template/`.
- **A schema written by hand** (structure, headings and rule numbers unlike the template's — typically pre-`1.1.0`) makes a line diff pure noise. Instead walk the release notes and the template's section headings, and for each topic find the wiki's counterpart (`rg` its key terms in `<schema>`); read in full only the sections where the two differ.
- **Sort every difference into one of three piles:**
  - **Local** — in the wiki, not in the template: frontmatter values, **About this wiki**, sections or rules the owner added, wording they changed, a rule they deleted. These stay.
  - **Machinery** — `tools/`, fixes, clarified wording, token savings that change nothing the user notices. Taken without asking, unless it collides with something local.
  - **Features** — anything that changes what the agent does or what people see: a new or changed standing command or rule, a page or log convention, a frontmatter field, a new folder, a changed default. Each is a decision (step 3). In doubt: would the user notice the difference in what the agent says, asks or writes? Yes → feature.

## 3. Decide — ask only what the wiki hasn't answered

For each feature, look for an earlier decision first, cheapest first:

1. **`## Local decisions`** at the end of `<schema>` — what earlier upgrades recorded as kept or declined. Older wikis may record the same thing in prose ("deliberately not adopted: …"); that counts too — for the features it names. A feature it doesn't name is undecided, even if the prose sounds like a complete list.
2. **The wiki's own rules** — a rule it added that replaces or contradicts the feature, or a template section it deleted or rewrote (a wiki that dropped "Offer to capture" doesn't want a stronger version of it). How the wiki is actually used counts too: a solo wiki whose history and log show two people editing needs the shared-mode wording of rule 12 (history names whoever drives the session), not `owner_name` on every entry — when pruning in step 4, keep that span of the shared-only wording, and keep `owner_name` as the main owner's name. Ask who you're talking with if the session doesn't show it. A behaviour the wiki adopted by hand from an older template is a decision for that behaviour, not against its successor — ask about the successor.
3. **Its records** — `rg` the feature's key terms in `wiki-maintenance.md`, `log/` and `wiki/concepts/` (a page recording "we read it in Obsidian only" settles a link question). Search; don't read files whole. Search in every language the wiki is written in — a decision in a German log entry won't match English key terms.

Then:

- **Decided** → follow it; name it in the plan in half a line ("kept your own lint rule").
- **Not decided, optional** → ask, one feature per question: what it changes for them in one plain sentence, your recommendation (usually: take it), and the alternative (keep things as they are).
- **Not optional** — other parts depend on it (a log format the tools read) → don't ask whether; say it comes with the update, and ask only *how* if there's a real choice.
- **Decided against something `check` expects** (its own folders instead of `summaries/`, no `type:`, its own frontmatter names) → the wiki's decision wins. Record it in `## Local decisions` with the words *not a Maintain task*, and add matching `check_skip:` patterns to `<schema>`'s frontmatter (`schema/maintain.md`, "Silencing intended findings") — patterns for exactly the findings the decision covers, e.g. `"frontmatter: *: missing type"`, not whole categories — so `check` and `maintain` leave them alone instead of undoing the choice; `sources:` written as `raw/…` paths need no decision or pattern, the tools read them; a field the tools *read* is different: `created`/`modified` drive Lint's `scope` and `news` (a page without `modified` counts as changed on every lint), so renaming the wiki's own date fields to them is recommended even when other differences stay — a one-time Maintain task. Say what a decline costs: the template's Ingest must be reworded for where its source pages live (Lint's same-source comparison still works: it pairs pages citing the same raw file).

Never ask about machinery, wording or fixes. Group closely related features into one question rather than asking three times.

## 4. Plan, confirm, apply

1. **Show the plan** in plain lines: what's new for them, what stays as they had it, what they declined. Many settled points → one line per group ("kept your folders, link style and source paths, as decided in August"), not one per point. Ask once for the go-ahead; nothing is written before it.
2. **Lock** `<wiki>` (op `maintain`) and hold it to the end. A wiki without current tools → run the template's copy against it: `<python> <tpl>/tools/wiki.py --root <wiki> lock acquire …`; no Python → `<tpl>/schema/lock.md`.
3. **Back up** `<schema>`, `CLAUDE.md`, `schema/`, `tools/` (and `personal-template/`): a git wiki with a clean working tree needs nothing more; otherwise copy them into a folder outside the wiki, tell the user where, and that they can delete it once they're happy.
4. **Rebuild the schema:** start from `<tpl>/AGENTS.md`; refill it from the wiki's current values (`project`, `mode`, owner fields, `repo_path`, `link_style`, `python`, `created`, **About this wiki**); prune it as `schema/first-run.md` step 5 does for this mode; carry over every local section, rule and deliberate wording; leave out what the user declined (or keep their old wording for it). The template's standing rules keep their numbers — the modules cite them ("rule 2"); a wiki rule saying the same as a template rule merges into it (keeping any stricter local detail), and the wiki's other rules are appended after the template's. Keep it lean: don't carry over wiki text the template now says, and don't restate a rule in two places — every session reads this file. Aim for the pruned template plus the wiki's own sections; growth beyond that needs a reason. It becomes `<wiki>/AGENTS.md` with `CLAUDE.md` as the template's pointer — unless the wiki decided to keep a single `CLAUDE.md` (then rebuild into that file, don't create `AGENTS.md`, and change the carried-over template text that names `AGENTS.md` as the schema — Layout, Notes, Tools — to name `CLAUDE.md`); moving an old `CLAUDE.md` schema is otherwise a feature question with "move" recommended. Set `schema_version` to the target and `modified` to today. Add or extend **`## Local decisions`** at the end: one line per feature asked about or settled from the wiki's records, e.g. `- 2026-12-13 1.3.1: declined offer-to-capture (rule 8)`. Keep it terse — every session reads it.
5. **Copy machinery:** `schema/lock.md`, `lint.md`, `maintain.md` (and `shared.md` for a shared wiki) over the wiki's copies — merging, not overwriting, where the wiki changed them on purpose; never `first-run.md` or `upgrade.md`. Every `tools/*.py` over the wiki's; delete wiki `tools/*.py` files the template no longer has; leave other files in `tools/` alone. `CLAUDE.md` → the template's pointer, keeping any lines the wiki added — only when the schema now lives in `AGENTS.md`; a wiki whose schema *is* `CLAUDE.md` keeps the file rebuilt in step 4. A git wiki gets the template's `.gitignore` lines it lacks (Python's `__pycache__/`).
6. **Shared wiki:** replace `personal-template/` with the template's, filled as first-run step 6 does (`{{PROJECT_NAME}}`, `{{PROJECT_ONE_LINE}}`, `{{wikilinks|markdown}}` from this wiki; other placeholders left). Carry over rules the team added to the old `personal-template/AGENTS.md` and the decisions above that apply to personal wikis too. Its new `schema_version` is what makes every personal wiki update on its next `pull`.
7. **Python:** find `<python>` as the rebuilt schema's Tools section says; solo wikis update `python:` if it changed.
8. **Legacy log:** a `log.md` at the root (pre-`1.2.0`) → `<python> tools/wiki.py migrate-log` now: it is mechanical, keeps the old file as `log/legacy-log.md`, and without it `recent` and Lint's `scope` can't see the wiki's history. Old logs often carry knowledge in their entry bodies (decisions, findings, lint results) that no page holds; skim for it first (`rg` the long entries) and, if there is some, add an Open task to `wiki-maintenance.md` to move it into pages — reading `legacy-log.md` for that task is the one sanctioned exception.
9. **Other files that restate the old rules** — the intro of `wiki-maintenance.md`, a setup or how-to page, links to the old `log.md` — reword them to match, or point them at the schema. Pages you edit here follow the new page conventions (`history`, `schema_version`, field names). Content to-dos already in `wiki-maintenance.md` (facts to check, answers to wait for) are not Maintain's work: move them under a `## Content to-dos` heading there, which Maintain leaves alone.
10. **Check your own work:** `<python> tools/wiki.py check` and fix what the rebuild itself got wrong (a link style in the new schema, a broken link you introduced). Everything else is for step 5.
11. **Log and release:** `<python> tools/wiki.py log maintain "schema <old> → <new>"`, release the lock, delete `<tpl>`.

Pages are not rewritten: each keeps its `schema_version` until its next real edit (Notes in `AGENTS.md`).

## 5. Bring the pages in line

Use the `check` from step 4.10. Findings are expected when the new version changed page or index conventions — they are Maintain's job, not this run's. Findings matching a `check_skip:` pattern no longer show up — `check` only says how many it skipped. Mention both kinds in the report in one line each, with rough counts, so a long `check` list doesn't look like breakage. Offer to run **`maintain`** now; on a big wiki say it may take a few runs, cheapest tasks first.

## 6. Report — one short message

From which version to which; what's new for them, as two to five plain bullets (what they can say or will notice, not file names); what was kept or declined; the next step (`maintain`, if `check` found anything). **Shared:** tell them each teammate should say `pull` in their personal wiki to pick up the update — and that a personal wiki older than `1.2.0` instead needs, once: *"Upgrade this wiki's schema from `<shared>/personal-template/`, following step 5 of Pull in its `schema/sync.md`."*
