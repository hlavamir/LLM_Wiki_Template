# Maintain — structural health

Triggered by **"maintain"**. Scope: folder structure, frontmatter, naming, link format and broken links, orphans, missing cross-references, index and log shape, page size — never factual contradictions (that's Lint). `wiki-maintenance.md` holds both the issues Maintain finds and plain-language structural instructions the owner writes there (e.g. "convert all `[[wikilinks]]` to markdown links").

1. **Lock** (op `maintain`) and hold it for the whole run.
2. **Scan:** `<python> tools/wiki.py check` (`--full` when a category is truncated). Skip findings that the schema's `## Local decisions` marks as intended (*not a Maintain task*) — they are the owner's choice, not drift — and add a `check_skip:` pattern for each (below), so `check` stops printing them. Add each other finding not already listed to **Open tasks** — group many alike into one task ("trim 187 index lines"), don't copy 187 lines. No Python → check the same things by hand, but sample rather than read every page.
3. **Work every open task**, owner instructions included, one at a time — not a `## Content to-dos` section, if the file has one: those are facts for Lint or the owner, never Maintain's. For each: fix it with targeted edits, then move it to `## Log` as `- YYYY-MM-DD <one-line result>`. Ambiguous, or needs a decision or approval → ask, leave it open, move on to the next. Add new tasks as you find them. Recipes:
   - **Superseded material above `## History`** (`superseded`): move superseded facts into `## History`, one line each with dates and source; keep the current state accurate. Judgment call — when unsure whether something is superseded, leave it.
   - **Oversized page** (`size`): split coherent sub-topics into their own pages (one thing = one page) and link them; condense an oversized `## History` to one line per fact — the full text is in raw/.
   - **History compaction** (`history`): fold the oldest entries into one `"YYYY-MM-DD..YYYY-MM-DD N edits (Name A, Name B)"`, keeping the newest 10.
   - **Index** (`index`): trim each line to one clause of at most 120 chars (a table index: each row, link markup included); remove summary and raw lines; add missing pages; past 300 lines split into `index/<category>.md` linked from `index.md`.
   - **Glossary** (`glossary`): fix the term fields the finding names, then run `glossary`. A term on two pages → one thing = one page: merge them, or ask which one keeps the name. A name that is one page's term and another's alias, or an ambiguous old name, is a naming decision → ask the owner. Stale `glossary.md` → just run `glossary`.
   - **Log** (`log`): a legacy `log.md` → run `migrate-log` (one line per entry, monthly files, old file kept as `log/legacy-log.md`); multi-line entries in `log/` → move any detail missing from the linked page into that page, then cut the entry to one line.
   - **Orphans / missing pages:** link the page from where it belongs, or ask whether it should go; a concept mentioned on several pages without its own page → create it.
   - **Secrets** (`secrets`): show the user where (never the value) and ask; in `wiki/` replace the value with its location. raw/ is immutable, so a secret there means asking the user to remove or redact the raw file themselves.
   - **Personal wikis only:** a page without `public:` simply gets `default_public` (no task, no question); a public page whose path the shared wiki would file differently → rename it to match, since Push/Pull pair pages by path.
   - **Raw without summary** (`raw-only`): a raw file no summary covers, no page cites in `sources:` and — for an attachment such as a photo or PDF — no page or raw capture links to. One summary citing several captures, or a capture embedding its photos, already accounts for them, so `check` doesn't list those. For the rest, ask whether to ingest it or leave it raw-only on purpose; record the answer so it isn't asked again (in `## Local decisions`, with a `check_skip:` pattern such as `"raw-only: raw/scans/*"`).
4. **Wiki wants grouping** by some axis (time, module, client)? File it as a task for the owner.
5. **Finish:** `log maintain "<k> closed, <a> added, <w> waiting"`, release the lock, and report what was closed, what was added, and what waits on the user.

## Silencing intended findings (`check_skip:`)

A wiki that deliberately differs from the template (its own folders, no `type:`, a table index) keeps getting the same findings. List them in the schema file's frontmatter (`AGENTS.md`, or `CLAUDE.md` where that is the schema) and `check` leaves them out:

```yaml
check_skip:                                    # findings check leaves out (see ## Local decisions)
  - "layout: missing folder wiki/summaries/"   # one exact finding
  - "frontmatter: *: missing type"             # one part of a finding, on every page
  - "raw-only: raw/chats/*"                    # everything under a path
```

Each pattern is matched against the whole finding as `check` prints it, prefixed by its category (`frontmatter: wiki/2023/x.md: missing type`); `*` is any text, `?` one character, everything else literal. A finding that lists several items (`missing type, created, modified`) is matched one item at a time, so skipping `missing type` still reports `missing created`. The report ends with the number skipped and any pattern that no longer matches anything — remove those. Add a pattern only for a choice recorded in `## Local decisions`; keep them narrow (a whole category hides new problems too).

## Per-wiki settings

A wiki whose layout or limits differ from the template's says so in the same frontmatter, instead of editing `tools/` (an update overwrites it). All are optional; without them the defaults apply.

```yaml
categories:                     # wiki/ folder → its `type:`, or a list of allowed types
  models: model                 #   a new folder
  pitch-pls: [entity, concept]  #   a folder whose pages may have either type
  summaries: none               #   a default folder this wiki doesn't have
# or inline: categories: {models: model, pitch-pls: [entity, concept], summaries: none}
page_max_kb: 12                 # size limit above '## History' (default 8)
size_exempt: ["*-changelog.md", "wiki/archive/*"]   # file-name globs; with a '/', path globs
log_ops: [release, review]      # log verbs on top of ingest, query, lint, init, maintain, push, pull
```

`categories:` merges with the defaults (`parties`, `entities`, `concepts`, `summaries`) and only names top-level folders under `wiki/`; the required-folder check follows it (`assets: none` drops `wiki/assets/`). A setting `check` can't read is reported under `settings`. Slugs may end in a version (`release-v1.8.0`) without any setting.

Other things `check` treats specially:

- **`frozen: true`** on a page — a record that must not change (a copy of a sent letter, a retired team's page): no `size`, `superseded` or `history` findings. Frontmatter, links and secrets are still checked.
- **`*.local.md`** next to a page (`wiki/entities/render-farm.local.md`) — machine-specific notes that version control ignores: not pages (no frontmatter, orphan or index findings), but scanned for secrets. A link to one from a page or `index.md` is reported under `broken-links`: it is broken on every other machine.
- **`tasks/`** at the wiki root — a plain-markdown task list, no frontmatter, not in the index: not pages. Its links into `wiki/` are checked, but don't keep a page from being an orphan.

## Adopting the glossary (1.3.0) in an existing wiki

Nothing breaks without it: the term fields are optional. Once, at the first Maintain after the upgrade — unless `## Local decisions` already declined the glossary — ask the owner whether to tag the wiki's existing coined terms. If yes: propose candidates from `entities/` and `concepts/` titles and the words their pages use as names (a short list, a few at a time — not a sweep of every page), set `term`/`definition`/`aliases`/`coined` only on the ones the owner confirms, run `glossary`, and record the answer in `## Log` so it isn't asked again.

## Upgrading from 1.1.0

After `AGENTS.md`, `schema/` and `tools/` are replaced with the 1.2.0 template (keeping this wiki's frontmatter values and its own additions to `AGENTS.md`), the first Maintain does the migration: `migrate-log`, then the index, superseded and size tasks above. Spread big wikis over several runs — closing the cheap tasks first (log, index) gets most of the savings.
