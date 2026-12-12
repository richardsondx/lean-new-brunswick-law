# Golden corpus: hand-written from the raw official source

These four files were written by hand from the cached official laws.gnb.ca HTML in
`src-data/docs/acts/` and `src-data/docs/regs/` (fetched Dec 12, 2026), with titles and
chapters checked against `src-data/catalogue.json`. No generator output was read or copied,
and `tools/generate.py` was not read.

## How each file was made

For each instrument, in English and in French:

1. Every `id="se:..."` and `id="sc-nb:..."` attribute was listed in document order
   (grep / a small throwaway extraction script used only to print the raw ids and the
   raw text around them).
2. The printed text around each id was read by eye to confirm the label, the order,
   the printed definition terms, and every internal cross-reference in the sections
   named in `refsScope`.
3. The JSON was then written from those hand-checked lists.

Notation:

- `label` is the section number as printed, with the underscore in the source id
  read as a decimal point: `se:5_01` is section 5.01, `se:43-ss:2_1` is subsection 43(2.1).
- `ctx` is `body` before any schedule div, and `schN` after the Nth `div id="sc-nb:N"`.
  In these four instruments no schedule contains any `se:` div, so no section carries
  a `schN` context. The schedules are described in `notes` instead. See the quirks below.
- `subs` entries are `kind:designator`, joined with `-` for nesting:
  `ss:(1)` subsection, `p:(a)` paragraph, `sp:(i)` subparagraph.
  Examples: `ss:(1)-p:(a)`, `p:(b)-sp:(ii)`, `p:(a.1)`.
- `defs` entries are the defined terms exactly as printed, without the quotation
  marks: for example `def` term `communication and communicate` in O-0.5 section 1.
  Definitions are listed under `defs`, not under `subs`.
- `internalRefs` entries carry `site`, `target`, `resolves`, and `lang`.
  Only references inside the same instrument are listed. References to other Acts
  (common inside definitions and in regulation preambles) are external and are excluded.

## The four cases

### `2011_c.179.json` - International Wills Act, 2011, c.179 (acts)

The small act with a schedule.

- Body sections: 2 in English, 2 in French (sections 1 and 2).
- Section 1 has 2 definitions in each language. Section 2 has subsections (1) to (4).
- Schedule A (`sc-nb:1`) reproduces the Convention Providing a Uniform Law on the Form
  of an International Will: Convention Articles I to XVI in roman numerals, then the
  Annex (Uniform Law) Articles 1 to 15 in arabic numerals. Numbering restarts twice
  inside the schedule, and none of it has `se:` ids.
- Block types covered: sections, section headings, subsections, definitions,
  historical notes, schedule, and a table inside the schedule (the certificate form
  under Article 10 of the Annex).

### `O-0.5.json` - Official Languages Act, O-0.5 (acts)

- Sections: 55 in English, 55 in French. The count is the top-level `se:` divs:
  sections 1 to 47 plus the inserted sections 1.1, 5.01, 5.1, 28.1, 41.1, 43.01,
  43.1 and 43.2. The last numbered section is 47.
- Section 1 has 12 definitions in each language. The English order is the English
  alphabetical order; the French order is the French alphabetical order, so the two
  lists are in different orders and the `df:` slugs differ between languages
  (for example English `se:1-df:citycite` first, French `se:1-df:peaceofficeragentdelapaix` first).
- Section 43 alone has 59 subdivisions, including decimal subsections such as
  (2.1), (4.5), (5.5), (10.1) and (17.2).
- Block types covered: sections, section headings, subsections, paragraphs,
  subparagraphs (section 45, paragraph (b)(i) and (b)(ii)), definitions, part
  headings (`ge:h_...` divs), and 32 historical notes in each language.
- `refsScope`: complete for sections 1 to 10 (including 1.1, 5.01 and 5.1) in both
  languages, plus the ranged and multi-section citations spotted anywhere in the Act:
  sections 27 to 29 at section 30, sections 27 and 28 at section 33, and
  sections 36 and 41 at section 45. Every one of these targets exists in the Act,
  so every listed reference has `resolves: true`. No unresolved internal reference
  was found in the scoped sections.

