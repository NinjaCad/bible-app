#!/usr/bin/env bash
# Download every source the generator reads into .cache/sources/.
# All sources are public domain or openly licensed (see CLAUDE.md, "Sources").
set -euo pipefail
cd "$(dirname "$0")/.."
S=.cache/sources
mkdir -p "$S"/{step,scrollmapper,geneva,scofield,openscriptures,creeds,xmlbible}
RAW=https://raw.githubusercontent.com
get() { [ -s "$2" ] || curl -fsSL --retry 4 -o "$2" "$1"; }

# STEPBible-Data (CC BY 4.0, Tyndale House / STEPBible.org)
STEP=$RAW/STEPBible/STEPBible-Data/master
for f in \
  "Lexicons/TBESG - Translators Brief lexicon of Extended Strongs for Greek - STEPBible.org CC BY.txt" \
  "Lexicons/TBESH - Translators Brief lexicon of Extended Strongs for Hebrew - STEPBible.org CC BY.txt" \
  "Proper Nouns/TIPNR - Translators Individualised Proper Names with all References - STEPBible.org CC BY.txt" \
  "Translators Amalgamated OT+NT/TAHOT Gen-Deu - Translators Amalgamated Hebrew OT - STEPBible.org CC BY.txt" \
  "Translators Amalgamated OT+NT/TAHOT Jos-Est - Translators Amalgamated Hebrew OT - STEPBible.org CC BY.txt" \
  "Translators Amalgamated OT+NT/TAHOT Job-Sng - Translators Amalgamated Hebrew OT - STEPBible.org CC BY.txt" \
  "Translators Amalgamated OT+NT/TAHOT Isa-Mal - Translators Amalgamated Hebrew OT - STEPBible.org CC BY.txt" \
  "Translators Amalgamated OT+NT/TAGNT Mat-Jhn - Translators Amalgamated Greek NT - STEPBible.org CC-BY.txt" \
  "Translators Amalgamated OT+NT/TAGNT Act-Rev - Translators Amalgamated Greek NT - STEPBible.org CC-BY.txt"; do
  get "$STEP/${f// /%20}" "$S/step/$(basename "$f")"
done

# KJV verse list (versification check) and OpenBible.info cross references (CC BY, with votes)
get $RAW/scrollmapper/bible_databases/master/sources/en/KJV/KJV.json "$S/scrollmapper/KJV.json"
get $RAW/scrollmapper/bible_databases/master/sources/extras/cross_references.txt "$S/scrollmapper/cross_references.txt"

# Full BDB (1906, public domain text; Open Scriptures XML markup, CC BY 4.0)
for f in BrownDriverBriggs.xml LexicalIndex.xml HebrewStrong.xml; do
  get $RAW/openscriptures/HebrewLexicon/master/$f "$S/openscriptures/$f"
done

# Creeds, confessions and catechisms: public-domain texts only (see build_history.py for those left out;
# apostles_creed is fetched for its metadata, its text is the BCP 1662 one)
for f in apostles_creed irenaeus_rule_of_faith tertullians_rule_of_faith gregorys_declaration_of_faith nicene_creed \
         chalcedonian_definition athanasian_creed waldensian_confession zwinglis_67_articles \
         ten_theses_of_berne tetrapolitan_confession zwinglis_fidei_ratio first_helvetic_confession \
         consensus_tigurinus french_confession_of_faith scots_confession canons_of_dort \
         westminster_confession_of_faith london_baptist_1689 abstract_of_principles \
         westminster_shorter_catechism westminster_larger_catechism exposition_of_the_assemblies_catechism \
         1695_baptist_catechism matthew_henrys_scripture_catechism shorter_catechism_explained \
         keachs_catechism catechism_for_young_children puritan_catechism; do
  get $RAW/NonlinearFruit/Creeds.json/master/creeds/$f.json "$S/creeds/$f.json"
done

# Scofield Reference Notes 1917 (public domain): CrossWire SWORD module packaged by Ubuntu
if [ ! -d "$S/scofield/sw" ]; then
  ( cd "$S/scofield" && apt-get download sword-comm-scofield >/dev/null 2>&1 \
    && dpkg-deb -x sword-comm-scofield_*_all.deb x && mkdir -p sw \
    && cp -r x/usr/share/sword/* sw/ && printf "[Install]\nDataPath=%s/sw/\n" "$PWD" > sw/sword.conf )
fi
echo "Scofield needs the SWORD 'diatheke' tool: apt-get install -y diatheke"
