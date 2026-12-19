"""The 66 books: names, codes used by each source, testament, group, traditional author.

Author and genre values are traditional attributions summarised by Claude, not quoted from a source.
"""

# name, OSIS (OpenBible), STEP 3-letter, USFM, short display abbreviation, group, author
_BOOKS = [
    ("Genesis", "Gen", "Gen", "GEN", "Gen", "Law", "Moses (traditional)"),
    ("Exodus", "Exod", "Exo", "EXO", "Exod", "Law", "Moses (traditional)"),
    ("Leviticus", "Lev", "Lev", "LEV", "Lev", "Law", "Moses (traditional)"),
    ("Numbers", "Num", "Num", "NUM", "Num", "Law", "Moses (traditional)"),
    ("Deuteronomy", "Deut", "Deu", "DEU", "Deut", "Law", "Moses (traditional)"),
    ("Joshua", "Josh", "Jos", "JOS", "Josh", "History", "Joshua (traditional)"),
    ("Judges", "Judg", "Jdg", "JDG", "Judg", "History", "Samuel (traditional)"),
    ("Ruth", "Ruth", "Rut", "RUT", "Ruth", "History", "Samuel (traditional)"),
    ("1 Samuel", "1Sam", "1Sa", "1SA", "1 Sam", "History", "Samuel, Nathan and Gad (traditional)"),
    ("2 Samuel", "2Sam", "2Sa", "2SA", "2 Sam", "History", "Nathan and Gad (traditional)"),
    ("1 Kings", "1Kgs", "1Ki", "1KI", "1 Kgs", "History", "Jeremiah (traditional)"),
    ("2 Kings", "2Kgs", "2Ki", "2KI", "2 Kgs", "History", "Jeremiah (traditional)"),
    ("1 Chronicles", "1Chr", "1Ch", "1CH", "1 Chr", "History", "Ezra (traditional)"),
    ("2 Chronicles", "2Chr", "2Ch", "2CH", "2 Chr", "History", "Ezra (traditional)"),
    ("Ezra", "Ezra", "Ezr", "EZR", "Ezra", "History", "Ezra (traditional)"),
    ("Nehemiah", "Neh", "Neh", "NEH", "Neh", "History", "Nehemiah (traditional)"),
    ("Esther", "Esth", "Est", "EST", "Esth", "History", "Unknown (Mordecai, traditional)"),
    ("Job", "Job", "Job", "JOB", "Job", "Poetry", "Unknown"),
    ("Psalms", "Ps", "Psa", "PSA", "Ps", "Poetry", "David and others (traditional)"),
    ("Proverbs", "Prov", "Pro", "PRO", "Prov", "Poetry", "Solomon and others (traditional)"),
    ("Ecclesiastes", "Eccl", "Ecc", "ECC", "Eccl", "Poetry", "Solomon (traditional)"),
    ("Song of Solomon", "Song", "Sng", "SNG", "Song", "Poetry", "Solomon (traditional)"),
    ("Isaiah", "Isa", "Isa", "ISA", "Isa", "Prophets", "Isaiah"),
    ("Jeremiah", "Jer", "Jer", "JER", "Jer", "Prophets", "Jeremiah"),
    ("Lamentations", "Lam", "Lam", "LAM", "Lam", "Prophets", "Jeremiah (traditional)"),
    ("Ezekiel", "Ezek", "Ezk", "EZK", "Ezek", "Prophets", "Ezekiel"),
    ("Daniel", "Dan", "Dan", "DAN", "Dan", "Prophets", "Daniel"),
    ("Hosea", "Hos", "Hos", "HOS", "Hos", "Prophets", "Hosea"),
    ("Joel", "Joel", "Jol", "JOL", "Joel", "Prophets", "Joel"),
    ("Amos", "Amos", "Amo", "AMO", "Amos", "Prophets", "Amos"),
    ("Obadiah", "Obad", "Oba", "OBA", "Obad", "Prophets", "Obadiah"),
    ("Jonah", "Jonah", "Jon", "JON", "Jonah", "Prophets", "Jonah (traditional)"),
    ("Micah", "Mic", "Mic", "MIC", "Mic", "Prophets", "Micah"),
    ("Nahum", "Nah", "Nam", "NAM", "Nah", "Prophets", "Nahum"),
    ("Habakkuk", "Hab", "Hab", "HAB", "Hab", "Prophets", "Habakkuk"),
    ("Zephaniah", "Zeph", "Zep", "ZEP", "Zeph", "Prophets", "Zephaniah"),
    ("Haggai", "Hag", "Hag", "HAG", "Hag", "Prophets", "Haggai"),
    ("Zechariah", "Zech", "Zec", "ZEC", "Zech", "Prophets", "Zechariah"),
    ("Malachi", "Mal", "Mal", "MAL", "Mal", "Prophets", "Malachi"),
    ("Matthew", "Matt", "Mat", "MAT", "Matt", "Gospels and Acts", "Matthew (traditional)"),
    ("Mark", "Mark", "Mrk", "MRK", "Mark", "Gospels and Acts", "John Mark (traditional)"),
    ("Luke", "Luke", "Luk", "LUK", "Luke", "Gospels and Acts", "Luke (traditional)"),
    ("John", "John", "Jhn", "JHN", "John", "Gospels and Acts", "John the Apostle (traditional)"),
    ("Acts", "Acts", "Act", "ACT", "Acts", "Gospels and Acts", "Luke (traditional)"),
    ("Romans", "Rom", "Rom", "ROM", "Rom", "Paul's Letters", "Paul"),
    ("1 Corinthians", "1Cor", "1Co", "1CO", "1 Cor", "Paul's Letters", "Paul"),
    ("2 Corinthians", "2Cor", "2Co", "2CO", "2 Cor", "Paul's Letters", "Paul"),
    ("Galatians", "Gal", "Gal", "GAL", "Gal", "Paul's Letters", "Paul"),
    ("Ephesians", "Eph", "Eph", "EPH", "Eph", "Paul's Letters", "Paul"),
    ("Philippians", "Phil", "Php", "PHP", "Phil", "Paul's Letters", "Paul"),
    ("Colossians", "Col", "Col", "COL", "Col", "Paul's Letters", "Paul"),
    ("1 Thessalonians", "1Thess", "1Th", "1TH", "1 Thess", "Paul's Letters", "Paul"),
    ("2 Thessalonians", "2Thess", "2Th", "2TH", "2 Thess", "Paul's Letters", "Paul"),
    ("1 Timothy", "1Tim", "1Ti", "1TI", "1 Tim", "Paul's Letters", "Paul"),
    ("2 Timothy", "2Tim", "2Ti", "2TI", "2 Tim", "Paul's Letters", "Paul"),
    ("Titus", "Titus", "Tit", "TIT", "Titus", "Paul's Letters", "Paul"),
    ("Philemon", "Phlm", "Phm", "PHM", "Phlm", "Paul's Letters", "Paul"),
    ("Hebrews", "Heb", "Heb", "HEB", "Heb", "General Letters", "Unknown"),
    ("James", "Jas", "Jas", "JAS", "Jas", "General Letters", "James, brother of Jesus (traditional)"),
    ("1 Peter", "1Pet", "1Pe", "1PE", "1 Pet", "General Letters", "Peter"),
    ("2 Peter", "2Pet", "2Pe", "2PE", "2 Pet", "General Letters", "Peter"),
    ("1 John", "1John", "1Jn", "1JN", "1 John", "General Letters", "John the Apostle (traditional)"),
    ("2 John", "2John", "2Jn", "2JN", "2 John", "General Letters", "John the Apostle (traditional)"),
    ("3 John", "3John", "3Jn", "3JN", "3 John", "General Letters", "John the Apostle (traditional)"),
    ("Jude", "Jude", "Jud", "JUD", "Jude", "General Letters", "Jude, brother of James (traditional)"),
    ("Revelation", "Rev", "Rev", "REV", "Rev", "Prophecy", "John the Apostle (traditional)"),
]

