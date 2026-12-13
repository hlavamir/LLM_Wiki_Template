"""
The building blocks every wiki tool shares.

    Small helpers      die(), today(), read_text(), relative()
    Frontmatter        split_frontmatter(), parse_frontmatter(), read_schema_config()
    Per-wiki settings  WikiSettings: the schema frontmatter's overrides of wiki_settings.py
    Pages              the Page class: one markdown file under wiki/
    Sources            Wiki.resolve_source(): what a `sources:` entry names
    Links              find_links(): every wikilink and local markdown link in a text
    The wiki           the Wiki class: all pages, link resolution, the link graph, the log
    Secrets            find_secret(), redact_secrets()

Nothing in this file writes to disk; the command modules (wiki_*.py) do that.
"""

import datetime as dt
import fnmatch
import re
import sys
from pathlib import Path
from urllib.parse import unquote

from wiki_settings import (
    CATEGORY_TYPES,
    FENCE_RE,
    INLINE_CODE_RE,
    JUNK_FILES,
    LOCAL_SUFFIX,
    LOG_ENTRY_RE,
    LOG_OPS,
    MDLINK_RE,
    PAGE_CURRENT_MAX,
    SECRET_PATTERNS,
    WIKILINK_RE,
)


# =============================================================================
# Small helpers
# =============================================================================

def die(message, exit_code=2):
    """Print an error and stop. Exit code 2 = wrong usage or missing input."""
    print(f"error: {message}", file=sys.stderr)
    sys.exit(exit_code)


def today():
    """Today's date as YYYY-MM-DD."""
    return dt.date.today().isoformat()


def read_text(path):
    """Read a file as UTF-8. A stray invalid byte becomes '�' instead of crashing."""
    try:
        return Path(path).read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return Path(path).read_text(encoding="utf-8", errors="replace")


def relative(root, path):
    """`path` relative to `root`, with forward slashes on every OS: 'wiki/parties/acme.md'."""
    return Path(path).relative_to(root).as_posix()


def plural(count, singular, plural_form=None):
    """'1 entry', '3 entries' — pass the plural when it isn't just singular + 's'."""
    return f"{count} {singular if count == 1 else (plural_form or singular + 's')}"


# =============================================================================
# Frontmatter
#
# Wiki pages start with a small YAML block between two '---' lines. We only need a tiny
# subset of YAML, so instead of depending on a YAML library we parse these shapes:
#
#     title: "Some title"         -> a string (quotes removed)
#     sources: [a, b, c]          -> a list
#     history:                    -> a list, one item per '- ' line below it
#       - "2026-10-20 09:00 Doe Jane"
#     categories:                 -> a map, one 'key: value' per indented line below it
#       models: model
#       pitch-pls: [entity, concept]
#     categories: {models: model, pitch-pls: [entity, concept]}   -> the same map, inline
#     link_style: "markdown"  # a comment   -> comments after ' #' are dropped
# =============================================================================

def split_frontmatter(text):
    """Split a markdown file into (frontmatter text, body).

    Returns (None, text) when the file has no frontmatter block.
    """
    if text.startswith("﻿"):  # a byte-order mark some Windows editors add
        text = text[1:]
    if not text.startswith("---"):
        return None, text
    lines = text.split("\n")
    if lines[0].strip() != "---":  # e.g. a horizontal rule like '------'
        return None, text
    for i in range(1, len(lines)):
        if lines[i].strip() in ("---", "..."):
            return "\n".join(lines[1:i]), "\n".join(lines[i + 1:])
    return None, text  # an opening '---' that is never closed is not frontmatter


def _strip_comment(value):
    """Drop a trailing ' # comment', but not a '#' inside quotes."""
    kept, open_quote = [], None
    for i, char in enumerate(value):
        if open_quote:
            if char == open_quote:
                open_quote = None
        elif char in "\"'":
            open_quote = char
        elif char == "#" and (i == 0 or value[i - 1].isspace()):
            break
        kept.append(char)
    return "".join(kept).strip()


