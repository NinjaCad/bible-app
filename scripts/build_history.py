#!/usr/bin/env python3
"""Generate the History creeds, confessions and catechisms from Creeds.json, and the History folder notes.

Only texts whose English wording is public domain are used. Creeds.json labels every file it does not list
as copyrighted "Public Domain", but some of its English texts are modern translations, so these are left
out (their History notes are Claude summaries instead):

    heidelberg_catechism        Canadian Reformed (Book of Praise) translation
    belgic_confession_of_faith  Christian Reformed Church 1985 translation
    second_helvetic_confession  Arthur Cochrane's 1966 translation
    council_of_orange           modern translation (John Leith's)
    first_confession_of_basel   modern translation (Arthur Cochrane's)
    ignatius_creed              Cyril Richardson's 1953 translation
    apostles_creed              its text is the 1988 ecumenical (ELLC) version; the 1662 Book of
                                Common Prayer text below is used instead

Block IDs: confession sections ^c<chapter>-<section>, articles ^a<n>, catechism answers ^q<n>.
Scripture proofs link to KJV verses. Hand-written notes (councils, doctrines, heresies, people,
denominations, summaries of the texts above) are not generated: they carry `source: Claude summary`.
The folder notes (History/Creeds/Creeds.md and so on) list every note in their folder.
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

APOSTLES_CREED_BCP = """I believe in God the Father Almighty, Maker of heaven and earth:

And in Jesus Christ his only Son our Lord, Who was conceived by the Holy Ghost, Born of the Virgin Mary, \
Suffered under Pontius Pilate, Was crucified, dead, and buried: He descended into hell; The third day he \
rose again from the dead, He ascended into heaven, And sitteth on the right hand of God the Father \
Almighty; From thence he shall come to judge the quick and the dead.

