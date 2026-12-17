#!/usr/bin/env python3
"""Links, on this computer. No Qt here.

- backlinks_in_context: each note that links here, with the line that does it (you see why, not just who).
- complete: titles for the [[ you're typing, best first.

Run: python simplebrain_links.py   (selftest)
"""
import os
import re

import simplebrain_core as core

GENERATED = re.compile(r"^(Today|Inbox|Calendar)(\s*\(.*\))?\.md$|" + re.escape(core.ANSWERS_SUFFIX) + r"\.md$")
_CACHE = {}  # path -> ((mtime_ns, size), text)


def _text(name, vault):
    path = os.path.join(vault, name)
    try:
        st = os.stat(path)
    except OSError:
        return ""
    key = (st.st_mtime_ns, st.st_size)
    hit = _CACHE.get(path)
    if hit and hit[0] == key:
        return hit[1]
    text = core.read_note(name, vault)
    _CACHE[path] = (key, text)
    return text


def notes(vault):
    return [n for n in core.list_user_notes(vault) if not GENERATED.search(n)]


def backlinks_in_context(filename, vault=None):
    """[(note, line)] for every line elsewhere that links to this note."""
    vault = vault or core.VAULT
    title = core.note_title(filename).lower()
    out = []
    for n in notes(vault):
        if n == filename:
            continue
        for line in _text(n, vault).splitlines():
            if any(l.strip().lower() == title for l in core.parse_links(line)):
                out.append((n, line.strip()))
    return out


def complete(prefix, titles, n=8):
    """Titles for '[[prefix': starts-with first, then word starts, then anywhere; shortest first within each."""
    p = prefix.strip().lower()
    if not p:
        return sorted(titles, key=str.lower)[:n]
    rank = []
    for t in titles:
        tl = t.lower()
        if tl.startswith(p):
            r = 0
        elif any(w.startswith(p) for w in re.split(r"[\s\-_]+", tl)):
            r = 1
        elif p in tl:
            r = 2
        else:
            continue
        rank.append((r, len(t), t))
    return [t for _, _, t in sorted(rank)[:n]]


OPEN_LINK = re.compile(r"\[\[([^\[\]]*)$")


def typing_link(before_cursor):
    """The text after an unclosed '[[' just before the cursor, or None."""
    m = OPEN_LINK.search(before_cursor)
    return m.group(1) if m else None


def selftest():
    import shutil
    import tempfile
    v = tempfile.mkdtemp()
    try:
        core.ensure_vault(v)
        core.write_note("Walker Supply.md", "# Walker Supply\nOperator company with Dad. Warehouses downtown, permit "
                        "number, bond and letter of credit.\n", v)
        core.write_note("Bond.md", "# Bond\nThe city wants financial assurance: a bond or letter of credit for the "
                        "permit. The bank's letter of credit, signed online.\n", v)
        core.write_note("Dad.md", "# Dad\nevery:: 1 week\nTalked about [[Walker Supply]] leases today.\n", v)
        core.write_note("Week.md", "# Week\nCall the attorney about walker supply and the assignment.\n"
                        "Already linked: [[Walker Supply]] and also Walker Supply here.\n", v)
        core.write_note("Python.md", "# Python\nStudy Group exam prep: lists, loops, functions. Edube course modules.\n", v)
        core.write_note("Study Group Exam.md", "# Study Group Exam\nPython Institute exam December 19; lists, functions, modules.\n", v)
        core.write_note("Today.md", "# Today\nWalker Supply call\n", v)  # generated: never a source
        assert backlinks_in_context("Walker Supply.md", v) == [
            ("Dad.md", "Talked about [[Walker Supply]] leases today."),
            ("Week.md", "Already linked: [[Walker Supply]] and also Walker Supply here.")]
        titles = ["Walker Supply", "Python", "Study Group Exam", "Bond", "Python Notes"]
        assert complete("py", titles) == ["Python", "Python Notes"] and complete("exam", titles) == ["Study Group Exam"]
        assert complete("upp", titles) == ["Walker Supply"]
        assert typing_link("see [[Vig") == "Vig" and typing_link("see [[done]] x") is None and typing_link("[[") == ""
    finally:
        shutil.rmtree(v, ignore_errors=True)
    print("links selftest OK")


if __name__ == "__main__":
    selftest()
