# Model: how the New Brunswick source is read

This register declares every modelling decision the generator
(`tools/generate.py`) makes, before any headline number is
published. It follows the verification standard in CHARTER.md:
the generator declares its assumptions in writing, a golden corpus
written by hand from the raw source tests them, and a model audit
separate from the verifier hunts for classes of material the
rules misread. No headline number is final until the golden
corpus passes and the model audit has reported on each item here.

## The source

- Official source: Acts and Regulations of New Brunswick,
  https://laws.gnb.ca/, published by the King's Printer for
  New Brunswick. Reproduction terms are recorded in
  LICENSE-NOTE.md; the licence gate passed on 2026-12-11.
- Each consolidated Act and regulation is one HTML page per
  language: `/en/showfulldoc/cs/<chapter>` and
  `/fr/showfulldoc/cs/<chapter>` for Acts, `cr` in place of `cs`
  for regulations. The catalogue is enumerated from the site's
  own titles index (`/en/titles?corpus=...&selection=<letter>`).
- The pages are Arbortext HTML. Elements carry structural ids
  that are identical in the English and French versions of an
  instrument. Structure is read from those ids, not inferred
  from prose layout.
- Both languages are modelled separately and in full. English
  and French are equally authoritative for New Brunswick law;
  neither is treated as a translation layer. Structural
  differences between the two versions are published in
  results/divergences.csv.
- Consolidation date: the pages fetched are the current
  consolidations served on the fetch date recorded in
  src-data/manifest.json.

## Structure rules

- S1. A `div` with id `se:<label>` is a section. An underscore in
  the id is a decimal point in the printed label (`se:1_1` is
  section 1.1).
