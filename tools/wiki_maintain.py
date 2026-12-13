"""
`check` — the structural report behind the Maintain operation (schema/maintain.md).

The agent runs this instead of reading every page itself. It looks at the wiki's
structure only, never at whether facts agree (that is Lint's job), and prints a short
list of findings grouped by category:

    lock          a wiki.lock is present (an active write, or an abandoned one)
    settings      per-wiki settings in the schema frontmatter that couldn't be read
    layout        required folders or files are missing (the folders follow `categories:`)
    frontmatter   missing fields, wrong `type:` for the folder, bad dates, missing `public:`
    naming        file names that aren't lowercase-hyphenated slugs
    sources       `sources:` naming raw files that don't exist, or entries that name no file
                  at all; summaries without a raw file
    broken-links  links that point nowhere — from pages, index.md and tasks/ — and links to
                  a *.local.md file, which exists on one machine only
    link-style    [[wikilinks]] in a markdown-link wiki, or the other way round
    orphans       pages nothing links to (summaries: nothing cites them either)
    index         long catalog lines, summaries or raw files listed, pages missing
    glossary      term fields: missing definitions, duplicate terms, rename collisions,
                  unexplained ambiguous names, a stale glossary.md (see wiki_glossary.py)
    log        a legacy log.md, multi-line or overlong log entries
    size          pages above the size limits (`page_max_kb:`; not `size_exempt:` or frozen)
    superseded    'superseded' wording above '## History' (a hint; not on frozen pages)
    history       frontmatter `history:` lists past the cap (not on frozen pages)
    secrets       lines that look like credentials (the value is never printed)
    raw-only      raw files no summary covers, no page cites in `sources:`, and (for an
                  attachment such as a photo) nothing links to (often fine; ask once)

Findings the wiki has decided to live with are silenced by `check_skip:` in the schema
frontmatter (AGENTS.md, or CLAUDE.md in older wikis): one pattern per line, matched against
"<category>: <finding>" as printed, where * stands for any text and ? for one character.

    check_skip:
      - "layout: missing folder wiki/summaries/"   # one exact finding
      - "frontmatter: *: missing type"              # one part of a finding, on every page
      - "raw-only: raw/chats/*"                     # every finding under a path

Per-wiki settings (`categories:`, `page_max_kb:`, `size_exempt:`, `log_ops:`) come from
the same frontmatter; see WikiSettings in wiki_common.py and schema/maintain.md.
*.local.md files under wiki/ and the files in tasks/ are not pages: no frontmatter, orphan
or index checks. Secrets are looked for in them too.

A finding that lists several items ("missing type, created") is matched one item at a time,
so a pattern can silence "missing type" and leave "missing created" reported. The report ends
with how many findings were skipped and any pattern that no longer matches anything.

Usage:  wiki.py check [--full] [--strict]
"""

import re
from pathlib import Path

import wiki_glossary
from wiki_common import (Page, Wiki, find_secret, parse_frontmatter, plural, read_text,
                         relative)
from wiki_settings import (
    DATE_RE,
    HISTORY_CAP,
    INDEX_LINE_MAX,
    INDEX_SPLIT_LINES,
    LIST_LIMIT,
    LOG_ENTRY_RE,
    LOG_LINE_MAX,
    PAGE_HISTORY_MAX,
    SLUG_RE,
    TASKS_DIR,
)

# The order categories are printed in: blocking problems first, judgment calls last.
CATEGORY_ORDER = [
    "lock", "settings", "layout", "frontmatter", "naming", "sources", "broken-links", "link-style",
    "orphans", "index", "glossary", "log", "size", "superseded", "history", "secrets", "raw-only",
]

REQUIRED_FILES = ["index.md", "wiki-maintenance.md"]


# =============================================================================
# Command-line registration
# =============================================================================

def register(subcommands):
    parser = subcommands.add_parser("check", help="structural report for Maintain")
    parser.add_argument("--full", action="store_true",
                        help="list every finding, not just the first few per category")
    parser.add_argument("--strict", action="store_true",
                        help="exit with code 1 when there are findings (for CI)")
    parser.set_defaults(run=run_check)


# =============================================================================
# The command
# =============================================================================

