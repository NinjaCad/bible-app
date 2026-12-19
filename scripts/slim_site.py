#!/usr/bin/env python3
"""Shrink a built Quartz site so it fits GitHub Pages' 1 GB limit.

1. Quartz inlines the same CSS and two scripts into every page (about 12 KB each).
   With about 26,000 pages that alone is roughly 300 MB. Every inline <style> or
   <script> block that appears on most pages moves into one shared file under
   static/, and each page points at it.
2. Every page load downloads static/contentIndex.json (the explorer and search
   both read it), and search indexes all of its text. Full text it is 64 MB, which
   made the site slow. It keeps: KJV chapters' verse text, History in full, the
   first line of lexicon entries, the start of people and places; original-language
   and study-note pages are found by title only. Links (used only by the graph)
   are dropped.

Run after `quartz build`:

    python3 scripts/slim_site.py public
"""
import collections
import hashlib
import json
import pathlib
import re
import sys

BLOCK = re.compile(r"<style[^>]*>.*?</style>|<script(?![^>]*\bsrc=)[^>]*>.*?</script>", re.S)
PREFIX = re.compile(r'src="((?:\.\./)*|\./)prescript\.js"')
MIN_SIZE = 400  # bytes; smaller blocks are not worth a request


VERSE_LINE = re.compile(r"^(\d+|Title) ")


def index_text(slug, text):
    parts = slug.split("/")
    if parts[0] != "Bible":
        return text
    if parts[1] == "KJV" and len(parts) == 4 and parts[2] != parts[3]:
        return "\n".join(line for line in text.split("\n") if VERSE_LINE.match(line))
    if parts[1] == "Lexicon":
        return text.split("\n", 1)[0]
    if parts[1] == "People-and-Places":
        return text[:300]
    if parts[1] in ("Original", "Study-Notes"):
        return ""
    return text


def slim_index(root):
    path = root / "static" / "contentIndex.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    before = path.stat().st_size
    for slug, entry in data.items():
        entry.pop("links", None)
        entry["content"] = index_text(slug, entry.get("content", ""))
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"contentIndex.json {before / 1e6:.0f} MB -> {path.stat().st_size / 1e6:.1f} MB")


def main(root):
    root = pathlib.Path(root)
    slim_index(root)
    pages = sorted(root.rglob("*.html"))
    counts = collections.Counter()
    for p in pages[:: max(1, len(pages) // 500)]:
        for m in BLOCK.finditer(p.read_text(encoding="utf-8")):
            if len(m.group(0)) >= MIN_SIZE:
                counts[m.group(0)] += 1
    sampled = len(pages[:: max(1, len(pages) // 500)])
    shared = {}
    for block, n in counts.items():
        if n < sampled * 0.5:
            continue
        h = hashlib.sha1(block.encode()).hexdigest()[:10]
        if block.startswith("<style"):
            name = f"static/shared-{h}.css"
            body = re.sub(r"^<style[^>]*>|</style>$", "", block)
            tag = '<link href="{p}%s" rel="stylesheet" type="text/css" spa-preserve/>' % name
        else:
            attrs = re.match(r"<script([^>]*)>", block).group(1)
            name = f"static/shared-{h}.js"
            body = re.sub(r"^<script[^>]*>|</script>$", "", block)
            tag = "<script%s src=\"{p}%s\"></script>" % (attrs, name)
        (root / name).write_text(body, encoding="utf-8")
        shared[block] = tag
    before = after = 0
    for p in pages:
        s = p.read_text(encoding="utf-8")
        m = PREFIX.search(s)
        if not m:
            continue
        before += len(s.encode())
        for block, tag in shared.items():
            s = s.replace(block, tag.replace("{p}", m.group(1)))
        after += len(s.encode())
        p.write_text(s, encoding="utf-8")
    print(f"{len(shared)} shared blocks; pages {before / 1e6:.0f} MB -> {after / 1e6:.0f} MB")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "public")
