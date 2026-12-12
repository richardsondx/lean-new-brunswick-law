# Model audit

Auditor: independent model auditor. I did not write the generator or the verifier.
Method: I read MODEL.md in full, golden/README.md, and results/counts.json.
I then checked the rules against the raw HTML in src-data/docs and the records
in src-data/cache.json and src-data/citations.json.
Citation sample: 30 internal, 30 external, and 10 definition references drawn
from src-data/citations.json, plus targeted probes for the risk areas named
in the audit scope. citations.json carries no table class marker, so no table
class sample could be drawn from that file. Table checks were done in raw HTML.

## S5. Section identity is the pair (context, label)

Verdict: CONFIRMED WITH NOTES.

Evidence: cache.json holds 69,732 sections and every one has context body.
No instrument has a duplicate (context, label) pair. counts.json also reports
duplicates 0. A raw scan of all 2,598 files found no duplicate top level se:
id inside any one file. The pair rule is safe, but it is never tested by this
source, because no schedule contains a section. See S4 and S9 below. The rule
protects against a case that does not occur in the current source.

Schedule contexts in the raw source: 610 files contain sc-nb divs, 1,426 divs
in total. A scan for se: ids after the first sc-nb div in each file found zero.
So contexts sch1, sch2 and so on never occur in the parsed records. MODEL.md
S4 describes them as if they occur. S9 states the true position. The two rules
read against each other and should be reconciled.

## S6. Parts are headings only and do not restart numbering

Verdict: CONFIRMED.

Evidence: no raw file contains the same top level se: label twice, so no part
restarts numbering anywhere in the 2,598 files. English Acts use PART headings
sparsely in the text scanned. Section counts match between languages for every
instrument, which would be unlikely if one language restarted numbering at a
part and the other did not.

## S7. Historical notes are counted and excluded

Verdict: WRONG on the count. The exclusion itself is confirmed.

Evidence for exclusion: every historical note block in the raw source uses one
class only, body historicalnote. No other note class was found. The only near
misses are schedule-amended (18 divs, a schedule context marker, seen in
src-data/docs/regs/2000-47.en.html) and amendingtitle headings. No amendments
not in force or related provisions block uses a different class in the files
scanned. The largest note holders are I-12 (658 raw note divs in English),
91-191, and M-17, and their notes sit in the same single class.

Evidence against the count: the raw source holds 52,809 historicalnote divs.
counts.json reports notesExcluded 47,597, and cache.json per instrument notes
sum to the same 47,597. The gap is 5,212 notes, about one in ten.
Two spot checks: O-0.5 English has 32 note divs in the raw HTML and the golden
corpus also counts 32, but cache.json records 24 notes for O-0.5.
I-12 English has 658 note divs in the raw HTML, but cache.json records 627.
The published notesExcluded number does not match the raw source.

## S8. Table text is not body text; table references form a separate class

Verdict: CONFIRMED WITH NOTES.

Evidence: counts.json reports tableRefs separately (1,243 internal, 3,383
external, 2 definition references, 4,628 total), apart from the main classes.
Raw spot checks fit the rule: I-12.en.html has 2 tables, M-17.en.html has 3,
91-191.en.html has 9, and the header table that lists the enabling Act appears
in files with no operative table at all, as the golden README states for
O-0.5 and 84-200. The Schedule A table in 2013-38 contains species rows and
no provision citations.
Note: citations.json does not tag its rows by class, so the table class cannot
be sampled or rechecked from that file. Anyone auditing table references must
go back to the raw HTML. The file should carry the class on each row.

## S10. A definition element is a unit; repealed definition stubs are not recorded

Verdict: WRONG in the recorded subdivisions. One gap on repealed material.

Evidence: in cache.json, the subdivisions list of a section includes the
paragraphs nested inside its definitions, recorded with the definition slug
inside the designator. Example: S-5.5 section 1 in en-acts lists 284 subs,
including df:(1)(associatepersonnequiaunlien) and then
p:(1)(associatepersonnequiaunlien)(a) through (f), and the same pattern for
benchmark and clearing agency. Across the corpus, 4,697 subs entries start
with df: and about 6,194 subs entries carry a long definition slug. The total
of all subs entries is 326,484, which is exactly the subdivisions headline in
counts.json. So definition paragraphs are counted in the published
subdivisions number, although S10 says they are part of the definition and
not subdivisions of the section. The entries are at least marked with the
slug, so the fix is a filter, not a reparse.
Gap: repealed-parent-text on this site also marks whole repealed subsections,
not only definition stubs. Example: 2011_c.106.en.html section 2 subsection
(3) carries the span repealed-parent-text with the text Repealed: 2016, c.28,
s.10, and cache.json still records ss:(3) in section 2 of 2011, c.106 as a
current subdivision. MODEL.md has no rule for repealed sections or
subsections. They are modelled as current law. See also the definition
reference disagreement from repealed section 0.1 of 2011, c.152 under R5
sampling below.