def _scalar(value):
    """A single value: comment removed, surrounding quotes removed."""
    value = _strip_comment(value)
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def _split_top_level(inner):
    """Split '[a, "b, c", [d, e]]'-style contents at commas outside quotes and brackets."""
    items, current, open_quote, depth = [], [], None, 0
    for char in inner:
        if open_quote:
            if char == open_quote:
                open_quote = None
        elif char in "\"'":
            open_quote = char
        elif char in "[{":
            depth += 1
        elif char in "]}":
            depth -= 1
        elif char == "," and depth == 0:
            items.append("".join(current))
            current = []
            continue
        current.append(char)
    items.append("".join(current))
    return [item.strip() for item in items if item.strip()]


def _split_inline_list(inner):
    """The items of '[a, "b, c", d]' (without the brackets), quotes removed."""
    return [_value(item) for item in _split_top_level(inner)]


def _split_inline_map(inner):
    """The pairs of '{a: x, b: [y, z]}' (without the braces) as a dict."""
    result = {}
    for item in _split_top_level(inner):
        key, _, value = item.partition(":")
        if key.strip():
            result[_scalar(key.strip())] = _value(value)
    return result


def _value(value):
    """One value: an inline list, an inline map, or a scalar."""
    value = _strip_comment(value)
    if value.startswith("[") and value.endswith("]"):
        return _split_inline_list(value[1:-1])
    if value.startswith("{") and value.endswith("}"):
        return _split_inline_map(value[1:-1])
    return _scalar(value)


def parse_frontmatter(frontmatter_text):
    """Turn a frontmatter block into a dict (see the shapes described above)."""
    data, current_key = {}, None
    for line in frontmatter_text.split("\n"):
        if not line.strip() or line.lstrip().startswith("#"):
            continue

        # "key: value" at the start of a line
        key_match = re.match(r"^([A-Za-z0-9_\-]+):\s*(.*)$", line)
        if key_match and not line.startswith((" ", "\t")):
            current_key = key_match.group(1)
            value = _strip_comment(key_match.group(2))
            if value == "":
                data[current_key] = []  # a block list or map follows (or the value is empty)
            else:
                data[current_key] = _value(value)
            continue

        # "  - item" belonging to the last key
        item_match = re.match(r"^\s+-\s*(.*)$", line)
        if item_match and current_key is not None:
            if not isinstance(data.get(current_key), list):
                data[current_key] = []
            data[current_key].append(_scalar(item_match.group(1)))
            continue

        # "  key: value" belonging to the last key, when that key holds a map (it has no
        # list items): 'categories:' followed by '  models: model'
        entry_match = re.match(r"^\s+([^\s:#\-\"'][^:#]*?):\s*(.*)$", line)
        holder = data.get(current_key)
        if entry_match and current_key is not None and (holder == [] or isinstance(holder, dict)):
            if not isinstance(data.get(current_key), dict):
                data[current_key] = {}
            data[current_key][entry_match.group(1).strip()] = _value(entry_match.group(2))
    return data


def read_schema_config(root):
    """The wiki's settings: the frontmatter of AGENTS.md (or, in older wikis, CLAUDE.md).

    Useful keys: schema_version, mode ('solo' | 'shared' | 'personal'), link_style.
    Returns {} when neither file has a schema frontmatter.
    """
    for name in ("AGENTS.md", "CLAUDE.md"):
        path = root / name
        if not path.exists():
            continue
        frontmatter, _ = split_frontmatter(read_text(path))
        if frontmatter:
            config = parse_frontmatter(frontmatter)
            if config.get("type") == "schema" or "schema_version" in config:
                config["_file"] = name
                return config
    return {}


# =============================================================================
# Per-wiki settings
#
# A wiki may override some defaults of wiki_settings.py in its schema frontmatter, so it
# never has to edit tools/ (which an update would overwrite). All are optional:
#
#     categories: {models: model, pitch-pls: [entity, concept], summaries: none}
#     page_max_kb: 12
#     size_exempt: ["*-letter.md", "wiki/archive/*"]
#     log_ops: [release, review]
#     check_skip: [...]            (read by wiki_maintain.py)
# =============================================================================