GROUP_SLUG = {
    "Law": "law", "History": "history", "Poetry": "poetry", "Prophets": "prophets",
    "Gospels and Acts": "gospels-and-acts", "Paul's Letters": "pauls-letters",
    "General Letters": "general-letters", "Prophecy": "prophecy",
}


class Book:
    def __init__(self, idx, row):
        (self.name, self.osis, self.step, self.usfm, self.abbr, self.group, self.author) = row
        self.idx = idx  # 0-based canonical order
        self.nt = idx >= 39
        self.testament = "New Testament" if self.nt else "Old Testament"
        self.testament_tag = "bible/nt" if self.nt else "bible/ot"
        self.genre_tag = "bible/genre/" + GROUP_SLUG[self.group]
        self.chapters = 0       # filled from the KJV verse list
        self.verses = {}        # chapter -> verse count

    @property
    def number(self):
        return self.idx + 1

    @property
    def xmlbible_folder(self):
        return f"{self.number:02d}-{self.name.replace(' ', '')}"

    def chapter_label(self, ch):
        """Human label for a chapter: 'Psalm 23', 'John 1'."""
        return f"Psalm {ch}" if self.name == "Psalms" else f"{self.name} {ch}"

    def __repr__(self):
        return f"<Book {self.name}>"


BOOKS = [Book(i, r) for i, r in enumerate(_BOOKS)]
BY_NAME = {b.name: b for b in BOOKS}
BY_OSIS = {b.osis: b for b in BOOKS}
BY_STEP = {b.step: b for b in BOOKS}
BY_USFM = {b.usfm: b for b in BOOKS}