## R1. External references from the site hyperlinks

Verdict: WRONG as written. The practice looks right; the rule text is incomplete.

Evidence: R1 names only hrefs of the form /en/document/(cs|cr)/<id> and the
/fr/ form of the same. French pages do not use cs and cr. They use lc for Acts
and rc for regulations. Counts from the raw source: cs 22,854 hrefs, lc
22,248, cr 1,784, rc 1,780. Example: O-0.5.fr.html links
/fr/document/lc/2011, c.160 and /fr/document/rc/85-165%20/, while
O-0.5.en.html links the same targets as /en/document/cs/2011, c.160 and
/en/document/cr/85-165%20/. The golden README records the lc and rc forms.
The model text does not. A reader who implements R1 as written loses every
French hyperlink reference.
Second point: many regulation hrefs carry a trailing %20 and slash, for
example /en/document/cr/85-165%20/. R1 says the target is URL-decoded.
Decoding gives a trailing space. The rule should say the decoded id is also
trimmed, or some external targets will miss the instrument index.

## R2. Internal references from text patterns

Verdict: CONFIRMED WITH NOTES.

Evidence: the sampled internal citations match the raw text. Examples:
U-3 section 36, sections 3 to 16, recorded targets include each label in the
range. C-6 section 6.6 cites section 6.4 and records 6.4. 2015, c.23 section 7
cites paragraph 6(1)(c) and records section 6, as the rule states.
Note: the French keyword list in R2 does not include sous-alinéa or division,
yet the raw French text uses both often, for example fr-regs 2009-20 section
27, which strings together alinéa, sous-alinéa and division citations. Those
citations still record the section label because a nearby article keyword
carries them, but a lone sous-alinéa citation with no keyword nearby would be
missed. The rule text should name this limit.

## R2a. Name attachment, including of the Act in a regulation

Verdict: CONFIRMED WITH NOTES, with disagreements found in the French sample.

What holds: the enabling Act route works at scale in English regulations.
Regulation 2000-4 cites subsection 8(1), 19(1), 19(2), 20(1) and section 23.1
of the Act, and every one is recorded as external to 2014, c.132, the enabling
Act. In Acts, of this Act stays internal in the sample.
Disagreement 1: fr-regs 85-153, frontmatter. The enactment line reads En vertu
de l'article 27 de la Loi sur la pension de retraite des enseignants. That Act
is in the index as 2014, c.61. The citation is recorded with target la Loi,
the fallback fault form, although the enabling Act was named in the line the
rule says the generator reads.
Disagreement 2: fr-regs 2015-4 section 3. Several permits are described as
pris en vertu de la Loi through New Brunswick Regulation 84-133. The records
again carry target la Loi. The attachment chain is longer here, so this one is
weaker than disagreement 1, but the fallback was used where the sentence names
its route to the Act.
Disagreement 3: fr-acts 2016, c.112 section 1. An external record carries the
name Loi fédérale ni. That is not the shape of a title. The R2a refinement
says such a capture is not a name and the citation falls back. It was recorded
as a name instead.
Disagreement 4: fr-regs 94-33 section 17. An external record carries the name
Loi qu'il a reçue, captured from l'article 8 ou 12 de la Loi qu'il a reçue.
That is a clause, not a title, and the same refinement should have rejected it.
Pattern: all four disagreements are French. The French title shape check in
R2a is weaker than the rule claims.

## R2b. Sentence level attachment

Verdict: CONFIRMED WITH NOTES.

Evidence: no sampled citation contradicted the rule. The sample had few true
list attachment cases, so this verdict rests on a thin sample. The rule
interacts with R2a: where the sentence attachment is French and the name check
fails, R2b inherits the R2a failures above. A larger targeted sample of list
sentences is advised before the numbers are treated as final.

## R2c. Bare subsection citations cite the citing section itself

Verdict: CONFIRMED WITH NOTES.