I believe in the Holy Ghost; The holy Catholick Church; The Communion of Saints; The Forgiveness of sins; \
The Resurrection of the body, And the life everlasting. Amen."""

PD = "public domain; via Creeds.json"

# key, folder, note name, description, source, related links
DOCS = [
    ("apostles_creed", "Creeds", "Apostles' Creed",
     "The baptismal creed of the Western church, in its traditional English form.",
     "Book of Common Prayer (1662) text, public domain", ["Nicene Creed", "Trinity", "Resurrection"]),
    ("irenaeus_rule_of_faith", "Creeds", "Irenaeus' Rule of Faith",
     "Irenaeus' summary of the faith held by the churches, about 180.",
     "Irenaeus, Against Heresies 1.10.1, Ante-Nicene Fathers vol. 1 (1885), " + PD,
     ["Irenaeus", "Gnosticism", "Apostles' Creed"]),
    ("tertullians_rule_of_faith", "Creeds", "Tertullian's Rule of Faith",
     "Tertullian's rule of faith, about 200.",
     "Tertullian, Prescription against Heretics 13, Ante-Nicene Fathers vol. 3 (1885), " + PD,
     ["Tertullian", "Trinity"]),
    ("gregorys_declaration_of_faith", "Creeds", "Gregory Thaumaturgus' Declaration of Faith",
     "Gregory the Wonderworker's confession of the Trinity, about 265.",
     "Ante-Nicene Fathers vol. 6 (1886), " + PD, ["Trinity", "Origen"]),
    ("nicene_creed", "Creeds", "Nicene Creed",
     "The creed of Nicaea (325) as completed at Constantinople (381).",
     "English text (Western form, with the filioque) as collected in Creeds.json from onthewing.org; "
     "public domain", ["First Council of Nicaea", "First Council of Constantinople", "Arianism", "Athanasius",
                       "Trinity", "Incarnation"]),
    ("chalcedonian_definition", "Creeds", "Chalcedonian Definition",
     "The Council of Chalcedon's definition of the two natures of Christ (451).",
     "Philip Schaff, The Creeds of Christendom, vol. 2 (1877), " + PD,
     ["Council of Chalcedon", "Incarnation", "Nestorianism", "Eutychianism"]),
    ("athanasian_creed", "Creeds", "Athanasian Creed",
     "The Latin creed Quicunque vult on the Trinity and the Incarnation.",
     "Traditional English text (Book of Common Prayer), " + PD, ["Trinity", "Incarnation", "Athanasius"]),

    ("waldensian_confession", "Confessions", "Waldensian Confession",
     "Fourteen articles of the Waldensians; traditionally dated 1120, probably much later.",
     "English translation as collected in Creeds.json, which marks it public domain", ["Waldensians", "Peter Waldo"]),
    ("zwinglis_67_articles", "Confessions", "Zwingli's Sixty-Seven Articles",
     "The theses Zwingli defended at Zurich's first disputation, 1523.",
     "English translation as collected in Creeds.json, which marks it public domain", ["Ulrich Zwingli", "Reformed Churches"]),
    ("ten_theses_of_berne", "Confessions", "Ten Theses of Berne",
     "The ten theses of the Bern disputation, 1528.",
     "Philip Schaff, History of the Christian Church, vol. 8 (1892), " + PD,
     ["Ulrich Zwingli", "Reformed Churches"]),
    ("tetrapolitan_confession", "Confessions", "Tetrapolitan Confession",
     "The confession of Strasbourg, Constance, Memmingen and Lindau at the Diet of Augsburg, 1530.",
     "English translation as collected in Creeds.json, which marks it public domain", ["Martin Bucer", "Augsburg Confession"]),
    ("zwinglis_fidei_ratio", "Confessions", "Zwingli's Fidei Ratio",
     "Zwingli's account of his faith sent to Emperor Charles V, 1530.",
     "Translated by Thomas Cotsforde (1555), " + PD, ["Ulrich Zwingli", "Lord's Supper"]),
    ("first_helvetic_confession", "Confessions", "First Helvetic Confession",
     "The first common confession of the Swiss Reformed cities, 1536 (in a 1537 English translation).",
     "Translated by George Wishart (1537?), original spelling, " + PD,
     ["Heinrich Bullinger", "Second Helvetic Confession", "Reformed Churches"]),
    ("consensus_tigurinus", "Confessions", "Consensus Tigurinus",
     "Calvin and Bullinger's agreement on the Lord's Supper, 1549.",
     "English translation as collected in Creeds.json, which marks it public domain", ["John Calvin", "Heinrich Bullinger", "Lord's Supper"]),
    ("french_confession_of_faith", "Confessions", "French Confession of Faith",
     "The Gallican Confession of the French Reformed churches, 1559.",
     "Translated by Emily O. Butler for Schaff's Creeds of Christendom (1877), " + PD,
     ["John Calvin", "Huguenots", "Reformed Churches"]),
    ("scots_confession", "Confessions", "Scots Confession",
     "The confession of the Scottish Reformation, written by John Knox and five others, 1560.",
     "English translation as collected in Creeds.json, which marks it public domain", ["John Knox", "Presbyterianism"]),
    ("canons_of_dort", "Confessions", "Canons of Dort",
     "The Synod of Dort's answer to the Remonstrants on the five points in dispute, 1619.",
     "English translation as collected in Creeds.json, which marks it public domain",
     ["Synod of Dort", "Arminianism", "Five Points of Calvinism", "Election"]),
    ("westminster_confession_of_faith", "Confessions", "Westminster Confession of Faith",
     "The Westminster Assembly's confession, 1646/1647, standard of Presbyterian churches.",
     "Westminster Assembly, 1646/1647 text with Scripture proofs, " + PD,
     ["Westminster Assembly", "Westminster Shorter Catechism", "Westminster Larger Catechism",
      "Presbyterianism", "1689 London Baptist Confession"]),
    ("london_baptist_1689", "Confessions", "1689 London Baptist Confession",
     "The Second London Baptist Confession (1677, reissued 1689), a Baptist revision of Westminster.",
     "Second London Baptist Confession (1677, reissued 1689), " + PD,
     ["Reformed Baptists", "Westminster Confession of Faith", "Savoy Declaration", "Baptist Catechism"]),
    ("abstract_of_principles", "Confessions", "Abstract of Principles",
     "The confession of the Southern Baptist Theological Seminary, 1858.",
     "Abstract of Principles (1858), " + PD, ["Baptists", "1689 London Baptist Confession"]),

    ("westminster_shorter_catechism", "Catechisms", "Westminster Shorter Catechism",
     "The Westminster Assembly's 107 questions for the instruction of children, 1647.",
     "Westminster Assembly, 1647 text with Scripture proofs, " + PD,
     ["Westminster Assembly", "Westminster Confession of Faith", "Westminster Larger Catechism"]),
    ("westminster_larger_catechism", "Catechisms", "Westminster Larger Catechism",
     "The Westminster Assembly's 196 questions for preaching and teaching, 1647.",
     "Westminster Assembly, 1647 text with Scripture proofs, " + PD,
     ["Westminster Assembly", "Westminster Confession of Faith", "Westminster Shorter Catechism"]),
    ("exposition_of_the_assemblies_catechism", "Catechisms", "Flavel's Exposition of the Shorter Catechism",
     "John Flavel's question-by-question exposition of the Shorter Catechism, 1688.",
     "John Flavel, An Exposition of the Assemblies Catechism (1688), " + PD,
     ["John Flavel", "Westminster Shorter Catechism"]),
    ("1695_baptist_catechism", "Catechisms", "Baptist Catechism",
     "The Particular Baptists' adaptation of the Shorter Catechism, 1695, often called Keach's Catechism.",
     "A Brief Instruction in the Principles of Christian Religion (1695), " + PD,
     ["Benjamin Keach", "1689 London Baptist Confession", "Keach's Catechism", "Westminster Shorter Catechism"]),
    ("matthew_henrys_scripture_catechism", "Catechisms", "Matthew Henry's Scripture Catechism",
     "Matthew Henry's Shorter Catechism, each answer broken into questions answered from Scripture, 1703.",
     "Matthew Henry, A Scripture-Catechism, in the Method of the Assemblies (1703), " + PD,
     ["Matthew Henry", "Westminster Shorter Catechism"]),
    ("shorter_catechism_explained", "Catechisms", "Fisher's Catechism",
     "Ebenezer Erskine and James Fisher's exposition of the Shorter Catechism (1753; 1765 edition).",
     "The Assembly's Shorter Catechism Explained (1765 edition), " + PD,
     ["Westminster Shorter Catechism"]),
    ("keachs_catechism", "Catechisms", "Keach's Catechism",
     "A later revised form of the 1695 Baptist Catechism (1794 edition).",
     "Keach's Catechism (1794 edition), " + PD, ["Baptist Catechism", "Benjamin Keach"]),
    ("catechism_for_young_children", "Catechisms", "Catechism for Young Children",
     "Joseph Engles' first catechism for children, 1840.",
     "Joseph P. Engles, Catechism for Young Children (1840), " + PD, ["Westminster Shorter Catechism"]),
    ("puritan_catechism", "Catechisms", "Spurgeon's Puritan Catechism",
     "Charles Spurgeon's compilation from the Westminster and Baptist catechisms, 1855.",
     "C. H. Spurgeon, A Puritan Catechism (1855), " + PD,
     ["Charles Spurgeon", "Baptist Catechism", "Westminster Shorter Catechism"]),
]

FOLDER_TAGS = {"Creeds": "history/creed", "Confessions": "history/confession", "Catechisms": "history/catechism"}


def era(year):
    if year is None:
        return None
    if year < 590:
        return "early-church"
    if year < 1517:
        return "medieval"
    if year < 1648:
        return "reformation"
    if year < 1800:
        return "post-reformation"
    return "modern"


def year_of(meta, key):
    fixed = {"apostles_creed": None, "london_baptist_1689": 1689, "tertullians_rule_of_faith": 200}
    if key in fixed:
        return fixed[key]
    y = str(meta.get("Year", ""))
    return int(y) if y.isdigit() else None


def proof_links(refs):
    out = []
    for r in refs:
        ref = parse_dotted_range(r, OSIS_EXTRA)
        out.append(ref.link(abbr=True) if ref else r)
    return ", ".join(out)


def proofs_md(item):
    proofs = sorted(item.get("Proofs") or [], key=lambda p: p["Id"])
    return [f"- [{p['Id']}] {proof_links(p['References'])}" for p in proofs]


def block_id(s):
    return re.sub(r"[^A-Za-z0-9-]", "", str(s))


def article_heading(n, title):
    title = (title or "").strip()
    if not title:
        return f"Article {n}"
    if re.match(r"^([IVXLC]+\.|\d|Article|Thesis|Canon)", title):
        return title
    return f"{n}. {title}"


# Source corrections: Creeds.json numbers the Canons of Dort's fifth head of doctrine "4"
CHAPTER_FIX = {"canons_of_dort": {"4": "5"}}
# ... and mistitles three chapters of the 1689 Confession (titles here are the 1689 text's own)
TITLE_FIX = {"london_baptist_1689": {"20": "Of the Gospel, and of the Extent of the Grace Thereof",
                                     "21": "Of Christian Liberty and Liberty of Conscience",
                                     "25": "Of Marriage"}}


def body_for(key, data):
    body = []
    for ch in data if isinstance(data, list) else []:
        if "Chapter" in ch and ch["Chapter"] in CHAPTER_FIX.get(key, {}):
            ch["Chapter"] = CHAPTER_FIX[key][ch["Chapter"]]
        if "Chapter" in ch and str(ch["Chapter"]) in TITLE_FIX.get(key, {}):
            ch["Title"] = TITLE_FIX[key][str(ch["Chapter"])]
    if key == "apostles_creed":
        return [APOSTLES_CREED_BCP]
    if isinstance(data, dict):  # creed
        return ["\n\n".join(p.strip() for p in data["Content"].split("\n\n"))]
    first = data[0]
    if "Sections" in first:  # confession: chapters and sections
        body.append("**Chapters:** " + " · ".join(f"[[#Chapter {c['Chapter']}. {c['Title']}|{c['Chapter']}]]"
                                                  for c in data))
        for ch in data:
            n, title = ch["Chapter"], ch["Title"]
            body.append(f"\n## Chapter {n}. {title}\n")
            for i, sec in enumerate(ch["Sections"], 1):
                sn = sec.get("Section", str(i))
                text = sec.get("ContentWithProofs") or sec["Content"]
                body.append(f"**{sn}.** {text.strip()} ^c{block_id(n)}-{block_id(sn)}\n")
                p = proofs_md(sec)
                if p:
                    body += p + [""]
    elif "Article" in first:  # articles
        for art in data:
            n = art["Article"]
            body.append(f"\n## {article_heading(n, art.get('Title'))}\n")
            text = (art.get("ContentWithProofs") or art["Content"]).strip()
            body.append(f"{text} ^a{block_id(n)}\n")
            p = proofs_md(art)
            if p:
                body += p + [""]
    else:  # catechism
        for q in data:
            n = q["Number"]
            body.append(f"\n### {n}. {q['Question'].strip()}\n")
            text = (q.get("AnswerWithProofs") or q["Answer"]).strip()
            body.append(f"{text} ^q{block_id(n)}\n")
            p = proofs_md(q)
            if p:
                body += p + [""]
            for sq in q.get("SubQuestions") or []:
                body.append(f"- **{sq['Number']}.** {sq['Question'].strip()} — {sq['Answer'].strip()}")
            if q.get("SubQuestions"):
                body.append("")
    return body


def build(key, folder, name, description, source, links):
    d = json.load(open(SRC / f"{key}.json", encoding="utf-8"))
    meta, data = d["Metadata"], d["Data"]
    year = year_of(meta, key)
    body = body_for(key, data)
    if links:
        body.append("\n## Related\n\n" + " · ".join(f"[[{x}]]" for x in links))
    tags = [FOLDER_TAGS[folder]] + ([f"history/era/{era(year)}"] if era(year) else ["history/era/early-church"])
    aliases = [a for a in (meta.get("AlternativeTitles") or []) if a != name and len(a) < 80][:3]
    if meta.get("Title") and meta["Title"] != name:
        aliases = [meta["Title"]] + aliases
    props = OrderedDict([
        ("aliases", aliases or None),
        ("tags", tags),
        ("description", description),
        ("year", year),
        ("place", meta.get("Location") or None),
        ("original_language", meta.get("OriginalLanguage") or None),
        ("authors", meta.get("Authors")[:6] if meta.get("Authors") else None),
        ("source", source),
    ])
    bv.write(HIST / folder / f"{name}.md", props, "\n".join(body))


# ---------------------------------------------------------------- folder notes

FOLDERS = OrderedDict([
    ("Creeds", ("history/creed", "The ecumenical creeds and early rules of faith.")),
    ("Councils", ("history/council", "Church councils and assemblies, from Jerusalem to Vatican II.")),
    ("Confessions", ("history/confession", "Confessions of faith, mainly of the Reformation churches. "
                                           "Full public-domain texts where available, summaries otherwise.")),
    ("Catechisms", ("history/catechism", "Catechisms: the faith taught by question and answer.")),
    ("Doctrines", ("history/doctrine", "Christian doctrines, each with its main Scripture passages and "
                                       "how the creeds and confessions state it.")),
    ("Heresies", ("history/heresy", "Teachings the church judged false, and how it answered them.")),
    ("People", ("history/person", "Theologians, pastors and reformers, from the apostolic fathers on.")),
    ("Denominations", ("history/denomination", "Churches and traditions: where they came from and what "
                                               "they confess.")),
])

ERAS = [("early-church", "Early church (to 590)"), ("medieval", "Medieval (590–1517)"),
        ("reformation", "Reformation (1517–1648)"), ("post-reformation", "Post-Reformation (1648–1800)"),
        ("modern", "Modern (from 1800)")]


def frontmatter(path):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    out = {"tags": []}
    if not m:
        return out
    key = None
    for line in m.group(1).split("\n"):
        if line.startswith("  - ") and key:
            out.setdefault(key, [])
            if isinstance(out[key], list):
                out[key].append(line[4:].strip().strip('"'))
        elif ":" in line:
            key, _, val = line.partition(":")
            key, val = key.strip(), val.strip().strip('"')
            out[key] = val if val else []
    return out


def write_folder_notes():
    for folder, (tag, about) in FOLDERS.items():
        d = HIST / folder
        if not d.is_dir():
            continue
        notes = []
        for p in sorted(d.glob("*.md")):
            if p.stem == folder:
                continue
            fm = frontmatter(p)
            m = None
            for key in ("year", "born", "died"):
                m = m or re.search(r"-?\d+", str(fm.get(key) or ""))
            notes.append((int(m.group(0)) if m else None, p.stem, fm))
        lines = [about]
        if folder in ("Doctrines", "Denominations"):
            lines.append("")
            for _, name, fm in sorted(notes, key=lambda n: n[1].lower()):
                desc = fm.get("description")
                lines.append(f"- [[{name}]]" + (f" — {desc}" if desc else ""))
        else:
            for era_key, era_title in ERAS:
                group = [n for n in notes if f"history/era/{era_key}" in fm_tags(n[2])]
                if not group:
                    continue
                lines.append(f"\n## {era_title}\n")
                for year, name, fm in sorted(group, key=lambda n: (n[0] if n[0] is not None else -10**6, n[1])):
                    when = f" ({fm_when(fm)})" if fm_when(fm) else ""
                    desc = fm.get("description")
                    lines.append(f"- [[{name}]]{when}" + (f" — {desc}" if desc else ""))
        props = OrderedDict([("tags", ["history/index"]), ("source", "Claude summary")])
        bv.write(d / f"{folder}.md", props, "\n".join(lines))


def fm_tags(fm):
    t = fm.get("tags")
    return t if isinstance(t, list) else []


def fm_when(fm):
    born, died = fm.get("born"), fm.get("died")
    if born in (None, "", "unknown") and died:
        return f"d. {died}"
    if born or died:
        return f"{born or '?'}–{died or '?'}"
    return fm.get("year") or ""


def main():
    bv.load_versification()
    for doc in DOCS:
        build(*doc)
        print("wrote", doc[2], file=sys.stderr)
    write_folder_notes()


if __name__ == "__main__":
    main()
