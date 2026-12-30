# Bible App vault

An Obsidian vault of public-domain Bible and church-history notes, also published as a Quartz site on GitHub Pages. This file describes the layout, naming, properties and link formats. Keep it current when they change.

## Rules

- **Public domain or openly licensed content only.** No ESV, no MacArthur, no 1967 New Scofield, nothing copyrighted. Do not fetch or add copyrighted text. CC BY sources (STEPBible, OpenBible.info, Open Scriptures) are allowed, with attribution (see `site/index.md`, "Sources and licences").
- STEPBible's Hebrew brief lexicon (TBESH) takes its definitions from Online Bible's Abridged BDB, which is copyrighted. Use only its lemma, transliteration, gloss and part of speech; Hebrew definitions come from the full BDB (1906) and Strong's (1890).
- Anything Claude writes itself is marked `source: Claude summary`.
- No URLs in properties.
- Only `Bible/` and `History/` are published (an allowed list in `.github/workflows/deploy.yml`). Nothing else in the vault reaches the site.

## Folder layout

```
Bible/
  Bible.md                                   home: 66 books by testament and group
  KJV/KJV.md                                 folder note
  KJV/<Book>/<Book>.md                       book page (the book folder's note)
  KJV/<Book>/<Book> <n> (KJV).md             chapter
  Original/Original.md, Original/<Book>/<Book> (Original).md      folder notes
  Original/<Book>/<Book> <n> (Hebrew|Aramaic|Greek).md
  Study Notes/Study Notes.md, Scofield/Scofield.md, Geneva/Geneva.md   folder notes
  Study Notes/Scofield/<Book>/<Book> (Scofield).md                 folder note
  Study Notes/Scofield/<Book>/<Book> <n> (Scofield).md
  Study Notes/Geneva/<Book>/<Book> (Geneva).md, <Book> <n> (Geneva).md
  People and Places/People and Places.md     folder note
  People and Places/<Name>.md
  Lexicon/Lexicon.md                         folder note
  Lexicon/<Strong's>.md                      H835.md, G3056.md
History/
  History.md                                 home: sections and a timeline
  Creeds/  Councils/  Confessions/  Catechisms/  Doctrines/  Heresies/  People/  Denominations/
                                             each with a folder note of the same name
scripts/                                     generators (see "Generating notes")
site/                                        Quartz config, layout and landing page
.obsidian/graph.json                         graph colour groups
```

## Naming

- Every folder has a note of its own name (`KJV/KJV.md`), or `<Folder> (<Qualifier>)` where the plain name is taken (`Original/John/John (Original).md`, since `John.md` is the book page). The site's explorer opens that note when the folder is clicked. Folder notes are generated (`build_vault.py --folders`, `build_history.py`), except `Bible.md` and `History.md`.
- Book names are the KJV names: `Psalms`, `Song of Solomon`, `1 Samuel`, `Revelation`. Psalm notes get an alias in the singular (`Psalm 23`).
- One original-language note per chapter, named by the chapter's main language. A chapter mixing Hebrew and Aramaic (e.g. Daniel 2) lists both in `language` and both language tags.
- Strong's numbers carry no leading zeros or disambiguation letters: `H835`, not `H0835G`. Prefix and suffix tags (H9000+) get no lexicon note.
- People and places use STEPBible TIPNR's name. When several share a name, the most-mentioned one keeps the plain name if it has at least three times as many mentions as the next; others get the role TIPNR gives (`Isaiah (prophet)`, `Joseph (Mary's husband)`) or, failing that, their first mention (`John (Matthew 16.17)`); two first mentioned in the same verse keep TIPNR's letter (`Azariah (2 Chronicles 29.12a)`). A name that equals a book name always gets a suffix. Fixed overrides: `Jesus Christ`, `John the Baptist`. File names never contain `: / \ | # ^ [ ]`.

## Tags

Nested tags; every note has exactly one type tag.

| Type | Tag |
|---|---|
| Book page | `bible/book` |
| KJV chapter | `bible/chapter` |
| Original-language chapter | `bible/original` |
| Lexicon entry | `bible/lexicon` |
| Person / place | `bible/person` / `bible/place` |
| Study note | `bible/studynote` |
| Creed / council / confession / catechism | `history/creed` / `history/council` / `history/confession` / `history/catechism` |
| Denomination / doctrine / heresy / person | `history/denomination` / `history/doctrine` / `history/heresy` / `history/person` |