class Findings:
    """Findings collected per category, in the order they were found, minus skipped ones."""

    def __init__(self, skip_patterns=()):
        self.by_category = {}
        self.patterns = [(pattern, _pattern_regex(pattern)) for pattern in skip_patterns]
        self.used_patterns = set()
        self.skipped = 0

    def _is_skipped(self, category, message):
        line = f"{category}: {message}"
        for pattern, regex in self.patterns:
            if regex.fullmatch(line):
                self.used_patterns.add(pattern)
                self.skipped += 1
                return True
        return False

    def add(self, category, message):
        if not self._is_skipped(category, message):
            self.by_category.setdefault(category, []).append(message)

    def add_parts(self, category, prefix, parts):
        """One finding listing several items, e.g. 'x.md: missing ' + ['type', 'created'].

        Skip patterns are matched per item ('x.md: missing type'); the rest stay one line.
        """
        kept = [part for part in parts if not self._is_skipped(category, prefix + part)]
        if kept:
            self.by_category.setdefault(category, []).append(prefix + ", ".join(kept))

    def total(self):
        return sum(len(messages) for messages in self.by_category.values())


def run_check(args):
    wiki = Wiki(args.root)
    findings = Findings(_skip_patterns(wiki))
    raw_slugs = set(wiki.raw_by_stem)

    _check_layout(wiki, findings)
    _check_pages(wiki, findings, raw_slugs)
    outgoing = _check_links(wiki, findings)
    _check_raw_only(wiki, findings, outgoing)
    _check_orphans(wiki, findings, outgoing)
    _check_index(wiki, findings, outgoing)
    for message in wiki_glossary.problems(wiki):
        findings.add("glossary", message)
    _check_log(wiki, findings)
    _check_secrets(wiki, findings)

    _print_report(wiki, findings, show_all=args.full)
    return 1 if (args.strict and findings.total()) else 0


# =============================================================================
# The individual checks
# =============================================================================

def _skip_patterns(wiki):
    """The schema's `check_skip:` patterns, as a list of strings."""
    value = wiki.config.get("check_skip", [])
    patterns = [value] if isinstance(value, str) else value
    return [pattern.strip() for pattern in patterns if pattern.strip()]


def _pattern_regex(pattern):
    """A `check_skip:` pattern as a regex: * is any text, ? one character, the rest literal."""
    wildcards = {"*": ".*", "?": "."}
    return re.compile("".join(wildcards.get(char, re.escape(char)) for char in pattern),
                      re.DOTALL)


def _check_layout(wiki, findings):
    """Required folders and files, the personal wiki's shared link, and a lingering lock."""
    root, mode = wiki.root, wiki.config.get("mode", "")
    for problem in wiki.settings.problems:
        findings.add("settings", f"{wiki.config.get('_file', 'schema')}: {problem}")
    for folder in _required_folders(wiki):
        if not (root / folder).is_dir():
            findings.add("layout", f"missing folder {folder}/")
    for name in REQUIRED_FILES:
        if not (root / name).exists():
            findings.add("layout", f"missing {name}")
    if mode == "personal" and not (root / "wiki-shared-link.md").exists():
        findings.add("layout", "missing wiki-shared-link.md")

    lock_file = root / "wiki.lock"
    if lock_file.exists():
        lock = parse_frontmatter(read_text(lock_file))
        findings.add("lock", f"wiki.lock present (host={lock.get('host')}, op={lock.get('operation')}, "
                             f"created={lock.get('created')}) — active write or abandoned")


def _required_folders(wiki):
    """raw/, log/, wiki/assets/ and one wiki/ folder per category — minus `none` ones."""
    folders = [f"wiki/{folder}" for folder in wiki.settings.category_types]
    if "assets" not in wiki.settings.dropped_folders:
        folders.append("wiki/assets")
    return ["raw"] + folders + ["log"]