- S2. A descendant element with id `se:<label>-<suffix>` is a
  subdivision of that section. Suffixes: `ss:<n>` subsection,
  `p<n>:<x>` paragraph, deeper suffixes joined in order
  (`ss:1-p1:a` is (1)(a)). The recorded subdivision is
  `kind:designator`, for example `ss:(1)`, `p:(1)(a)`.
  Underscores in id numbers are decimal points in print
  (`ss:2_2` is subsection (2.2)). The first paragraph level
  is kind `p`; a paragraph level below it is a subparagraph,
  kind `sp`. A definition element may carry several quoted
  terms (a term and its verb form); the defined term is the
  whole set joined as printed ("communication and
  communicate", "communication et communiquer"). These
  readings were confirmed against the hand-written golden
  corpus, which caught all three in its first run.
- S3. A descendant with id `se:<label>-df:<slug>` is a
  definition. The defined term is the quoted text inside it
  (the `span.text-current` term), not the slug.
- S4. A `div` with id `sc-nb:<n>` opens the Nth schedule
  context. Every section after it, until the next schedule or
  the end of the document, has context `schN`. All other
  sections have context `body`. Read with S9: on this source
  the schedules themselves carry no `se:` sections, so in the
  generated records every section in fact sits in the `body`
  context and no `schN` context occurs. The context machinery
  stands because identity is defined over it, and the golden
  corpus records the schedule cases that show it.
- S5. Section identity is the pair (context, label), never the
  label alone. Schedules restart numbering (federal lesson 4).
  Duplicate (context, label) pairs inside one instrument are
  published in results/duplicates.csv.
- S6. Parts (`PART I`, `PARTIE I`) are headings only. They do
  not restart numbering in this source and are not part of
  section identity. If the model audit finds an instrument
  where a part restarts numbering, this rule must be revisited
  before numbers are published.
- S7. Historical notes (`div.body.historicalnote`) are counted
  (results/counts.json, `notesExcluded`) and excluded from the
  text that references are extracted from. Their citations
  record amendment history and belong to the amending
  instruments, not to this one (federal lesson 1, block
  attribution). The same exclusion applies to any
  amendments-not-in-force or related-provisions material the
  source marks as a note block; the model audit samples the
  largest note blocks to confirm the marking is complete.
- S8. Text inside `<table>` elements is not body text for
  reference extraction. References found there form the
  separate table class (federal lesson 3), counted in
  results/table-refs.csv and never mixed into the main classes.
- S12. The site embeds previous-version snapshots of
  amended provisions as sibling elements whose id carries
  `-pv-nb:<n>` (6,860 of them in the corpus). They print the
  former text, not the current text. They are excluded from
  the structure (they are not subdivisions or definitions)
  and from the text references are extracted from. The
  verifier's definition count caught the first build
  recording five snapshot elements as definitions in one
  section of the Cost of Credit Disclosure Act.
- S11. A section repealed in full prints only its heading
  and a repeal note. It stays in the section list (its
  position is printed in the consolidation) but carries no
  operative text, so no references are extracted from it.
  A repealed subsection inside a live section keeps its
  designator and is recorded the same way: the printed
  position exists, and references into it resolve to it.
  The model audit raised both cases; this rule settles them.
- S10. A definition element is a unit: elements nested
  inside it (its own paragraphs, id `...-df:<slug>-p1:a`)
  are part of the definition, not subdivisions of the
  section. A repealed definition stub, an element whose
  only content is the term and a repeal note (marked
  `repealed-parent-text` on the site), is not a current
  definition and is not recorded. The stub test reads the
  element's own text, excluding nested subdivision
  elements, and the body verbs it accepts are "means",
  "includes", "désigne", "s'entend" and "comprend", matched
  on word boundaries ("means," with a comma is a body: the
  Mental Health Services Act's "nearest relative ... means,
  in the case of a child ..."): a live
  definition can contain a repealed paragraph (the
  Consumer Product Warranty and Liability Act's "business",
  whose paragraph (c) is repealed), and the marker inside
  that paragraph does not condemn the whole definition.
  The independent verifier found the first build counting a
  definition's paragraphs as definitions; this rule is the
  fix, applied in both the generator and the verifier's raw
  count.
- S9. Schedule provisions carry no `se:` ids on this site
  (the golden corpus confirmed this on two instruments):
  the Convention articles inside Schedule A of the
  International Wills Act are plain HTML. They are not
  modelled as sections, references inside schedule text are
  not extracted, and a reference to a schedule as a whole
  ("under Schedule A") is not a provision citation. A
  schedule that contains a table is still scanned for the
  table reference class. This is a stated scope limit, not
  a silent gap: the golden cases record it.

## Reference rules

- R1. External references come first from the site's own
  hyperlinks: an `a.hyperlien` (any anchor) whose href is
  `/en/document/(cs|cr)/<id>` in English or
  `/fr/document/(lc|rc)/<id>` in French names the target
  instrument exactly (the model audit counted 22,248 lc and
  1,780 rc hrefs in the French pages). The target recorded
  is the chapter or regulation id in the href, URL-decoded,
  with trailing whitespace (some hrefs end in `%20`) and
  slashes trimmed.
  Hyperlinks in the site's navigation menus are outside
  section elements and are never seen by the extractor, which
  only scans inside section elements.
- R2. Internal references come from text patterns, applied to
  the section's text (notes and tables excluded): English
  `section`, `subsection`, `paragraph`, `clause`, `subclause`
  followed by a label; French `article`, `paragraphe`,
  `alinéa`, `disposition` followed by a label. The recorded
  target is the section label only; subdivision designators
  in the citation do not change the target section.
- R2a. Name attachment. A provision citation whose text
  attaches it to a named instrument is an external reference
  to that instrument, never an internal one: English
  "section 28 of the Assessment Act", French "article 172 de
  la Loi sur la gouvernance locale". The name is resolved
  against the same language's title index; a name that
  resolves to no instrument in the index is recorded as the
  name as written and is an external fault (R6). "of the Act"
  in a regulation names the enabling Act: the generator
  reads the enabling Act from the regulation's own
  front-matter enactment line ("under section ... of the
  ... Act" / "En vertu de ... de la Loi ...") and resolves it
  the same way; when no enabling Act can be read, the target
  is recorded as "the Act" / "la Loi" and is a fault. "of the
  Act" inside an Act, and "of this Act" / "de la présente
  loi" anywhere, name the instrument itself and stay
  internal. This rule was added after the first full parse:
  91 percent of the first run's internal faults carried a
  named-instrument attachment in the citing sentence.
  Refinements from the second parse's fault sample: a ranged
  citation may carry "inclusivement" / "inclusive" before the
  attachment; a French attachment may name a Règlement as
  well as a Loi or a Code; a captured name that contains
  digits or parentheses, runs over 70 characters, or (in
  French) does not have the shape of a title is not a name
  and the citation falls back to the bare-Act rule; and in
  an amending Act (title "An Act to Amend the X Act" / "Loi
  modifiant la Loi ..."), "of the Act" names the amended
  instrument read from the title, which is the
  block-attribution rule of federal lesson 1 applied to
  amendment text. A regulation's enabling Act is also read
  from its header line ("NEW BRUNSWICK REGULATION <n> under
  the X Act") when the enactment line does not name it.
- R2b. Sentence-level attachment. When a sentence attaches
  its citations to a named instrument at the end of a list
  ("sections 6 to 10, subsection 15(2), sections 21 to 25
  and Schedules II and III of the Federal Guidelines"), every
  citation in that sentence with no attachment of its own
  takes the sentence's attachment. The bare-Act sentence
  rule follows R2a (enabling Act in a regulation, amended
  instrument in an amending Act, otherwise internal).
- R2c. A bare subsection citation inside a section
  ("Subsection (1) does not apply to the Education Act",
  inside section 3) cites that section's own subsection, so
  it is recorded as an internal reference to the citing
  section itself. The golden corpus records one in each
  language (Official Languages Act, section 3). A bare cite
  that names its section ("subsection (1) of section 5") is
  an ordinary citation under R1, not this rule.
- R3. Ranged citations are split into individual labels before
  any comparison or resolution (federal lesson 2): English
  `sections 5 to 8`, French `articles 5 à 8`, and hyphenated
  forms expand to 5, 6, 7, 8 when both endpoints are plain
  integers and the span is at most 40. A range with decimal
  endpoints is recorded as its two endpoints only, and the
  model audit samples ranged citations to check this.
- R3a. List continuations belong to the citation: in
  "sections 27 and 28" and "articles 36 et 41" the later
  items carry no keyword of their own and are recorded with
  the same attachment as the first item. The golden corpus
  caught this in the Official Languages Act (sections 33
  and 45).
- R4. An internal reference resolves when the (context, label)
  pair it names is in the citing instrument's section list.
  A citation that names no schedule resolves in the citing
  section's own context (the position form in NbLaw/Basic.lean
  states this exactly; the generator mirrors it).
- R5. Definition references come from `definition of "X"` /
  `definition "X" means` and `définition de « X »` patterns.
  A definition reference is a fault when the term is not
  defined in the same instrument. Terms defined in another
  instrument (for example the enabling Act of a regulation)
  are faults by design: this check is local scope only, and
  the README says so.
- R6. An external reference is a fault when its target id is
  not in the same language's instrument index. This is the
  published named-chapter-not-in-index class: it includes
  citations to repealed instruments, to federal law, and to
  documents the site links outside the consolidated
  collection. The fault list does not distinguish those
  sub-classes; the fault-composition measurement samples the
  list and reports the shares it finds.
- R7. Each (site, target) pair is recorded once per instrument
  per class. Repeated citations of the same target from the
  same section are one record. Citations from different
  sections are separate records.
- R8. Front-matter references (before the first section) are
  recorded with site `frontmatter` and resolve in the `body`
  context.

## What is excluded, and why

- Repealed instruments: the titles index used for the
  catalogue lists the current consolidated collection.
  Repealed Acts and regulations have their own index on the
  site and are out of scope, as in the other provinces.
- Annual (sessional) Acts not yet consolidated into a chapter
  of the current collection are out of scope until the site
  consolidates them.
- PDF and EPUB renditions are not parsed. The HTML full text
  is the source of record for this build.
- No rules layer. This build is structure and references only,
  as in the federal and other provincial builds.

## The gate

Headline numbers in the README come only from
results/counts.json, written by the generator, after:

1. the golden corpus in golden/ passes
   (`python3 tools/check-golden.py`), including one Act with a
   schedule, one with note blocks, one with ranged citations,
   and one table-heavy regulation;
2. the model audit (MODEL-AUDIT.md) has read the raw source
   behind S5-S8 and R1-R3 and reported per item;
3. the independent verifier has re-derived the counts from the
   cached source by a route that does not reuse the generator's
   parse, and the judge has recorded a verdict in
   VERIFICATION.md.