Also: testament `bible/ot`, `bible/nt`; genre `bible/genre/law|history|poetry|prophets|gospels-and-acts|pauls-letters|general-letters|prophecy`; language `bible/lang/hebrew|aramaic|greek`; era `history/era/early-church` (to 590), `medieval` (590–1517), `reformation` (1517–1648), `post-reformation` (1648–1800), `modern` (from 1800). Home pages use `bible/home`, `history/home`; folder notes `bible/index`, `history/index`.

## Properties

| Note | Properties |
|---|---|
| Book | `book, testament, genre, author, chapters, prev, next, source` |
| KJV chapter | `aliases, book, chapter, testament, genre, translation, verses, prev, next, source` |
| Original | `book, chapter, testament, language, text, kjv, prev, next, source` |
| Study note | `book, chapter, testament, commentary, author, kjv, prev, next, verses_with_notes, source` |
| Lexicon | `strongs, lemma, transliteration, language, part_of_speech, gloss, source` |
| Person / place | `aliases, type, gender, strongs, also_called, first_mention, source` |
| History | `source` and `description` (one line, shown in the folder note) always; creeds, confessions and catechisms also `year, place, original_language, authors`; councils and heresies `year`; people `born, died` |
| Folder note | `tags, source`; Original folder notes also `book, testament, language` |

`book`, `kjv`, `prev` and `next` hold wikilinks (`"[[John]]"`). `source` names the work and its licence in words, never a URL. `author` on book pages is the traditional attribution, so it says "(traditional)" where authorship is not stated in the text.

## Link formats

| To | Format |
|---|---|
| Chapter | `[[John 1 (KJV)]]` |
| Verse | `[[John 1 (KJV)#^v14\|John 1:14]]` (block ID `^vN`; a psalm title is `^v0`) |
| Original verse | `[[John 1 (Greek)#^v14\|…]]` |
| Study note on a verse | `[[John 1 (Scofield)#Verse 14\|Scofield]]` (heading `## Verse N`, or `## Verses N–M` for a range) |
| Lexicon | `[[G3056\|Word]]` in KJV text, `[[G3056]]` elsewhere |
| Confession section | `[[Westminster Confession of Faith#^c8-1]]` (block ID `^c<chapter>-<section>`; Canons of Dort `^c1-A1`, heads 3–4 `^c34-…`) |
| Article | `[[Ten Theses of Berne#^a3]]` (block ID `^a<n>`, for documents in articles) |
| Catechism answer | `[[Westminster Shorter Catechism#^q33]]` (heading `### N. Question`, block ID `^q<n>`) |

## Note formats

- **KJV chapter:** navigation line; links to the original and both study notes; then per verse `**N** text ^vN`, every tagged word or phrase a Strong's link, supplied (italic) words in `*…*`, the divine name as `LORD`/`GOD`. Under each verse, as needed: `- **Refs:**` (top 5 OpenBible.info cross references by votes), `- **People & places:**`, `- **Notes:**` (Scofield/Geneva), `- **Hebrew|Greek:**` (link to the original verse). Poetry verses break into lines at `:` and `;`, and at commas before nor/and/but/that etc. The KJV prints whole verses, so these line breaks are editorial.
- **Original:** per verse `**N** text ^vN`, then one line per word: `- word: gloss · [[H835]]`. Hebrew notes give the Hebrew verse number when it differs (Psalm titles). Greek notes add, per word, the editions lacking it (`not in …`), other editions' readings (`variant …`) and spelling differences, from TAGNT.
- **Study notes:** `## Verse N` per verse with notes, starting with a link to the KJV verse. Scofield's book introduction sits in the chapter 1 note (`## Introduction to <Book>`); Geneva's "Argument" likewise. Geneva notes were written for the Geneva translation; the module keys them to the KJV verse and words, shown as `**(a)** “anchor words” — note`.

## Generating notes

```
scripts/fetch_sources.sh                         # downloads sources into .cache/sources/ (gitignored)
apt-get install -y diatheke                      # SWORD reader, for the Scofield module
python3 scripts/build_vault.py "Psalms 1" "John 1"   # or --book John, or --all
python3 scripts/slim_site.py public             # after a Quartz build: shared CSS and scripts
python3 scripts/build_vault.py --folders         # only the Bible folder notes
python3 scripts/build_history.py                 # creeds, confessions, catechisms from Creeds.json; History folder notes
```

