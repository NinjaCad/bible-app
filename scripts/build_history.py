#!/usr/bin/env python3
"""Generate History/Creeds and History/Confessions notes from Creeds.json (public-domain texts).

Each confession section gets a block ID ^c<chapter>-<section>, and Scripture proofs link to KJV verses.
Hand-written notes (doctrines, heresies, people, denominations) are not generated: they are edited
directly and carry `source: Claude summary`.
"""
import json
import re
import sys
from collections import OrderedDict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from books import BY_OSIS, BY_NAME  # noqa: E402
from refs import parse_dotted_range  # noqa: E402
import build_vault as bv  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / ".cache" / "sources" / "creeds"
HIST = ROOT / "History"

OSIS_EXTRA = dict(BY_OSIS)
OSIS_EXTRA.update({"Ps": BY_NAME["Psalms"], "Psa": BY_NAME["Psalms"], "Song": BY_NAME["Song of Solomon"],
                   "Phlm": BY_NAME["Philemon"], "Jas": BY_NAME["James"]})

DOCS = {
    "nicene_creed": dict(folder="Creeds", name="Nicene Creed", era="early-church", tag="history/creed",
                         source="English text (Western form, with the filioque) as collected in Creeds.json from "
                                "onthewing.org; public domain",
                         links=["[[Arianism]]", "[[Athanasius]]", "[[Trinity]]", "[[Incarnation]]"]),
    "chalcedonian_definition": dict(folder="Creeds", name="Chalcedonian Definition", era="early-church",
                                    tag="history/creed",
                                    source="Philip Schaff, The Creeds of Christendom, vol. 2 (1877), public domain; "
                                           "via Creeds.json",
                                    links=["[[Incarnation]]", "[[Nicene Creed]]"]),
    "athanasian_creed": dict(folder="Creeds", name="Athanasian Creed", era="early-church", tag="history/creed",
                             source="Traditional English text (Book of Common Prayer), public domain; via Creeds.json",
                             links=["[[Trinity]]", "[[Incarnation]]", "[[Athanasius]]"]),
    "westminster_confession_of_faith": dict(folder="Confessions", name="Westminster Confession of Faith",
                                            era="reformation", tag="history/confession",
                                            source="Westminster Assembly, 1646/1647 text with Scripture proofs, public "
                                                   "domain; via Creeds.json",
                                            links=["[[Presbyterianism]]", "[[1689 London Baptist Confession]]"]),
    "london_baptist_1689": dict(folder="Confessions", name="1689 London Baptist Confession",
                                era="post-reformation", tag="history/confession",
                                source="Second London Baptist Confession (1677, reissued 1689), public domain; "
                                       "via Creeds.json",
                                links=["[[Reformed Baptists]]", "[[Westminster Confession of Faith]]"]),
}


def proof_links(refs):
    out = []
    for r in refs:
        ref = parse_dotted_range(r, OSIS_EXTRA)
        if ref is None:
            out.append(r)
            continue
        out.append(ref.link(abbr=True))
    return ", ".join(out)


def build(key, cfg):
    d = json.load(open(SRC / f"{key}.json", encoding="utf-8"))
    meta, data = d["Metadata"], d["Data"]
    body = []
    if isinstance(data, dict):
        body.append("\n\n".join(p.strip() for p in data["Content"].split("\n\n")))
    else:
        toc = []
        for ch in data:
            n, title = ch["Chapter"], ch["Title"]
            toc.append(f"[[#Chapter {n}. {title}|{n}]]")
        body.append("**Chapters:** " + " · ".join(toc))
        for ch in data:
            n, title = ch["Chapter"], ch["Title"]
            body.append(f"\n## Chapter {n}. {title}\n")
            for i, sec in enumerate(ch["Sections"], 1):
                sn = sec.get("Section", str(i))
                text = sec.get("ContentWithProofs") or sec["Content"]
                body.append(f"**{sn}.** {text.strip()} ^c{n}-{sn}\n")
                proofs = sorted(sec.get("Proofs", []), key=lambda p: p["Id"])
                if proofs:
                    for p in proofs:
                        body.append(f"- [{p['Id']}] {proof_links(p['References'])}")
                    body.append("")
    if cfg.get("links"):
        body.append("\n## Related\n\n" + " · ".join(cfg["links"]))
    props = OrderedDict([
        ("aliases", meta.get("AlternativeTitles")[:3] if meta.get("AlternativeTitles") else None),
        ("tags", [cfg["tag"], f"history/era/{cfg['era']}"]),
        ("year", int(meta["Year"]) if str(meta.get("Year", "")).isdigit() else None),
        ("place", meta.get("Location")),
        ("original_language", meta.get("OriginalLanguage")),
        ("authors", meta.get("Authors")[:6] if meta.get("Authors") else None),
        ("source", cfg["source"]),
    ])
    bv.write(HIST / cfg["folder"] / f"{cfg['name']}.md", props, "\n".join(body))


def main():
    bv.load_versification()
    for k, cfg in DOCS.items():
        build(k, cfg)
        print("wrote", cfg["name"], file=sys.stderr)


if __name__ == "__main__":
    main()
