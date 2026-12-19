#!/usr/bin/env python3
"""Shrink a built Quartz site so it fits GitHub Pages' 1 GB limit.

Quartz inlines the same CSS and two scripts into every page (about 12 KB each).
With about 26,000 pages that alone is roughly 300 MB. This moves every inline
<style> or <script> block that appears on most pages into one shared file under
static/, and points each page at it. Run after `quartz build`:

    python3 scripts/slim_site.py public
"""
import collections
import hashlib
import pathlib
import re
import sys

BLOCK = re.compile(r"<style[^>]*>.*?</style>|<script(?![^>]*\bsrc=)[^>]*>.*?</script>", re.S)
PREFIX = re.compile(r'src="((?:\.\./)*|\./)prescript\.js"')
MIN_SIZE = 400  # bytes; smaller blocks are not worth a request


def main(root):
    root = pathlib.Path(root)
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
