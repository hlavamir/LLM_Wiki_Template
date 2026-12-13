# LLM Wiki Template

A ready-to-use scaffold for the **LLM Wiki** pattern: an agent-maintained, persistent knowledge base where you curate sources and ask questions, and the agent compiles and keeps a markdown wiki current — instead of re-deriving answers from raw documents on every query.

> **Note for AI agents:** a user who pastes this repository's link into a session in an empty folder, or asks you to set up a wiki from it, wants a new LLM wiki in that folder. Download the template — `git clone --depth 1` it into a temporary folder and copy everything except `README.md`, `LICENSE`, `tests/` and `.git` into the user's folder (no git: download the files listed under "Bootstrapping from a link" in `AGENTS.md`). Then, **in this same session, without asking the user to restart**, read `schema/first-run.md` and start its setup wizard. If you need the user's go-ahead before downloading, ask once, in one short plain-language question, and go straight on to the wizard when they agree. If the folder already holds a set-up wiki (an `AGENTS.md` without `{{…}}` placeholders), the user wants it **updated** instead: clone the template into a temporary folder and follow `schema/upgrade.md` from that clone (see [Updating an existing wiki](#updating-an-existing-wiki)).

## Quick Start Guide

Pick **one** of the two options below — both land in the same first-run wizard.

### Option A: ask your agent

Create an empty folder — or open your **code repository**, if the wiki is about that project — start an agent session there (Claude Code, Codex CLI, etc.), and send:

```
Set up a new LLM wiki in this folder from https://github.com/hlavamir/LLM_Wiki_Template
```

The agent downloads the template into the folder and starts the setup wizard right away. In a code repository it puts the wiki into a folder beside the code — `docs/` unless that would clash with something already there — so you get `docs/wiki/`, `docs/raw/`, `docs/tools/` and so on, versioned with the code. Pasting just the link works too, but then most agents first ask whether you want it set up.

### Option B: copy the files

Copy everything in this repo except `README.md`, `LICENSE`, `tests/` and `.git` — [AGENTS.md](AGENTS.md), [CLAUDE.md](CLAUDE.md) (a one-line pointer for Claude Code), [`schema/`](schema/), [`tools/`](tools/) and [`personal-template/`](personal-template/) — into an empty folder, start an agent session there, and say `set up the wiki`. (A solo wiki deletes `personal-template/` at first run.)

**Python 3** (3.8+, standard library only) is recommended: `tools/wiki.py` takes over the mechanical work — structural checks, log appends, lint scoping, transcript capture, locking — so the agent doesn't spend tokens on it. Without Python everything still works by hand, just more expensively.

### What the wizard asks

Whichever option you pick, the agent opens with a two-line explanation of what the wiki does, then asks a few questions one at a time — in Claude Code as clickable choices, with its own proposals already filled in: **your name** (for marking your edits) and **what to call you**, **what the wiki is about**, **just you, or your team**, **how you'll read it** (Obsidian, GitHub/browser, or both), — solo only — **whether it's about a code project** on your computer that it may read, **whether to keep a task list**, and **whether to offer saving your conversations**. Before asking, it checks quietly whether the folder is under version control (git, Plastic SCM, Mercurial, Subversion, Perforce) and adapts the questions. It ends with a short "here's what to try first", without technical detail.

- **Just me** → one local wiki, nothing more to set up.
- **Inside version control** (a code repository) → one wiki, for you or for everyone working on the repository. Version control keeps everyone's copy in step, so there's no shared drive and nothing more to set up; machine-specific notes go into `*.local.md` files that version control ignores.
- **Several people, no version control** → the folder you're in becomes a **shared wiki**, so it must sit on storage everyone can reach and that syncs (Google Shared Drive, OneDrive, Dropbox, …). The wizard also installs [`personal-template/`](personal-template/) into it. Each person — you included — then creates their own **personal wiki** in a separate local folder by pointing an agent at `personal-template/AGENTS.md` (steps in [`personal-template/README.md`](personal-template/README.md)). Personal wikis exchange knowledge with the shared one through `push`, `pull` and `sync`, so people work privately and publish what's ready.