def _check_pages(wiki, findings, raw_slugs):
    """Everything that can be judged one page at a time, then raw files without a summary."""
    is_personal = wiki.config.get("mode", "") == "personal"

    for page in wiki.pages:
        fm = page.fm

        # --- file name -----------------------------------------------------------------
        if not SLUG_RE.match(page.slug):
            findings.add("naming", f"{page.rel}: filename is not a lowercase-hyphenated slug")

        # --- frontmatter ---------------------------------------------------------------
        if not page.has_frontmatter:
            findings.add("frontmatter", f"{page.rel}: no frontmatter")
            continue

        missing = [key for key in ("title", "type", "created", "modified") if not fm.get(key)]
        if missing:
            findings.add_parts("frontmatter", f"{page.rel}: missing ", missing)

        allowed = wiki.settings.category_types.get(page.category)
        if allowed and fm.get("type") and fm.get("type") not in allowed:
            implied = " or ".join(f"'{kind}'" for kind in allowed)
            findings.add("frontmatter", f"{page.rel}: type '{fm.get('type')}' "
                                        f"but folder implies {implied}")

        for key in ("created", "modified"):
            value = fm.get(key)
            if value and not DATE_RE.match(str(value)):
                findings.add("frontmatter", f"{page.rel}: {key} '{value}' is not YYYY-MM-DD")

        created, modified = str(fm.get("created", "")), str(fm.get("modified", ""))
        if DATE_RE.match(created) and DATE_RE.match(modified) and modified < created:
            findings.add("frontmatter", f"{page.rel}: modified is before created")

        if is_personal and str(fm.get("public", "")).lower() not in ("true", "false"):
            findings.add("frontmatter", f"{page.rel}: `public:` missing or not true/false "
                                        f"(set it to default_public)")

        history = fm.get("history")
        if isinstance(history, list) and len(history) > HISTORY_CAP and not page.is_frozen:
            findings.add("history", f"{page.rel}: {len(history)} history entries "
                                    f"(cap {HISTORY_CAP}) — compact the oldest")

        # --- sources -------------------------------------------------------------------
        for source in page.sources:
            if not raw_slugs:
                break
            status, _targets = wiki.resolve_source(source)
            if status == "missing":
                findings.add("sources", f"{page.rel}: sources lists '{source}' "
                                        f"but raw/ has no such file")
            elif status == "text":
                findings.add("sources", f"{page.rel}: sources entry '{_shorten(source)}' names "
                                        f"no file — cite the raw file, or say it in the page")

        # --- a summary needs its raw file ---------------------------------------------
        if page.category == "summaries" and raw_slugs and page.slug not in raw_slugs:
            findings.add("sources", f"{page.rel}: summary without a raw/{page.slug}.* source")

        # --- a frozen page is a record: its size and wording stay as they are -----------
        if page.is_frozen:
            continue

        # --- size ----------------------------------------------------------------------
        current_bytes = len(page.current.encode("utf-8"))
        history_bytes = len(page.history_section.encode("utf-8"))
        page_max = wiki.settings.page_max
        if wiki.settings.is_size_exempt(page.rel):
            current_bytes = history_bytes = 0
        if current_bytes > page_max:
            findings.add("size", f"{page.rel}: {current_bytes // 1024} KB above '## History' "
                                 f"(max {page_max / 1024:g}) — split or condense")
        if history_bytes > PAGE_HISTORY_MAX:
            findings.add("size", f"{page.rel}: '## History' is {history_bytes // 1024} KB "
                                 f"(max {PAGE_HISTORY_MAX // 1024}) — condense to one line "
                                 f"per superseded fact")

        # --- superseded wording in the current-state part -------------------------------
        # Only a hint: "supersedes" can be a legitimate fact. Maintain reviews each one.
        mentions = [line for line in page.current.split("\n")
                    if re.search(r"supersed", line, re.IGNORECASE)]
        if mentions:
            findings.add("superseded", f"{page.rel}: {len(mentions)} 'superseded' mention(s) "
                                       f"above '## History' — move old facts down (review)")


def _check_raw_only(wiki, findings, outgoing):
    """Raw files nothing in the wiki accounts for. Often deliberate, so Maintain asks once.

    A raw file is accounted for when
      - a summary page has its slug, or
      - any page cites its slug in `sources:` (one summary can cover several captures), or
      - it is an attachment (not markdown: a photo, a PDF) that a wiki page or a raw
        capture links to or embeds — it was ingested together with that capture.
    """
    raw_files = wiki.raw_files
    if not raw_files:
        return

    # A `sources:` entry covers the files it resolves to: by slug, by path (a cited folder
    # covers everything in it), with or without a trailing note (see Wiki.resolve_source).
    summary_slugs = {page.slug for page in wiki.pages if page.category == "summaries"}
    cited = {target for page in wiki.pages for target in wiki.source_keys(page)}

    # Attachments: anything a wiki page or a raw markdown capture links to.
    captures = [rel for rel in raw_files if rel.lower().endswith(".md")]
    capture_links, _ = wiki.link_graph(extra_files=captures)
    linked = {target for targets in list(outgoing.values()) + list(capture_links.values())
              for target in targets}

    for rel in raw_files:
        slug = Path(rel).stem
        is_markdown = rel.lower().endswith(".md")
        if slug in summary_slugs or rel in cited or (not is_markdown and rel in linked):
            continue
        shown = f"raw/{slug}" if is_markdown and rel.count("/") == 1 else rel
        findings.add("raw-only", f"{shown}: no summary page (fine if raw-only was intended)")