# Aliases seen in sources beyond the tables above.
BY_OSIS.update({"Psa": BY_NAME["Psalms"], "Psalm": BY_NAME["Psalms"], "Phm": BY_NAME["Philemon"]})

# SWORD-style abbreviations (Scofield module, Creeds.json): these need a fixed answer;
# everything else resolves to the first book, in canonical order, whose name starts with it.
_SWORD_FIXED = {
    "mt": "Matthew", "mat": "Matthew", "mr": "Mark", "mk": "Mark", "mrk": "Mark", "lu": "Luke",
    "lk": "Luke", "jn": "John", "joh": "John", "jhn": "John", "ro": "Romans", "phm": "Philemon",
    "phlm": "Philemon", "php": "Philippians", "phil": "Philippians", "jas": "James", "jud": "Judges",
    "jdg": "Judges", "judg": "Judges", "jude": "Jude", "ps": "Psalms", "psa": "Psalms",
    "psalm": "Psalms", "pr": "Proverbs", "pro": "Proverbs", "prov": "Proverbs", "ec": "Ecclesiastes",
    "so": "Song of Solomon", "sos": "Song of Solomon", "song": "Song of Solomon", "sng": "Song of Solomon",
    "ca": "Song of Solomon", "is": "Isaiah", "eze": "Ezekiel", "ezk": "Ezekiel", "ezek": "Ezekiel",
    "ho": "Hosea", "joe": "Joel", "jol": "Joel", "am": "Amos", "ob": "Obadiah", "jon": "Jonah",
    "na": "Nahum", "nah": "Nahum", "nam": "Nahum", "zep": "Zephaniah", "zec": "Zechariah",
    "ge": "Genesis", "gen": "Genesis", "ex": "Exodus", "exo": "Exodus", "le": "Leviticus",
    "nu": "Numbers", "de": "Deuteronomy", "deu": "Deuteronomy", "jos": "Joshua", "josh": "Joshua",
    "ru": "Ruth", "es": "Esther", "est": "Esther", "ne": "Nehemiah", "ac": "Acts", "ga": "Galatians",
    "re": "Revelation", "rev": "Revelation", "1jo": "1 John", "2jo": "2 John", "3jo": "3 John",
    "1jn": "1 John", "2jn": "2 John", "3jn": "3 John", "jo": "John", "job": "Job", "ma": "Malachi",
    "tit": "Titus", "heb": "Hebrews", "he": "Hebrews",
}


def sword_book(abbr):
    a = abbr.lower().replace(" ", "").replace(".", "")
    if a in _SWORD_FIXED:
        return BY_NAME[_SWORD_FIXED[a]]
    for b in BOOKS:
        if b.name.lower().replace(" ", "").startswith(a):
            return b
    for b in BOOKS:  # OSIS forms such as 1Kgs, 1Thess
        if b.osis.lower() == a or b.step.lower() == a:
            return b
    return None