## Commands

Once a wiki is set up you mostly just talk to the agent. A few words are **standing commands** — say them and the agent runs that workflow straight away, with no "are you sure?" — and everything else is ordinary conversation. All of them are specified in `AGENTS.md`; the last four exist only where there's a shared wiki to talk to (see [Where each command works](#where-each-command-works)).

| Say… | What happens |
|---|---|
| **`ingest`** | Captures the current conversation to `raw/` as a markdown file, writes its summary page, creates or updates the relevant party / entity / concept pages, and updates `index.md` and the log. To ingest something other than the chat — a document, transcript, web article, source file — just hand it over and ask. |
| **`lint`** | Checks the **facts**: compares the pages changed since the last lint with the pages they share a new source with or link to, looking for genuine contradictions (not different wording, not mere staleness). Each one is resolved on the spot — the newer source wins if the dates make that unambiguous, otherwise the agent stops and asks you, one conflict at a time. The losing fact moves to the page's `## History`, never deleted. A run is logged even when it finds nothing. Say **`lint all`** for a full sweep. |
| **`maintain`** | Checks the **structure**: runs `tools/wiki.py check` (folder layout, frontmatter, link format and broken links, naming, orphan pages, index and log shape, glossary problems, oversized pages, secrets), then works through *every* open item in `wiki-maintenance.md` — things it found itself and plain-language instructions you wrote there (e.g. "convert all `[[wikilinks]]` to markdown links") — closes each into that file's log, and asks about anything ambiguous. |
| **`sync`** | Shared setups: **pull**, then **ingest** anything durable from the session, then **push**, as one run. If the two sides genuinely disagree it stops at that page, explains the conflict, asks you, and then asks whether to continue from where it stopped. |
| **`pull`** | Shared setups: brings the shared wiki's pages into your personal wiki, reconciling pages that differ, and picks up any new schema rules from the shared wiki's `personal-template/`. |
| **`push`** | Shared setups: sends your `public: true` pages to the shared wiki (new pages are created, differing ones reconciled — newer wins, or it asks), and adds them to the shared `index.md` and log. `public: false` pages never leave your wiki. |
| **`fetch news`** | Shared setups: read-only. Summarizes what changed in the shared wiki — optionally "since" a date you give — calling out what's actually notable rather than dumping a file list. |

### Not commands, but worth knowing