def _check_links(wiki, findings):
    """Broken links, and links written in the style the wiki doesn't use.

    Returns the outgoing-link map, which the orphan and index checks reuse.
    """
    style = wiki.config.get("link_style", "")
    outgoing, records = wiki.link_graph()

    # tasks/ is checked for links that point nowhere, but doesn't count as linking to a page
    # (a page only a task mentions is still an orphan in the wiki).
    _tasks_outgoing, task_records = wiki.link_graph(extra_files=_tasks_files(wiki),
                                                    include_pages=False)
    local_files = set(wiki.local_files)

    wrong_style_counts = {}  # file -> how many links in the wrong style
    for source, kind, target, line_number, resolved in records + task_records:
        if resolved is None:
            findings.add("broken-links", f"{source}:{line_number}: {target}")
        elif resolved in local_files:
            findings.add("broken-links", f"{source}:{line_number}: {target} — a *.local.md "
                                         f"file, missing on every other machine")

        links_to_a_page = target.split("#")[0].lower().endswith(".md")
        if style == "wikilinks" and kind == "md" and links_to_a_page:
            wrong_style_counts[source] = wrong_style_counts.get(source, 0) + 1
        elif style == "markdown" and kind == "wiki":
            wrong_style_counts[source] = wrong_style_counts.get(source, 0) + 1

    other_style = "markdown links" if style == "wikilinks" else "[[wikilinks]]"
    for source, count in sorted(wrong_style_counts.items()):
        findings.add("link-style", f"{source}: {count} {other_style} (link_style is {style})")

    return outgoing


def _tasks_files(wiki):
    """The markdown files in tasks/ at the wiki root, relative paths (empty without one)."""
    tasks_dir = wiki.root / TASKS_DIR
    if not tasks_dir.is_dir():
        return []
    return sorted(relative(wiki.root, path) for path in tasks_dir.rglob("*.md"))


def _check_orphans(wiki, findings, outgoing):
    """Pages nothing links to. A summary also counts as reached when a page cites its slug."""
    inbound = {}
    for source, targets in outgoing.items():
        for target in targets:
            inbound.setdefault(target, set()).add(source)

    cited = {source for page in wiki.pages for source in page.sources}
    cited |= {Path(key).stem for page in wiki.pages for key in wiki.source_keys(page)}
    for page in wiki.pages:
        if page.category == "summaries":
            if page.slug not in cited and not inbound.get(page.rel):
                findings.add("orphans", f"{page.rel}: no page cites it in `sources:` or links to it")
        elif not inbound.get(page.rel):
            findings.add("orphans", f"{page.rel}: no inbound links")


def _check_index(wiki, findings, outgoing):
    """index.md: short lines, no summaries or raw files, every other page listed."""
    index_file = wiki.root / "index.md"
    if not index_file.exists():
        return
    lines = read_text(index_file).split("\n")
    listed = outgoing.get("index.md", set())

    catalog = _catalog_lines(lines)
    long_lines = [(number, len(line)) for number, line in catalog if len(line) > INDEX_LINE_MAX]
    if long_lines:
        worst_line, worst_length = max(long_lines, key=lambda item: item[1])
        findings.add("index", f"index.md: {len(long_lines)} catalog line(s) over {INDEX_LINE_MAX} "
                              f"chars (longest: line {worst_line}, {worst_length} chars) — trim to "
                              f"one short clause")
    elif not catalog and listed:
        findings.add("index", "index.md: links found but no '- ' list or '| … |' table lines — "
                              "line lengths not checked (unknown index format)")

    listed_summaries = [rel for rel in listed if rel.startswith("wiki/summaries/")]
    if listed_summaries:
        findings.add("index", f"index.md lists {len(listed_summaries)} summary page(s) — summaries "
                              f"stay out of the index (reached via `sources:` and log/)")

    listed_raw = [rel for rel in listed if rel.startswith("raw/")]
    if listed_raw:
        findings.add("index", f"index.md lists {len(listed_raw)} raw file(s) — raw/ stays out of "
                              f"the index (each summary links its source)")

    for page in wiki.pages:
        if page.category != "summaries" and page.rel not in listed:
            findings.add("index", f"{page.rel}: not in index.md")

    if len(lines) > INDEX_SPLIT_LINES:
        findings.add("index", f"index.md has {len(lines)} lines — consider splitting into "
                              f"index/<category>.md")


