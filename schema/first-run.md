# First run — setup wizard

Read this when `AGENTS.md` sends you here (no `index.md` or `wiki/` yet) — including right after downloading the template in the same session: start at once, don't ask the user to restart or to ask again. This file deletes itself at the end; a running wiki never needs it again.

## How to talk during setup

The person may never have heard of an LLM wiki. Setup is their first impression, so:

- **Plain words, short messages.** Never say: lock, scaffold, frontmatter, schema, prune, placeholder, `link_style`, `mode`, session id, `check`, "Windows Store stub". Do the mechanical work silently; don't narrate it or list files you created.
- **Ask with your question tool when you have one** — a tool that shows the question with clickable answers (Claude Code: `AskUserQuestion`; other agents: their equivalent). **One question per call, in the order below**, so a later question can depend on an earlier answer. Put your proposal first, marked "(Recommended)", give each option a one-line description in plain words, and rely on the tool's own "Other" choice for typed answers. Such tools need at least two options: for a question you can't propose anything for, ask in a normal message instead.
- **No question tool:** ask one question per message, numbered ("Question 2 of 6"), with lettered options.
- **Propose, don't interrogate.** Fill in proposals from what you can see (`git config user.name`, the folder name, a README, the git remote); the user only confirms or corrects. If they already answered something — even several things in one message — don't ask it again.

## 1. Welcome — one short message, then the first question

Something like:

> Let's set up your wiki. The idea: you give me things worth remembering — chats, documents, notes — and I organize them into linked pages you can read and search. Later, when you ask something, I answer from those pages instead of starting from scratch. A few quick questions and it's ready.

## 2. The questions

**Before the first question, look — silently — whether the wiki root sits inside version control**, walking up from it: git (`git rev-parse --show-toplevel`), Plastic SCM / Unity Version Control (a `.plastic` folder, or `cm wi`), Mercurial (`.hg`), Subversion (`.svn`), Perforce (`p4 where` succeeds). Found → `vcs` is that system (`git`, `plastic`, `hg`, `svn`, `perforce`) and the questions below use its variants; nothing → `vcs: none`. Never initialize version control yourself.

Ask them in this order. The wording is a suggestion; keep it this plain. *Stored as* is for you — never show it.

1. **"What name should go on your edits?"** — *Every page keeps a record of who changed it and when, written surname first.* Options: your best proposal in `Lastname Firstname` form (from git, the e-mail address, the OS account), plus a variant (other order, or short first name). If the split between first name and surname is unclear, ask. *Stored as* `owner_name` (solo) and in every `history` entry.
2. **"What should I call you?"** — Options: the first name, a short form of it. *Stored as* `owner_nickname`.
3. **"What's this wiki about?"** — Draft a short name and a one-line description from the folder name, a README, the git remote or top-level files. Options: your draft (Recommended); a second, different draft. *Stored as* `project` and **About this wiki**.
4. **"Who will use this wiki?"** — Options:
   - **Just me (Recommended)** — *"One wiki for you, on this computer. You can turn it into a team wiki later, but that takes some manual work."* → `mode: solo`.
   - **My team** — *"A wiki in a shared folder (Google Drive, OneDrive, Dropbox …) that several people add to. Each person also gets a private wiki of their own, where they work before sharing."* → `mode: shared`. Follow up: **"Is this folder somewhere everyone on the team can open?"** — *Yes* / *No, not yet*. If not yet: explain they should move this folder to the shared location (or start again there), and offer to continue as "just me" instead. Mention, in one plain sentence, that on shared drives two people saving at the very same moment can occasionally clash.
   - **Under version control** the options are instead **Just me** and **Everyone working on this repository** (Recommended when the repository has other committers) — *"The wiki travels with the code: whoever has the repository can read it and add to it, and <git/Plastic/…> keeps everyone's copy in step."* → `mode: solo` or `shared`. No shared drive, no private wikis and no follow-up question: version control does that job.
5. **"How will you read the wiki?"** — Options:
   - **Obsidian** — *"A free notes app that shows the pages and how they connect."* → `link_style: wikilinks`.
   - **On GitHub or in a browser** → `markdown`.
   - **Both, or not sure (Recommended)** — *"Works everywhere, including Obsidian."* → `markdown`.
   In shared mode, personal wikis inherit this and never ask it.
6. **Solo only — "Is this wiki about a code project on this computer?"** — *"If so, I can look at its code when answering questions. I'll never change it."* Options: **No**, plus up to two plausible project folders you can see (else ask for a path in a normal message if they say yes). *Stored as* `repo_path` (or `none`). **Under version control, inside a code repository** → don't ask: `repo_path` is the relative path from the wiki root to the repository root (`..` for `docs/`), in either mode.
7. **"Shall I also keep a task list for this project?"** — *"Ideas, open tasks, what's being worked on and what's done, as a few plain pages next to the wiki. I add and move items when you ask."* Options: **Yes** (Recommended when the wiki is about code) / **No** (Recommended otherwise). *Stored as* the `tasks-only` spans (step 5) and the `tasks/` folder.
8. **"Should I offer to save our conversations into the wiki?"** — *"At the end of a useful chat I'd ask, in one line, whether to file it. Saying no keeps the wiki to the documents you hand me."* Options: **Yes (Recommended)** / **No**. No → in step 4 replace rule 8 with `8. **No chat capture.** This wiki doesn't save conversations; "ingest" works on documents and files the user hands over.` and drop the conversation case from Ingest step 1.