- **Questions are queries.** Ask anything; the agent searches the wiki for the key terms (browsing `index.md` only when search comes up empty), reads the relevant pages, answers with citations to the raw sources, and files a durable answer back into the wiki as a new page.
- **Project words get a glossary.** When a source coins a name for something (a feature's nickname, a label for a group of assets) or renames one, the agent records it on that thing's page — current name, one-line definition, every earlier name — and regenerates `glossary.md`, an A–Z list where old names point to the current page. Ask about "the Mock MOT" months after it was renamed and the agent still finds it.
- **The agent offers to capture.** At the end of a session that produced something worth keeping, it offers — in one line — to save and ingest the chat. Saying `ingest` is the shortcut.
- **Writes take a lock.** Every command that writes holds `wiki.lock` while it does, so two agents can't write at once; `lint`, `maintain`, `push` and `pull` hold it for the whole run. On synced storage the lock is advisory (sync lag), as `AGENTS.md` explains.
- **Code changes are recorded too.** When the project itself changes (code, a decision you make in the chat), the agent updates the affected pages directly, in the same commit, without needing a source document.
- **Optional task list.** If you said yes at setup, `tasks/` holds ideas, open, in-progress and closed items (numbered, labelled `[Fix]`, `[Feature]` or `[Chore]`). Say things like *"add a task: …"*, *"what's open?"*, *"start #7"*, *"close #7"*. The rules are in `schema/tasks.md`.
- **No scheduled checks.** The agent may casually ask at a natural point whether you'd like it to `fetch news`, but it won't set up automatic polling unless you ask.

### Adding your own commands

Anything your wiki does repeatedly — a release checklist, a weekly report, an export to another tool — can become a command of its own. Tell the agent, for example: *"Make 'publish latest' a command that builds the app, updates the website page and logs the release."* It writes the steps into a module `schema/<name>.md` and adds one line under Operations in `AGENTS.md` with the trigger words; from then on saying them runs it. The module is read only when the command runs, so it costs nothing the rest of the time.

### Orchestrator and workers

If your agent can start sub-agents (Claude Code can), the wiki is written for the **orchestrator–workers** pattern: run the main session on your strongest model (say Opus) as the **orchestrator** — it talks with you, decides, and makes every write to the wiki — and let it hand bounded jobs to **workers**, fresh sub-agents on a cheaper model (say Sonnet): reading many pages for a question, Lint comparisons, a first draft of a summary, building one task-list item. Each worker gets a full brief, since it hasn't seen your conversation; the orchestrator takes back its conclusions and checks them. You get the strong model's judgment where it matters and cheaper tokens for the bulk.

### Where each command works

| Wiki | `ingest` `lint` `maintain` | `sync` `pull` `push` `fetch news` |
|---|---|---|
| Solo wiki | ✓ | — |
| Shared wiki (the synced folder) | ✓ | — (contributors push to it from their personal wikis) |
| Personal wiki (bootstrapped from `personal-template/`) | ✓ | ✓ |

## Updating an existing wiki

To bring a wiki you set up earlier to the latest version of this template, start an agent session in the wiki's folder and paste:

```
Update this LLM wiki to the latest version of https://github.com/hlavamir/LLM_Wiki_Template. Clone the template into a temporary folder, read schema/upgrade.md in that clone and follow it. Take every fix and improvement that doesn't change how the wiki behaves for me. For each feature that does, check whether this wiki already shows what I decided (its AGENTS.md, wiki-maintenance.md, log and pages); if it doesn't, ask me, one question at a time, whether I want it. Show me the plan before changing anything.
```

The agent works out which version the wiki is on and what changed since, keeps your own rules and settings, and asks you only about features the wiki hasn't already decided — recording your answers under `## Local decisions` in `AGENTS.md`, so the next update doesn't ask again. Afterwards it offers to run **`maintain`**, which brings existing pages, the index and the log into line with any new conventions (pages themselves are never rewritten by the update). It works from any version, including 1.0.0 and 1.1.0 wikis.

- **Shared setups:** run the prompt in the **shared** wiki. That also refreshes its `personal-template/`; each person then just says **`pull`** in their personal wiki to pick up the new version. A personal wiki older than 1.2.0 can't do that through Pull — its owner says once: *"Upgrade this wiki's schema from `<shared>/personal-template/`, following step 5 of Pull in its `schema/sync.md`."*
- **Personal wikis:** pasting the prompt there is harmless — the agent checks whether the shared wiki is up to date and then tells you to `pull` (or to update the shared wiki first).

## Credits

This is an implementation of Andrej Karpathy's **LLM Wiki** pattern, described in his gist: [gist.github.com/karpathy/442a6bf555914893e9891c11519de94f](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f). The core idea, the three-layer split, and the guiding philosophy below are his — this repo turns that description into a concrete, reusable schema file plus a few operational additions covered below.

> "The human's job is to curate sources, direct the analysis, ask good questions... The LLM's job is everything else."

## What's carried over from the original

- **Three layers**: immutable raw sources → an LLM-owned wiki of markdown pages → a schema document that governs how the LLM behaves as maintainer.
- **`index.md`** — a content-oriented catalog of every page.
- **`log.md`** — an append-only chronological record of activity (here: one line per entry, in monthly `log/YYYY-MM.md` files).
- **Ingest** (add a source, update the wiki in one pass), **Query** (answer with citations, file durable answers back), and **Lint** (periodic health check for contradictions, staleness, orphans, gaps) as the core operations.
- The human/LLM division of labor as the guiding philosophy.

## What this template adds

The gist describes the pattern; this repo is a distributable schema built on top of it, with the following additions:

| Addition | What it does | Why |
|---|---|---|
| **First-run bootstrap wizard** | Scaffolds all folders and files automatically, then asks four setup questions (who you are, project name/description, solo vs. shared, Obsidian vs GitHub vs both) before doing anything else. | Turns the pattern from "a description to implement" into a template you can copy and run. |
| **Shared mode** (`mode: shared`) + **`personal-template/`** | Optional multi-person setup: a synced shared wiki plus one personal wiki per person, bootstrapped from `personal-template/`. Personal wikis `push` / `pull` / `sync` / `fetch news` against the shared one, with page pairing by path, a `public:` flag per page, and schema updates that propagate to every personal wiki on its next pull. | Lets a team build one knowledge base on a shared drive without everyone editing the same files at once. |
| **Identity & per-page `history`** | The wizard asks who you are; every page, solo or shared, carries an append-only `history` of `"YYYY-MM-DD HH:MM Lastname Firstname"` edits (in shared mode the agent also asks rather than guesses who is driving a write). | Makes edits attributable, and means any solo wiki can later become a shared one without rewriting its pages. |
| **Schema versioning** (`schema_version`, currently `1.4.0`) | The schema file carries a semantic version; every page records the version that was active at its last edit. | Shows which pages were written under which schema, so a schema change can be rolled out to the pages that predate it. |
| **Update prompt** (`schema/upgrade.md`) | A copy-paste prompt brings an existing wiki of any version up to the latest template: fixes and tooling go in silently, new behaviour is adopted only where the wiki's own records show the owner wants it or they say so, and their answers are kept in `## Local decisions`. | Wikis keep improving with the template without losing their owners' customizations or re-asking settled questions. |
| **Version control** (`vcs:`, `1.4.0`) | Set up inside a code repository, the wiki lives beside the code (`docs/`), is shared through git, Plastic SCM or any other version control, and keeps machine-specific notes in ignored `*.local.md` files. | Most project wikis belong to a codebase; version control already does the syncing a shared drive would. |
| **Task list** (`tasks/`, optional) | Ideas → opened → in progress → closed, as plain pages with numbered, labelled items the agent adds, orders and moves. | Two real project wikis grew the same task flow by hand; now it's one question at setup. |
| **Orchestrator and workers** | The main session decides and writes; bounded jobs go to sub-agents on a cheaper model, briefed fully and checked afterwards. | Strong-model judgment where it matters, cheap tokens for bulk reading. |
| **Your own commands** | A repeated procedure becomes `schema/<name>.md` plus a trigger line in `AGENTS.md`. | Project-specific routines (releases, reports) get the same one-word convenience as `ingest`. |
| **Solo/shared pruning** | The one `AGENTS.md` carries both modes; at first run the agent deletes the parts that don't apply to the chosen mode. | A solo wiki doesn't carry the multi-person rules around, yet one template serves both. |
| **Bootstrap from a link** | Paste this repo's GitHub URL into an agent session in an empty folder; the agent fetches `AGENTS.md`/`CLAUDE.md` itself and runs the same wizard — no manual file copy needed. | Gets a new wiki running in one pasted link instead of a download-and-copy step. |
| **`link_style` (wikilinks vs. markdown)** | A single frontmatter setting that switches every cross-link between Obsidian-style `[[wikilinks]]` and relative markdown links, decided once at setup. | Makes the same schema work whether the wiki is read in Obsidian, on GitHub, or both. |
| **Multi-agent write lock** (`wiki.lock`) | A plaintext lock file with atomic create, staleness takeover, and a bounded retry loop, so two agent sessions can't write at once. | The original describes a single-user system; this template is built to be safe when several agents (parallel sessions, different machines) touch the same wiki. |
| **Standing rules** | Eleven explicit rules (twelve in shared mode) covering conflict resolution ("newer information wins"), tone, secrets handling, one-page-per-thing, token discipline, and more. | Encodes judgment calls once instead of re-deciding them per session. |
| **Spoken trigger commands** | Saying "ingest", "maintain" or "lint" runs that workflow immediately, no further confirmation needed (shared mode adds "sync", "push", "pull" and "fetch news"). | Removes friction for the most common actions. |
| **Cross-agent portability** | `AGENTS.md` (read natively by Codex, Gemini CLI, Aider, Zed, Devin, etc.) as the source of truth, with `CLAUDE.md` as a minimal pointer for Claude Code — plus guidance for adding similar pointers for Cursor, Windsurf, or Copilot. | The original is written as `CLAUDE.md` for a single tool; this template works the same wiki across most current coding agents. |
| **Explicit page conventions** | Required YAML frontmatter (`title`, `type`, `created`/`modified`, `sources`), slug rules, a current-state-first page shape with optional `## Open questions` and `## History` sections, size limits, citation rules, and a no-manual-line-wrap rule. | Makes every page structurally consistent and diffable, rather than leaving format to the LLM's judgment each time. |
| **Lint vs. Maintain split** + **`wiki-maintenance.md`** | **Maintain** works a backlog + changelog of technical/structural health (link format, broken links, frontmatter, naming, orphans), separate from `log.md`'s knowledge timeline; you can write plain-language structural instructions into it too. **Lint** checks only whether pages state contradicting facts, and resolves each live — newer wins, or it asks you — instead of filing it away. | Keeps mechanical clean-up and factual judgment calls apart, so findings get resolved rather than piling up unread. |
| **Token budget** (`1.2.0`) | One-line log entries in monthly `log/` files; a short index without summaries; search-first queries; incremental Lint; current-state-first pages with superseded facts in a terse `## History`; `history` compaction; first-run and rarely needed rules moved to on-demand `schema/` modules; transcripts and files copied by tool rather than re-typed; bulk reading handed to cheaper sub-agents. | Keeps cost tied to what changed rather than to the wiki's size. On a 143-page wiki: one read of the log drops from ~50k tokens to ~4k, and an incremental lint reads 10 pages in full instead of all 143. |
| **`tools/`** | A standard-library Python helper the agent runs: `check` (structural report), `scope` (lint work list), `log` / `recent` / `news`, `pair` (Push/Pull work list), `capture` (Claude Code transcript → `raw/`, secrets redacted), `glossary` (rebuilds `glossary.md`), `lock`, `migrate-log`. `wiki.py` is the entry point; each operation lives in its own commented `wiki_*.py` file, and the tunable limits sit together in `wiki_settings.py`. | Mechanical checks done by a script cost no tokens; the agent reads a few lines of findings instead of every page. |
| **Project-term glossary** (`1.3.0`) | Optional `term` / `definition` / `aliases` / `coined` frontmatter on the page of the thing a project-coined name refers to. A rename moves the old name into `aliases:` and adds a `## History` line; `tools/wiki.py glossary` generates an A–Z `glossary.md` from these fields, and `check` flags duplicate terms, rename collisions and unexplained ambiguous names. | Coined and renamed terms are where newcomers and agents get lost. Keeping the term on the page it names (not in a separate glossary page) keeps one thing on one page, and file names never change on a rename, so links and Push/Pull pairing survive it. |
| **`parties/` vs `entities/` vs `concepts/` split** | Wiki pages are sorted by a concrete test ("would this exist if the project didn't?") instead of one generic entity/concept bucket. | Keeps person/org pages (which shouldn't duplicate across projects) distinct from project-internal artifacts. |
| **Dedicated `summaries/` and `assets/` folders** | One page per raw source lives in `summaries/`; agent-generated diagrams/charts live in `assets/`, separate from ingested knowledge. | Keeps generated-from-source content and agent-authored artifacts out of the general wiki namespace. |


## License

MIT — see [LICENSE](LICENSE). The pattern itself is Karpathy's; this repo licenses the template implementation.