Evidence: I sampled bare subsection citations across Acts and regulations.
The sampled ones point at the citing section's own subsection. Examples:
2011, c.101 section 3, subsection (1), recorded to section 3. 2011, c.103
section 2, Subsection (1) does not apply, recorded to section 2. 2011, c.147
sections 17 and 18, subject to subsection (2), recorded to the citing section
even though subsection 16(1) and 16(2) appear earlier in the same sentence.
Risk noted: 475 internal records have a context window that names another
section before the bare subsection word. In each one I opened, the bare
subsection still meant the citing section's own, because the named section
carried its own designator, as in subsection 31(1) at 2011, c.125 section 34.
The rule held in every case checked, but the class is large (about 34,000
self records carry a bare subsection pattern) and a small error rate would
move the internal count. The verdict is confirmed on the sample, not proven
for the whole class.

## R3. Ranged citations are split; decimal ranges record endpoints only

Verdict: CONFIRMED.

Evidence: fr-regs 87-97 section 239, articles 241 à 249, is recorded as nine
records, one per label 241 to 249. en-acts C-13 section 86.11, sections 86.1
to 86.9, records the two decimal endpoints 86.1 and 86.9 only, as the rule
states. en-acts 2013, c.7 section 50.7, sections 50.1 to 50.61, records 50.1
and 50.61 only. Section 139.3 of the same Act, sections 50.1 to 50.9, records
the two endpoints. The decimal endpoint rule matches the source in each case
opened.
Note: citations.json contains exact duplicate rows for some ranged citations,
for example the 50.1 record at 2013, c.7 section 50.7 appears twice with the
same context. counts.json totals are lower than the row count of
citations.json (125,298 rows against 75,632 records across the classes), so a
deduplication step exists somewhere, but the audit file does not show it.

## R3a. List continuations belong to the citation

Verdict: CONFIRMED.

Evidence: en-acts B-9.1 section 123 cites sections 121 and 122 and records
both labels. fr-regs 87-97 section 239 records every label of its list and
range forms. The golden corpus case, Official Languages Act sections 33
and 45, is consistent with the raw text.

## Definition reference sampling (R5 scope)

Ten definition references were sampled. Eight match the raw text. Two notes:
First, en-regs 2011-73 section 2, definition of Act, and fr-regs 2014-30
section 2, définition de Loi, are the instruments' own definition sections.
The pattern fires on the definition itself, not only on later uses of the
term. The records resolve, so they are not faults, but the class mixes
definitions with references to definitions.
Second, disagreement 5: en-acts 2011, c.152 section 0.1 records a definition
reference to fiscal year. Section 0.1 is repealed in full; the raw text reads
Definition of fiscal year, Repealed: 2019, c.29, s.1, and the section body is
the repeal note alone. A reference extracted from a repealed section should
not be recorded as a current reference. This is the repealed material gap
noted under S10.

## English and French section counts

Checked as part of scope item 1: every chapter in en-acts has the same section
count in fr-acts, and every chapter in en-regs matches fr-regs. 426 Acts and
873 regulations per language, no differences. counts.json divergences 0 is
consistent with cache.json. The largest instruments also match: 91-191 with
576 sections in both languages, I-12 with 551, M-17 with 496. The sections
with the most subdivisions match too: S-5.5 section 200 with 301 subs in both
languages, S-5.5 section 1 with 284.

## Citation disagreement count

Sample: 30 internal, 30 external, 10 definition references.
Disagreements found: 5. Four sit in R2a French name attachment and the
enabling Act fallback. One sits in repealed material under S10 and R5.
All five are listed with document, site, and correct reading above.

## Recommended generator changes (recommend only)

1. Fix the historical note count. Recount body historicalnote divs from the
   raw HTML and republish notesExcluded. The current figure is short by
   about 5,212.
2. Exclude definition nested paragraphs and df: entries from the
   subdivisions count, or publish them as their own line. S10 already states
   the rule; the count does not follow it.
3. Add a rule for repealed sections and subsections marked
   repealed-parent-text, and stop extracting references from repealed
   sections. Decide whether they count as current sections and say so in
   MODEL.md.
4. Strengthen the French name shape check in R2a. Reject captures that are
   clauses, such as Loi qu'il a reçue and Loi fédérale ni, and fall back as
   the rule already provides.
5. Read the French enactment line for the enabling Act in regulations. The
   85-153 case names the Act in the line and still fell back to la Loi.
6. Correct R1 in MODEL.md to name the French lc and rc href forms, and state
   that decoded target ids are trimmed of trailing space.
7. Tag every row of citations.json with its class, including the table class,
   and remove exact duplicate rows, so the next audit can sample each class
   from the file directly.
8. Reconcile S4 with S9 in MODEL.md. In this source, schedule contexts hold
   no sections, so schN contexts never occur in the records.

MODEL AUDIT: WRONG