Generated notes are overwritten on each run: change the generator, not the notes. Hand-written History notes (councils, doctrines, heresies, people, denominations, the summaries of confessions with no public-domain text, History.md) are not generated; every wikilink in them must resolve to an existing note, heading or block. `.cache/build-report.txt` lists skipped references and source corrections. Raw source files are never committed (STEPBible asks that its files not be reposted).

## Sources

| Content | Source |
|---|---|
| KJV text, Strong's numbers | KJV 1769 (public domain); CrossWire KJV module via xmlBible.org (DannyCarlton/xmlBible.org) |
| Hebrew (Leningrad Codex), Greek | STEPBible TAHOT, TAGNT (CC BY 4.0) |
| Lexicon | STEPBible TBESG (Abbott-Smith 1922 / Middle Liddell 1889 definitions), TBESH (lemma and gloss only); BDB 1906 and Strong's 1890 via Open Scriptures (CC BY 4.0 markup) |
| People and places | STEPBible TIPNR (CC BY 4.0) |
| Cross references | OpenBible.info (CC BY), via scrollmapper/bible_databases |
| Scofield 1917 | CrossWire SWORD `Scofield` v2.1 (Ubuntu package sword-comm-scofield) |
| Geneva 1599 notes | CrossWire SWORD `Geneva` v1.1, verse-keyed by samueldotj/bible-commentaries |
| Creeds, confessions, catechisms | NonlinearFruit/Creeds.json (public-domain texts only). Creeds.json marks everything public domain, but several English texts are modern copyrighted translations and are left out (Heidelberg, Belgic, Second Helvetic, Council of Orange, First Basel, Ignatius); the Apostles' Creed is the BCP 1662 text, not its 1988 ELLC one. `build_history.py` lists them. |

## Website

Quartz v4.5.2, built by `.github/workflows/deploy.yml` on every push to `main` and published to GitHub Pages. The workflow copies `Bible/`, `History/`, `site/index.md` and the `site/` config into a fresh Quartz checkout, so nothing else is published. To preview locally: clone Quartz into `.quartz/` (gitignored), copy the same files, and run `npx quartz build --serve`. After the build, `scripts/slim_site.py public` moves the CSS and scripts Quartz inlines into every page into shared files (about 300 MB saved) and cuts the search index `static/contentIndex.json` from 64 MB to about 10 MB: KJV chapters keep their verse text, History its full text, lexicon entries their first line, people and places their first 300 characters; original-language and study-note pages are found by title only. The workflow fails if the site passes 1000 MB.

`site/quartz/` holds Bible App versions of Quartz files, copied over the Quartz checkout before the build (written for v4.5.2: check them when upgrading Quartz):
- `components/scripts/explorer.inline.ts`: builds a folder's entries only when it is opened; a folder with a page of its own name (`John/John.md`, `Bible/Bible.md`) or `<Folder> (<Qualifier>)` (`John (Original).md`) opens that page when clicked; that page is listed first; books are in Bible order; in `Bible/` the folders run KJV, Original, Study Notes, People and Places, Lexicon (Lexicon last), and in `History/` as on its home page.
- `components/scripts/search.inline.ts`: builds the search index the first time search is opened, not on every page load.
- `styles/custom.scss`: the tinted liquid-glass look (a fixed coloured backdrop, frosted panels in light and dark mode (the page, sidebar, table of contents and footer), a sticky glass top bar and full-screen menu on phones); also lets the mouse wheel scroll the explorer over nested folders. The frost sits on each panel's `::before`, because `backdrop-filter` on the sidebar itself would trap the search box and phone menu, which are fixed-position children of it.
- `components/Footer.tsx`: the footer, "© 2026 Caedmon Julian. All rights reserved." and the Sources and licences and GitHub links. The notice covers the site's own work; the Bible texts and sources keep their own public-domain or CC BY status, so the Sources and licences link must stay.

The site has no graph view, backlinks, or date and reading-time line (removed in `site/quartz.layout.ts`): with about 26,000 pages they were too crowded or too slow.

## Obsidian

`.obsidian/graph.json` holds one colour group per type tag. Edit it with Obsidian closed, or reload Obsidian afterwards, because Obsidian rewrites the file from memory. To add these groups to an existing graph.json without losing its own: `python3 scripts/merge_graph_groups.py <vault>/.obsidian/graph.json`.

Obsidian's own file explorer sorts folders alphabetically, so the Bible order and Lexicon-last order are on the website only (a plugin such as Custom File Explorer sorting would be needed in Obsidian).