class WikiSettings:
    """The effective settings of one wiki: defaults merged with its schema frontmatter.

    Attributes:
        category_types   {wiki/ folder: [allowed types]} — `categories:` adds folders,
                         gives a folder several types, or drops one with `none`
        dropped_folders  folders `categories:` set to `none` (no longer required)
        page_max         bytes allowed above '## History' (`page_max_kb:`)
        size_exempt      file-name globs exempt from the size check (`size_exempt:`)
        log_ops          allowed log verbs: the defaults plus `log_ops:`
        problems         settings that couldn't be read, as messages for `check`
    """

    def __init__(self, config):
        self.problems = []
        self.category_types = {folder: [kind] for folder, kind in CATEGORY_TYPES.items()}
        self.dropped_folders = set()
        categories = config.get("categories", {})
        if categories == []:
            categories = {}
        if not isinstance(categories, dict):
            self.problems.append("categories: expected a map, e.g. {models: model} "
                                 "or one 'folder: type' per indented line")
            categories = {}
        for folder, kinds in categories.items():
            folder = str(folder).strip().strip("/")
            kinds = [kinds] if isinstance(kinds, str) else list(kinds or [])
            kinds = [str(kind).strip() for kind in kinds if str(kind).strip()]
            if not kinds or kinds == ["none"]:
                self.category_types.pop(folder, None)
                self.dropped_folders.add(folder)
            else:
                self.category_types[folder] = kinds

        self.page_max = PAGE_CURRENT_MAX
        if config.get("page_max_kb") not in (None, "", []):
            try:
                self.page_max = int(float(config["page_max_kb"]) * 1024)
            except (TypeError, ValueError):
                self.problems.append(f"page_max_kb: '{config['page_max_kb']}' is not a number")

        self.size_exempt = _as_list(config.get("size_exempt"))
        self.log_ops = LOG_OPS | {op.lower() for op in _as_list(config.get("log_ops"))}

    def is_size_exempt(self, rel):
        """Does a `size_exempt:` glob match this page? Globs with a '/' match the path from
        the wiki root ('wiki/archive/*'), others the file name ('*-letter.md')."""
        name = rel.rsplit("/", 1)[-1]
        return any(fnmatch.fnmatchcase(rel if "/" in pattern else name, pattern)
                   for pattern in self.size_exempt)


def _as_list(value):
    """A setting that may be written as one value or a list, as a list of strings."""
    if value in (None, ""):
        return []
    values = [value] if isinstance(value, str) else value
    return [str(item).strip() for item in values if str(item).strip()]


# =============================================================================
# Pages
# =============================================================================

def split_history(body):
    """Split a page body into (current state, '## History' section).

    The history part is "" when the page has no '## History' heading.
    """
    match = re.search(r"(?m)^## History\s*$", body)
    if not match:
        return body, ""
    return body[:match.start()], body[match.start():]


class Page:
    """One markdown file in the wiki, read once and kept in memory.

    Attributes:
        path             absolute Path
        rel              path relative to the wiki root, e.g. 'wiki/parties/acme.md'
        slug             file name without '.md', e.g. 'acme'
        category         wiki/ sub-folder ('parties', 'entities', …), or None for wiki/x.md
        text             the whole file
        body             everything after the frontmatter
        has_frontmatter  whether a frontmatter block exists
        fm               the parsed frontmatter (a dict)
        current          the body above '## History' — what is true now
        history_section  the '## History' section, or ""
    """

    def __init__(self, root, path):
        self.path = path
        self.rel = relative(root, path)
        self.slug = path.stem
        parts = Path(self.rel).parts  # ('wiki', 'parties', 'acme.md')
        self.category = parts[1] if len(parts) > 2 else None

        self.text = read_text(path)
        frontmatter, self.body = split_frontmatter(self.text)
        self.has_frontmatter = frontmatter is not None
        self.fm = parse_frontmatter(frontmatter) if frontmatter else {}
        self.current, self.history_section = split_history(self.body)

    @property
    def sources(self):
        """The entries of `sources:` as written, always as a list (see Wiki.resolve_source)."""
        value = self.fm.get("sources", [])
        if isinstance(value, str):
            return [value] if value else []
        return value or []

    @property
    def is_frozen(self):
        """`frozen: true` — a record that must not change (a sent letter, a retired team's
        page): exempt from the size, superseded and history-length checks."""
        return str(self.fm.get("frozen", "")).lower() == "true"

    @property
    def is_public(self):
        """Personal wikis only: does `public:` say true?"""
        return str(self.fm.get("public", "")).lower() == "true"


