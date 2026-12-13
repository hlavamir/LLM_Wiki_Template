"""
`scope` — the work list behind the Lint operation (schema/lint.md).

Lint asks whether the facts across pages agree. Comparing every page with every other
page grows with the square of the wiki, so Lint is incremental: it looks only at pages
changed since the last lint, and for each one lists what it has to be compared with.

For each changed page the output has up to three lists:

    same-source   pages drawing on a source that was ingested since the last lint.
                  These state facts from the same material — read them in full and compare.
                  Pages pair when their `sources:` name the same raw file, however each
                  spells it (slug, path, path with a note). A source counts as new when its
                  summary changed since the last lint; one without a summary (a wiki that
                  keeps none, or a raw file cited directly) when the raw file arrived since
                  then (raw/ is never edited, so its modification date is its arrival), and
                  a cited wiki page when its `modified` is that recent. A source that names
                  no file at all ("Chat 2026-10-11") always counts as new.
    links-to      pages the changed page links to. Check what the linking lines claim
                  against that page's current state.
    mentioned-by  pages linking to the changed page. Check only their mentioning lines
                  (--excerpts prints those lines, so the pages needn't be opened at all).

"Since the last lint" means the date of the newest `lint` entry in log/. With no lint
yet, or with --all, every page is in scope.

Usage:  wiki.py scope [--since YYYY-MM-DD | --all] [--excerpts]
"""

import datetime as dt
from pathlib import Path

from wiki_common import Wiki


# =============================================================================
# Command-line registration
# =============================================================================

def register(subcommands):
    parser = subcommands.add_parser("scope", help="Lint scope: changed pages and their neighbours")
    when = parser.add_mutually_exclusive_group()
    when.add_argument("--since", help="YYYY-MM-DD (default: date of the last lint entry in log/)")
    when.add_argument("--all", action="store_true", help="every page (full sweep)")
    parser.add_argument("--excerpts", action="store_true",
                        help="print the lines that mention each changed page")
    parser.set_defaults(run=run_scope)


# =============================================================================
# The command
# =============================================================================

def run_scope(args):
    wiki = Wiki(args.root)
    since = None if args.all else (args.since or _date_of_last_lint(wiki))

    # Who links to whom, and on which line (for the mentioned-by excerpts).
    outgoing, records = wiki.link_graph(extra_files=())
    mentions = {}  # page -> [(page that links to it, line number), …]
    for source, _kind, _target, line_number, resolved in records:
        if resolved and resolved != source and resolved in wiki.by_rel:
            mentions.setdefault(resolved, []).append((source, line_number))

    # Which pages draw on each source: keyed by the files a `sources:` entry resolves to,
    # so a slug and a path to the same raw file pair up (Wiki.source_keys).
    keys_by_page = {page.rel: wiki.source_keys(page) for page in wiki.pages}
    pages_by_source = {}
    for rel, keys in keys_by_page.items():
        for key in keys:
            pages_by_source.setdefault(key, set()).add(rel)

    # A page has "changed" when its `modified` date is on or after `since`.
    # (A page without `modified` sorts as '9999', i.e. always in scope.)
    changed = [page for page in wiki.pages
               if since is None or str(page.fm.get("modified", "9999")) >= since]

    # Only sources ingested since the last lint are a reason to compare whole pages.
    # Older shared sources were already linted when they arrived.
    new_sources = _new_sources(wiki, changed, since, pages_by_source) if since else None

    _print_header(wiki, since, changed)

    read_in_full, spot_check = set(), set()
    for page in sorted(changed, key=lambda page: page.rel):
        same_source = set()
        for source in keys_by_page[page.rel]:
            if new_sources is None or source in new_sources:
                same_source |= pages_by_source.get(source, set())
        same_source.discard(page.rel)

        links_to = sorted(target for target in outgoing.get(page.rel, set())
                          if target in wiki.by_rel and target not in same_source
                          and target != page.rel)
        mentioned_by = sorted({source for source, _ in mentions.get(page.rel, [])
                               if source not in same_source and source not in links_to
                               and source != page.rel})

        read_in_full |= same_source | {page.rel}
        spot_check |= set(links_to) | set(mentioned_by)

        print(f"\n{_short(page.rel)}")
        if same_source:
            print(f"  same-source: {', '.join(_short(rel) for rel in sorted(same_source))}")
        if links_to:
            print(f"  links-to: {', '.join(_short(rel) for rel in links_to)}")
        if mentioned_by and args.excerpts:
            print(f"  mentioned-by {len(mentioned_by)}:")
            for source, line_number in mentions[page.rel]:
                if source in mentioned_by:
                    print(f"    {_excerpt(wiki, source, line_number)}")
        elif mentioned_by:
            print(f"  mentioned-by: {', '.join(_short(rel) for rel in mentioned_by)}")

    print(f"\n{len(read_in_full)} page(s) to read in full; "
          f"{len(spot_check - read_in_full)} more to spot-check by their linking lines")
    return 0


# =============================================================================
# Helpers
# =============================================================================

def _new_sources(wiki, changed, since, pages_by_source):
    """The source keys that arrived since `since` (see the module docstring)."""
    changed_summaries = {page.slug for page in changed if page.category == "summaries"}
    all_summaries = {page.slug for page in wiki.pages if page.category == "summaries"}
    new = set()
    for key in pages_by_source:
        path = wiki.root / key
        stem = Path(key).stem
        if stem in changed_summaries:
            new.add(key)
        elif stem in all_summaries:
            continue  # its summary exists and hasn't changed: linted when it arrived
        elif key in wiki.by_rel:  # a wiki page cited as a source
            if str(wiki.by_rel[key].fm.get("modified", "9999")) >= since:
                new.add(key)
        elif path.is_file() or path.is_dir():
            arrived = dt.date.fromtimestamp(path.stat().st_mtime).isoformat()
            if arrived >= since:
                new.add(key)
        else:
            new.add(key)  # names no file: no date to go by, so compare
    return new


def _date_of_last_lint(wiki):
    """The date of the newest `lint` log entry, or None when there has never been one."""
    lint_dates = [date for date, verb, _line in wiki.log_entries() if verb == "lint"]
    return max(lint_dates) if lint_dates else None


def _print_header(wiki, since, changed):
    if since is None:
        print(f"lint scope: ALL {len(wiki.pages)} pages (no previous lint, or --all)")
    else:
        print(f"lint scope since {since}: {len(changed)} changed page(s)")
    print("same-source: read in full and compare | links-to: check the linking lines' claims "
          "against that page | mentioned-by: check only the mentioning lines (--excerpts prints "
          "them).  Paths are under wiki/, no .md")


def _short(rel):
    """'wiki/parties/acme.md' -> 'parties/acme' — shorter output, fewer tokens."""
    if rel.startswith("wiki/") and rel.endswith(".md"):
        return rel[len("wiki/"):-len(".md")]
    return rel


def _excerpt(wiki, source, line_number, max_chars=240):
    """'parties/acme:12: <the line, trimmed>'."""
    lines = wiki.by_rel[source].text.split("\n")
    text = lines[line_number - 1].strip() if 0 < line_number <= len(lines) else ""
    if len(text) > max_chars:
        text = text[:max_chars] + "…"
    return f"{_short(source)}:{line_number}: {text}"
