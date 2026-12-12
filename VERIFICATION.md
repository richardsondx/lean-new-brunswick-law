# Verification

This file records how the New Brunswick build was checked:
the hand-written golden corpus, the model audit, the three
sampled measurements, the independent verifier, and the
judge's ruling. Steward is the maintainer.

## Golden corpus

Four instruments were written out by hand from the raw
source pages by an agent that never saw the generator:
the International Wills Act, 2011, c.179 (a small act
with a schedule), the Official Languages Act, O-0.5, the
List of Species at Risk Regulation, 2013-38 (the table
case), and the Fees for Services Provided under the
Liquor Control Act Regulation, 84-200 (a small regulation
read in full in both languages). The four files are
`golden/2011_c.179.json`, `golden/2013-38.json`,
`golden/84-200.json` and `golden/O-0.5.json`, with the
method in `golden/README.md`.

Result on the final build: 4 files, 0 failures
(`tools/check-golden.py`). References into schedules are
reported as scope notes under MODEL S9, not as failures.

## Model audit

MODEL-AUDIT.md records an audit of MODEL.md against the
raw source, run by an agent separate from the generator
and the verifier, against parse 7. Its overall verdict on
that build was WRONG. The findings were then fixed in the
generator: the historical note count, definition counting
(S10), sections repealed in full (S11), previous-version
snapshots (S12), French name shapes and the French
enactment-line enabling-Act reading (R2a), list
continuations (R3a), and the bare subsection self-reference
(R2c).

Two audit points stand open, and both are stated here so
the record is plain:

- The audit was not re-run end to end on the final build.
  Its checks were written against parse 7. The fixes were
  verified piece by piece (the golden corpus, the sampled
  measurements below, and the verifier), but no fresh
  full audit verdict exists for the final parse.
- Audit item 7 asked that rows in `src-data/citations.json`
  carry a class tag and that exact duplicate rows be
  dropped. That change was not made. The citation rows
  carry no class tag.

## Measurements

Three samples were drawn with fixed seeds and judged by
agents that read the raw source pages.

- Precision (seed 20261222): 200 recorded references
  sampled across strata. 193 of 200 judged correct.
  Precision 0.965. The 7 errors: four references in
  amending Acts that belong to the Act being amended, two
  self-citations recorded as external, one generic
  "la Loi" that named a different Act. Verdicts:
  `results/precision-verdicts.json`, score in
  `results/precision.json`.
- Fault composition (seed 20261223): 200 of the 1,711
  internal fault rows. Genuine 1, misread 198, missed 1,
  unclear 0. The one genuine row is the Pre-arranged
  Funeral Services Act citing its own former numbering.
  The one missed row is a citation to an item of a
  schedule, a target class the structure layer does not
  index. Projected genuine faults in the full list: about
  9 of 1,711. Verdicts: `results/fault-verdicts.json`.
- Inverse check (seed 20261224): 100 of the 371
  name-attached resolved internal citations. Misresolved
  16, fine 84, unclear 0. The floor estimate for the full
  pool is about 59 misresolved of 371. Verdicts:
  `results/inverse-verdicts.json`.

## Independent verifier

`tools/verify.py` re-derives the corpus by routes that do
not share the generator's code: regular expressions over
the raw HTML for sections, a separate stack parser for
definitions, a from-scratch resolver over the cache for
the fault lists, and direct reads of the shard files.
Final run, on the shipped parse:

```text
FAIL V1 raw-vs-cache sections/defs (7 mismatches [('en-regs', 'Rule-70', (14, 7), (14, 6)), ('fr-acts', '2011, c.160', (69, 23), (69, 22)), ('fr-acts', 'P-22.1', (174, 39), (174, 38))])
PASS V2 counts.json totals
PASS V3 faults-internal.csv (file 1711, derived 1711)
PASS V3 faults-external.csv (file 2580, derived 2580)
PASS V3 faults-defRefs.csv (file 468, derived 468)
PASS V4 shard instrument count (2598 vs 2598)
PASS V4 shard theorem count (7794)
PASS V4 instrument ids sequential
PASS V5 no sorry/native_decide ([])
PASS V6 index lists cover catalogue
PASS V7 divergences (file 0, derived 0)
PASS V8 duplicates (file 0, derived 0)
VERDICT: FAIL ['V1 raw-vs-cache sections/defs']
```

V1 compares section and definition counts, record by
record, between the raw pages and the cache. Section
counts agree on all 2,598 records. Definition counts
agree on 2,591 of 2,598 records. The 7 records that
differ, each by the verifier counting one or two more
definitions than the generator:

- Regulation Rule-70 (English): 7 against 6. This rule
  prints its terms in italic spans, not in the
  text-current spans the rest of the corpus uses. Two of
  its elements define a term through the words "title
  declaration" quoted in their bodies, and the
  generator's fallback takes that quoted phrase as the
  term for both elements, so the two elements produce
  one entry.
- Acts 2011, c.160 (French): 23 against 22. Act P-22.1
  (French): 39 against 38. Act P-7.05 (French): 25
  against 24. Regulation 2006-41 (French): 8 against 7.
  Regulation 2008-54 (French): 67 against 66. In each,
  one definition element carries two quoted terms, and
  the generator records the element under its joined
  term set while the verifier's route counts the
  element's terms singly.
- Act S-5.5 (French, the Securities Act): 121 against
  119. The same joined-term difference, twice: the plain
  terms "fonds commun de placement" and "valeur
  mobilière" are each defined inside an element that
  also defines a longer term, and the generator records
  each element once under the joined set.

No other record differs, and no section count differs
anywhere. The differences are confined to how a
definition element that carries two terms is counted.
They do not touch the section structure, the reference
resolution (V3 re-derives all three fault lists
exactly), or the proved layer (V4, V5).

### Overall verifier verdict

FAIL

The verifier fails the build on V1 alone: definition
counts disagree on 7 of 2,598 records, each a named
record with a named mechanism, set out above. Every
other check passes.

## Judge

Steward read the golden result, the audit, the three
measurements, the verifier's output, and the build log
(`results/build-log.txt`: the library and all 37 shards
checked by the Lean kernel, 37 PASS, no FAIL).

What holds:

- The structure layer is complete: every act and every
  regulation in the official catalogue, in English and
  in French, 2,598 records, with section counts in full
  agreement between the generator and the independent
  verifier on every record.
- The reference layer is proved: 7,794 theorems, three
  per record, all checked by the kernel in the shipped
  shards, with no `sorry` and no `native_decide`.
- The fault lists are exact: the verifier re-derived
  all three lists from the cache and matched every row
  (1,711 internal, 2,580 external, 468 definition
  references). The sampled composition says most of the
  internal list is misreads, and the README says so.
- The golden corpus passes 4 of 4 on the final build.

The notes:

- The verifier's V1 check fails on definition counts in
  7 of 2,598 records. Each record is named above with
  its mechanism. The differences are confined to
  definition elements that carry two terms, plus one
  regulation that prints its terms in italic spans.
  Nothing else in V1 differs, and V2 to V8 pass.
- The model audit found the parse 7 build WRONG. Its
  fixes are in the shipped generator and were verified
  piece by piece, but the audit was not re-run end to
  end on the final build.
- Audit item 7 (a class tag on citation rows, and
  dropping exact duplicate citation rows) was not done.
- The inverse check puts a floor of about 59 misresolved
  citations among the 371 name-attached resolved internal
  citations. The README states this limit.

None of the notes touches the section structure, the
proved layer, or the fault lists. Each note is recorded
in the README's Limits section in the same terms.

### Overall judge verdict

COMPLETE WITH NOTES