# =============================================================================
# Links
# =============================================================================

def _blank_out_code(text):
    """Replace code blocks and `inline code` with nothing, keeping line numbers intact.

    Links written inside code are examples, not links.
    """
    lines, inside_fence = [], False
    for line in text.split("\n"):
        if FENCE_RE.match(line):
            inside_fence = not inside_fence
            lines.append("")
        elif inside_fence:
            lines.append("")
        else:
            lines.append(INLINE_CODE_RE.sub("", line))
    return "\n".join(lines)


def find_links(text):
    """Yield (kind, target, line_number) for every link in `text`, outside code.

    kind is 'wiki' for [[wikilinks]] and 'md' for [markdown](links). Web links
    (http:, mailto:, …) and same-page anchors (#heading) are skipped.
    """
    for line_number, line in enumerate(_blank_out_code(text).split("\n"), start=1):
        for match in WIKILINK_RE.finditer(line):
            target = match.group(1).strip()
            if target:
                yield "wiki", target, line_number
        for match in MDLINK_RE.finditer(line):
            target = match.group(1).strip()
            is_url = re.match(r"^[a-z][a-z0-9+.\-]*:", target, re.IGNORECASE)
            if is_url or target.startswith("#"):
                continue
            yield "md", target, line_number


def _source_candidates(entry):
    """The ways to read one `sources:` entry, longest first: as written, then with each
    trailing note in brackets removed. 'raw/x.pdf (dup: (1) is identical)' ->
    ['raw/x.pdf (dup: (1) is identical)', 'raw/x.pdf']. The last one is the entry's core."""
    candidates = [str(entry).strip()]
    while candidates[-1].endswith(")"):
        text, depth = candidates[-1], 0
        for i in range(len(text) - 1, -1, -1):  # find the bracket that opens the last note
            depth += {")": 1, "(": -1}.get(text[i], 0)
            if depth == 0:
                break
        if depth != 0 or i == 0 or not text[i - 1].isspace():
            break  # unbalanced, or part of a name like 'scan(1)'
        candidates.append(text[:i].rstrip())
    return candidates


# =============================================================================
# The wiki
# =============================================================================

