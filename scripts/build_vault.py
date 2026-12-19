#!/usr/bin/env python3
"""Generate the Bible/ notes of the vault from the sources in .cache/sources/.

    scripts/fetch_sources.sh                 # once
    python3 scripts/build_vault.py "Psalms 1" "John 1"
    python3 scripts/build_vault.py --book John
    python3 scripts/build_vault.py --all

For each chapter it writes the KJV chapter, the original-language chapter, both study notes,
and every lexicon entry and person/place note those chapters link to; then the book pages
and Bible/Bible.md. Generated notes are overwritten on every run: edit the generator, not
the notes. Conventions are documented in CLAUDE.md.
"""
import argparse
import html
import json
import os
import re
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET
from collections import defaultdict, OrderedDict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from books import BOOKS, BY_NAME, BY_OSIS, BY_STEP, BY_USFM, GROUP_SLUG  # noqa: E402
from refs import (Ref, kjv_note, original_note, study_note, lex_id, parse_dotted,  # noqa: E402
                  parse_dotted_range, parse_sword)

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / ".cache" / "sources"
BIBLE = ROOT / "Bible"
LOG = []  # build report lines


def log(msg):
    LOG.append(msg)


# ----------------------------------------------------------------------------- utilities

def yaml_str(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    s = str(v)
    if s == "" or re.search(r"[:#\[\]{},&*!|>'\"%@`]|^[-?\s]|\s$", s) or s.lower() in ("yes", "no", "true", "false", "null"):
        return json.dumps(s, ensure_ascii=False)
    return s


def frontmatter(props):
    out = ["---"]
    for k, v in props.items():
        if v is None or v == [] or v == "":
            continue
        if isinstance(v, list):
            out.append(f"{k}:")
            out.extend(f"  - {yaml_str(x)}" for x in v)
        else:
            out.append(f"{k}: {yaml_str(v)}")
    out.append("---")
    return "\n".join(out) + "\n"


def write(path, props, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = frontmatter(props) + "\n" + body.strip() + "\n"
    path.write_text(text, encoding="utf-8")


def wl(target, text=None):
    return f"[[{target}|{text}]]" if text and text != target else f"[[{target}]]"


def fetch(url, dest):
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(url, timeout=60) as r:
            dest.write_bytes(r.read())
    return dest


def step_file(prefix, book):
    """The STEPBible TAHOT/TAGNT file that holds this book."""
    ranges = {"TAHOT": [("Gen", "Deu"), ("Jos", "Est"), ("Job", "Sng"), ("Isa", "Mal")],
              "TAGNT": [("Mat", "Jhn"), ("Act", "Rev")]}
    for a, b in ranges[prefix]:
        if BY_STEP[a].idx <= book.idx <= BY_STEP[b].idx:
            hits = list((SRC / "step").glob(f"{prefix} {a}-{b} *.txt"))
            return hits[0]
    raise KeyError(book)


# ----------------------------------------------------------------------------- versification

def load_versification():
    data = json.load(open(SRC / "scrollmapper" / "KJV.json", encoding="utf-8"))
    for book, jb in zip(BOOKS, data["books"]):
        book.chapters = len(jb["chapters"])
        book.verses = {c["chapter"]: len(c["verses"]) for c in jb["chapters"]}


def prev_next_chapter(book, ch):
    if ch > 1:
        prev = (book, ch - 1)
    elif book.idx > 0:
        pb = BOOKS[book.idx - 1]
        prev = (pb, pb.chapters)
    else:
        prev = None
    if ch < book.chapters:
        nxt = (book, ch + 1)
    elif book.idx < len(BOOKS) - 1:
        nxt = (BOOKS[book.idx + 1], 1)
    else:
        nxt = None
    return prev, nxt


# ----------------------------------------------------------------------------- KJV (xmlBible)

_TRAIL = re.compile(r"^(.*?)([,.;:!?)\]’'”\"]*)$")
_LEAD = re.compile(r"^([(\[‘“\"]*)(.*)$")
_BREAK_WORDS = {"nor", "and", "but", "for", "that", "which", "neither", "yea", "who", "when", "or",
                "so", "therefore", "until", "till", "lest", "because", "whose", "where", "as", "then"}


def _phrase_tokens(parent):
    tokens = []  # (text, strong or None, kind)
    for ph in parent.findall("phrase"):
        kind = ph.get("type")
        if kind in ("orig-only", "cam-only"):
            continue
        words = []
        for w in ph.findall("word"):
            t = w.text or ""
            if ph.get("divine") == "true" and re.match(r"^(Lord|God)\b", t):
                t = re.sub(r"^(Lord|God)", lambda m: m.group(1).upper(), t)
            words.append(t)
        if not words:
            continue
        strong, strong2 = ph.get("strongs"), ph.get("strongs2")
        if strong == "G3588" and strong2:
            # KJV tags "the Word" as article + noun: link "the" to the article, the rest to the noun
            if len(words) > 1 and words[0].lower() == "the":
                tokens.append((words[0], strong, kind))
                words = words[1:]
            strong = strong2
        if kind in ("untagged", "supplied") or not strong:
            tokens.extend((w, None if kind == "untagged" else strong, kind) for w in words)
        else:
            tokens.append((" ".join(words), strong, kind))
    return tokens


def kjv_chapter(book, ch):
    """Verses of a KJV chapter. A psalm title is verse 0; other titles (Psalm 119's acrostic
    letters) become a heading on the verse that follows."""
    url = (f"https://raw.githubusercontent.com/DannyCarlton/xmlBible.org/master/KJVs/"
           f"{book.xmlbible_folder}/chapter-{ch:03d}.xml")
    path = fetch(url, SRC / "xmlbible" / book.xmlbible_folder / f"chapter-{ch:03d}.xml")
    chapter = ET.parse(path).getroot().find(".//chapter")
    verses, heading = [], None

    def walk(el, poetry):
        nonlocal heading
        for child in el:
            if child.tag == "title":
                toks = _phrase_tokens(child)
                text = " ".join(t[0] for t in toks) or (child.text or "").strip()
                if child.get("type") == "psalm" and toks:
                    verses.append({"num": 0, "poetry": False, "tokens": toks, "title": True})
                elif text:
                    heading = text
            elif child.tag == "verse":
                verses.append({"num": int(child.get("num")), "poetry": poetry,
                               "tokens": _phrase_tokens(child), "heading": heading})
                heading = None
            elif child.tag in ("paragraph", "poetry"):
                walk(child, child.tag == "poetry")
    walk(chapter, False)
    return verses


def render_token(text, strong, kind):
    lead, rest = _LEAD.match(text).groups()
    core, trail = _TRAIL.match(rest).groups()
    if kind == "supplied":
        core = f"*{core}*" if core else core
    elif strong and lex_id(strong) and core:
        core = f"[[{lex_id(strong)}|{core}]]"
    return lead + core + trail, trail


def render_verse_text(verse):
    pieces = [render_token(*t) for t in verse["tokens"]]
    plain = [t[0] for t in verse["tokens"]]
    if not verse["poetry"]:
        return " ".join(p for p, _ in pieces)
    lines, cur, cur_words = [], [], 0
    total = sum(len(t.split()) for t in plain)
    seen = 0
    for i, ((md, trail), raw) in enumerate(zip(pieces, plain)):
        cur.append(md)
        n = len(raw.split())
        cur_words += n
        seen += n
        nxt = plain[i + 1].split()[0].lower().strip("(*") if i + 1 < len(plain) else ""
        brk = False
        if ":" in trail or ";" in trail:
            brk = True
        elif "," in trail and nxt in _BREAK_WORDS and cur_words >= 4 and total - seen >= 3:
            brk = True
        if brk and i + 1 < len(pieces):
            lines.append(" ".join(cur))
            cur, cur_words = [], 0
    if cur:
        lines.append(" ".join(cur))
    return "\n".join(lines)


# ----------------------------------------------------------------------------- cross references

_XREF = None


def xrefs(book, ch, v, n=5):
    global _XREF
    if _XREF is None:
        _XREF = defaultdict(list)
        with open(SRC / "scrollmapper" / "cross_references.txt", encoding="utf-8") as f:
            next(f)
            for line in f:
                a, b, votes = line.rstrip("\n").split("\t")
                _XREF[a].append((int(votes), b))
    key = f"{book.osis}.{ch}.{v}"
    out = []
    for votes, target in sorted(_XREF.get(key, []), key=lambda x: -x[0]):
        r = parse_dotted_range(target, BY_OSIS)
        if r is None or not r.valid():
            log(f"xref skipped: {key} -> {target}")
            continue
        out.append(r)
        if len(out) == n:
            break
    return out


# ----------------------------------------------------------------------------- TIPNR people & places

PERSON_OVERRIDES = {
    "Jesus@Isa.7.14-Rev": "Jesus Christ",
    "John@Mat.3.1-Act": "John the Baptist",
}


REF_SIGS = {"Named", "Spelled", "Name combined", "Greek", "Aramaic", "Mentioned", "Spelled combined",
            "Aramaic combined", "(same form with Variant)", "(same ref[s] with Variant)",
            "(same form with alt. meaning)", "(same ref[s] with alt Tags)"}


class Entity:
    def __init__(self, uid, ustrong, category, fields):
        self.uid, self.ustrong, self.category = uid, ustrong, category
        self.fields = fields
        self.subs = []      # (significance, unique name, strong field, names, refs)
        self.brief = self.short = ""
        self.name = None

    @property
    def kind(self):
        return "place" if "PLACE" in self.category and "PERSON" not in self.category else "person"

    @property
    def summary(self):
        for f in self.fields:
            if f.startswith("#"):
                return f[1:]
        return ""

    @property
    def gender(self):
        for f in reversed(self.fields):
            if f in ("Male", "Female"):
                return f
        return None

    def family(self):
        if self.kind != "person":
            return {}
        labels = ["Parents", "Siblings", "Partners", "Offspring"]
        out = {}
        for label, f in zip(labels, self.fields[1:5]):
            ids = [x.strip() for x in re.split(r"\s\+\s|,\s*|;\s*", f) if "@" in x]
            if ids:
                out[label] = ids
        return out

    def refs(self):
        seen, out = set(), []
        for sig, _, _, _, rs in self.subs:
            if sig in REF_SIGS:
                for r in rs:
                    # "Num.13.8,16" or "Gen.1.2a": expand lists, drop letters
                    m = re.match(r"^(\w+\.\d+\.)(.+)$", r)
                    parts = [m.group(1) + v for v in re.findall(r"\d+", m.group(2).split("-")[0] if "," not in m.group(2) else m.group(2))] if m else [r]
                    for r in parts:
                        if r not in seen:
                            seen.add(r)
                            out.append(r)
        return out

    def also_called(self):
        names = []
        for sig, uname, sf, nm, _ in self.subs:
            if sig in ("Total", "Group", "Significance"):
                continue
            for part in nm.split(";"):
                n = part.split("=")[0].strip()
                if n and n[0].isupper() and n not in names:
                    names.append(n)
        base = self.uid.split("@")[0].replace("_", " ")
        return [n for n in names if n != base]

    def strongs(self):
        out = []
        for _, _, sf, _, _ in self.subs:
            m = re.match(r"([HG]\d+[A-Za-z]?)", sf)
            if m and lex_id(m.group(1)) and lex_id(m.group(1)) not in out:
                out.append(lex_id(m.group(1)))
        return out


_TIPNR = None
_LOWER_ROLES = {"King", "Warrior", "Priest", "Prophet", "Singer", "High Priest", "Judge", "Apostle", "Emperor",
                "Giant", "Tetrarch", "Queen", "Ruler", "Prophetess", "Governor"}


def _role(e):
    """'Prophet living at the time of ...' -> 'prophet'; '' for generic descriptions."""
    d = (e.fields[0] if e.fields else "").split(" living")[0].split(" at the")[0].strip()
    if d in ("", "Man", "Woman", "People", "Man or town") or len(d) > 30:
        return ""
    return d.lower() if d in _LOWER_ROLES else d


def tipnr():
    global _TIPNR
    if _TIPNR is not None:
        return _TIPNR
    path = next((SRC / "step").glob("TIPNR*.txt"))
    ents, cur, cat = OrderedDict(), None, None
    for raw in open(path, encoding="utf-8-sig"):
        line = raw.rstrip("\n").rstrip("\t")
        if line.startswith("$"):
            cat = line.strip("$= \t")
            cur = None
            continue
        if cat is None or not line.strip():
            continue
        if line.startswith("– "):
            if cur is None:
                continue
            f = line.split("\t")
            sig = f[0][2:].strip()
            refs = [r.strip() for r in f[4].split(";")] if len(f) > 4 and sig != "Total" else []
            cur.subs.append((sig, f[1] if len(f) > 1 else "", f[2] if len(f) > 2 else "",
                             f[3] if len(f) > 3 else "", [r for r in refs if r]))
        elif line.startswith("@"):
            if cur is not None:
                k, _, v = line.partition("=")
                if k == "@Brief":
                    cur.brief = v.strip()
                elif k == "@Short":
                    cur.short = v.strip()
        elif "@" in line.split("\t")[0] and "=" in line.split("\t")[0]:
            f = line.split("\t")
            uid, _, ustrong = f[0].partition("=")
            cur = Entity(uid.strip(), ustrong.strip(), cat, f[1:])
            if "OTHER" not in cat and cur.uid.split("@")[0].strip("*"):
                ents[cur.uid] = cur
    # names
    book_names = {b.name for b in BOOKS}
    base_count = defaultdict(int)
    for e in ents.values():
        base_count[e.uid.split("@")[0]] += 1
    groups = defaultdict(list)
    for e in ents.values():
        groups[e.uid.split("@")[0]].append(e)
    dominant = set()
    for base, es in groups.items():
        if len(es) > 1 and base.replace("_", " ") not in book_names:
            es = sorted(es, key=lambda x: -len(x.refs()))
            if len(es[0].refs()) >= 3 * max(1, len(es[1].refs())):
                dominant.add(es[0].uid)
    role_count = defaultdict(int)
    for e in ents.values():
        if e.kind == "person":
            role_count[(e.uid.split("@")[0], _role(e))] += 1
    for e in ents.values():
        base = e.uid.split("@")[0].replace("_", " ")
        if e.uid in PERSON_OVERRIDES:
            e.name = PERSON_OVERRIDES[e.uid]
        elif e.uid in dominant or (base_count[e.uid.split("@")[0]] == 1 and base not in book_names):
            e.name = base
        elif e.kind == "person" and role_count[(e.uid.split("@")[0], _role(e))] == 1 and _role(e):
            e.name = f"{base} ({_role(e)})"
        else:
            first = re.match(r"^[^@]+@([1-3]?[A-Za-z]+)\.(\d+)\.(\d+)", e.uid)
            b = BY_STEP.get(first.group(1)) if first else None
            e.name = f"{base} ({b.name} {first.group(2)}.{first.group(3)})" if b else f"{base} ({e.uid.split('@')[1]})"
    # two people first mentioned in the same verse: keep TIPNR's letter (29.12a, 29.12b)
    by_name = defaultdict(list)
    for e in ents.values():
        by_name[e.name].append(e)
    for n, es in by_name.items():
        if len(es) > 1:
            for e in es:
                letter = re.search(r"\.\d+([a-z])$", e.uid)
                if letter and n.endswith(")"):
                    e.name = n[:-1] + letter.group(1) + ")"
    for e in ents.values():
        e.name = re.sub(r'[\\/:*?"<>|#^\[\]]', "", re.sub(r":[^)]*", "", e.name)).strip()
    _TIPNR = ents
    return ents


def entities_by_verse(book, ch):
    out = defaultdict(list)
    pref = f"{book.step}.{ch}."
    for e in tipnr().values():
        for r in e.refs():
            if r.startswith(pref):
                v = int(r[len(pref):])
                if e not in out[v]:
                    out[v].append(e)
    return out


# ----------------------------------------------------------------------------- lexicons

_LEX = None
GREEK_TYPES = {"N": "Noun", "V": "Verb", "A": "Adjective", "Adv": "Adverb", "Art": "Article",
               "Cond": "Conditional", "Conj": "Conjunction", "Cor": "Correlative",
               "DemP": "Demonstrative pronoun", "ImpP": "Impersonal pronoun", "Intg": "Interrogative",
               "Intj": "Interjection", "Neg": "Negative", "Part": "Particle", "Prep": "Preposition",
               "PerP": "Personal pronoun", "PosP": "Possessive pronoun", "RefP": "Reflexive pronoun",
               "RelP": "Relative pronoun", "RecP": "Reciprocal pronoun", "IntP": "Interrogative pronoun",
               "IndP": "Indefinite pronoun", "Pron": "Pronoun", "Num": "Number", "Heb": "Hebrew word",
               "Ara": "Aramaic word", "Lat": "Latin word", "T": "Particle"}
GENDERS = {"M": "masculine", "F": "feminine", "N": "neuter", "C": "common"}
NAME_EXTRA = {"P": "person", "L": "location", "LG": "gentilic (place)", "PG": "gentilic (people)", "T": "title"}


def part_of_speech(morph):
    lang, _, rest = morph.partition(":")
    parts = rest.split("-")
    if lang == "N" or (len(parts) > 2 and parts[2] in NAME_EXTRA):
        extra = NAME_EXTRA.get(parts[2], "") if len(parts) > 2 else ""
        g = GENDERS.get(parts[1], "") if len(parts) > 1 else ""
        return ("Proper name" + (f", {extra}" if extra else "") + (f", {g}" if g else "")).strip()
    s = GREEK_TYPES.get(parts[0], parts[0])
    if len(parts) > 1 and parts[1] in GENDERS:
        s += f", {GENDERS[parts[1]]}"
    return s


def lexicons():
    global _LEX
    if _LEX is not None:
        return _LEX
    lex = defaultdict(list)
    for fn in ("TBESH", "TBESG"):
        path = next((SRC / "step").glob(f"{fn}*.txt"))
        for line in open(path, encoding="utf-8-sig"):
            f = line.rstrip("\n").split("\t")
            if len(f) < 7 or not re.match(r"^[HG]\d{4}", f[0]):
                continue
            lid = lex_id(f[0])
            if lid is None:
                continue
            row = {"estrong": f[0], "dstrong": f[1].split("=")[0].strip(), "rel": f[1].partition("=")[2].strip(),
                   "ustrong": f[2], "lemma": f[3], "translit": f[4], "morph": f[5], "gloss": f[6],
                   "meaning": f[7] if len(f) > 7 and fn == "TBESG" else ""}  # TBESH meanings: (c) Online Bible, not used
            lex[lid].append(row)
    _LEX = lex
    return lex


_BDB = None


def bdb():
    """strong number (int) -> list of BDB entry elements (Open Scriptures)."""
    global _BDB
    if _BDB is not None:
        return _BDB
    ns = "{http://openscriptures.github.com/morphhb/namespace}"
    entries = {}
    for e in ET.parse(SRC / "openscriptures" / "BrownDriverBriggs.xml").getroot().iter(ns + "entry"):
        entries[e.get("id")] = e
    idx = defaultdict(list)
    for x in ET.parse(SRC / "openscriptures" / "LexicalIndex.xml").getroot().iter(ns + "xref"):
        s, b = x.get("strong"), x.get("bdb")
        m = re.match(r"^\d+$", s or "")
        if m and b and b in entries and entries[b] not in idx[int(s)]:
            idx[int(s)].append(entries[b])
    strong = {}
    for e in ET.parse(SRC / "openscriptures" / "HebrewStrong.xml").getroot().iter(ns + "entry"):
        strong[e.get("id")] = e
    _BDB = (idx, strong, ns)
    return _BDB


def xml_md(el, ns):
    """BDB / Strong's XML element -> markdown."""
    def walk(e, depth=0):
        tag = e.tag.replace(ns, "")
        if tag in ("status", "page"):
            return e.tail or ""
        sub = depth + 1 if tag == "sense" else depth
        inner = (e.text or "") + "".join(walk(c, sub) for c in e)
        if tag == "w" and e.get("src", "").startswith("H"):
            return f"[[{lex_id(e.get('src'))}|{inner}]]" + (e.tail or "")
        if tag == "def":
            s = f"**{inner.strip()}**" if inner.strip() else inner
        elif tag == "em":
            s = f"*{inner}*"
        elif tag == "sense":
            n = e.get("n")
            s = f"\n{'\x01' * depth}- {'**' + n + '.** ' if n else ''}{inner.lstrip(' \t').rstrip()}"
        elif tag == "stem":
            s = f"**{inner}**"
        else:
            s = inner
        return s + (e.tail or "")
    s = (el.text or "") + "".join(walk(c) for c in el)
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\n[ \t]*\n\s*", "\n", s)
    s = re.sub(r"\n(?![\x01]*- )\s+", "\n", s)
    return s.strip().replace("\x01", "    ")


def greek_def_md(s):
    s = s.replace("<BR />", "\n").replace("<br>", "\n").replace("<BR/>", "\n")
    s = re.sub(r"<ref='[^']*'>(.*?)</ref>", r"\1", s)
    s = re.sub(r"</?b>", "**", s)
    s = re.sub(r"</?i>", "*", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s)
    s = re.sub(r"^\s*__", "", s, flags=re.M)
    s = re.sub(r"\*\*\s+\*\*", " ", s)
    lines = [ln.strip() for ln in s.split("\n")]
    return "\n\n".join(ln for ln in lines if ln)


def write_lexicon(lid):
    rows = lexicons().get(lid, [])
    lang_letter = lid[0]
    main = next((r for r in rows if r["rel"] == "" or r["dstrong"] == r["ustrong"]), rows[0] if rows else None)
    language = "Greek" if lang_letter == "G" else ("Aramaic" if main and main["morph"].startswith("A:") else "Hebrew")
    tags = ["bible/lexicon", f"bible/lang/{language.lower()}"]
    body, sources = [], []
    if main:
        sources.append("STEPBible TBESG/TBESH brief lexicon (CC BY 4.0): lemma, transliteration, gloss, part of speech"
                       .replace("TBESG/TBESH", "TBESG" if lang_letter == "G" else "TBESH"))
        body.append(f"**{main['lemma']}** ({main['translit']}) · *{main['gloss']}*")
        others = [r for r in rows if r is not main]
        if others:
            body.append("\n## Senses (STEPBible)\n")
            body.append(f"- {main['dstrong']}: {main['gloss']}")
            for r in others:
                rel = r["rel"]
                link = lex_id(r["ustrong"])
                tail = f" ({rel} [[{link}]])" if rel and link and link != lid else ""
                body.append(f"- {r['dstrong']}: {r['gloss']}{tail}")
        rel_targets = {lex_id(r["ustrong"]) for r in rows if r["rel"].startswith("a Form of")} - {lid, None}
        for t in sorted(rel_targets):
            body.append(f"\nSee the lexical form [[{t}]].")
    if lang_letter == "G" and main:
        defn = next((r["meaning"] for r in rows if r["meaning"].strip()), "")
        if defn:
            m = re.search(r"\((AS|ML)\)\s*$", defn)
            work = {"AS": "Abbott-Smith, *A Manual Greek Lexicon of the New Testament* (1922)",
                    "ML": "Liddell & Scott, *Intermediate Greek-English Lexicon* (Middle Liddell, 1889)"}.get(
                m.group(1) if m else "", "STEPBible scholars")
            defn = re.sub(r"\((AS|ML)\)\s*$", "", defn)
            body.append(f"\n## Definition\n\nFrom {work}.\n\n" + greek_def_md(defn))
            sources.append({"AS": "definition from Abbott-Smith (1922, public domain)",
                            "ML": "definition from Middle Liddell (1889, public domain)"}.get(
                m.group(1) if m else "", "definition by STEPBible scholars (CC BY 4.0)"))
    if lang_letter == "H":
        idx, strong, ns = bdb()
        num = int(lid[1:])
        ents = idx.get(num, [])
        if ents:
            texts = [xml_md(e, ns) for e in ents]
            body.append("\n## Definition (Brown-Driver-Briggs)\n\n" + "\n\n".join(texts))
            sources.append("definition from Brown-Driver-Briggs (1906, public domain; digitised by the Open Scriptures Hebrew Bible Project, CC BY 4.0)")
        se = strong.get(lid)
        partial = all(e.find(ns + "status") is not None and e.find(ns + "status").text != "done" for e in ents)
        if se is not None and (not ents or partial):
            parts = []
            for tag in ("source", "meaning", "usage"):
                x = se.find(ns + tag)
                if x is not None:
                    parts.append(xml_md(x, ns))
            if parts:
                body.append("\n## Strong's dictionary (1890)\n\n" + "\n\n".join(parts))
                sources.append("Strong's Hebrew dictionary (1890, public domain)")
            if not main:
                w = se.find(ns + "w")
                if w is not None:
                    body.insert(0, f"**{w.text}** ({w.get('xlit')})")
    if not body:
        log(f"lexicon: no data for {lid}")
        body.append("*No lexicon entry was found for this number in the sources.*")
    props = OrderedDict([
        ("tags", tags),
        ("strongs", lid),
        ("lemma", main["lemma"] if main else None),
        ("transliteration", main["translit"] if main else None),
        ("language", language),
        ("part_of_speech", part_of_speech(main["morph"]) if main else None),
        ("gloss", main["gloss"] if main else None),
        ("source", "; ".join(sources) if sources else "none"),
    ])
    write(BIBLE / "Lexicon" / f"{lid}.md", props, "\n".join(body))


# ----------------------------------------------------------------------------- originals (TAHOT / TAGNT)

ALL_EDITIONS = ["NA28", "NA27", "Tyn", "SBL", "WH", "Treg", "TR", "Byz"]


def original_chapter(book, ch):
    """Returns (language, [verse dicts]) with words for each English verse number."""
    path = step_file("TAGNT" if book.nt else "TAHOT", book)
    pref = f"{book.step}.{ch}."
    verses = OrderedDict()
    langs = defaultdict(int)
    with open(path, encoding="utf-8-sig") as f:
        for line in f:
            if not line.startswith(pref):
                continue
            fl = line.rstrip("\n").split("\t")
            ref, _, typ = fl[0].partition("=")
            ref = ref.split("#")[0]
            m = re.match(r"^[^.]+\.(\d+)\.(\d+)(?:\((\d+)\.(\d+)\))?", ref)
            if not m or int(m.group(1)) != ch:
                continue
            v = int(m.group(2))
            heb_ref = f"{m.group(3)}:{m.group(4)}" if m.group(3) else None
            if book.nt:
                word = fl[1].split(" (")[0]
                translit = fl[1].partition(" (")[2].rstrip(")")
                strong = fl[3].split("=")[0]
                w = {"text": word, "translit": translit, "gloss": fl[2].strip(), "strong": strong,
                     "editions": fl[5].split("+") if fl[5] else [], "meaning_var": fl[6].strip(),
                     "spelling_var": fl[7].strip().rstrip(";").strip(), "type": typ}
                langs["Greek"] += 1
            else:
                word = fl[1].replace("/", "").replace("\\׀", " ׀").replace("\\", "")
                main = re.search(r"\{([HA]?[HG]?\d+[A-Za-z]?)\}", fl[4])
                strong = main.group(1) if main else fl[4].split("/")[-1]
                gloss = re.sub(r"\s+", " ", fl[3].replace("/", " ")).strip()
                lang = "Aramaic" if fl[5].startswith("A") else "Hebrew"
                langs[lang] += 1
                w = {"text": word, "translit": fl[2], "gloss": gloss, "strong": strong, "type": typ,
                     "lang": lang, "heb_ref": heb_ref}
            verses.setdefault(v, []).append(w)
    language = max(langs, key=langs.get) if langs else ("Greek" if book.nt else "Hebrew")
    return language, langs, verses


def join_hebrew(words):
    out = ""
    for w in words:
        t = w["text"]
        out += t
        if not t.endswith("־"):
            out += " "
    return out.strip()


def greek_variant_note(w):
    notes = []
    if w["editions"] and set(w["editions"]) != set(ALL_EDITIONS):
        missing = [e for e in ALL_EDITIONS if e not in w["editions"]]
        notes.append("not in " + ", ".join(missing))
    if w["meaning_var"]:
        for part in [p.strip() for p in w["meaning_var"].split(";") if p.strip()]:
            m = re.match(r"^(.+?) \((\w)=(.+?)\) (.+?) - ([GH]\d+[A-Za-z]?)=\S+ in: (.+)$", part)
            if m:
                lid = lex_id(m.group(5))
                notes.append(f"variant {m.group(1)} ({m.group(3)}) “{m.group(4)}” "
                             f"{'[[' + lid + ']] ' if lid else ''}in {m.group(6).replace('+', ', ')}")
            else:
                notes.append("variant " + part)
    if w["spelling_var"]:
        notes.append("spelling " + w["spelling_var"].replace(" ; ", "; "))
    return notes


def write_original(book, ch, needed_lex):
    language, langs, verses = original_chapter(book, ch)
    prev, nxt = prev_next_chapter(book, ch)
    note = original_note(book, ch, language)
    if book.nt:
        src = ("STEPBible TAGNT, Translators Amalgamated Greek NT (Tyndale House / STEPBible.org, CC BY 4.0); "
               "editions NA28, NA27, Tyndale House GNT, SBL, Westcott-Hort, Tregelles, Textus Receptus, Byzantine")
        text = "TAGNT (amalgamated Greek New Testament)"
    else:
        src = ("STEPBible TAHOT, Translators Amalgamated Hebrew OT (Tyndale House / STEPBible.org, CC BY 4.0); "
               "Leningrad Codex text")
        text = "Leningrad Codex (TAHOT)"
    lang_tags = [f"bible/lang/{l.lower()}" for l in sorted(langs)]
    def pn(x):
        if not x:
            return None
        lang = "Greek" if x[0].nt else "Hebrew"
        return f"[[{original_note(x[0], x[1], lang)}]]"
    props = OrderedDict([
        ("aliases", [f"{book.chapter_label(ch)} ({language})"] if book.name == "Psalms" else None),
        ("tags", ["bible/original", book.testament_tag, book.genre_tag] + lang_tags),
        ("book", f"[[{book.name}]]"), ("chapter", ch), ("testament", book.testament),
        ("language", language if len(langs) <= 1 else " and ".join(sorted(langs))),
        ("text", text), ("kjv", f"[[{kjv_note(book, ch)}]]"),
        ("prev", pn(prev)), ("next", pn(nxt)), ("source", src),
    ])
    out = [nav_line(prev, nxt, book, lambda b, c: original_note(b, c, "Greek" if b.nt else "Hebrew")),
           f"**KJV:** [[{kjv_note(book, ch)}|{book.chapter_label(ch)} (KJV)]]"]
    if book.nt:
        out.append("\n> [!info] About this text\n> The verse lines show every word found in any of the eight "
                   "editions TAGNT compares. Under each word, *not in …* lists the editions that lack it, and "
                   "*variant* gives another edition's reading. NA28/NA27 = Nestle-Aland, Tyn = Tyndale House GNT, "
                   "SBL = SBL GNT, WH = Westcott-Hort, Treg = Tregelles, TR = Textus Receptus (the text behind "
                   "the KJV), Byz = Byzantine.")
    for v, words in verses.items():
        if book.nt:
            vt = " ".join(w["text"] for w in words)
        else:
            vt = join_hebrew(words)
        heb = words[0].get("heb_ref") if not book.nt else None
        label = ("**Title**" if v == 0 else f"**{v}**") + (f" *(Hebrew {heb})*" if heb else "")
        out.append(f"\n{label} {vt} ^v{v}\n")
        for w in words:
            lid = lex_id(w["strong"])
            if lid:
                needed_lex.add(lid)
            word = w["text"].rstrip("־׃ ").strip() if not book.nt else w["text"].strip(",.;:·?!")
            word = word.replace("׀", "").strip()
            gloss = re.sub(r"[,.;:·?!]+$", "", w["gloss"]).replace("<", "\\<").replace(">", "\\>")
            line = f"- {word}: {gloss}" + (f" · [[{lid}]]" if lid else "")
            if book.nt:
                vn = greek_variant_note(w)
                if vn:
                    line += " · *" + "; ".join(vn) + "*"
                for m in re.finditer(r"\[\[([GH]\d+)\]\]", line.split(" · ", 1)[-1]):
                    needed_lex.add(m.group(1))
            elif w["type"] not in ("L", ""):
                tnote = {"Q(K)": "Qere (read); Ketiv differs", "Q(k)": "Qere (read); Ketiv differs slightly",
                         "K": "Ketiv (written, not read)", "X": "extra word in some texts", "R": "restored"}.get(w["type"])
                if tnote:
                    line += f" · *{tnote}*"
            out.append(line)
    write(BIBLE / "Original" / book.name / f"{note}.md", props, "\n".join(out))
    return language, verses


# ----------------------------------------------------------------------------- study notes

def sword_ref_link(osis, text):
    """Scofield <reference osisRef="..."> -> link."""
    first = re.findall(r"(?:Scofield:)?[1-3]?\s?[A-Za-z]+\s\d+(?::[\d-]+)?", osis)
    first = first[0] if first else osis
    if first.startswith("Scofield:"):
        r = parse_sword(first[len("Scofield:"):])
        if r and r.valid():
            return wl(f"{study_note(r.book, r.ch, 'Scofield')}#Verse {r.v}", text.strip()) if r.v else wl(study_note(r.book, r.ch, "Scofield"), text.strip())
        return text
    r = parse_sword(first)
    if r is None:
        log(f"scofield ref unparsed: {osis}")
        return text
    if not r.valid() and r.book.name == "Philemon" and r.ch > 1:   # module typo: 'phm' for Philippians
        r.book = BY_NAME["Philippians"]
        log(f"scofield ref corrected Philemon->Philippians: {osis}")
        text = r.label()
    if not r.valid():
        log(f"scofield ref invalid: {osis}")
        return text
    return r.link(text.strip() or r.label())


def osis_md(s):
    s = re.sub(r"<div[^>]*/>|<chapter[^>]*/>|<milestone[^>]*/>", " ", s)
    s = re.sub(r'<reference osisRef="([^"]+)">(.*?)</reference>', lambda m: sword_ref_link(m.group(1), m.group(2)), s)
    s = re.sub(r'<hi type="bold">(.*?)</hi>', r"**\1**", s)
    s = re.sub(r'<hi type="italic">(.*?)</hi>', r"*\1*", s)
    s = re.sub(r'<item type="x-indent-2">', "\n    - ", s)
    s = re.sub(r"<item[^>]*>", "\n- ", s)
    s = re.sub(r"</item>|</?list>", "\n", s)
    s = re.sub(r'<title[^>]*>(.*?)</title>', r"\n### \1\n", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s)
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r" +([,.;:)])", r"\1", s)
    s = re.sub(r"\n[ ]+(?!-)", "\n", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    s = re.sub(r"\s*(\*\*[A-Z][A-Z ]+\*\*:)", r"\n\n\1", s)          # WRITER: DATE: THEME: labels
    prev = None
    while prev != s:                                                     # compact lists
        prev = s
        s = re.sub(r"(\n *- [^\n]*)\n\n(?= *- )", r"\1\n", s)
    return s.strip()


def scofield_chapter(book, ch):
    env = dict(os.environ, SWORD_PATH=str(SRC / "scofield" / "sw"))
    key = f"{book.name} {ch}"
    out = subprocess.run(["diatheke", "-b", "Scofield", "-o", "", "-k", key], capture_output=True,
                         text=True, env=env, check=True).stdout
    intro, notes = None, defaultdict(list)
    for line in out.splitlines():
        m = re.match(r"^.+? (\d+):(\d+): (.*)$", line)
        if not m or not m.group(3).strip():
            continue
        v, raw = int(m.group(2)), m.group(3)
        if "Book Introduction" in raw:
            # intro runs until the first bold term that is not an all-caps label
            parts = re.split(r'(?=<hi type="bold">)', raw)
            intro_parts, rest = [], []
            for p in parts:
                t = re.match(r'<hi type="bold">(.*?)</hi>', p)
                if rest or (t and not t.group(1).isupper()):
                    rest.append(p)
                else:
                    intro_parts.append(p)
            intro_raw = "".join(intro_parts)
            intro_raw = re.sub(r'<title[^>]*>.*?</title>', "", intro_raw)
            intro_raw = re.sub(r'<reference osisRef="[^"]+">Read first chapter of [^<]*</reference>', "", intro_raw)
            intro = osis_md(intro_raw)
            raw = "".join(rest)
        for seg in re.split(r'(?=<hi type="bold">)', raw):
            md = osis_md(seg)
            if md:
                notes[v].append(md)
    return intro, notes


def scofield_outline(intro):
    """Division lines such as '- The witness of John the Baptist, 1:15-34.' -> [(title, Ref)]."""
    items = []
    for line in (intro or "").splitlines():
        m = re.match(r"^- (.+?),?\s+(\d+):(\d+)\s*[-–]\s*(?:(\d+):)?(\d+)\.?\s*$", line)
        if m:
            items.append((m.group(1).rstrip(",. "), int(m.group(2)), int(m.group(3)),
                          int(m.group(4) or m.group(2)), int(m.group(5))))
            continue
        m = re.match(r"^- (?:Psalms|Chapters?)\s+(\d+)\s*[-–]\s*(\d+)\.?\s*$", line)
        if m:
            items.append((None, int(m.group(1)), 1, int(m.group(2)), None))
    return items


def geneva_chapter(book, ch):
    base = "https://raw.githubusercontent.com/samueldotj/bible-commentaries/main/en/geneva"
    try:
        data = json.load(open(fetch(f"{base}/{book.usfm}/{ch}.json", SRC / "geneva" / book.usfm / f"{ch}.json")))
    except Exception:
        data = {"units": []}
    intro = None
    if ch == 1:
        try:
            idata = json.load(open(fetch(f"{base}/{book.usfm}/intro.json", SRC / "geneva" / book.usfm / "intro.json")))
            intro = idata.get("units", [])
        except Exception:
            intro = None
    return intro, data.get("units", [])


def geneva_para_md(p):
    text = p["text"]
    for r in sorted(p.get("refs", []), key=lambda r: -len(r["text"])):
        ref = parse_dotted_range(r["ref"], BY_USFM)
        if ref is not None and ref.valid():
            text = text.replace(r["text"], ref.link(r["text"]), 1)
    return text


def study_props(book, ch, work, verses_with_notes):
    prev, nxt = prev_next_chapter(book, ch)
    if work == "Scofield":
        meta = {"commentary": "Scofield Reference Bible notes (1917 edition)", "author": "C. I. Scofield",
                "source": "Scofield Reference Notes, 1917 edition (public domain); CrossWire SWORD module "
                          "'Scofield' v2.1, text from Wikisource, as packaged by Debian/Ubuntu (sword-comm-scofield)"}
    else:
        meta = {"commentary": "Geneva Bible notes (1599 edition)",
                "author": "Geneva translators, with Laurence Tomson's notes after Beza (numbered notes)",
                "source": "Geneva Bible 1599 marginal notes (public domain), modernised spelling; CrossWire SWORD "
                          "module 'Geneva' v1.1, keyed by verse in the samueldotj/bible-commentaries dataset"}
    return OrderedDict([
        ("aliases", [f"{book.chapter_label(ch)} ({work})"] if book.name == "Psalms" else None),
        ("tags", ["bible/studynote", book.testament_tag, book.genre_tag]),
        ("book", f"[[{book.name}]]"), ("chapter", ch), ("testament", book.testament),
        ("commentary", meta["commentary"]), ("author", meta["author"]),
        ("kjv", f"[[{kjv_note(book, ch)}]]"),
        ("prev", f"[[{study_note(prev[0], prev[1], work)}]]" if prev else None),
        ("next", f"[[{study_note(nxt[0], nxt[1], work)}]]" if nxt else None),
        ("verses_with_notes", len(verses_with_notes)),
        ("source", meta["source"]),
    ])


def write_scofield(book, ch):
    intro, notes = scofield_chapter(book, ch)
    prev, nxt = prev_next_chapter(book, ch)
    out = [nav_line(prev, nxt, book, lambda b, c: study_note(b, c, "Scofield")),
           f"**KJV:** [[{kjv_note(book, ch)}|{book.chapter_label(ch)} (KJV)]] · "
           f"**Geneva notes:** [[{study_note(book, ch, 'Geneva')}|{book.chapter_label(ch)} (Geneva)]]"]
    if intro:
        out.append(f"\n## Introduction to {book.name}\n\n{intro}")
    for v in sorted(notes):
        out.append(f"\n## Verse {v}\n\n{Ref(book, ch, v).link()}\n")
        out.extend(n + "\n" for n in notes[v])
    if not intro and not notes:
        out.append("\n*Scofield has no notes on this chapter.*")
    write(BIBLE / "Study Notes" / "Scofield" / book.name / f"{study_note(book, ch, 'Scofield')}.md",
          study_props(book, ch, "Scofield", notes), "\n".join(out))
    return intro, notes


def write_geneva(book, ch):
    intro, units = geneva_chapter(book, ch)
    prev, nxt = prev_next_chapter(book, ch)
    out = [nav_line(prev, nxt, book, lambda b, c: study_note(b, c, "Geneva")),
           f"**KJV:** [[{kjv_note(book, ch)}|{book.chapter_label(ch)} (KJV)]] · "
           f"**Scofield notes:** [[{study_note(book, ch, 'Scofield')}|{book.chapter_label(ch)} (Scofield)]]",
           "\n> [!note] About these notes\n> The 1599 notes were written for the Geneva translation. This edition "
           "places each note on the KJV verse and words it explains, so the quoted words are KJV wording. "
           "Lettered notes are the Geneva translators'; numbered notes are Laurence Tomson's, after Beza."]
    if intro:
        for u in intro:
            paras = "\n\n".join(geneva_para_md(p) for p in u.get("paragraphs", []))
            if paras:
                out.append(f"\n## The Argument\n\n{paras}")
    verses = defaultdict(list)
    for u in units:
        r = parse_dotted_range(u["range"], BY_USFM)
        if r is None or r.v is None:
            continue
        verses[r.v].append((r, u))
    for v in sorted(verses):
        for r, u in verses[v]:
            label = f"Verses {r.v}–{r.v2}" if r.v2 and r.ch2 == r.ch else f"Verse {r.v}"
            out.append(f"\n## {label}\n\n{r.link()}\n")
            for p in u["paragraphs"]:
                lab = f"**({p['label']})** " if p.get("label") else ""
                anchor = f"“{p['anchor']}” — " if p.get("anchor") else ""
                out.append(f"- {lab}{anchor}{geneva_para_md(p)}")
    if not units and not intro:
        out.append("\n*The Geneva notes have no entry for this chapter in the source.*")
        log(f"geneva: no notes for {book.name} {ch}")
    write(BIBLE / "Study Notes" / "Geneva" / book.name / f"{study_note(book, ch, 'Geneva')}.md",
          study_props(book, ch, "Geneva", verses), "\n".join(out))
    return verses


# ----------------------------------------------------------------------------- KJV chapter

def nav_line(prev, nxt, book, namer):
    parts = []
    if prev:
        parts.append(f"← [[{namer(*prev)}|{prev[0].chapter_label(prev[1])}]]")
    parts.append(f"[[{book.name}]]")
    if nxt:
        parts.append(f"[[{namer(*nxt)}|{nxt[0].chapter_label(nxt[1])}]] →")
    return " · ".join(parts)


def write_kjv_chapter(book, ch, needed_lex, needed_people):
    verses = kjv_chapter(book, ch)
    lang, orig = write_original(book, ch, needed_lex)
    sco_intro, sco = write_scofield(book, ch)
    gen = write_geneva(book, ch)
    people = entities_by_verse(book, ch)
    prev, nxt = prev_next_chapter(book, ch)
    out = [nav_line(prev, nxt, book, kjv_note),
           f"**Original:** [[{original_note(book, ch, lang)}|{lang}]] · **Study notes:** "
           f"[[{study_note(book, ch, 'Scofield')}|Scofield]] · [[{study_note(book, ch, 'Geneva')}|Geneva]]"]
    if len([x for x in verses if x["num"] > 0]) != book.verses.get(ch):
        log(f"verse count mismatch {book.name} {ch}: xmlBible {len(verses)} vs KJV list {book.verses.get(ch)}")
    for verse in verses:
        v = verse["num"]
        for _, strong, _ in verse["tokens"]:
            if lex_id(strong):
                needed_lex.add(lex_id(strong))
        if verse.get("heading"):
            out.append(f"\n### {verse['heading']}")
        if verse.get("title"):
            out.append(f"\n**Title** {render_verse_text(verse)} ^v0\n")
        else:
            out.append(f"\n**{v}** {render_verse_text(verse)} ^v{v}\n")
        rs = xrefs(book, ch, v)
        if rs:
            out.append("- **Refs:** " + " · ".join(r.link(abbr=True) for r in rs))
        if people.get(v):
            for e in people[v]:
                needed_people.add(e.uid)
            out.append("- **People & places:** " + " · ".join(f"[[{e.name}]]" for e in people[v]))
        notes = []
        if v in sco:
            notes.append(f"[[{study_note(book, ch, 'Scofield')}#Verse {v}|Scofield]]")
        if v in gen:
            r, _ = gen[v][0]
            label = f"Verses {r.v}–{r.v2}" if r.v2 and r.ch2 == r.ch else f"Verse {v}"
            notes.append(f"[[{study_note(book, ch, 'Geneva')}#{label}|Geneva]]")
        if notes:
            out.append("- **Notes:** " + " · ".join(notes))
        if v in orig:
            words = orig[v]
            preview = (" ".join(w["text"] for w in words[:4]) if book.nt else join_hebrew(words[:3])).strip()
            out.append(f"- **{lang}:** [[{original_note(book, ch, lang)}#^v{v}|{preview} …]]")
    props = OrderedDict([
        ("aliases", [book.chapter_label(ch)] if book.name == "Psalms" else None),
        ("tags", ["bible/chapter", book.testament_tag, book.genre_tag]),
        ("book", f"[[{book.name}]]"), ("chapter", ch), ("testament", book.testament), ("genre", book.group),
        ("translation", "KJV"), ("verses", len([x for x in verses if x["num"] > 0])),
        ("prev", f"[[{kjv_note(*prev)}]]" if prev else None),
        ("next", f"[[{kjv_note(*nxt)}]]" if nxt else None),
        ("source", "King James Version, 1769 Oxford text (public domain) with Strong's numbers from the CrossWire "
                   "KJV module, via xmlBible.org; cross references from OpenBible.info (CC BY), top 5 by votes; "
                   "people and places from STEPBible TIPNR (CC BY 4.0); poetry line breaks are editorial"),
    ])
    write(BIBLE / "KJV" / book.name / f"{kjv_note(book, ch)}.md", props, "\n".join(out))
    return sco_intro


# ----------------------------------------------------------------------------- people & places

def write_entity(e):
    ents = tipnr()
    fam = e.family()
    body = []
    summary = e.short or re.sub(r"<[^>]+>", "", e.summary).strip()
    if summary:
        body.append(summary)
    desc = re.sub(r"<ref=\"([^\"]+)\">[^<]*</ref>\)?", lambda m: parse_dotted(m.group(1), BY_STEP).link() if parse_dotted(m.group(1), BY_STEP) else m.group(1), e.summary)
    desc = re.sub(r'<strong="[^"]+">([^<]*)</strong>', r"**\1**", desc)
    desc = desc.replace("<br>", "\n").replace(") \n", ")\n")
    desc = re.sub(r"<[^>]+>", "", desc)
    if desc.strip() and desc.strip() != summary:
        body.append("\n## Identification (STEPBible)\n\n" + "\n".join(ln.strip() for ln in desc.split("\n") if ln.strip()))
    if fam:
        body.append("\n## Family\n")
        for label, ids in fam.items():
            names = []
            for i in ids:
                clean = re.sub(r"\([adf?]\)$", "", i).strip()
                tgt = ents.get(clean)
                names.append(f"[[{tgt.name}]]" if tgt else clean.split("@")[0].replace("_", " "))
            body.append(f"- **{label}:** " + ", ".join(names))
    refs = e.refs()
    if refs:
        pick = refs if len(refs) <= 8 else [refs[0]] + [refs[round(i * (len(refs) - 1) / 7)] for i in range(1, 8)]
        links = []
        for r in dict.fromkeys(pick):
            rr = parse_dotted(r, BY_STEP)
            if rr:
                links.append(rr.link(abbr=True))
        body.append("\n## Key verses\n\n" + " · ".join(links))
        body.append(f"\nMentioned in {len(refs)} verse{'s' if len(refs) != 1 else ''}.")
    also = e.also_called()
    props = OrderedDict([
        ("aliases", also or None),
        ("tags", [f"bible/{e.kind}"]),
        ("type", e.kind),
        ("gender", e.gender.lower() if e.gender else None),
        ("strongs", e.strongs()),
        ("also_called", also or None),
        ("first_mention", (parse_dotted(refs[0], BY_STEP).label() if refs and parse_dotted(refs[0], BY_STEP) else None)),
        ("source", "STEPBible TIPNR, Translators Individualised Proper Names (Tyndale House / STEPBible.org, CC BY 4.0)"),
    ])
    folder = BIBLE / "People and Places"
    write(folder / f"{e.name}.md", props, "\n".join(body))


# ----------------------------------------------------------------------------- book pages and home

def write_book(book, sco_intro=None):
    prev = BOOKS[book.idx - 1] if book.idx else None
    nxt = BOOKS[book.idx + 1] if book.idx < 65 else None
    outline = scofield_outline(sco_intro)
    out = [" · ".join(x for x in [f"← [[{prev.name}]]" if prev else "", "[[Bible]]",
                                   f"[[{nxt.name}]] →" if nxt else ""] if x)]
    sources = ["author and genre: Claude summary of traditional attribution"]
    if sco_intro:
        out.append(f"\n**Introduction:** [[{study_note(book, 1, 'Scofield')}#Introduction to {book.name}|Scofield's introduction to {book.name}]]")
    if outline:
        sources.append("outline: Scofield Reference Bible (1917, public domain)")
        out.append("\n## Outline (Scofield, 1917)\n")
        for i, (title, c1, v1, c2, v2) in enumerate(outline, 1):
            if title is None:   # Psalms: five books
                rng = f"Psalms {c1}–{c2}"
                out.append(f"{i}. Book {['I','II','III','IV','V'][i-1] if i <= 5 else i}: "
                           f"[[{kjv_note(book, c1)}|{rng}]]")
            else:
                rng = f"{c1}:{v1}–{c2}:{v2}" if c1 != c2 else f"{c1}:{v1}–{v2}"
                out.append(f"{i}. {title} — {Ref(book, c1, v1).link(rng)}")
    out.append("\n## Chapters\n")
    if outline and outline[0][0] is None:
        for i, (_, c1, _, c2, _) in enumerate(outline, 1):
            out.append(f"\n**Book {['I','II','III','IV','V'][i-1]}**\n")
            out.append(" · ".join(f"[[{kjv_note(book, c)}|{c}]]" for c in range(c1, c2 + 1)))
    else:
        for c in range(1, book.chapters + 1):
            secs = [t for (t, c1, v1, c2, v2) in outline if t and c1 <= c <= c2]
            line = f"- [[{kjv_note(book, c)}|{book.chapter_label(c)}]]"
            if secs:
                line += " — " + "; ".join(secs)
            out.append(line)
    props = OrderedDict([
        ("tags", ["bible/book", book.testament_tag, book.genre_tag]),
        ("book", book.name), ("testament", book.testament), ("genre", book.group),
        ("author", book.author), ("chapters", book.chapters),
        ("prev", f"[[{prev.name}]]" if prev else None), ("next", f"[[{nxt.name}]]" if nxt else None),
        ("source", "; ".join(sources)),
    ])
    write(BIBLE / "KJV" / book.name / f"{book.name}.md", props, "\n".join(out))


def write_home():
    out = ["The King James Version with Strong's numbers, the Hebrew, Aramaic and Greek texts, two "
           "public-domain study Bibles' notes, a lexicon, and the people and places of Scripture. "
           "Church history lives in [[History]].",
           "\n- **Study notes:** Scofield Reference Bible (1917) and Geneva Bible (1599)",
           "- **Lexicon:** Strong's numbers, e.g. [[H835]] or [[G3056]]",
           "- **People and places:** from STEPBible's TIPNR, e.g. [[Moses]] or [[Nazareth]]"]
    for testament, nt in (("Old Testament", False), ("New Testament", True)):
        out.append(f"\n## {testament}")
        groups = OrderedDict()
        for b in BOOKS:
            if b.nt == nt:
                groups.setdefault(b.group, []).append(b)
        for g, bs in groups.items():
            out.append(f"\n### {g}\n")
            out.append(" · ".join(f"[[{b.name}]]" for b in bs))
    props = OrderedDict([("tags", ["bible/home"]), ("source", "Claude summary")])
    write(BIBLE / "Bible.md", props, "\n".join(out))


# ----------------------------------------------------------------------------- folder notes
# Every folder has a note of its own name, which the site opens when the folder is clicked.
# Per-book folders outside KJV add the folder's kind, so [[John]] stays the book page:
# Original/John/John (Original).md, Study Notes/Scofield/John/John (Scofield).md.

def _chapter_number(path):
    m = re.search(r" (\d+) \(", path.stem)
    return int(m.group(1)) if m else 0


def _book_lists(link):
    out = []
    for testament, nt in (("Old Testament", False), ("New Testament", True)):
        out.append(f"\n## {testament}")
        groups = OrderedDict()
        for b in BOOKS:
            if b.nt == nt:
                groups.setdefault(b.group, []).append(b)
        for g, bs in groups.items():
            links = [link(b) for b in bs]
            links = [x for x in links if x]
            if links:
                out.append(f"\n### {g}\n")
                out.append(" · ".join(links))
    return out


def write_folder_notes():
    index = OrderedDict([("tags", ["bible/index"]), ("source", "Claude summary")])

    # KJV
    write(BIBLE / "KJV" / "KJV.md", index, "\n".join([
        "The King James Version (1769 Oxford text, public domain), with every word linked to its "
        "Strong's number in the [[Lexicon]]. Each chapter lists cross references, the people and "
        "places in each verse, and links to the [[Original]] text and the [[Study Notes]].",
        "\nWords in *italics* were supplied by the translators; LORD and GOD in capitals stand for "
        "the divine name.",
        *_book_lists(lambda b: f"[[{b.name}]]" if (BIBLE / "KJV" / b.name / f"{b.name}.md").exists() else None),
    ]))

    # Original
    orig = BIBLE / "Original"
    write(orig / "Original.md", index, "\n".join([
        "The Hebrew and Aramaic Old Testament (Leningrad Codex) and the Greek New Testament, word by "
        "word with English glosses and Strong's numbers, from STEPBible's TAHOT and TAGNT (CC BY 4.0). "
        "Greek chapters note where the main printed editions differ. Each verse links back to the "
        "[[KJV]].",
        *_book_lists(lambda b: f"[[{b.name} (Original)|{b.name}]]" if (orig / b.name).is_dir() else None),
    ]))
    for d in sorted(p for p in orig.iterdir() if p.is_dir()):
        b = BY_NAME[d.name]
        chapters = sorted((f for f in d.glob("*.md") if _chapter_number(f)), key=_chapter_number)
        langs = []
        for f in chapters:
            lang = f.stem.rsplit("(", 1)[1].rstrip(")")
            if lang not in langs:
                langs.append(lang)
        props = OrderedDict([
            ("book", f"[[{b.name}]]"), ("testament", "New" if b.nt else "Old"),
            ("tags", ["bible/index", b.testament_tag] + [f"bible/lang/{x.lower()}" for x in langs]),
            ("language", langs),
            ("source", "STEPBible TAHOT / TAGNT (CC BY 4.0); index by Claude summary"),
        ])
        lines = [f"The {' and '.join(langs)} text of [[{b.name}]], chapter by chapter. "
                 f"The KJV is at [[{b.name}]].", "\n## Chapters\n",
                 " · ".join(f"[[{f.stem}|{_chapter_number(f)}]]" for f in chapters)]
        write(d / f"{b.name} (Original).md", props, "\n".join(lines))

    # Study notes
    sn = BIBLE / "Study Notes"
    write(sn / "Study Notes.md", index, "\n".join([
        "Two public-domain study Bibles' notes, one note per chapter, each keyed to its KJV verse:",
        "\n- [[Scofield]]: the Scofield Reference Bible (1917), with book introductions and outlines. "
        "This is the original 1917 edition, not the copyrighted 1967 New Scofield.",
        "- [[Geneva]]: the notes of the Geneva Bible (1599 edition), the study Bible of the English "
        "Reformation. They were written for the Geneva translation, so the words they quote can "
        "differ slightly from the KJV.",
    ]))
    about = {
        "Scofield": ("The notes of the Scofield Reference Bible (1917), by C. I. Scofield: book "
                     "introductions, outlines, and notes on verses. Public domain; CrossWire SWORD module.",
                     "Scofield Reference Bible notes (1917), public domain; index by Claude summary"),
        "Geneva": ("The marginal notes of the Geneva Bible (1599), with each book's Argument. Public "
                   "domain; CrossWire SWORD module, verse-keyed by samueldotj/bible-commentaries.",
                   "Geneva Bible notes (1599), public domain; index by Claude summary"),
    }
    for kind, (text, source) in about.items():
        kdir = sn / kind
        if not kdir.is_dir():
            continue
        write(kdir / f"{kind}.md", index, "\n".join([
            text,
            *_book_lists(lambda b: f"[[{b.name} ({kind})|{b.name}]]" if (kdir / b.name).is_dir() else None),
        ]))
        for d in sorted(p for p in kdir.iterdir() if p.is_dir()):
            b = BY_NAME[d.name]
            chapters = sorted((f for f in d.glob("*.md") if _chapter_number(f)), key=_chapter_number)
            props = OrderedDict([
                ("book", f"[[{b.name}]]"), ("testament", "New" if b.nt else "Old"),
                ("commentary", kind), ("tags", ["bible/index", b.testament_tag]), ("source", source),
            ])
            first = f"{b.name} 1 ({kind})"
            heading = f"Introduction to {b.name}" if kind == "Scofield" else "The Argument"
            intro = ""
            if (d / f"{first}.md").exists() and f"## {heading}" in (d / f"{first}.md").read_text(encoding="utf-8"):
                intro = f"\n**{'Introduction' if kind == 'Scofield' else 'Argument'}:** [[{first}#{heading}|{heading}]]\n"
            lines = [f"The {kind} notes on [[{b.name}]], chapter by chapter.", intro, "## Chapters\n",
                     " · ".join(f"[[{f.stem}|{_chapter_number(f)}]]" for f in chapters)]
            write(d / f"{b.name} ({kind}).md", props, "\n".join(lines))

    # Lexicon
    lex = BIBLE / "Lexicon"
    n_h = sum(1 for _ in lex.glob("H*.md"))
    n_g = sum(1 for _ in lex.glob("G*.md"))
    write(lex / "Lexicon.md", index, "\n".join([
        f"One note per Strong's number: {n_h:,} Hebrew and Aramaic entries (H) and {n_g:,} Greek "
        "entries (G). Every word in the [[KJV]] text links to its entry, and each entry lists the "
        "lemma, transliteration, part of speech, gloss and a definition.",
        "\n- **Hebrew and Aramaic:** definitions from Brown-Driver-Briggs (1906) and Strong's "
        "dictionary (1890), via Open Scriptures; lemma and gloss from STEPBible's TBESH.",
        "- **Greek:** definitions from Abbott-Smith (1922) or the Middle Liddell (1889), via "
        "STEPBible's TBESG.",
        "\nTo find a word, open it from a verse, or search for the English word or the Strong's "
        "number. For example: [[H430]] (God), [[H3068]] (LORD), [[H2617]] (mercy), [[G26]] (love), "
        "[[G3056]] (word), [[G4102]] (faith), [[G5485]] (grace).",
    ]))

    # People and places
    pp = BIBLE / "People and Places"
    ents = [e for e in tipnr().values() if (pp / f"{e.name}.md").exists()]
    lines = [f"{sum(1 for e in ents if e.kind == 'person'):,} people and "
             f"{sum(1 for e in ents if e.kind == 'place'):,} places named in Scripture, from "
             "STEPBible's TIPNR (CC BY 4.0). Each note has a summary, family links and key verses, and "
             "the [[KJV]] lists them under each verse."]
    for kind, title in (("person", "Most-mentioned people"), ("place", "Most-mentioned places")):
        top = sorted((e for e in ents if e.kind == kind), key=lambda e: -len(e.refs()))[:40]
        lines += [f"\n## {title}\n", " · ".join(f"[[{e.name}]]" for e in top)]
    write(pp / "People and Places.md", index, "\n".join(lines))


# ----------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("chapters", nargs="*", help='e.g. "Psalms 1" "John 1"')
    ap.add_argument("--book", action="append", default=[])
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--folders", action="store_true", help="only (re)write the folder notes")
    a = ap.parse_args()
    load_versification()
    if a.folders:
        write_folder_notes()
        return
    todo = []
    for c in a.chapters:
        name, _, n = c.rpartition(" ")
        todo.append((BY_NAME[name], int(n)))
    for name in a.book:
        b = BY_NAME[name]
        todo.extend((b, c) for c in range(1, b.chapters + 1))
    if a.all:
        todo = [(b, c) for b in BOOKS for c in range(1, b.chapters + 1)]
    needed_lex, needed_people = set(), set()
    intros = {}
    for book, ch in todo:
        print(f"chapter {book.name} {ch}", file=sys.stderr)
        intro = write_kjv_chapter(book, ch, needed_lex, needed_people)
        if ch == 1:
            intros[book.name] = intro
    for book in {b for b, _ in todo}:
        intro = intros.get(book.name)
        if intro is None and book.name not in intros:
            intro, _ = scofield_chapter(book, 1)
        write_book(book, intro)
    write_home()
    print(f"lexicon entries: {len(needed_lex)}", file=sys.stderr)
    for lid in sorted(needed_lex):
        write_lexicon(lid)
    ents = tipnr()
    print(f"people/places: {len(needed_people)}", file=sys.stderr)
    for uid in sorted(needed_people):
        write_entity(ents[uid])
    write_folder_notes()
    report = ROOT / ".cache" / "build-report.txt"
    report.write_text("\n".join(LOG) + "\n", encoding="utf-8")
    print(f"{len(LOG)} report lines in {report}", file=sys.stderr)


if __name__ == "__main__":
    main()
