"""Verse references and the vault's link formats.

Link formats (see CLAUDE.md):
  chapter   [[John 1 (KJV)]]
  verse     [[John 1 (KJV)#^v14|John 1:14]]
  original  [[John 1 (Greek)#^v14|...]]
  note      [[John 1 (Scofield)#Verse 14|Scofield]]
  lexicon   [[G3056|Word]]  /  [[H835]]
"""
import re
from books import BOOKS, BY_OSIS, BY_STEP, BY_USFM, sword_book


class Ref:
    __slots__ = ("book", "ch", "v", "ch2", "v2")

    def __init__(self, book, ch, v=None, ch2=None, v2=None):
        self.book, self.ch, self.v, self.ch2, self.v2 = book, ch, v, ch2, v2

    def valid(self):
        b = self.book
        if b is None or not (1 <= self.ch <= b.chapters):
            return False
        if self.v is not None and not (1 <= self.v <= b.verses.get(self.ch, 0)):
            return False
        return True

    def label(self, abbr=False, en="–"):
        name = self.book.abbr if abbr else self.book.name
        if self.book.name == "Psalms" and not abbr:
            name = "Psalm" if (self.ch2 in (None, self.ch)) else "Psalms"
        s = f"{name} {self.ch}"
        if self.v is not None:
            s += f":{self.v}"
        if self.ch2 is not None and self.ch2 != self.ch:
            s += f"{en}{self.ch2}" + (f":{self.v2}" if self.v2 is not None else "")
        elif self.v2 is not None and self.v2 != self.v:
            s += f"{en}{self.v2}"
        return s

    def link(self, text=None, abbr=False):
        """Wikilink to the KJV verse (or chapter); plain text if the reference is not in the KJV."""
        text = text or self.label(abbr=abbr)
        if not self.valid():
            return text
        target = kjv_note(self.book, self.ch)
        if self.v is not None:
            target += f"#^v{self.v}"
        return f"[[{target}|{text}]]"


def kjv_note(book, ch):
    return f"{book.name} {ch} (KJV)"


def original_note(book, ch, lang):
    return f"{book.name} {ch} ({lang})"


def study_note(book, ch, work):
    return f"{book.name} {ch} ({work})"


def lex_id(strong):
    """'H0835G' / 'H835' / 'G0746' -> 'H835' / 'G746'. None for non-lexical tags (H9xxx etc.)."""
    m = re.match(r"^([HG])0*(\d+)", strong or "")
    if not m:
        return None
    letter, num = m.group(1), int(m.group(2))
    if letter == "H" and num >= 9000:   # prefixes, suffixes and punctuation in TAHOT
        return None
    if num == 0:
        return None
    return f"{letter}{num}"


_DOT = re.compile(r"^([1-3]?[A-Za-z]+)\.(\d+)(?:\.(\d+))?$")


def parse_dotted(s, table):
    """'Gen.1.1', 'Jhn.1.14', 'JHN.1.14' (with table BY_OSIS / BY_STEP / BY_USFM)."""
    m = _DOT.match(s.strip())
    if not m:
        return None
    book = table.get(m.group(1))
    if book is None:
        return None
    return Ref(book, int(m.group(2)), int(m.group(3)) if m.group(3) else None)


def parse_dotted_range(s, table):
    """'Prov.8.22-Prov.8.30', 'JHN.3.16-18', 'JHN.3.36-4.2' -> Ref with an end."""
    a, _, b = s.partition("-")
    r = parse_dotted(a, table)
    if r is None or not b:
        return r
    parts = b.split(".")
    try:
        if len(parts) == 3:            # Book.ch.v
            r.ch2, r.v2 = int(parts[1]), int(parts[2])
        elif len(parts) == 2 and not parts[0].isdigit():   # Book.ch
            r.ch2, r.v2 = int(parts[1]), None
        elif len(parts) == 2:          # ch.v
            r.ch2, r.v2 = int(parts[0]), int(parts[1])
        elif len(parts) == 1 and parts[0].isdigit():
            r.ch2, r.v2 = r.ch, int(parts[0])
    except ValueError:
        r.ch2 = r.v2 = None
    if r.ch2 == r.ch and r.v2 == r.v:
        r.ch2 = r.v2 = None
    return r


_SWORD = re.compile(r"^\s*([1-3]?\s?[A-Za-z]+)\.?\s+(\d+)(?::(\d+)(?:-(\d+))?)?")


def parse_sword(s):
    """'joh 1:3-5', 'Is 10:21', '1co 1:24' -> Ref."""
    m = _SWORD.match(s)
    if not m:
        return None
    book = sword_book(m.group(1))
    if book is None:
        return None
    r = Ref(book, int(m.group(2)), int(m.group(3)) if m.group(3) else None)
    if m.group(4):
        r.ch2, r.v2 = r.ch, int(m.group(4))
    return r