## 3. Build it — silently

While or after asking, without telling the user about each step:

1. **Find Python:** try `python3 --version`, `python --version`, `py --version`; the first that reports Python 3.8+ is `<python>`, else `none`. Only if none works, add one plain sentence to the final message: *"Optional: installing Python 3 (for example `winget install Python.Python.3.12` on Windows) lets me do routine housekeeping faster and cheaper. Everything works without it."*
2. **Lock:** generate a session id (any random string) and run `<python> tools/wiki.py lock acquire --op init --session <id>` (no Python: `schema/lock.md`). Hold it until step 7.
3. **Create** next to `AGENTS.md`: `index.md` (a `# <project> — Index` heading and empty `## Parties`, `## Entities`, `## Concepts` sections), `wiki-maintenance.md` (`## Open tasks` and `## Log`), and the folders `raw/`, `log/`, `wiki/parties/`, `wiki/entities/`, `wiki/concepts/`, `wiki/summaries/`, `wiki/assets/` (a `.gitkeep` in each empty one). Task list chosen → `tasks/` with the four pages `schema/tasks.md` describes, each with its heading and intro line only.
   **Under version control** also: add the wiki's ignore patterns — `wiki.lock`, `*.local.md`, `__pycache__/`, `.obsidian/workspace*.json` — to the system's ignore mechanism (git: the `.gitignore` the template put in the wiki root — add what it lacks; Plastic: `ignore.conf` at the workspace root; Mercurial: `.hgignore` at the repository root; Subversion: `svn:ignore` on the wiki folder; Perforce: the file `P4IGNORE` names, else tell the user). If the repository root has an `AGENTS.md` or `CLAUDE.md` and the wiki root is a subfolder, add one line there: *Project knowledge lives in the wiki at `<folder>/` — read `<folder>/AGENTS.md` before working with it.* Commit nothing — the user commits.
4. **Personalize `AGENTS.md`** with targeted edits: `project`, **About this wiki**, `mode`, `vcs`, `link_style`, `python`, `template_version` (= `schema_version`), and `created`/`modified` = today. Solo: fill `owner_name`, `owner_nickname`, `repo_path`. Shared: delete `owner_name` and `owner_nickname` — the schema belongs to the team — and `repo_path` too unless step 2 set it.
5. **Prune `AGENTS.md`:**
   - Delete everything from the `template-only` marker comment through its `/template-only` closing comment (the bootstrap and first-run sections), and the `TEMPLATE FILE` comment at the top.
   - Spans fenced by marker comments (`<!-- name-only -->` … `<!-- /name-only -->`, inline or whole blocks): where the span applies delete only the two markers; where it doesn't, delete the markers and everything between them. No marker comments may remain. The spans:
     - `solo-only` — `mode: solo`; `shared-only` — `mode: shared`;
     - `pair-only` — `mode: shared` **and** `vcs: none` (the shared-drive wiki with personal wikis);
     - `vcs-only` — `vcs` is not `none`;
     - `tasks-only` — the user wants the task list.
   - **No `pair-only`** (solo, or under version control): delete `schema/shared.md` and the `personal-template/` folder, and remove their two lines from the Layout tree. **No task list:** delete `schema/tasks.md`.
6. **Shared drive only (`pair-only`) — prepare `personal-template/`.** If the folder is missing, download it from the source you bootstrapped from, else from `hlavamir/LLM_Wiki_Template` on `main` (`personal-template/AGENTS.md`, `README.md`, `schema/first-run.md`, `schema/sync.md`); no network → ask the user to copy it in, never invent it. In `personal-template/AGENTS.md` replace `{{PROJECT_NAME}}`, `{{PROJECT_ONE_LINE}}` and `{{wikilinks|markdown}}` with this wiki's values; leave the other `{{…}}` placeholders.
7. **Log, verify, release:** `<python> tools/wiki.py log init "<project name>"` (shared: `"<project name> (shared, set up by Lastname Firstname)"`); `<python> tools/wiki.py check` should report nothing but the lock you hold (anything else: fix it quietly); `lock release --session <id>`. Finally delete this file and `schema/upgrade.md` (it is only ever read from a fresh copy of the template).

## 4. Done — one short, friendly message

No settings table, no file list, no internals (offer them only if asked). Something like:

> Your wiki is ready. Some things to try:
> - Tell me something worth keeping, or share a document, and say **ingest** — I'll file it into pages.
> - Ask me anything about the project — I'll answer from the wiki and tell you where each fact came from.
> - Open this folder in Obsidian to browse the pages. *(only if they chose Obsidian or Both)*
>
> Now and then, say **maintain** to tidy up the wiki's structure, or **lint** to check that pages don't contradict each other. At the end of a useful conversation I'll offer to save it.

**Under version control:** add that the wiki is a new folder in their repository, ready for them to commit like any other change (and, in a team, that colleagues get it with their next update). Task list chosen: mention they can say things like *"add a task: …"* or *"what's open?"*.

**Shared drive:** add, in plain words, that each teammate (the user included) now sets up a private wiki in a separate folder on their own computer — the steps are in `personal-template/README.md` in this folder, ready to send round.