class Wiki:
    """Everything the tools need to know about one wiki folder.

    Attributes:
        root         absolute Path of the wiki (the folder holding AGENTS.md); it need not
                     be a repository root — a wiki in <repo>/docs/ works the same
        config       the schema frontmatter (see read_schema_config)
        settings     WikiSettings: the defaults merged with the schema's overrides
        pages        every Page under wiki/, except wiki/assets/ and *.local.md files
        local_files  the *.local.md files under wiki/ (machine-specific, relative paths)
        by_rel       the pages keyed by their relative path
    """

    def __init__(self, root):
        self.root = Path(root).resolve()
        if not self.root.is_dir():
            die(f"wiki root not found: {self.root}")
        self.config = read_schema_config(self.root)
        self.settings = WikiSettings(self.config)

        # --- the pages ---------------------------------------------------------------
        self.pages, self.local_files = [], []
        wiki_dir = self.root / "wiki"
        if wiki_dir.is_dir():
            for path in sorted(wiki_dir.rglob("*.md")):
                if path.relative_to(wiki_dir).parts[0] == "assets":
                    continue
                if path.name.endswith(LOCAL_SUFFIX):
                    self.local_files.append(relative(self.root, path))
                    continue
                self.pages.append(Page(self.root, path))
        self.by_rel = {page.rel: page for page in self.pages}

        # --- lookup tables for resolving links -----------------------------------------
        # Obsidian resolves [[name]] by file name anywhere in the vault, and [[folder/name]]
        # by path; both case-insensitively. So we index every file (hidden ones excluded):
        #   by_name['acme']                 -> ['wiki/parties/acme.md', …]   (.md files by stem)
        #   by_name['diagram.svg']          -> ['wiki/assets/diagram.svg']   (other files by name)
        #   by_path['wiki/parties/acme']    -> 'wiki/parties/acme.md'        (with or without .md)
        self.by_name, self.by_path = {}, {}
        for path in self.root.rglob("*"):
            rel = relative(self.root, path)
            if not path.is_file() or any(part.startswith(".") for part in rel.split("/")):
                continue
            name_key = path.stem.lower() if path.suffix.lower() == ".md" else path.name.lower()
            self.by_name.setdefault(name_key, []).append(rel)
            self.by_path[rel.lower()] = rel
            if rel.lower().endswith(".md"):
                self.by_path[rel[:-3].lower()] = rel

        # Two files can share a name (raw/foo.md and wiki/summaries/foo.md). Like a reader
        # would, prefer the wiki page, then a file at the root, then anything else.
        def preference(rel):
            if rel.startswith("wiki/"):
                rank = 0
            elif "/" not in rel:
                rank = 1
            else:
                rank = 2
            return rank, len(rel)

        for candidates in self.by_name.values():
            candidates.sort(key=preference)

        # --- raw/, for resolving `sources:` entries ------------------------------------
        #   raw_files            every file under raw/ (junk files excluded), relative paths
        #   raw_by_stem['acme']  -> ['raw/acme.md', 'raw/acme.pdf']
        raw_dir = self.root / "raw"
        self.raw_files = sorted(
            relative(self.root, path) for path in raw_dir.rglob("*")
            if path.is_file() and path.name.lower() not in JUNK_FILES) if raw_dir.is_dir() else []
        self.raw_by_stem = {}
        for rel in self.raw_files:
            self.raw_by_stem.setdefault(Path(rel).stem, []).append(rel)
        self._source_cache = {}

    # -------------------------------------------------------------------------------------
    # Sources
    # -------------------------------------------------------------------------------------

    def resolve_source(self, entry):
        """What one `sources:` entry names. Returns (status, targets).

        An entry can be written three ways, each optionally followed by a note in brackets:
            acme-call-2026-10-20                     a slug: the raw file(s) with that name
            raw/2022/Vonovia/231019 Abrechnung.pdf   a path from the wiki root (or from raw/);
                                                     a folder stands for every file in it
            raw/2022/Vonovia/x.pdf (page 2 only)     the note is ignored when the path alone exists

        status   'found'    targets = the relative paths it names (raw files, or a wiki page)
                 'missing'  it looks like a slug or a path, but nothing is there
                 'text'     a description ("Chat 2026-10-11"), not a file name at all
        """
        if entry not in self._source_cache:
            self._source_cache[entry] = self._resolve_source(entry)
        return self._source_cache[entry]

    def _resolve_source(self, entry):
        candidates = _source_candidates(entry)
        for candidate in candidates:
            targets = self._source_targets(candidate)
            if targets:
                return "found", targets
        core = candidates[-1]
        looks_like_file = (core.startswith(("raw/", "wiki/")) or " " not in core
                           or re.search(r"\.[A-Za-z][A-Za-z0-9]{0,4}$", core))
        return ("missing" if looks_like_file else "text"), set()

    def _source_targets(self, candidate):
        """The files one candidate spelling of a source names (empty set: none)."""
        name = candidate.replace("\\", "/")
        while name.startswith("./"):
            name = name[2:]
        if not name:
            return set()
        if "/" not in name:  # a slug, or a bare file name in raw/
            return set(self.raw_by_stem.get(name, [])) | {
                rel for rel in self.raw_files if Path(rel).name == name}
        for base in (self.root, self.root / "raw"):
            path = base / name.lstrip("/")
            try:
                rel = relative(self.root, path.resolve())
            except (ValueError, OSError):
                continue  # outside the wiki
            if path.is_file():
                return {rel}
            if path.is_dir():
                prefix = rel.rstrip("/") + "/"
                return {raw for raw in self.raw_files if raw.startswith(prefix)} or {rel}
        return set()

    def source_keys(self, page):
        """Everything a page's `sources:` names, as comparable keys: the files it resolves
        to, and for descriptions or missing files the entry itself (its note removed)."""
        keys = set()
        for entry in page.sources:
            status, targets = self.resolve_source(entry)
            keys |= targets if status == "found" else {_source_candidates(entry)[-1]}
        return keys

    # -------------------------------------------------------------------------------------
    # Links
    # -------------------------------------------------------------------------------------

    def resolve(self, source_rel, kind, target):
        """The relative path a link points to, or None when it points nowhere (broken).

        source_rel  the file the link is written in (markdown links are relative to it)
        kind        'wiki' or 'md' (see find_links)
        target      the link target as written
        """
        target = unquote(target.split("#")[0]).strip()  # drop '#heading', decode '%20'
        if not target:
            return source_rel  # a link to a heading on the same page

        if kind == "wiki":
            wanted = target.replace("\\", "/").lstrip("/")
            if wanted.lower() in self.by_path:
                return self.by_path[wanted.lower()]
            name = wanted.split("/")[-1].lower()
            if name.endswith(".md"):
                name = name[:-3]
            candidates = self.by_name.get(name)
            return candidates[0] if candidates else None

        # A markdown link: a path relative to the file it's written in.
        base_folder = (self.root / source_rel).parent
        try:
            path = (base_folder / target).resolve()
            rel = relative(self.root, path)
        except ValueError:
            return None  # points outside the wiki
        if path.is_file():
            return rel
        if path.with_name(path.name + ".md").is_file():  # written without the .md extension
            return rel + ".md"
        return None

    def link_graph(self, extra_files=("index.md",), include_pages=True):
        """Who links to whom.

        Returns (outgoing, records):
            outgoing  {file: set of files it links to}, for every page plus `extra_files`
            records   one (source, kind, target, line_number, resolved_or_None) per link
        """
        texts = [(page.rel, page.text) for page in self.pages] if include_pages else []
        for name in extra_files:
            path = self.root / name
            if path.exists():
                texts.append((name, read_text(path)))

        outgoing, records = {}, []
        for source, text in texts:
            links_from_here = outgoing.setdefault(source, set())
            for kind, target, line_number in find_links(text):
                resolved = self.resolve(source, kind, target)
                records.append((source, kind, target, line_number, resolved))
                if resolved and resolved != source:
                    links_from_here.add(resolved)
        return outgoing, records

    # -------------------------------------------------------------------------------------
    # The log
    # -------------------------------------------------------------------------------------

    def log_files(self):
        """The monthly log files, oldest first: log/2026-09.md, log/2026-10.md, …

        log/legacy-log.md (a migrated pre-1.2.0 log) is deliberately not included.
        """
        log_dir = self.root / "log"
        if not log_dir.is_dir():
            return []
        return sorted(path for path in log_dir.glob("*.md")
                      if re.match(r"^\d{4}-\d{2}\.md$", path.name))

    def log_entries(self):
        """Yield (date, verb, line) for every log entry, oldest first."""
        for path in self.log_files():
            for line in read_text(path).split("\n"):
                match = LOG_ENTRY_RE.match(line)
                if match:
                    verb = match.group(2).rstrip("|").lower()
                    yield match.group(1), verb, line.rstrip()


# =============================================================================
# Secrets
# =============================================================================

def find_secret(line):
    """The name of the first secret pattern matching `line`, or None."""
    for name, pattern in SECRET_PATTERNS:
        if pattern.search(line):
            return name
    return None


def redact_secrets(text):
    """Replace everything that looks like a secret with [REDACTED:<kind>].

    Returns (new text, number of replacements).
    """
    total = 0
    for name, pattern in SECRET_PATTERNS:
        text, count = pattern.subn(f"[REDACTED:{name}]", text)
        total += count
    return text, total