def _catalog_lines(lines):
    """(line number, line) for each catalog entry of index.md: list items, and table rows
    other than a table's header row and its |---| separator. Line numbers start at 1."""
    separator = re.compile(r"^\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?$")
    entries = []
    for i, line in enumerate(lines):
        text = line.strip()
        if text.startswith(("- ", "* ")):
            entries.append((i + 1, line))
        elif text.startswith("|") and not separator.match(text):
            next_line = lines[i + 1].strip() if i + 1 < len(lines) else ""
            if not separator.match(next_line):  # the row above a separator is the header
                entries.append((i + 1, line))
    return entries


def _shorten(text, max_chars=60):
    return text if len(text) <= max_chars else text[:max_chars - 1] + "…"


def _check_log(wiki, findings):
    """The log is one line per entry, in monthly files."""
    if (wiki.root / "log.md").exists():
        findings.add("log", "legacy log.md present — run `wiki.py migrate-log`")

    for log_file in wiki.log_files():
        content_lines = [line for line in read_text(log_file).split("\n")
                         if line.strip() and not line.startswith("# ")]
        not_entries = [line for line in content_lines if not LOG_ENTRY_RE.match(line)]
        too_long = [line for line in content_lines
                    if LOG_ENTRY_RE.match(line) and len(line) > LOG_LINE_MAX]
        if not_entries:
            findings.add("log", f"log/{log_file.name}: {len(not_entries)} non-entry line(s) — "
                                f"entries are one line each, details belong in pages")
        if too_long:
            findings.add("log", f"log/{log_file.name}: {len(too_long)} entr(y/ies) over "
                                f"{LOG_LINE_MAX} chars")


def _check_secrets(wiki, findings):
    """Credential-looking lines in wiki/ (*.local.md files too), tasks/ and raw/ (markdown
    files). Never prints the value."""
    files = list(wiki.pages)
    files += [Page(wiki.root, wiki.root / rel) for rel in wiki.local_files + _tasks_files(wiki)]
    raw_dir = wiki.root / "raw"
    if raw_dir.is_dir():
        files += [Page(wiki.root, path) for path in raw_dir.rglob("*.md")]

    for page in files:
        for line_number, line in enumerate(page.text.split("\n"), start=1):
            kind = find_secret(line)
            if kind:
                findings.add("secrets", f"{page.rel}:{line_number}: looks like a {kind} "
                                        f"(value not shown)")


# =============================================================================
# Output
# =============================================================================

def _print_report(wiki, findings, show_all):
    config = wiki.config
    print(f"wiki check  root={wiki.root}  pages={len(wiki.pages)}  "
          f"schema={config.get('schema_version', '?')}  "
          f"link_style={config.get('link_style', '') or '?'}  mode={config.get('mode', '') or '?'}")

    if not findings.by_category:
        print("clean — no issues")
        _print_skips(findings)
        return

    def print_position(category):
        return CATEGORY_ORDER.index(category) if category in CATEGORY_ORDER else len(CATEGORY_ORDER)

    for category in sorted(findings.by_category, key=print_position):
        messages = findings.by_category[category]
        print(f"\n[{category}] {len(messages)}")
        shown = messages if show_all else messages[:LIST_LIMIT]
        for message in shown:
            print(f"  {message}")
        if len(messages) > len(shown):
            print(f"  … +{len(messages) - len(shown)} more (--full)")

    count = len(findings.by_category)
    print(f"\n{findings.total()} issue(s) in {plural(count, 'category', 'categories')}")
    _print_skips(findings)


def _print_skips(findings):
    """How many findings `check_skip:` silenced, and which patterns matched nothing."""
    if findings.skipped:
        print(f"{plural(findings.skipped, 'finding')} skipped by check_skip")
    for pattern, _regex in findings.patterns:
        if pattern not in findings.used_patterns:
            print(f"check_skip pattern matches nothing (remove it?): \"{pattern}\"")