### `2013-38.json` - List of Species at Risk Regulation, 2013-38 (regs)

The table case, picked instead of the Motor Vehicle Act because its operative table
is complete in a small regulation.

- Sections: 3 in English, 3 in French (citation, listing, commencement). No
  subsections and no definitions.
- Schedule A (`sc-nb:1`) is one `<table>` and nothing else: species grouped under
  EXTIRPATED / ENDANGERED / THREATENED / SPECIAL CONCERN headings. The table has
  154 `<tr>` rows in the English file and 152 `<tr>` rows in the French file as
  counted in the raw HTML. The schedule table has no `se:` ids at all.
- Block types covered: sections, section headings, one historical note in each
  language, schedule, schedule table.

### `84-200.json` - Fees for Services Provided under the Liquor Control Act Regulation, 84-200 (regs)

The small regulation, read in full in both languages.

- Sections: 2 in English, 2 in French. Section 1 is the citation, section 2 sets
  the fee at one hundred dollars (cent dollars).
- No subsections, no paragraphs, no definitions, no historical notes, no schedule,
  and no internal cross-reference in either language. `internalRefs` is empty on
  purpose: that is the hand-checked result, not a gap.

## Source quirks found

- Schedules have no `se:` ids. In both schedule cases (2011, c.179 and 2013-38) the
  schedule opens with `div id="sc-nb:1"` and everything inside it, articles, species
  rows, the certificate form table, is plain HTML with no section ids. A parser that
  only reads `se:` ids sees the body correctly and the schedule not at all.
- Schedule numbering restarts. Schedule A of 2011, c.179 runs Articles I to XVI
  (Convention) and then Articles 1 to 15 (Annex). Article numbers in the schedule
  collide with body section numbers and with each other.
- Decimal labels are underscores in ids. `se:5_01` is 5.01, `se:1_1` is 1.1, and
  `se:43-ss:2_1` is subsection (2.1). A literal reading gives the wrong label.
- Some sections have no heading div. In O-0.5, sections 28.1, 43.1 and 43.2 have no
  `se:<label>-sh` sibling. In 84-200 no section has a `-sh` div at all.
- Definition order and slugs are language-specific. The `df:` slug concatenates the
  English term, the French term, and sometimes a verb pair, in the order of the
  file being read, so the same definition has different slugs in the two languages.
  The printed term, not the slug, is the stable hand-checked value.
- French cross-reference links use `lc` and `rc`, English links use `cs` and `cr`.
  French pages link the table of contents as `/fr/tdm/lc/<chapter>` for an act and
  `/fr/tdm/rc/<number>` for a regulation, and documents as `/fr/document/lc/...` and
  `/fr/document/rc/...`. The English pages use `/en/document/cs/...` for acts and
  `/en/document/cr/...` for regulations. Several of these hrefs carry a trailing
  `%20` (an encoded space), for example `/fr/document/rc/85-165%20/`.
- A `<table>` count overstates operative tables. Every file here has a header table
  listing the enabling Act or related regulations. In O-0.5 and 84-200 that header
  table is the only table in the file: the 84-200 fee is set in prose, and O-0.5 has
  no operative table at all.
- Row counts differ between languages. The Schedule A table in 2013-38 has 154
  `<tr>` rows in English and 152 in French in the raw HTML, although the two
  schedules list the same species under the same four status headings.
- Encoding. The files carry no charset meta tag in the head sections checked. The
  English 2011, c.179 file contains a soft hyphen (U+00AD, bytes C2 AD) inside the
  schedule certificate table, in the word "affixed". French text uses the
  typographic apostrophe and « » guillemets for defined terms, where English uses
  curly double quotes.
- Historical notes are amendment citations, not prose. They sit in
  `div.body.historicalnote` after the section they amend, for example
  `2011, c.20, s.11; 2013, c.38, s.1` after O-0.5 section 1. The single historical
  note in 2013-38 lists amending regulations as far forward as 2026-56, although
  the page header says "Current to 4 June 2024".
